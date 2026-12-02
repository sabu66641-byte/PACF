# PACF Core Technology

**Status:** architecture specifications; no runtime implementation is implied.

PACF's top-level role is a cross-platform mediation and trust-boundary layer between applications and host OS/runtime/driver/hardware facilities. This directory records the computation, resilience, and adaptation mechanisms that operate behind that boundary. See [Boundary Model](../docs/BOUNDARY_MODEL.md).

This directory records the root mechanisms that define PACF. It is deliberately separate from PStudio and from the security-governance documents in `security/`.

## Core decision and resilience cycle

```text
Task + Contract
    |
    v
CNF: Is work necessary and provably reusable?
    |
    v
Causal Data Fabric: What can this change affect?
    |
    v
Stationary Data: Where should data and compute reside?
    |
    v
Essence / Precision Gate: What is the minimum valid result?
    |
    v
CRP + TCF: Can a provisional result be verified in time?
    |
    v
Execution with task-approved redundancy
    |
    v
Anomaly / Health Detection
    |                        |
    v                        v
Verified recovery       RL plan proposal
    |                        |
    +------ Deterministic safety shield ------+
                         |
                         v
                Baseline or approved plan
                         |
                         v
                  Telemetry / replay
```

This is a conceptual map, not a mandatory linear pipeline. A task uses only the components required by its contract. The learner is advisory and cannot bypass proofs, authority checks, or the baseline executor.

## Technology index

| Document | Root responsibility |
|---|---|
| [CNF](CNF.md) | Prove when computation can be reused, reduced, or omitted |
| [Causal Data Fabric](CAUSAL_DATA_FABRIC.md) | Track dependencies and change impact |
| [Stationary Data Architecture](STATIONARY_DATA_ARCHITECTURE.md) | Reduce unnecessary data movement and place compute near data |
| [Essence and Precision](ESSENCE_PRECISION.md) | Select the minimum information and precision allowed by the contract |
| [CRP and TCF](CRP_TCF.md) | Verify, refine, and assess temporal usefulness of results |
| [Precision Debt](PRECISION_DEBT.md) | Bound approximation error and trigger exact refinement |
| [Dynamic Hierarchy](DYNAMIC_HIERARCHY.md) | Adapt execution topology without a permanent central bottleneck |
| [Redundancy](REDUNDANCY.md) | Preserve recoverable state and availability under declared failure assumptions |
| [Anomaly Detection](ANOMALY_DETECTION.md) | Detect invariant violations, health regressions, and workload drift |
| [Constrained Reinforcement Learning](REINFORCEMENT_LEARNING.md) | Optimize pre-approved reversible execution choices |
| [Safe Self-Evolution](SELF_EVOLUTION.md) | Validate and adopt bounded execution-plan improvements |

## Reference implementation

The optional Python package [PACF Guard](../runtime/python/pacf-guard/README.md) contains bounded prototypes for selected defensive and research components. See [Advanced Technologies](../docs/ADVANCED_TECHNOLOGIES.md) for the exact implementation boundary. This package is not part of the always-present core and does not make the corresponding distributed/runtime roadmap phases complete.

## Global constraints

1. Correctness and declared task semantics take precedence over resource savings.
2. No heuristic alone may authorize skipping work.
3. Every optimization defines validity, invalidation, resource budgets, fallback, and measurable evidence.
4. PACF must account for its own CPU, memory, bandwidth, energy, and idle overhead.
5. Untrusted task metadata is never executable authority.
6. Optional capabilities are demand-loaded; the core remains small.
7. Every change that affects execution behavior must be inspectable and reversible.
8. Replicas do not become independent authorities; stale epochs cannot publish.
9. Anomaly scores are evidence, not authorization.
10. Learning policies select only statically approved action templates and always remain behind a deterministic safety shield.

## Evidence labels

- **Concept:** research idea.
- **Specified:** behavior and constraints documented.
- **Prototyped:** code exists, but validation is incomplete.
- **Validated:** reproducible tests support the stated behavior.

The architecture documents here remain **Specified/Conceptual**. Separate experimental Python reference modules exist for selected defensive and research techniques, but they are not integrated into a production PACF runtime and are not independently audited.
