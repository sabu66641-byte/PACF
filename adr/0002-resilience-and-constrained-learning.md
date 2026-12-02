# ADR 0002: Redundancy, anomaly detection, and constrained reinforcement learning

- **Status:** Accepted as an architectural direction; implementation deferred
- **Date:** 2026-12-02

## Context

PACF already defines adaptive placement, safe self-evolution, and verified self-healing as research directions. These mechanisms need resilience and observation foundations, while any learned optimizer must remain subordinate to correctness and security invariants.

## Decision

1. Adopt explicit redundancy profiles for compute, state, and control metadata, selected according to declared RPO/RTO and resource budgets.
2. Adopt layered anomaly detection: deterministic invariant checks first, compact statistical detectors second, optional advanced models last.
3. Adopt constrained reinforcement learning as an optional planner for pre-approved reversible execution choices.
4. Keep hard safety constraints outside the learned reward/policy. The learner cannot grant permissions, weaken correctness, bypass CNF proof obligations, or control trust roots.
5. Train offline/replay first, then shadow, canary, and bounded rollout. Always retain a deterministic baseline.
6. Keep these features modular and demand-loaded to preserve PACF's lightweight-core requirement.
7. Start on one machine with simulated logical failure domains; do not claim host-level fault tolerance until replicas are independently placed and tested.

## Consequences

### Benefits

- Fault recovery can use independently stored state and predictable failover contracts.
- Workload drift and failures can be detected through explicit signals rather than guessed from one metric.
- An adaptive planner can learn workload-specific scheduling/placement choices while remaining inside a verified action set.

### Costs and risks

- Replication adds storage, transfer, synchronization, and consistency complexity.
- Anomaly detection can create false positives or be poisoned by corrupted telemetry.
- RL can exploit poorly designed rewards, overfit workloads, oscillate, or fail under distribution shift.
- These controls add implementation and test burden; no performance or availability gain is assumed before measurement.

## Revisit when

A prototype demonstrates that a proposed redundancy profile, detector, or learning controller has unacceptable overhead, fails its declared safety contract, or offers no measured benefit over simpler deterministic policies.
