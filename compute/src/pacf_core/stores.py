"""Durable local result storage with conservative integrity checks."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from threading import RLock

from .cnf import ResultRecord, StoredResult
from .contracts import InputVersion


_MAX_RESULT_BYTES = 1024 * 1024 * 1024
_MAX_TOTAL_BYTES = 4 * 1024 * 1024 * 1024
_MAX_RECORD_METADATA_BYTES = 1024 * 1024
_MAX_TOTAL_METADATA_BYTES = 256 * 1024 * 1024
_RECORD_KEYS = {
    "result_id", "task_id", "semantic_version", "contract_fingerprint",
    "inputs", "produced_at", "valid_until", "output_digest",
}


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    values: dict[str, object] = {}
    for key, value in pairs:
        if key in values:
            raise ValueError("duplicate result-record JSON key")
        values[key] = value
    return values


def _record_to_json(record: ResultRecord) -> str:
    value = {
        "result_id": record.result_id,
        "task_id": record.task_id,
        "semantic_version": record.semantic_version,
        "contract_fingerprint": record.contract_fingerprint,
        "inputs": [
            {"input_id": item.input_id, "version": item.version}
            for item in record.inputs
        ],
        "produced_at": record.produced_at,
        "valid_until": record.valid_until,
        "output_digest": record.output_digest,
    }
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def _record_from_json(value: str) -> ResultRecord:
    decoded = json.loads(value, object_pairs_hook=_reject_duplicate_keys)
    if not isinstance(decoded, dict) or set(decoded) != _RECORD_KEYS:
        raise ValueError("stored result metadata has an invalid field set")
    raw_inputs = decoded["inputs"]
    if not isinstance(raw_inputs, list):
        raise ValueError("stored result inputs must be an array")
    inputs: list[InputVersion] = []
    for item in raw_inputs:
        if not isinstance(item, dict) or set(item) != {"input_id", "version"}:
            raise ValueError("stored input version has an invalid field set")
        inputs.append(InputVersion(item["input_id"], item["version"]))
    return ResultRecord(
        result_id=decoded["result_id"],
        task_id=decoded["task_id"],
        semantic_version=decoded["semantic_version"],
        contract_fingerprint=decoded["contract_fingerprint"],
        inputs=tuple(inputs),
        produced_at=decoded["produced_at"],
        valid_until=decoded["valid_until"],
        output_digest=decoded["output_digest"],
    )


class SQLiteResultStore:
    """Transactional durable local store; persistence does not establish trust.

    Stored output bytes are rechecked against their SHA-256 digest on every read.
    The database is not authenticated, signed, encrypted, or a trusted provenance
    anchor. File-system permissions and backup policy remain host responsibilities.
    """

    SCHEMA_VERSION = 1

    def __init__(
        self,
        database: str | Path,
        capacity: int = 100_000,
        *,
        max_result_bytes: int = 16 * 1024 * 1024,
        max_total_bytes: int = 256 * 1024 * 1024,
        max_total_metadata_bytes: int = 256 * 1024 * 1024,
    ) -> None:
        if not isinstance(database, (str, Path)):
            raise TypeError("database must be a path string or pathlib.Path")
        database_path = str(database)
        if not database_path:
            raise ValueError("database path must not be empty")
        if type(capacity) is not int or not 1 <= capacity <= 1_000_000:
            raise ValueError("capacity must be an integer from 1 to 1,000,000")
        if type(max_result_bytes) is not int or not 1 <= max_result_bytes <= _MAX_RESULT_BYTES:
            raise ValueError("max_result_bytes must be an integer from 1 byte to 1 GiB")
        if type(max_total_bytes) is not int or not 1 <= max_total_bytes <= _MAX_TOTAL_BYTES:
            raise ValueError("max_total_bytes must be an integer from 1 byte to 4 GiB")
        if max_result_bytes > max_total_bytes:
            raise ValueError("max_result_bytes cannot exceed max_total_bytes")
        if (
            type(max_total_metadata_bytes) is not int
            or not 1 <= max_total_metadata_bytes <= _MAX_TOTAL_BYTES
        ):
            raise ValueError("max_total_metadata_bytes must be an integer from 1 byte to 4 GiB")

        self.database = database_path
        self.capacity = capacity
        self.max_result_bytes = max_result_bytes
        self.max_total_bytes = max_total_bytes
        self.max_total_metadata_bytes = max_total_metadata_bytes
        self._lock = RLock()
        self._closed = False
        self._connection = sqlite3.connect(
            self.database, timeout=5.0, isolation_level=None, check_same_thread=False
        )
        try:
            self._connection.execute("PRAGMA busy_timeout = 5000")
            self._connection.execute("PRAGMA synchronous = FULL")
            if self.database != ":memory:":
                self._connection.execute("PRAGMA journal_mode = WAL")
            self._initialize()
        except Exception:
            self._connection.close()
            self._closed = True
            raise

    def _ensure_open(self) -> None:
        if self._closed:
            raise RuntimeError("result store is closed")

    def _initialize(self) -> None:
        with self._lock:
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS pacf_result_store_meta (
                    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
                    schema_version INTEGER NOT NULL
                )
                """
            )
            row = self._connection.execute(
                "SELECT schema_version FROM pacf_result_store_meta WHERE singleton = 1"
            ).fetchone()
            if row is None:
                self._connection.execute(
                    "INSERT INTO pacf_result_store_meta(singleton, schema_version) VALUES (1, ?)",
                    (self.SCHEMA_VERSION,),
                )
            elif row[0] != self.SCHEMA_VERSION:
                raise ValueError("unsupported SQLite result-store schema version")
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS pacf_result_store_records (
                    result_id TEXT PRIMARY KEY,
                    record_json TEXT NOT NULL,
                    output_bytes BLOB NOT NULL,
                    output_size INTEGER NOT NULL
                        CHECK (output_size >= 0 AND output_size = length(output_bytes))
                )
                """
            )
            count, total_bytes, total_metadata, max_result, max_metadata = self._connection.execute(
                """
                SELECT COUNT(*), COALESCE(SUM(output_size), 0),
                       COALESCE(SUM(length(record_json)), 0),
                       COALESCE(MAX(output_size), 0),
                       COALESCE(MAX(length(record_json)), 0)
                FROM pacf_result_store_records
                """
            ).fetchone()
            if (
                count > self.capacity
                or total_bytes > self.max_total_bytes
                or total_metadata > self.max_total_metadata_bytes
                or max_result > self.max_result_bytes
                or max_metadata > _MAX_RECORD_METADATA_BYTES
            ):
                raise ValueError("existing database contents exceed the configured result-store limits")

    def put(self, record: ResultRecord, output_bytes: bytes) -> None:
        if not isinstance(record, ResultRecord):
            raise TypeError("record must be a ResultRecord")
        if not isinstance(output_bytes, bytes):
            raise TypeError("output_bytes must be bytes")
        if len(output_bytes) > self.max_result_bytes:
            raise ValueError("result exceeds the per-record byte limit")
        stored = StoredResult(record, output_bytes)
        record_json = _record_to_json(stored.record)
        if len(record_json.encode("utf-8")) > _MAX_RECORD_METADATA_BYTES:
            raise ValueError("result metadata exceeds the 1 MiB metadata limit")

        with self._lock:
            self._ensure_open()
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                exists = self._connection.execute(
                    "SELECT 1 FROM pacf_result_store_records WHERE result_id = ?",
                    (record.result_id,),
                ).fetchone()
                if exists is not None:
                    raise KeyError("result_id already exists; result records are immutable")
                count, total_bytes, total_metadata_bytes = self._connection.execute(
                    """
                    SELECT COUNT(*), COALESCE(SUM(output_size), 0),
                           COALESCE(SUM(length(record_json)), 0)
                    FROM pacf_result_store_records
                    """
                ).fetchone()
                if count >= self.capacity:
                    raise OverflowError("result store entry capacity reached; no records were evicted")
                if total_bytes + len(output_bytes) > self.max_total_bytes:
                    raise OverflowError("result store output-byte capacity reached; no records were evicted")
                metadata_size = len(record_json.encode("utf-8"))
                if total_metadata_bytes + metadata_size > self.max_total_metadata_bytes:
                    raise OverflowError("result store metadata-byte capacity reached; no records were evicted")
                self._connection.execute(
                    """
                    INSERT INTO pacf_result_store_records
                        (result_id, record_json, output_bytes, output_size)
                    VALUES (?, ?, ?, ?)
                    """,
                    (record.result_id, record_json, sqlite3.Binary(output_bytes), len(output_bytes)),
                )
                self._connection.execute("COMMIT")
            except Exception:
                self._connection.execute("ROLLBACK")
                raise

    def get(self, result_id: str) -> StoredResult | None:
        if not isinstance(result_id, str) or not result_id:
            raise ValueError("result_id must be a non-empty string")
        with self._lock:
            self._ensure_open()
            row = self._connection.execute(
                """
                SELECT record_json, output_bytes, output_size, length(record_json)
                FROM pacf_result_store_records
                WHERE result_id = ?
                """,
                (result_id,),
            ).fetchone()
        if row is None:
            return None
        record_json, output_bytes, output_size, metadata_size = row
        try:
            if type(metadata_size) is not int or metadata_size > _MAX_RECORD_METADATA_BYTES:
                return None
            if not isinstance(record_json, str) or not isinstance(output_bytes, bytes):
                return None
            if type(output_size) is not int or output_size != len(output_bytes):
                return None
            if output_size > self.max_result_bytes:
                return None
            stored_record = _record_from_json(record_json)
            if stored_record.result_id != result_id:
                return None
            return StoredResult(stored_record, output_bytes)
        except (TypeError, ValueError, KeyError, json.JSONDecodeError, OverflowError):
            # Malformed or corrupted rows are never exposed as reusable results.
            return None

    @property
    def metadata_bytes_used(self) -> int:
        """Number of serialized result-metadata bytes currently accounted for."""
        with self._lock:
            self._ensure_open()
            row = self._connection.execute(
                "SELECT COALESCE(SUM(length(record_json)), 0) FROM pacf_result_store_records"
            ).fetchone()
            return int(row[0])

    @property
    def bytes_used(self) -> int:
        with self._lock:
            self._ensure_open()
            row = self._connection.execute(
                "SELECT COALESCE(SUM(output_size), 0) FROM pacf_result_store_records"
            ).fetchone()
            return int(row[0])

    def __len__(self) -> int:
        with self._lock:
            self._ensure_open()
            return int(self._connection.execute(
                "SELECT COUNT(*) FROM pacf_result_store_records"
            ).fetchone()[0])

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._connection.close()
                self._closed = True

    def __enter__(self) -> "SQLiteResultStore":
        with self._lock:
            self._ensure_open()
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.close()
