"""Budgeted self-improvement using verified episodic memory.

The policy learns by reusing exact, contract-valid measured outcomes. Similar
workloads may transfer evidence only under a strict distance and support gate.
No neural framework, LLM, arbitrary code execution, or production write is used.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from enum import StrEnum
import hashlib
import math
import random
from typing import Protocol

from .authority import Capability, CapabilityAuthority
from .evaluation import PlanRunMetrics, evaluate_candidate
from .planning import (
    ActionKind,
    ConstrainedPlanner,
    PlannerAction,
    PlannerDecision,
    PlannerObservation,
)


class ImprovementFinding(StrEnum):
    VERIFIED_PLAN_AVAILABLE = "verified_plan_available"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    OUT_OF_DISTRIBUTION = "out_of_distribution"
    NO_VERIFIED_GAIN = "no_verified_gain"
    EVIDENCE_REJECTED = "evidence_rejected"
    SANDBOX_BUDGET_EXHAUSTED = "sandbox_budget_exhausted"
    NO_ELIGIBLE_EXPERIMENT = "no_eligible_experiment"


@dataclass(frozen=True, slots=True)
class ExperimentBudget:
    max_cpu_ms: int = 20
    max_memory_bytes: int = 2 * 1024 * 1024
    max_steps: int = 64
    network_access: bool = False
    filesystem_write: bool = False
    arbitrary_code: bool = False

    def __post_init__(self) -> None:
        if type(self.max_cpu_ms) is not int or not 1 <= self.max_cpu_ms <= 20:
            raise ValueError("sandbox CPU budget must be between 1 and 20 ms")
        if type(self.max_memory_bytes) is not int or not 1024 <= self.max_memory_bytes <= 2 * 1024 * 1024:
            raise ValueError("sandbox memory budget must be between 1 KiB and 2 MiB")
        if type(self.max_steps) is not int or not 1 <= self.max_steps <= 64:
            raise ValueError("sandbox steps must be between 1 and 64")
        if self.network_access or self.filesystem_write or self.arbitrary_code:
            raise ValueError("AIC sandbox cannot access network, write arbitrary files, or execute arbitrary code")


@dataclass(frozen=True, slots=True)
class ExperimentEvidence:
    """Untrusted sandbox result awaiting verification by a host/Compute adapter."""

    context_features: tuple[float, ...]
    sample: object

    def __post_init__(self) -> None:
        if not isinstance(self.context_features, tuple) or not self.context_features or len(self.context_features) > 128:
            raise ValueError("context_features must be a non-empty bounded tuple")
        if any(type(value) not in (int, float) or not math.isfinite(value) for value in self.context_features):
            raise ValueError("context_features must be finite numbers")


class EvidenceVerifier(Protocol):
    """Trusted host-injected verifier for Compute Core contract/result receipts."""

    def verify(self, evidence: ExperimentEvidence) -> bool: ...


class SandboxExperimentRunner(Protocol):
    """Host-provided runner for a finite PlannerAction, not arbitrary executable input."""

    def evaluate(
        self,
        observation: PlannerObservation,
        action: PlannerAction,
        *,
        budget: ExperimentBudget,
    ) -> ExperimentEvidence: ...


@dataclass(frozen=True, slots=True)
class _StoredExperience:
    context_features: tuple[float, ...]
    sample: object
    sample_key: str
    byte_size: int


@dataclass(frozen=True, slots=True)
class ExperienceMatch:
    experience: _StoredExperience
    distance: float


class VerifiedEpisodicMemory:
    """Bounded memory; verification happens before any record enters the memory."""

    def __init__(self, *, max_records: int = 2048, max_bytes: int = 8 * 1024 * 1024) -> None:
        if type(max_records) is not int or not 1 <= max_records <= 100_000:
            raise ValueError("max_records must be from 1 to 100,000")
        if type(max_bytes) is not int or not 1024 <= max_bytes <= 64 * 1024 * 1024:
            raise ValueError("max_bytes must be from 1 KiB to 64 MiB")
        self.max_records = max_records
        self.max_bytes = max_bytes
        self._items: deque[_StoredExperience] = deque()
        self._keys: set[str] = set()
        self._bytes = 0

    def append_verified(
        self,
        evidence: ExperimentEvidence,
        *,
        verifier: EvidenceVerifier,
        authority: CapabilityAuthority,
        principal_id: str = "aic.autonomous",
    ) -> str:
        from .dataset import OfflineSample

        if not isinstance(evidence, ExperimentEvidence):
            raise TypeError("evidence must be ExperimentEvidence")
        if not isinstance(evidence.sample, OfflineSample):
            raise TypeError("evidence sample must be OfflineSample")
        if not callable(getattr(verifier, "verify", None)):
            raise TypeError("a trusted EvidenceVerifier is required")
        try:
            trusted = verifier.verify(evidence)
        except Exception as exc:
            raise PermissionError("trusted evidence verification failed") from exc
        if trusted is not True:
            raise PermissionError("Compute Core / host evidence verifier rejected the sample")

        sample = evidence.sample
        if sample.compute_core_gate_passed is not True:
            raise PermissionError("Compute Core contract/resource gate did not pass")
        if sample.baseline.contract_fingerprint != sample.candidate.contract_fingerprint:
            raise ValueError("contract identity mismatch")
        if sample.baseline.output_digest != sample.candidate.output_digest:
            raise ValueError("exact output mismatch")
        if sample.action.kind is ActionKind.SELECT_RESOURCE and not sample.action.resource_id:
            raise ValueError("invalid selected resource")

        decision = authority.authorize_and_consume(
            principal_id,
            Capability.APPEND_VERIFIED_EXPERIENCE,
            "experience.verified",
            records=1,
            memory_bytes=min(self.max_bytes, len(sample.to_json().encode("utf-8")) + 512),
        )
        if not decision.allowed:
            raise PermissionError(decision.reason)

        feature_key = ",".join(format(float(value), ".8g") for value in evidence.context_features)
        sample_key = hashlib.sha256((sample.sample_id + "|" + feature_key).encode("utf-8")).hexdigest()
        if sample_key in self._keys:
            return sample_key

        byte_size = len(sample.to_json().encode("utf-8")) + len(evidence.context_features) * 8 + 128
        if byte_size > self.max_bytes:
            raise OverflowError("one verified experience exceeds the memory byte budget")
        while self._items and (len(self._items) >= self.max_records or self._bytes + byte_size > self.max_bytes):
            old = self._items.popleft()
            self._keys.remove(old.sample_key)
            self._bytes -= old.byte_size

        stored = _StoredExperience(evidence.context_features, sample, sample_key, byte_size)
        self._items.append(stored)
        self._keys.add(sample_key)
        self._bytes += byte_size
        return sample_key

    def nearest(
        self,
        observation: PlannerObservation,
        *,
        max_distance: float = 0.30,
        limit: int = 128,
    ) -> tuple[ExperienceMatch, ...]:
        if not isinstance(observation, PlannerObservation):
            raise TypeError("observation must be PlannerObservation")
        if type(limit) is not int or not 1 <= limit <= 512:
            raise ValueError("limit must be from 1 to 512")
        if type(max_distance) not in (int, float) or not math.isfinite(max_distance) or max_distance < 0:
            raise ValueError("max_distance must be finite and non-negative")

        matches: list[ExperienceMatch] = []
        for item in self._items:
            if item.sample.baseline.contract_fingerprint != observation.contract_fingerprint:
                continue
            distance = _context_distance(item.context_features, observation.features)
            if distance <= max_distance:
                matches.append(ExperienceMatch(item, distance))
        matches.sort(key=lambda match: (match.distance, match.experience.sample_key))
        return tuple(matches[:limit])

    def count_for_action(
        self,
        observation: PlannerObservation,
        action: PlannerAction,
        *,
        max_distance: float = 0.30,
    ) -> int:
        return sum(
            match.experience.sample.action == action
            for match in self.nearest(observation, max_distance=max_distance)
        )

    def sample_balanced(self, batch_size: int, *, seed: int) -> tuple[object, ...]:
        """Round-robin sample across workload families to reduce replay domination."""
        if type(batch_size) is not int or batch_size < 1 or batch_size > len(self._items):
            raise ValueError("batch_size must be between 1 and memory size")
        if type(seed) is not int:
            raise TypeError("seed must be an integer")
        groups: dict[str, list[_StoredExperience]] = {}
        for item in self._items:
            family = item.sample.workload_group_fingerprint
            groups.setdefault(family, []).append(item)
        rng = random.Random(seed)
        family_names = sorted(groups)
        rng.shuffle(family_names)
        for values in groups.values():
            rng.shuffle(values)
        picked: list[object] = []
        cursor = 0
        while len(picked) < batch_size:
            progressed = False
            for family in family_names:
                values = groups[family]
                if cursor < len(values):
                    picked.append(values[cursor].sample)
                    progressed = True
                    if len(picked) == batch_size:
                        break
            if not progressed:
                break
            cursor += 1
        return tuple(picked)

    @property
    def bytes_used(self) -> int:
        return self._bytes

    def __len__(self) -> int:
        return len(self._items)


class VerifiedEpisodicPolicy:
    """A low-cost contextual policy that acts only on repeated verified evidence."""

    METRICS = (
        ("elapsed_ms", "elapsed_ms"),
        ("process_cpu_ms", "process_cpu_ms"),
        ("transfer_bytes", "transfer_bytes"),
        ("peak_memory_bytes", "peak_memory_bytes"),
        ("energy_joules", "energy_joules"),
    )

    def __init__(
        self,
        memory: VerifiedEpisodicMemory,
        *,
        max_distance: float = 0.30,
        exact_min_samples: int = 2,
        general_min_samples: int = 4,
        general_min_families: int = 3,
        confidence_z: float = 1.96,
    ) -> None:
        if exact_min_samples < 2 or general_min_samples < 3 or general_min_families < 2:
            raise ValueError("evidence thresholds are too small")
        if not 0.0 <= max_distance <= 2.0:
            raise ValueError("max_distance must be between 0 and 2")
        if not 0.0 <= confidence_z <= 4.0:
            raise ValueError("confidence_z must be between 0 and 4")
        self.memory = memory
        self.max_distance = float(max_distance)
        self.exact_min_samples = exact_min_samples
        self.general_min_samples = general_min_samples
        self.general_min_families = general_min_families
        self.confidence_z = float(confidence_z)

    def propose(self, observation: PlannerObservation) -> PlannerAction:
        baseline = PlannerAction(ActionKind.KEEP_BASELINE)
        matches = self.memory.nearest(observation, max_distance=self.max_distance)
        if not matches:
            return baseline

        available = set(observation.eligible_resources)
        if observation.can_defer:
            available.add("__defer__")

        by_action: dict[tuple[str, str | None], list[ExperienceMatch]] = {}
        for match in matches:
            action = match.experience.sample.action
            if action.kind is ActionKind.SELECT_RESOURCE and action.resource_id not in available:
                continue
            if action.kind is ActionKind.DEFER_WITHIN_DEADLINE and not observation.can_defer:
                continue
            if action.kind is ActionKind.KEEP_BASELINE:
                continue
            key = (action.kind.value, action.resource_id)
            by_action.setdefault(key, []).append(match)

        supported: list[tuple[float, float, PlannerAction]] = []
        for records in by_action.values():
            exact = [item for item in records if item.distance <= 1e-9]
            if len(exact) >= self.exact_min_samples:
                selected = exact
            else:
                selected = records
                families = {item.experience.sample.workload_group_fingerprint for item in selected}
                if len(selected) < self.general_min_samples or len(families) < self.general_min_families:
                    continue
            lcb = self._lower_bounds(selected)
            if not lcb or any(value <= 0.0 for value in lcb.values()):
                continue
            action = selected[0].experience.sample.action
            supported.append((lcb["elapsed_ms"], lcb.get("process_cpu_ms", 0.0), action))

        if not supported:
            return baseline
        supported.sort(key=lambda item: (item[0], item[1], item[2].kind.value, item[2].resource_id or ""), reverse=True)
        return supported[0][2]

    def _lower_bounds(self, records: list[ExperienceMatch]) -> dict[str, float]:
        deltas: dict[str, list[float]] = {name: [] for name, _ in self.METRICS}
        for item in records:
            sample = item.experience.sample
            evaluation = evaluate_candidate(
                sample.baseline, sample.candidate,
                candidate_within_contract=sample.compute_core_gate_passed,
            )
            if not evaluation.learning_eligible:
                return {}
            for attribute, field in self.METRICS:
                before = getattr(sample.baseline, field)
                after = getattr(sample.candidate, field)
                if before is not None and after is not None:
                    deltas[attribute].append(float(before - after))

        bounds: dict[str, float] = {}
        for name, values in deltas.items():
            if len(values) != len(records) or not values:
                continue
            mean = sum(values) / len(values)
            if len(values) < 2:
                continue
            variance = sum((value - mean) ** 2 for value in values) / (len(values) - 1)
            standard_error = math.sqrt(variance / len(values))
            bounds[name] = mean - self.confidence_z * standard_error
        return bounds


@dataclass(frozen=True, slots=True)
class AutonomyReport:
    finding: ImprovementFinding
    decision: PlannerDecision
    experiments_tested: tuple[PlannerAction, ...]
    experiences_added: int
    nearest_distance: float | None
    reason: str


class AutonomousImprovementEngine:
    """Event-driven improvement cycle; no background loop or unrestricted authority."""

    PRINCIPAL = "aic.autonomous"
    SANDBOX_RESOURCE = "sandbox.aic-benchmarks"
    TELEMETRY_RESOURCE = "telemetry.aggregate"
    MEMORY_RESOURCE = "experience.verified"
    POLICY_RESOURCE = "policy.aic"

    def __init__(
        self,
        memory: VerifiedEpisodicMemory,
        *,
        authority: CapabilityAuthority,
        verifier: EvidenceVerifier,
        budget: ExperimentBudget = ExperimentBudget(),
        max_experiments_per_cycle: int = 2,
    ) -> None:
        if not isinstance(memory, VerifiedEpisodicMemory):
            raise TypeError("memory must be VerifiedEpisodicMemory")
        if not isinstance(authority, CapabilityAuthority):
            raise TypeError("authority must be CapabilityAuthority")
        if not callable(getattr(verifier, "verify", None)):
            raise TypeError("trusted evidence verifier is required")
        if type(max_experiments_per_cycle) is not int or not 0 <= max_experiments_per_cycle <= 2:
            raise ValueError("max_experiments_per_cycle must be between 0 and 2")
        self.memory = memory
        self.authority = authority
        self.verifier = verifier
        self.budget = budget
        self.max_experiments_per_cycle = max_experiments_per_cycle
        self.policy = VerifiedEpisodicPolicy(memory)

    def run_cycle(
        self,
        observation: PlannerObservation,
        *,
        runner: SandboxExperimentRunner | None = None,
        estimated_cpu_ms_per_experiment: int = 20,
    ) -> AutonomyReport:
        if type(estimated_cpu_ms_per_experiment) is not int or not 0 <= estimated_cpu_ms_per_experiment <= self.budget.max_cpu_ms:
            raise ValueError("invalid estimated experiment CPU budget")

        for capability, resource in (
            (Capability.READ_AGGREGATE_TELEMETRY, self.TELEMETRY_RESOURCE),
            (Capability.READ_VERIFIED_EXPERIENCE, self.MEMORY_RESOURCE),
            (Capability.TRAIN_OFFLINE_POLICY, self.POLICY_RESOURCE),
            (Capability.PROPOSE_CANDIDATE, self.POLICY_RESOURCE),
        ):
            decision = self.authority.authorize_and_consume(self.PRINCIPAL, capability, resource)
            if not decision.allowed:
                fallback = PlannerDecision(
                    PlannerAction(ActionKind.KEEP_BASELINE), False, True,
                    "authority_denied:" + decision.reason,
                )
                return AutonomyReport(
                    ImprovementFinding.SANDBOX_BUDGET_EXHAUSTED, fallback, (), 0, None,
                    "AIC authority denied the improvement cycle",
                )

        before = self.memory.nearest(observation, max_distance=self.policy.max_distance)
        nearest_distance = before[0].distance if before else None
        tested: list[PlannerAction] = []
        added = 0
        rejected = False
        budget_exhausted = False

        if runner is not None:
            candidate_actions = [
                PlannerAction(ActionKind.SELECT_RESOURCE, resource_id)
                for resource_id in observation.eligible_resources
            ]
            for action in candidate_actions:
                if len(tested) >= self.max_experiments_per_cycle:
                    break
                if self.memory.count_for_action(
                    observation, action, max_distance=self.policy.max_distance
                ) >= self.policy.general_min_samples:
                    continue
                permission = self.authority.authorize_and_consume(
                    self.PRINCIPAL,
                    Capability.RUN_SANDBOX_EXPERIMENT,
                    self.SANDBOX_RESOURCE,
                    cpu_ms=estimated_cpu_ms_per_experiment,
                    memory_bytes=self.budget.max_memory_bytes,
                    experiments=1,
                )
                if not permission.allowed:
                    budget_exhausted = True
                    break
                tested.append(action)
                try:
                    evidence = runner.evaluate(observation, action, budget=self.budget)
                    if not isinstance(evidence, ExperimentEvidence):
                        rejected = True
                        continue
                    if evidence.context_features != observation.features:
                        rejected = True
                        continue
                    if evidence.sample.action != action:
                        rejected = True
                        continue
                    if evidence.sample.baseline.contract_fingerprint != observation.contract_fingerprint:
                        rejected = True
                        continue
                    self.memory.append_verified(
                        evidence, verifier=self.verifier, authority=self.authority,
                        principal_id=self.PRINCIPAL,
                    )
                    added += 1
                except (PermissionError, ValueError, TypeError, OverflowError):
                    rejected = True
                except Exception:
                    # Runner failures are treated as missing evidence, never as a policy signal.
                    rejected = True

        self.policy = VerifiedEpisodicPolicy(self.memory)
        final_decision = ConstrainedPlanner(self.policy).decide(observation)
        after = self.memory.nearest(observation, max_distance=self.policy.max_distance)
        nearest_distance = after[0].distance if after else nearest_distance

        if final_decision.action.kind is not ActionKind.KEEP_BASELINE and not final_decision.used_fallback:
            finding = ImprovementFinding.VERIFIED_PLAN_AVAILABLE
            reason = "candidate is supported by exact or cross-family verified evidence and conservative cost bounds"
        elif rejected:
            finding = ImprovementFinding.EVIDENCE_REJECTED
            reason = "one or more sandbox results failed host verification or schema checks"
        elif budget_exhausted:
            finding = ImprovementFinding.SANDBOX_BUDGET_EXHAUSTED
            reason = "sandbox experiment quota or CPU budget was exhausted"
        elif not after and len(self.memory) > 0:
            finding = ImprovementFinding.OUT_OF_DISTRIBUTION
            reason = "no sufficiently similar verified workload evidence; deterministic baseline retained"
        elif runner is None or not tested:
            finding = ImprovementFinding.INSUFFICIENT_EVIDENCE
            reason = "insufficient evidence; further bounded sandbox evaluation is required"
        else:
            finding = ImprovementFinding.NO_VERIFIED_GAIN
            reason = "no candidate passed the exact-result and multi-objective confidence gates"

        return AutonomyReport(
            finding, final_decision, tuple(tested), added, nearest_distance, reason
        )


def _context_distance(left: tuple[float, ...], right: tuple[float, ...]) -> float:
    """RMS distance after log scaling non-negative cost features."""
    if len(left) != len(right) or not left:
        return math.inf
    squared = 0.0
    for index, (a, b) in enumerate(zip(left, right)):
        if index < 6:
            if a < 0 or b < 0:
                return math.inf
            delta = math.log1p(float(a)) - math.log1p(float(b))
        else:
            delta = float(a) - float(b)
        squared += delta * delta
    return math.sqrt(squared / len(left))
