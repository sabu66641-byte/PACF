"""Bounded telemetry sinks: in-memory and durable SQLite reference implementations."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import sqlite3
from pathlib import Path
from threading import RLock
from typing import Protocol

from .codec import decode_record, encode_record
from .schema import TelemetryEvent


class TelemetrySink(Protocol):
    def emit(self, event: TelemetryEvent) -> None: ...


@dataclass(frozen=True, slots=True)
class StoredTelemetry:
    sequence: int
    event: TelemetryEvent


class InMemoryTelemetrySink:
    """Bounded process-local sink; rejects overflow instead of silently dropping events."""
    def __init__(self, capacity: int = 10_000) -> None:
        if type(capacity) is not int or not 1 <= capacity <= 1_000_000:
            raise ValueError("capacity must be an integer from 1 to 1,000,000")
        self.capacity = capacity
        self._events: deque[TelemetryEvent] = deque()
        self._lock = RLock()

    def emit(self, event: TelemetryEvent) -> None:
        if not isinstance(event, TelemetryEvent):
            raise TypeError("event must be a TelemetryEvent")
        with self._lock:
            if len(self._events) >= self.capacity:
                raise OverflowError("telemetry capacity reached; no events were evicted")
            self._events.append(event)

    def snapshot(self) -> tuple[TelemetryEvent, ...]:
        with self._lock:
            return tuple(self._events)

    def __len__(self) -> int:
        with self._lock:
            return len(self._events)


class SQLiteTelemetrySink:
    """Append-only durable telemetry sink with explicit capacity and cursor reads.

    The SQLite file is not an authenticated audit log. Host file permissions,
    encryption, retention, backup, and signed export remain deployment concerns.
    Capacity is enforced transactionally; no event is silently evicted.
    """

    SCHEMA_VERSION = 1

    def __init__(
        self,
        database: str | Path,
        capacity: int = 100_000,
        *,
        max_event_bytes: int = 64 * 1024,
        max_total_bytes: int = 128 * 1024 * 1024,
    ) -> None:
        if not isinstance(database, (str, Path)) or not str(database):
            raise ValueError("database must be a non-empty path string or Path")
        if type(capacity) is not int or not 1 <= capacity <= 10_000_000:
            raise ValueError("capacity must be between 1 and 10,000,000")
        if type(max_event_bytes) is not int or not 256 <= max_event_bytes <= 1_048_576:
            raise ValueError("max_event_bytes must be between 256 bytes and 1 MiB")
        if type(max_total_bytes) is not int or not max_event_bytes <= max_total_bytes <= 4 * 1024 * 1024 * 1024:
            raise ValueError("max_total_bytes must be between max_event_bytes and 4 GiB")

        self.database = str(database)
        self.capacity = capacity
        self.max_event_bytes = max_event_bytes
        self.max_total_bytes = max_total_bytes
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
            raise RuntimeError("telemetry sink is closed")

    def _initialize(self) -> None:
        with self._lock:
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS pacf_telemetry_meta (
                    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
                    schema_version INTEGER NOT NULL
                )
                """
            )
            row = self._connection.execute(
                "SELECT schema_version FROM pacf_telemetry_meta WHERE singleton = 1"
            ).fetchone()
            if row is None:
                self._connection.execute(
                    "INSERT INTO pacf_telemetry_meta(singleton, schema_version) VALUES (1, ?)",
                    (self.SCHEMA_VERSION,),
                )
            elif row[0] != self.SCHEMA_VERSION:
                raise ValueError("unsupported telemetry database schema version")
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS pacf_telemetry_events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL UNIQUE,
                    event_payload BLOB NOT NULL,
                    event_size INTEGER NOT NULL
                        CHECK (event_size >= 0 AND event_size = length(event_payload))
                )
                """
            )
            count, total_bytes, largest = self._connection.execute(
                """
                SELECT COUNT(*), COALESCE(SUM(event_size), 0), COALESCE(MAX(event_size), 0)
                FROM pacf_telemetry_events
                """
            ).fetchone()
            if count > self.capacity or total_bytes > self.max_total_bytes or largest > self.max_event_bytes:
                raise ValueError("existing telemetry exceeds configured capacity limits")

    def emit(self, event: TelemetryEvent) -> None:
        if not isinstance(event, TelemetryEvent):
            raise TypeError("event must be a TelemetryEvent")
        payload = encode_record(event)
        if len(payload) > self.max_event_bytes:
            raise ValueError("telemetry event exceeds the per-event byte limit")
        with self._lock:
            self._ensure_open()
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                duplicate = self._connection.execute(
                    "SELECT 1 FROM pacf_telemetry_events WHERE event_id = ?",
                    (event.event_id,),
                ).fetchone()
                if duplicate is not None:
                    raise KeyError("telemetry event_id already exists")
                count, total_bytes = self._connection.execute(
                    "SELECT COUNT(*), COALESCE(SUM(event_size), 0) "
                    "FROM pacf_telemetry_events"
                ).fetchone()
                if count >= self.capacity:
                    raise OverflowError("telemetry event capacity reached; no events were evicted")
                if total_bytes + len(payload) > self.max_total_bytes:
                    raise OverflowError("telemetry byte capacity reached; no events were evicted")
                self._connection.execute(
                    """
                    INSERT INTO pacf_telemetry_events(event_id, event_payload, event_size)
                    VALUES (?, ?, ?)
                    """,
                    (event.event_id, sqlite3.Binary(payload), len(payload)),
                )
                self._connection.execute("COMMIT")
            except sqlite3.IntegrityError as exc:
                self._connection.execute("ROLLBACK")
                raise KeyError("telemetry event_id already exists") from exc
            except KeyError:
                self._connection.execute("ROLLBACK")
                raise
            except Exception:
                self._connection.execute("ROLLBACK")
                raise

    def read_after(self, sequence: int = 0, *, limit: int = 1000) -> tuple[StoredTelemetry, ...]:
        if type(sequence) is not int or sequence < 0:
            raise ValueError("sequence must be a non-negative integer")
        if type(limit) is not int or not 1 <= limit <= 100_000:
            raise ValueError("limit must be between 1 and 100,000")
        with self._lock:
            self._ensure_open()
            rows = self._connection.execute(
                """
                SELECT sequence, event_payload, event_size
                FROM pacf_telemetry_events
                WHERE sequence > ?
                ORDER BY sequence ASC
                LIMIT ?
                """,
                (sequence, limit),
            ).fetchall()
        stored: list[StoredTelemetry] = []
        for row_sequence, payload, stored_size in rows:
            if (
                not isinstance(payload, bytes)
                or type(stored_size) is not int
                or stored_size != len(payload)
                or stored_size > self.max_event_bytes
            ):
                raise ValueError("telemetry storage integrity check failed")
            decoded = decode_record(payload)
            if not isinstance(decoded, TelemetryEvent):
                raise ValueError("telemetry store contains a non-telemetry record")
            stored.append(StoredTelemetry(int(row_sequence), decoded))
        return tuple(stored)

    @property
    def bytes_used(self) -> int:
        with self._lock:
            self._ensure_open()
            row = self._connection.execute(
                "SELECT COALESCE(SUM(event_size), 0) FROM pacf_telemetry_events"
            ).fetchone()
            return int(row[0])

    def __len__(self) -> int:
        with self._lock:
            self._ensure_open()
            return int(self._connection.execute(
                "SELECT COUNT(*) FROM pacf_telemetry_events"
            ).fetchone()[0])

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._connection.close()
                self._closed = True

    def __enter__(self) -> "SQLiteTelemetrySink":
        with self._lock:
            self._ensure_open()
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.close()


__all__ = [
    "TelemetrySink", "InMemoryTelemetrySink", "StoredTelemetry", "SQLiteTelemetrySink",
]
