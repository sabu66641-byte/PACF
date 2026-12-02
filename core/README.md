# PACF Compute Core

**Role:** primary computation architecture  
**Status:** architecture specifications; no Compute Core runtime implementation is implied

The Compute Core is PACF's primary architecture. It aims to determine which work is necessary, avoid invalid recomputation, reduce unnecessary data movement, distribute work across eligible heterogeneous resources, select contract-valid precision and timing, and improve execution plans safely.

The [Compute Core charter](COMPUTE_CORE.md) defines the mission and subsystem boundaries. The foundational [Computation Contract](COMPUTATION_CONTRACT.md), [Execution Model](EXECUTION_MODEL.md), and [Heterogeneous Compute Fabric](HETEROGENEOUS_COMPUTE_FABRIC.md) define the first shared contracts and execution structure.

The Security Core is the mandatory foundation that protects the Compute Core's requests, authority, host adapters, results, and artifacts. See [Security Core](../security/SECURITY_CORE.md). This directory is separate from PStudio and from the security-governance documents in security/.

## Conceptual decision and execution cycle

~~~text
Computation Contract
        |
        v
Dependency / version resolution
        |
        +--> CNF: execute, prove reuse, reduce, approximate, or fallback
        |
        +--> Causal Data Fabric: impact radius / recompute frontier
        |
        v
Plan selection
  - Heterogeneous Compute Fabric
  - Stationary Data / locality
  - Precision and resource budgets
  - Temporal and resilience requirements
        |
        v
Authorized execution
        |
        v
Verification / refinement / publication
        |
        v
Telemetry and bounded future-plan evaluation
~~~

This is a conceptual map, not a mandatory linear pipeline. A task uses only the components required by its contract. The Security Core remains a mandatory foundation at protected boundaries.

## Technology index

| Document | Root responsibility |
|---|---|
| [Compute Core](COMPUTE_CORE.md) | Primary mission, design principles, boundaries, and development sequence |
| [Computation Contract](COMPUTATION_CONTRACT.md) | Define task semantics, inputs, outputs, correctness, time, and resource constraints |
| [Execution Model](EXECUTION_MODEL.md) | Coordinate decisions, execution, verification, publication, and adaptation |
| [Heterogeneous Compute Fabric](HETEROGENEOUS_COMPUTE_FABRIC.md) | Distribute work across eligible resources and adapt logical topology |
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

The optional Python package [PACF Guard](../runtime/python/pacf-guard/README.md) contains bounded prototypes for selected defensive and research components. It is not part of the always-present Compute Core and does not make the corresponding runtime or distributed-execution roadmap phases complete. See [Advanced Technologies](../docs/ADVANCED_TECHNOLOGIES.md) for its exact implementation boundary.

## Global constraints

1. Correctness and declared task semantics take precedence over resource savings.
2. No computation is omitted without a valid proof or explicit task contract.
3. Every optimization defines validity, invalidation, resource budgets, fallback, and measurable evidence.
4. PACF must account for its own CPU, memory, bandwidth, energy, and idle overhead.
5. Untrusted task metadata is never executable authority.
6. Optional capabilities are demand-loaded; the core remains small.
7. Every execution-plan change must be inspectable and reversible.
8. Replicas do not become independent authorities; stale epochs cannot publish.
9. Anomaly scores are evidence, not authorization.
10. Learning policies select only statically approved action templates and remain behind an independent deterministic safety shield.

## Evidence labels

- **Concept:** research idea.
- **Specified:** behavior and constraints documented.
- **Prototyped:** code exists, but validation is incomplete.
- **Validated:** reproducible tests support the stated behavior.

The architecture documents here remain **Specified/Conceptual**. Separate experimental Python reference modules exist for selected defensive and research techniques, but they are not integrated into a production PACF runtime and are not independently audited.
