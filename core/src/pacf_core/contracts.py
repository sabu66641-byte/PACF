"""Immutable, platform-neutral computation contracts for PACF's Compute Core."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum
import hashlib
import json
import math
from typing import Iterable


class CorrectnessClass(StrEnum):
    EXACT = "exact"
    BOUNDED_APPROXIMATION = "bounded_approximation"
    PROVISIONAL = "provisional"
    ADVISORY = "advisory"


@dataclass(frozen=True, slots=True, order=True)
class InputVersion:
    input_id: str
    version: str

    def __post_init__(self) -> None:
        _require_token(self.input_id, "input_id", 160)
        _require_token(self.version, "version", 160)


@dataclass(frozen=True, slots=True)
class ResourceBudget:
    max_compute_seconds: float = 30.0
    max_memory_bytes: int = 256 * 1024 * 1024
    max_transfer_bytes: int = 64 * 1024 * 1024
    max_concurrency: int = 1
    max_total_seconds: float | None = None
    max_energy_joules: float | None = None

    def __post_init__(self) -> None:
        if (type(self.max_compute_seconds) not in (int, float)
                or not math.isfinite(self.max_compute_seconds)
                or self.max_compute_seconds <= 0):
            raise ValueError("max_compute_seconds must be finite and positive")
        for name in ("max_memory_bytes", "max_transfer_bytes", "max_concurrency"):
            value = getattr(self, name)
            if type(value) is not int or value <= 0:
                raise ValueError(f"{name} must be a positive integer")
        for name in ("max_total_seconds", "max_energy_joules"):
            value = getattr(self, name)
            if value is not None and (
                type(value) not in (int, float) or not math.isfinite(value) or value <= 0
            ):
                raise ValueError(f"{name} must be finite and positive when supplied")


@dataclass(frozen=True, slots=True)
class ComputationContract:
    task_id: str
    semantic_version: str
    inputs: tuple[InputVersion, ...]
    output_schema: str
    correctness: CorrectnessClass = CorrectnessClass.EXACT
    resource_budget: ResourceBudget = ResourceBudget()
    valid_until: float | None = None
    allowed_error: float | None = None

    def __post_init__(self) -> None:
        _require_token(self.task_id, "task_id", 160)
        _require_token(self.semantic_version, "semantic_version", 80)
        _require_token(self.output_schema, "output_schema", 160)
        if not isinstance(self.correctness, CorrectnessClass):
            raise TypeError("correctness must be a CorrectnessClass")
        if not isinstance(self.resource_budget, ResourceBudget):
            raise TypeError("resource_budget must be a ResourceBudget")
        if not isinstance(self.inputs, tuple) or any(not isinstance(x, InputVersion) for x in self.inputs):
            raise TypeError("inputs must be a tuple of InputVersion values")
        ids = [item.input_id for item in self.inputs]
        if len(ids) != len(set(ids)):
            raise ValueError("input identities must be unique")
        if tuple(sorted(self.inputs)) != self.inputs:
            raise ValueError("inputs must be sorted by input_id for stable contracts")
        if self.valid_until is not None and (
            type(self.valid_until) not in (int, float) or not math.isfinite(self.valid_until)
        ):
            raise ValueError("valid_until must be a finite timestamp or None")
        if self.allowed_error is not None and (
            type(self.allowed_error) not in (int, float)
            or not math.isfinite(self.allowed_error)
            or self.allowed_error < 0
        ):
            raise ValueError("allowed_error must be finite and non-negative")
        if self.correctness is CorrectnessClass.BOUNDED_APPROXIMATION and self.allowed_error is None:
            raise ValueError("bounded approximation requires an explicit allowed_error")
        if self.correctness is CorrectnessClass.EXACT and self.allowed_error not in (None, 0, 0.0):
            raise ValueError("exact tasks cannot declare a non-zero approximation allowance")

    @classmethod
    def create(
        cls,
        *,
        task_id: str,
        semantic_version: str,
        inputs: Iterable[InputVersion],
        output_schema: str,
        correctness: CorrectnessClass = CorrectnessClass.EXACT,
        resource_budget: ResourceBudget = ResourceBudget(),
        valid_until: float | None = None,
        allowed_error: float | None = None,
    ) -> "ComputationContract":
        return cls(
            task_id=task_id,
            semantic_version=semantic_version,
            inputs=tuple(sorted(inputs)),
            output_schema=output_schema,
            correctness=correctness,
            resource_budget=resource_budget,
            valid_until=valid_until,
            allowed_error=allowed_error,
        )

    @property
    def fingerprint(self) -> str:
        payload = {
            "task_id": self.task_id,
            "semantic_version": self.semantic_version,
            "inputs": [asdict(item) for item in self.inputs],
            "output_schema": self.output_schema,
            "correctness": self.correctness.value,
            "resource_budget": asdict(self.resource_budget),
            "valid_until": self.valid_until,
            "allowed_error": self.allowed_error,
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _require_token(value: object, name: str, max_length: int) -> None:
    if not isinstance(value, str) or not value or len(value) > max_length:
        raise ValueError(f"{name} must be a non-empty string of at most {max_length} characters")
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in value):
        raise ValueError(f"{name} cannot contain control characters")
