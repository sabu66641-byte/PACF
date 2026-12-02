# PACF Compute Execution Model

**Status:** foundational specification; execution coordinator and runtime are not implemented

## 1. Purpose

This document describes how the Compute Core turns a validated task contract into a correct, resource-aware execution plan, verifies the resulting work, and uses measured evidence to improve later plans.

The model is a decision lifecycle, not a mandatory fixed pipeline. A task invokes only the subsystems needed to satisfy its contract.

## 2. High-level lifecycle

~~~text
Request
  |
  v
Security Core admission and host-authorized identity/capability checks
  |
  v
Computation Contract validation
  |
  v
Known-safe baseline candidate
  |
  v
Dependency/version resolution
  |
  +--> CNF: exact execution, proven reuse, permitted reduction,
  |         permitted approximation, or fallback
  |
  +--> Causal Data Fabric: impact radius and recompute frontier
  |
  +--> Plan generation: placement, locality, resources, time, precision
  |
  v
Plan validation and bounded resource reservation
  |
  v
Execution through authorized host adapters
  |
  v
Output, provenance, freshness, and error verification
  |
  +--> CRP / TCF: refine, verify, expire, or reject where applicable
  |
  v
Publish only contract-valid results
  |
  v
Minimized telemetry and bounded future-plan evaluation
~~~

Security Core checks apply at ingress, adapter dispatch, result publication, and protected state changes. The diagram does not authorize a direct bypass from a planner to a host resource.

## 3. Decision stages

### 3.1 Admission and contract normalization

The Security Core validates the bounded request envelope and obtains host-verified identity and capability evidence. The Compute Core then normalizes the task into the platform-neutral Computation Contract.

Reject unsupported task semantics, malformed references, expired requests, or resource declarations that cannot be enforced. Keep a deterministic baseline candidate available from the beginning.

### 3.2 Dependency and necessity analysis

Resolve the versions of inputs and dependencies that can affect the output. The Causal Data Fabric identifies the conservative impact region after a change.

CNF evaluates the available choices:

- EXECUTE_EXACT
- REUSE_VALID_RESULT
- EXECUTE_REDUCED
- EXECUTE_APPROXIMATE
- REJECT_OR_FALLBACK

Reuse or elimination requires a verifiable Computation Elimination Proof. A cache hit, prediction, matching timestamp, or model confidence is not enough. Unknown state means the work is not proven reusable.

### 3.3 Candidate plan generation

Generate only plans compatible with the contract. Candidate dimensions can include eligible CPU/GPU/accelerator resources, data locality and movement, partitioning and batching, precision and output resolution, provisional execution and refinement, and task-approved redundancy/recovery profiles.

A candidate plan is not permission. All host capabilities and resource references must already be authorized by the Security Core/host integration.

### 3.4 Total-cost evaluation

Compare candidates using a workload-specific cost model. At minimum, account for computation time and utilization; bytes transferred, copy count, and transfer latency; synchronization and coordination; working-set memory, cache pressure, and eviction; queueing, contention, and fairness; energy where measurable; verification, redundancy, recovery, and cancellation; and planning, telemetry, and PACF idle/active overhead.

Do not collapse hard correctness, permission, or freshness requirements into a weighted score. These are constraints that a candidate must satisfy before cost comparison.

### 3.5 Bounded execution

Reserve declared resources before dispatch. Enforce time, memory, transfer, concurrency, and queue limits. Work must be cancellable where its task semantics permit it.

Execution adapters must preserve host isolation and capability scope. A placement, scheduler, replica, or coordinator change never increases authority.

### 3.6 Verification and publication

Before publication, validate output schema, bounds, and task semantics; input and dependency versions; provenance and integrity requirements; precision/error bounds where applicable; freshness, deadline, and validity window; side-effect and idempotency rules; authoritative versus provisional status.

A mathematically correct but stale result may still be invalid for its consumer. A provisional value cannot become authoritative merely because a verifier timed out.

### 3.7 Observation and adaptation

Record privacy-minimized evidence about correctness, latency, resource consumption, locality, plan overhead, and fallback reasons.

An adaptive planner or learner may propose bounded changes for future work. Proposals must be schema-validated, replayed or shadow-evaluated, checked by an independent deterministic safety layer, and reversible. The learner cannot change task correctness, proof obligations, trust roots, or authorization policy.

## 4. Decision table

| Observed condition | Required decision |
|---|---|
| All dependencies and proof conditions validate | Reuse may be selected if the contract permits it |
| A dependency changed and affected outputs are known | Recompute the conservative affected frontier |
| Dependency state is missing or uncertain | Do not reuse; execute a safe wider/baseline computation |
| Task requires exact semantics | Use exact execution or proven exact reuse |
| Approximation is explicitly allowed and the bound is enforceable | Approximate within the contract and retain refinement/fallback |
| A provisional result is permitted and useful | Publish only with non-authoritative status and freshness metadata |
| Candidate placement exceeds resource or time limits | Reject candidate and try another authorized plan or baseline |
| Host identity, permission, ownership, or adapter trust is inconclusive | Deny protected dispatch or use only an explicitly authorized safe path |
| Output is stale, malformed, or outside its error bound | Reject publication and refine/recompute where permitted |

## 5. Failure and fallback

Every optimized path declares preconditions, invalidation triggers, resource limits, timeout behavior, output checks, and a fallback.

Fallback is not a hidden privilege escalation and cannot bypass the host. If no authorized baseline can execute the task, return a bounded failure rather than inventing a successful result.

Cancel obsolete work only when cancellation is safe for its side-effect class. Deduplicate or fence repeated executions where required.

## 6. Required measurements

Compare every optimized plan with a deterministic no-optimization baseline on the same workload and input state. Record output equivalence or declared error; p50/p95/p99 latency where meaningful; CPU/GPU time and utilization; peak and steady-state memory; data movement and synchronization; energy where measurable; plan construction and verification cost; failure, cancellation, retry, and recovery behavior; PACF startup, idle, and active overhead.

A reduction in one metric is not a net improvement when total system cost or correctness becomes worse.

## 7. Validation criteria

The initial coordinator should be tested with deterministic logical nodes on one machine. Test exact and approximate task classes, stale dependencies, invalid proofs, placement failures, resource exhaustion, deadline expiry, cancellation, side-effect retries, verifier failure, stale publication, and fallback.

The baseline path must remain available in every test. Physical multi-device or multi-host claims require later platform-specific evidence.
