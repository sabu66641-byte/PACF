"""Versioned, bounded offline dataset for correctness-eligible AIC outcomes."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re

from .evaluation import EvaluationStatus, PlanRunMetrics, evaluate_candidate
from .planning import ActionKind, PlannerAction

_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_SCHEMA_VERSION = 1
_METRIC_FIELDS = {
    "contract_fingerprint", "workload_fingerprint", "plan_id", "output_digest",
    "elapsed_ms", "process_cpu_ms", "transfer_bytes", "peak_memory_bytes",
    "energy_joules",
}


def _canonical_json(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON number is forbidden: {value}")


def _metrics_payload(metrics: PlanRunMetrics) -> dict[str, object]:
    return {
        "contract_fingerprint": metrics.contract_fingerprint,
        "workload_fingerprint": metrics.workload_fingerprint,
        "plan_id": metrics.plan_id,
        "output_digest": metrics.output_digest,
        "elapsed_ms": metrics.elapsed_ms,
        "process_cpu_ms": metrics.process_cpu_ms,
        "transfer_bytes": metrics.transfer_bytes,
        "peak_memory_bytes": metrics.peak_memory_bytes,
        "energy_joules": metrics.energy_joules,
    }


def _action_payload(action: PlannerAction) -> dict[str, object]:
    return {"kind": action.kind.value, "resource_id": action.resource_id}


def _action_from_payload(payload: object) -> PlannerAction:
    if not isinstance(payload, dict) or set(payload) != {"kind", "resource_id"}:
        raise ValueError("dataset action has missing or unsupported fields")
    try:
        kind = ActionKind(payload["kind"])
    except (ValueError, TypeError) as exc:
        raise ValueError("dataset action kind is not in the finite planner action schema") from exc
    return PlannerAction(kind, resource_id=payload["resource_id"])


def _metrics_from_payload(payload: object) -> PlanRunMetrics:
    if not isinstance(payload, dict) or set(payload) != _METRIC_FIELDS:
        raise ValueError("dataset metrics have missing or unsupported fields")
    return PlanRunMetrics(**payload)


@dataclass(frozen=True, slots=True)
class OfflineSample:
    """One exact, contract-valid candidate comparison.

    Only fingerprints, action identifiers, and measured metrics are retained;
    raw workload inputs and outputs are not part of the dataset record.
    """

    workload_group_fingerprint: str
    action: PlannerAction
    compute_core_gate_passed: bool
    baseline: PlanRunMetrics
    candidate: PlanRunMetrics
    schema_version: int = _SCHEMA_VERSION

    def __post_init__(self) -> None:
        if self.schema_version != _SCHEMA_VERSION or type(self.schema_version) is not int:
            raise ValueError("unsupported offline sample schema version")
        if not isinstance(self.workload_group_fingerprint, str) or not _DIGEST.fullmatch(
            self.workload_group_fingerprint
        ):
            raise ValueError("workload_group_fingerprint must be a SHA-256 hex digest")
        if not isinstance(self.action, PlannerAction):
            raise TypeError("action must be a PlannerAction from the finite action schema")
        if type(self.compute_core_gate_passed) is not bool:
            raise TypeError("compute_core_gate_passed must be bool")
        if not self.compute_core_gate_passed:
            raise ValueError("Compute Core contract/resource gate must pass before dataset admission")
        if not isinstance(self.baseline, PlanRunMetrics) or not isinstance(
            self.candidate, PlanRunMetrics
        ):
            raise TypeError("baseline and candidate must be PlanRunMetrics")
        evaluation = evaluate_candidate(
            self.baseline, self.candidate,
            candidate_within_contract=self.compute_core_gate_passed,
        )
        if evaluation.status is not EvaluationStatus.ELIGIBLE:
            raise ValueError("only exact, identity-matched outcomes are eligible for offline storage")

    def payload(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "workload_group_fingerprint": self.workload_group_fingerprint,
            "action": _action_payload(self.action),
            "compute_core_gate_passed": self.compute_core_gate_passed,
            "baseline": _metrics_payload(self.baseline),
            "candidate": _metrics_payload(self.candidate),
        }

    @property
    def sample_id(self) -> str:
        return hashlib.sha256(_canonical_json(self.payload())).hexdigest()

    def to_json(self) -> str:
        record = self.payload()
        record["sample_id"] = self.sample_id
        return _canonical_json(record).decode("utf-8")

    @classmethod
    def from_json(cls, text: str) -> "OfflineSample":
        if not isinstance(text, str) or not text:
            raise ValueError("dataset record must be a non-empty JSON string")
        try:
            raw = json.loads(text, parse_constant=_reject_constant)
        except (json.JSONDecodeError, TypeError) as exc:
            raise ValueError("invalid dataset JSON record") from exc
        expected = {
            "schema_version", "workload_group_fingerprint", "action",
            "compute_core_gate_passed", "baseline", "candidate", "sample_id",
        }
        if not isinstance(raw, dict) or set(raw) != expected:
            raise ValueError("dataset record has missing or unsupported fields")
        claimed_id = raw.pop("sample_id")
        if not isinstance(claimed_id, str) or not _DIGEST.fullmatch(claimed_id):
            raise ValueError("sample_id must be a SHA-256 hex digest")
        sample = cls(
            schema_version=raw["schema_version"],
            workload_group_fingerprint=raw["workload_group_fingerprint"],
            action=_action_from_payload(raw["action"]),
            compute_core_gate_passed=raw["compute_core_gate_passed"],
            baseline=_metrics_from_payload(raw["baseline"]),
            candidate=_metrics_from_payload(raw["candidate"]),
        )
        if sample.sample_id != claimed_id:
            raise ValueError("offline dataset record digest mismatch")
        return sample


@dataclass(frozen=True, slots=True)
class DatasetSplit:
    train: tuple[OfflineSample, ...]
    validation: tuple[OfflineSample, ...]
    test: tuple[OfflineSample, ...]


class OfflineDataset:
    """In-memory bounded dataset with explicit JSONL import/export.

    Exported JSONL can be stored by an external durable store. This class does
    not claim persistence, authentication, or tamper-proof provenance.
    """

    def __init__(
        self,
        *,
        max_records: int = 10_000,
        max_total_bytes: int = 16 * 1024 * 1024,
        max_record_bytes: int = 16 * 1024,
    ) -> None:
        if type(max_records) is not int or not 1 <= max_records <= 1_000_000:
            raise ValueError("max_records must be between 1 and 1,000,000")
        if type(max_total_bytes) is not int or not 1024 <= max_total_bytes <= 64 * 1024 * 1024:
            raise ValueError("max_total_bytes must be between 1 KiB and 64 MiB")
        if type(max_record_bytes) is not int or not 256 <= max_record_bytes <= max_total_bytes:
            raise ValueError("max_record_bytes must be between 256 bytes and max_total_bytes")
        self.max_records = max_records
        self.max_total_bytes = max_total_bytes
        self.max_record_bytes = max_record_bytes
        self._records: list[OfflineSample] = []
        self._sample_ids: set[str] = set()
        self._bytes_used = 0

    def append(self, sample: OfflineSample) -> str:
        if not isinstance(sample, OfflineSample):
            raise TypeError("sample must be an OfflineSample")
        sample_id = sample.sample_id
        if sample_id in self._sample_ids:
            raise KeyError("offline sample already exists")
        encoded_size = len(sample.to_json().encode("utf-8"))
        if encoded_size > self.max_record_bytes:
            raise ValueError("offline sample exceeds the per-record byte limit")
        if len(self._records) >= self.max_records:
            raise OverflowError("offline dataset record capacity reached; no samples were evicted")
        if self._bytes_used + encoded_size + 1 > self.max_total_bytes:
            raise OverflowError("offline dataset byte capacity reached; no samples were evicted")
        self._records.append(sample)
        self._sample_ids.add(sample_id)
        self._bytes_used += encoded_size + 1
        return sample_id

    def to_jsonl(self) -> str:
        if not self._records:
            return ""
        return "\n".join(sample.to_json() for sample in self._records) + "\n"

    @classmethod
    def from_jsonl(
        cls,
        text: str,
        *,
        max_records: int = 10_000,
        max_total_bytes: int = 16 * 1024 * 1024,
        max_record_bytes: int = 16 * 1024,
    ) -> "OfflineDataset":
        if not isinstance(text, str):
            raise TypeError("JSONL input must be a string")
        dataset = cls(
            max_records=max_records,
            max_total_bytes=max_total_bytes,
            max_record_bytes=max_record_bytes,
        )
        source_size = len(text.encode("utf-8"))
        if source_size > max_total_bytes:
            raise OverflowError("JSONL input exceeds the dataset byte limit")
        if not text:
            return dataset
        lines = text.splitlines()
        if not lines or any(not line for line in lines):
            raise ValueError("JSONL input cannot contain blank records")
        for line in lines:
            if len(line.encode("utf-8")) > max_record_bytes:
                raise ValueError("JSONL record exceeds the per-record byte limit")
            dataset.append(OfflineSample.from_json(line))
        return dataset

    def split(
        self,
        *,
        seed: str,
        train_percent: int = 80,
        validation_percent: int = 10,
    ) -> DatasetSplit:
        """Split by workload family so one family cannot leak across partitions."""
        if not isinstance(seed, str) or not seed or len(seed) > 128:
            raise ValueError("seed must be a non-empty string of at most 128 characters")
        if type(train_percent) is not int or type(validation_percent) is not int:
            raise TypeError("split percentages must be integers")
        if not 1 <= train_percent <= 98 or not 1 <= validation_percent <= 98:
            raise ValueError("train and validation percentages must be between 1 and 98")
        if train_percent + validation_percent >= 100:
            raise ValueError("test split must retain at least one percent")

        train: list[OfflineSample] = []
        validation: list[OfflineSample] = []
        test: list[OfflineSample] = []
        family_assignments: dict[str, str] = {}
        for sample in self._records:
            family = sample.workload_group_fingerprint
            partition = family_assignments.get(family)
            if partition is None:
                digest = hashlib.sha256(
                    (seed + "\0" + family).encode("utf-8")
                ).digest()
                bucket = int.from_bytes(digest[:8], "big") % 100
                if bucket < train_percent:
                    partition = "train"
                elif bucket < train_percent + validation_percent:
                    partition = "validation"
                else:
                    partition = "test"
                family_assignments[family] = partition
            if partition == "train":
                train.append(sample)
            elif partition == "validation":
                validation.append(sample)
            else:
                test.append(sample)

        return DatasetSplit(tuple(train), tuple(validation), tuple(test))

    @property
    def bytes_used(self) -> int:
        return self._bytes_used

    def __len__(self) -> int:
        return len(self._records)
