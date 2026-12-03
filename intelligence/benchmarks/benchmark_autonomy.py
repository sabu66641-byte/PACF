"""Deterministic synthetic benchmark for verified episodic AIC policy.

This is a small PACF-shaped benchmark, not a claim about all RL benchmarks.
It compares a deterministic baseline, a global one-action heuristic, and the
verified context-aware episodic policy on held-out workload families.
"""
from __future__ import annotations

import json

from pacf_adaptive.authority import CapabilityAuthority
from pacf_adaptive.autonomy import ExperimentEvidence, VerifiedEpisodicMemory, VerifiedEpisodicPolicy
from pacf_adaptive.dataset import OfflineSample
from pacf_adaptive.evaluation import PlanRunMetrics
from pacf_adaptive.planning import ActionKind, PlannerAction, PlannerObservation


def digest(char: str) -> str:
    return char * 64


def make_sample(family: str, elapsed_saved: float) -> OfflineSample:
    action = PlannerAction(ActionKind.SELECT_RESOURCE, "gpu-0")
    baseline = PlanRunMetrics(
        digest("a"), digest("b"), "baseline", digest("c"), 100.0,
        process_cpu_ms=80.0, transfer_bytes=1000, peak_memory_bytes=4096,
    )
    candidate = PlanRunMetrics(
        digest("a"), digest("b"), "gpu-plan", digest("c"), 100.0 - elapsed_saved,
        process_cpu_ms=80.0 - elapsed_saved * 0.75,
        transfer_bytes=1000 - int(elapsed_saved * 2),
        peak_memory_bytes=4096 - 128,
    )
    return OfflineSample(
        workload_group_fingerprint=digest(family),
        action=action,
        compute_core_gate_passed=True,
        baseline=baseline,
        candidate=candidate,
    )


class SyntheticVerifiedMeasurements:
    def verify(self, evidence: ExperimentEvidence) -> bool:
        sample = evidence.sample
        return (
            isinstance(sample, OfflineSample)
            and sample.compute_core_gate_passed
            and sample.baseline.output_digest == sample.candidate.output_digest
        )


def main() -> None:
    memory = VerifiedEpisodicMemory(max_records=128)
    authority = CapabilityAuthority()
    verifier = SyntheticVerifiedMeasurements()

    # Four verified examples from four different workload families.
    for index, family in enumerate(("d", "e", "f", "g")):
        sample = make_sample(family, 18.0 + index * 2.0)
        memory.append_verified(
            ExperimentEvidence((4.0, 0.0), sample),
            verifier=verifier,
            authority=authority,
        )

    policy = VerifiedEpisodicPolicy(memory)
    gpu = PlannerAction(ActionKind.SELECT_RESOURCE, "gpu-0")
    high_contexts = [
        PlannerObservation(digest("a"), (4.1, 0.0), ("cpu-0", "gpu-0"))
        for _ in range(20)
    ]
    low_contexts = [
        PlannerObservation(digest("a"), (0.1, 0.0), ("cpu-0", "gpu-0"))
        for _ in range(20)
    ]

    episodic_actions = [policy.propose(item) for item in high_contexts + low_contexts]
    baseline_actions = [PlannerAction(ActionKind.KEEP_BASELINE) for _ in episodic_actions]
    global_actions = [gpu for _ in episodic_actions]

    def correct(action: PlannerAction, high_load: bool) -> bool:
        return action == gpu if high_load else action.kind is ActionKind.KEEP_BASELINE

    def cost(action: PlannerAction, high_load: bool) -> float:
        if high_load:
            return 80.0 if action == gpu else 100.0
        return 120.0 if action == gpu else 100.0

    labels = [True] * 20 + [False] * 20

    def evaluate(actions: list[PlannerAction]) -> tuple[float, float]:
        accuracy = sum(correct(action, high) for action, high in zip(actions, labels)) / len(labels)
        total_cost = sum(cost(action, high) for action, high in zip(actions, labels))
        return accuracy, total_cost

    episodic_accuracy, episodic_cost = evaluate(episodic_actions)
    baseline_accuracy, baseline_cost = evaluate(baseline_actions)
    global_accuracy, global_cost = evaluate(global_actions)

    result = {
        "verified_training_samples": len(memory),
        "training_workload_families": 4,
        "held_out_cases": len(labels),
        "verified_episodic_accuracy": episodic_accuracy,
        "baseline_accuracy": baseline_accuracy,
        "global_gpu_heuristic_accuracy": global_accuracy,
        "verified_episodic_total_cost_ms": episodic_cost,
        "baseline_total_cost_ms": baseline_cost,
        "global_gpu_heuristic_total_cost_ms": global_cost,
        "verified_episodic_cost_reduction_percent": round(
            100.0 * (baseline_cost - episodic_cost) / baseline_cost, 2
        ),
    }
    print(json.dumps(result, indent=2, sort_keys=True))

    assert episodic_accuracy == 1.0
    assert episodic_cost < baseline_cost
    assert episodic_accuracy > baseline_accuracy
    assert episodic_accuracy > global_accuracy
    assert len(memory) == 4


if __name__ == "__main__":
    main()
