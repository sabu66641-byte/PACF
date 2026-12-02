# PACF Architecture

**Status:** conceptual architecture; interfaces and subsystem boundaries are not frozen.

## 1. Position in the system

PACF is a **cross-platform mediation and trust-boundary layer** between applications and the host execution environment. It standardizes application requests, validates them, applies host-verified capability policy, routes through compatible adapters, validates results, and preserves causal provenance.

```text
Application processes (untrusted request producers)
                  |
                  v
Application / protocol adapters
                  |
                  v
PACF boundary envelope + parser + policy gate
  identity handoff | capabilities | ABI/schema | limits
                  |
                  v
PACF execution, resilience, and scheduling services
                  |
                  v
Host OS / runtime / driver adapters
                  |
                  v
OS-controlled devices and hardware
  CPU | GPU | RAM | Storage | Accelerators
```

PACF is not an OS kernel, hypervisor, driver, or hardware security boundary replacement. Host OS/runtime facilities retain final authority for process isolation, memory protection, identity, privileges, and device access. PACF never bypasses those controls. See [Boundary Model](BOUNDARY_MODEL.md) and [Boundary Request Envelope](../spec/BOUNDARY_ENVELOPE.md) for the normative design direction.

## 2. Control and execution planes

### Boundary plane

- **Ingress adapters:** accept bounded, versioned request envelopes and normalize application-specific protocols.
- **Identity handoff:** obtain caller identity from the trusted host adapter; request payloads cannot assert their own identity or privilege.
- **Capability gate:** authorize the exact operation, target resource, scope, and lifetime before dispatch.
- **ABI/platform adapters:** translate typed operations to supported host APIs without widening authority.
- **Response gate:** validate output bounds, versions, ownership, freshness, and provenance before returning results.

### Decision/control plane

- **CNF:** evaluates whether work is required, reusable, reducible, or safely eliminable.
- **Causal Intelligence:** tracks dependencies and estimates the impact radius of changes.
- **Precision Intelligence:** enforces task-specific accuracy and error budgets.
- **Temporal Intelligence:** evaluates deadlines, freshness, and result usefulness.
- **Topology Intelligence:** selects placement while accounting for compute, transfer, and synchronization cost.
- **Health Intelligence:** runs deterministic invariant checks and bounded statistical anomaly detection.
- **Resilience Coordinator:** selects task-approved redundancy, fencing, and failover procedures.
- **Constrained Learning Controller:** proposes only pre-approved reversible execution-plan choices; a deterministic shield decides whether a proposal is allowed.
- **Self-Evolving controller:** evaluates candidates and accepts only validated improvements.

### Execution plane

- **Stationary Data Architecture:** keeps data resident and executes near it when beneficial.
- **Resident Compute Cells:** bounded execution units associated with data ownership or locality.
- **Redundancy fabric:** manages versioned replicas, checkpoints, standby workers, and coordinator epochs according to task-level RPO/RTO.
- **Essence Gate:** exposes only the information and resolution required by the task contract.
- **Dynamic Hierarchy:** allows aggregation and coordination roles to change instead of fixing one permanent central device.
- **CRP / TCF:** manages provisional, verified, refined, and time-valid results.

The control plane must remain lightweight. Expensive analysis, training, and advanced detection should be optional or offline. The runtime should use compact telemetry summaries and bounded inference only when enabled.

## 3. Core execution lifecycle

1. Receive a bounded, versioned request envelope from an integrated application adapter.
2. Parse and validate size, encoding, schema, operation ID, sequence, and resource-reference syntax.
3. Obtain the actual caller identity from a trusted host integration; ignore caller-supplied privilege booleans.
4. Authorize the exact capability, resource, scope, epoch, and deadline.
5. Validate contract, dependency versions, ABI compatibility, and resource limits.
6. Ask CNF whether a valid prior result can be reused or whether a safe subset is sufficient.
7. Select data placement, redundancy profile, and execution location using total compute, transfer, synchronization, storage, and recovery cost.
8. Execute only through the registered host adapter under the granted capability.
9. Validate output bounds, status, provenance, integrity, freshness, and side-effect semantics before publication.
10. Record minimized telemetry; an optional learner may propose an approved plan for a future epoch. Keep a known-safe fallback and rollback path.

## 4. Resilience and adaptation loop

```text
Telemetry / invariants
        |
        v
Anomaly assessment
        |
        +--> observe / alert
        |
        +--> deterministic fence on hard invariant failure
                    |
                    v
             Recovery controller
                    |
                    v
          verified replica/checkpoint
                    |
                    v
           staged self-healing

Healthy workload telemetry
        |
        v
Offline replay / constrained RL
        |
        v
Pre-approved action proposal
        |
        v
Independent deterministic safety shield
        |
        +--> reject -> baseline
        |
        +--> accept -> bounded reversible action
                            |
                            v
                   monitor / rollback
```

Anomaly scores cannot by themselves authorize destructive or privileged action. RL cannot control the safety shield, trust roots, access policies, task correctness classes, or CNF proof requirements. The redundancy manager cannot make a stale replica authoritative.

## 5. Subsystem responsibilities

### CNF — Computational Necessity Field

CNF is a decision framework, not a license to guess. A computation may be skipped only when a validity rule proves that a prior result remains correct for the current request, or when the task contract explicitly permits a bounded approximation.

**Computation Elimination Proof** should include input identity/version, dependency versions, validity conditions, output contract, and invalidation rules.

### Causal Data Fabric

Represents causal dependencies and change impact. **Impact Radius** identifies potentially affected outputs. **Causal Compression** communicates compact change descriptions while preserving access to authoritative source data. Compression must not erase information required to recompute or validate a result.

### Stationary Data Architecture

Prefers locality when it reduces total cost. **Resident Compute Cells**, **Predictive Placement**, **Boundary Fusion**, and a **Movement Budget** are candidate mechanisms. Replication or movement remains valid when it is cheaper or necessary for consistency.

### Redundancy and fault tolerance

Replicates only the state or work justified by a task's availability contract. Distinguish authoritative state from replicas, use epochs/leases to fence stale coordinators, and prevent duplicate side effects unless idempotency or transactional deduplication is guaranteed. Measure achieved RPO/RTO and replication overhead; do not claim protection from host-wide failure when all replicas share one host.

### Anomaly detection

Use deterministic invariant checks as the first layer, followed by compact statistical detectors such as EWMA, CUSUM, and rolling median/MAD. Advanced multivariate models are optional modules. Detection signals trigger predefined responses, not arbitrary code execution or privilege changes.

### Constrained reinforcement learning

Use offline replay first and a bounded discrete action space. A learner may propose choices such as eligible placement, allowed scheduling priority, bounded concurrency, prefetch policy, or a task-approved redundancy tier. An independent deterministic shield enforces all correctness, capability, privacy, temporal, and resource constraints. Uncertain states fall back to the baseline policy.

### Essence Gate / Multi-Resolution Essence

Selects the minimum information and precision that satisfies the task contract. Exactness-critical tasks must remain exact. Any approximate path needs an explicit error bound, validation method, and fallback.

### CRP — Continuous Refinement Pipeline

A proposed staged model:

1. Instant Approximation, with confidence and validity metadata.
2. Async Verification within a resource budget.
3. Progressive Compute Continuation when the algorithm supports resumable refinement.
4. Silent Reconciliation when the difference is within the output contract.
5. Adaptive Correction or selective exact recomputation when it is not.

Asynchronous work is not free: it consumes compute, memory, bandwidth, and power. Delta correction is not generally valid for nonlinear or stateful computations.

### TCF — Temporal Computation Fabric

Tracks whether a result is still useful at publication time. A mathematically precise result can be operationally stale. The system must decide whether to publish, refine, discard, or recompute based on declared temporal semantics.

### Precision Debt Management

Tracks accumulated approximation error and its propagation through dependencies. If the error budget is exceeded or cannot be proven, refine or recompute from authoritative inputs.

### Dynamic Hierarchy / Floating Core

Reconfigures coordination and aggregation roles based on workload and measured costs. It must avoid creating a new centralized bottleneck or spending more on topology changes than they save.

### Self-Evolving Architecture

Generates candidate execution plans, replays representative workloads, compares correctness and cost, and adopts only validated plans. A constrained learner may supply candidates, but the independent policy shield and validation gate remain authoritative. No unrestricted runtime self-modifying code is assumed.

## 6. Lightweight architecture

PACF's own cost is part of the optimization objective.

- Small always-present core.
- Demand-loaded optional modules.
- Compact, short-lived execution metadata.
- Materialize only the graph region needed for current work.
- Bound telemetry and policy-learning costs.
- Keep RL training outside the minimal runtime; load only compact inference components when enabled.
- Minimize idle work and release transient allocations promptly.

Measure package size, loaded code, initialization peak, steady-state RAM/VRAM, active CPU/GPU overhead, replication/storage amplification, model inference cost, and idle footprint separately. No size or performance target is considered achieved without measurement.

## 7. Failure and fallback

Every optimization must define:
- preconditions,
- validity/invalidation conditions,
- correctness oracle or comparison method,
- timeout and resource budget,
- failure behavior,
- safe fallback,
- telemetry needed to diagnose regressions.

If validation is inconclusive, use the safe baseline path. If replication cannot satisfy the task contract, report degraded availability rather than silently weakening durability.
