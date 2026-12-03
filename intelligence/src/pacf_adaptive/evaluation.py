"""Correctness-gated, multi-objective evaluation for adaptive plans.

AIC may learn from an outcome only after the Compute Core contract gate and
an exact-output comparison both pass. Metrics are measured values: None means
unknown and is never silently converted into a measured zero.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import math
import re

_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_PLAN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,119}$")


class EvaluationStatus(StrEnum):
    ELIGIBLE = "eligible"
    CONTRACT_MISMATCH = "contract_mismatch"
    WORKLOAD_MISMATCH = "workload_mismatch"
    CONTRACT_REJECTED = "contract_rejected"
    OUTPUT_MISMATCH = "output_mismatch"


@dataclass(frozen=True, slots=True)
class PlanRunMetrics:
    """One measured run of an already-admitted plan.

    elapsed_ms covers the complete decision-to-result interval, including AIC
    feature extraction, inference, planning, search, verification, data movement,
    and execution. Optional counters are independent dimensions, not values to
    add to elapsed_ms. Raw inputs and outputs are deliberately not retained.
    """

    contract_fingerprint: str
    workload_fingerprint: str
    plan_id: str
    output_digest: str
    elapsed_ms: float
    process_cpu_ms: float | None = None
    transfer_bytes: int | None = None
    peak_memory_bytes: int | None = None
    energy_joules: float | None = None

    def __post_init__(self) -> None:
        for name in ("contract_fingerprint", "workload_fingerprint", "output_digest"):
            value = getattr(self, name)
            if not isinstance(value, str) or not _DIGEST.fullmatch(value):
                raise ValueError(f"{name} must be a lowercase SHA-256 hex digest")
        if not isinstance(self.plan_id, str) or not _PLAN_ID.fullmatch(self.plan_id):
            raise ValueError("plan_id must be a bounded identifier")
        _require_non_negative_number(self.elapsed_ms, "elapsed_ms")
        for name in ("process_cpu_ms", "energy_joules"):
            value = getattr(self, name)
            if value is not None:
                _require_non_negative_number(value, name)
        for name in ("transfer_bytes", "peak_memory_bytes"):
            value = getattr(self, name)
            if value is not None and (type(value) is not int or value < 0):
                raise ValueError(f"{name} must be a non-negative integer or None")


@dataclass(frozen=True, slots=True)
class PlanEvaluation:
    """Candidate-versus-baseline result; objectives are not scalarized."""

    status: EvaluationStatus
    baseline_plan_id: str
    candidate_plan_id: str
    elapsed_ms_saved: float | None = None
    process_cpu_ms_saved: float | None = None
    transfer_bytes_saved: int | None = None
    peak_memory_bytes_saved: int | None = None
    energy_joules_saved: float | None = None
    pareto_dominates_baseline: bool = False

    @property
    def learning_eligible(self) -> bool:
        """Eligible for offline evaluation, not approved for deployment."""
        return self.status is EvaluationStatus.ELIGIBLE


def evaluate_candidate(
    baseline: PlanRunMetrics,
    candidate: PlanRunMetrics,
    *,
    candidate_within_contract: bool,
) -> PlanEvaluation:
    """Compare exact outputs without inventing reward weights.

    The caller sets candidate_within_contract only after Compute Core has
    validated the candidate against the active correctness and resource contract.
    This first evaluator is EXACT-only: approximate workloads need their own
    task-specific error metric and explicit error budget.
    """
    if not isinstance(baseline, PlanRunMetrics) or not isinstance(candidate, PlanRunMetrics):
        raise TypeError("baseline and candidate must be PlanRunMetrics")
    if type(candidate_within_contract) is not bool:
        raise TypeError("candidate_within_contract must be bool")

    def rejected(status: EvaluationStatus) -> PlanEvaluation:
        return PlanEvaluation(status, baseline.plan_id, candidate.plan_id)

    if baseline.contract_fingerprint != candidate.contract_fingerprint:
        return rejected(EvaluationStatus.CONTRACT_MISMATCH)
    if baseline.workload_fingerprint != candidate.workload_fingerprint:
        return rejected(EvaluationStatus.WORKLOAD_MISMATCH)
    if not candidate_within_contract:
        return rejected(EvaluationStatus.CONTRACT_REJECTED)
    if baseline.output_digest != candidate.output_digest:
        return rejected(EvaluationStatus.OUTPUT_MISMATCH)

    elapsed_saved = baseline.elapsed_ms - candidate.elapsed_ms
    cpu_saved = _delta(baseline.process_cpu_ms, candidate.process_cpu_ms)
    transfer_saved = _delta(baseline.transfer_bytes, candidate.transfer_bytes)
    memory_saved = _delta(baseline.peak_memory_bytes, candidate.peak_memory_bytes)
    energy_saved = _delta(baseline.energy_joules, candidate.energy_joules)

    pairs = (
        (baseline.elapsed_ms, candidate.elapsed_ms),
        (baseline.process_cpu_ms, candidate.process_cpu_ms),
        (baseline.transfer_bytes, candidate.transfer_bytes),
        (baseline.peak_memory_bytes, candidate.peak_memory_bytes),
        (baseline.energy_joules, candidate.energy_joules),
    )
    deltas: list[float | int] = []
    fully_comparable = True
    for before, after in pairs:
        if before is None and after is None:
            continue
        if before is None or after is None:
            fully_comparable = False
            continue
        deltas.append(before - after)

    dominates = (
        fully_comparable
        and bool(deltas)
        and all(delta >= 0 for delta in deltas)
        and any(delta > 0 for delta in deltas)
    )
    return PlanEvaluation(
        status=EvaluationStatus.ELIGIBLE,
        baseline_plan_id=baseline.plan_id,
        candidate_plan_id=candidate.plan_id,
        elapsed_ms_saved=elapsed_saved,
        process_cpu_ms_saved=cpu_saved,
        transfer_bytes_saved=transfer_saved,
        peak_memory_bytes_saved=memory_saved,
        energy_joules_saved=energy_saved,
        pareto_dominates_baseline=dominates,
    )


def _delta(before: float | int | None, after: float | int | None) -> float | int | None:
    if before is None or after is None:
        return None
    return before - after


def _require_non_negative_number(value: object, name: str) -> None:
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be finite and non-negative")
