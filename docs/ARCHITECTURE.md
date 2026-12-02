# PACF Architecture

**Status:** conceptual architecture; foundational contracts and subsystem boundaries are still being specified

## 1. Position and objective

PACF is an **adaptive computation architecture**. Its primary objective is to reduce unnecessary work and data movement, distribute necessary work across eligible heterogeneous resources, choose appropriate precision and timing, and safely improve execution plans.

The architecture has two named areas:

- **Compute Core — primary:** computation contracts, necessity analysis, causal impact, placement, locality, precision, temporal validity, execution, and safe adaptation.
- **Security Core — foundational:** identity, authorization, host mediation, integrity, provenance, failure containment, and audit. It protects the Compute Core but does not replace its purpose.

The host OS/runtime retains final authority over process isolation, memory protection, identity, privileges, driver access, and device permissions. PACF must preserve those controls.

~~~text
Applications / workloads
          |
          v
Security Core: bounded admission and host-backed authorization
          |
          v
+--------------------------------------------------------------+
| COMPUTE CORE — PRIMARY                                       |
|                                                              |
| Computation Contract                                         |
|      |                                                       |
| CNF / Causal Data Fabric / Execution Planner                 |
|      |                                                       |
| Heterogeneous Compute Fabric / Stationary Data Architecture  |
|      |                                                       |
| Essence & Precision / CRP & TCF / Precision Debt              |
|      |                                                       |
| Execution / Verification / Bounded Adaptation                 |
+--------------------------------------------------------------+
          |
          v
Security Core: adapter boundary, result assurance, audit
          |
          v
Host OS / Runtime / Driver APIs -> CPU / GPU / Memory / Devices
~~~

The diagram is a logical model, not an implementation claim. A task uses only the components needed by its contract. Security checks remain mandatory even when a task does not use an optional Compute Core subsystem.

## 2. Compute Core

The Compute Core owns the computational objective and the decisions that realize it.

### Contract and necessity

- **Computation Contract:** defines task semantics, inputs, outputs, correctness class, time, resource limits, and fallback.
- **CNF:** decides whether work must run, can reuse a valid result, can be reduced under an explicit contract, or must fall back.
- **Causal Data Fabric:** identifies which outputs may be affected by a change and defines the conservative recomputation frontier.

### Placement and execution

- **Heterogeneous Compute Fabric:** distributes eligible work across CPUs, GPUs, accelerators, and logical workers according to capabilities and total cost.
- **Stationary Data Architecture:** keeps data resident and executes near it when this is cheaper and valid.
- **Dynamic Hierarchy:** adapts coordinator and aggregation roles without assuming a permanent central device.
- **Execution Model:** coordinates planning, resource reservation, execution, verification, and publication.

### Precision and time

- **Essence Gate / Precision Intelligence:** selects only the representation and precision allowed by the task contract.
- **CRP / TCF:** refines results and validates whether they remain useful and fresh at publication.
- **Precision Debt Management:** tracks approximation error and triggers refinement or exact recomputation.

### Resilience and improvement

- **Redundancy:** selects task-approved checkpoint, replica, and recovery behavior.
- **Health / Anomaly Detection:** observes workload drift and invariant violations with bounded overhead.
- **Constrained Learning:** proposes only pre-approved reversible execution choices.
- **Safe Self-Evolution:** validates candidate plans before adoption and retains rollback paths.

## 3. Security Core

The Security Core is a mandatory cross-cutting foundation. Its role is to preserve the trust and authority required by every protected Compute Core decision.

### Admission and authorization

- bounded, versioned request parsing;
- host-backed process/session identity;
- scoped capability checks;
- ownership and resource-handle validation;
- denial of unsupported or ambiguous authority.

### Execution and result assurance

- host-authorized adapter registration and dispatch;
- enforcement of host process, memory, and device boundaries;
- resource and side-effect bounds;
- result schema, integrity, provenance, version, and freshness checks;
- fencing and bounded failure containment.

### Integrity and governance

- protected trust roots and independent validators;
- secret-minimized, bounded audit lineage;
- dependency, SBOM, reproducible-build, signing, static-analysis, fuzz, and sanitizer gates as applicable.

The Compute Core may optimize among valid, authorized choices. It cannot change identity, capability, trust-root, or security-policy decisions. Security is never traded for throughput.

See [Security Core](../security/SECURITY_CORE.md) and [Boundary Model](BOUNDARY_MODEL.md).

## 4. Compute decision and execution lifecycle

1. **Admit:** Security Core validates the bounded envelope and obtains host-backed authority evidence.
2. **Normalize:** validate the Computation Contract and its task semantic version.
3. **Establish baseline:** retain a known-safe deterministic candidate.
4. **Resolve dependencies:** validate input/dependency versions and causal impact.
5. **Decide necessity:** use CNF to prove reuse/elimination or select the required execution class.
6. **Generate plans:** evaluate eligible compute resources, locality, transfer, precision, timing, and task-approved resilience.
7. **Constrain:** reject plans that violate correctness, permission, memory, time, error, or freshness requirements; reserve bounded resources.
8. **Execute:** dispatch only through host-authorized adapters.
9. **Verify:** validate output semantics, provenance, integrity, error, and freshness.
10. **Publish:** expose only the contract-permitted authoritative or provisional result.
11. **Learn safely:** measure net cost and allow bounded, independently validated proposals for later tasks.

This is a logical lifecycle, not a mandatory one-pass pipeline. CNF, causal analysis, precision selection, and refinement may be revisited when versions or task conditions change.

## 5. Total-cost objective

PACF must not optimize a single device metric in isolation. Candidate plans account for computation; data movement and transfer; synchronization and coordination; memory, cache, and storage pressure; queueing and contention; energy where measurable; redundancy, verification, and recovery; and planning, telemetry, and PACF overhead.

Correctness, authorization, ownership, and task freshness are hard constraints, not weighted preferences. A candidate that violates one is invalid regardless of its estimated speed.

## 6. Lightweight operation

- Keep the always-present core small.
- Demand-load optional capabilities.
- Bound graph materialization, telemetry, background work, inference, retries, and replication.
- Release transient metadata promptly.
- Measure initialization peak, steady-state memory, active CPU/GPU overhead, transfer, energy, and idle footprint.
- Preserve a deterministic baseline without PACF optimizations.

## 7. Failure and fallback

Every optimized path defines preconditions, invalidation, resource budgets, timeout behavior, correctness checks, and fallback.

When computation validity is inconclusive, do not skip the work. When authority is inconclusive, do not dispatch a protected operation. When output validity is inconclusive, do not publish it as authoritative.

A fallback must itself be authorized and must preserve the task contract. It is not permission to bypass the host or security controls.

## 8. Evidence and maturity

Use **Concept**, **Specified**, **Prototyped**, **Validated**, and **Production-integrated** precisely. The presence of a document, architecture diagram, or passing documentation check does not prove runtime behavior.

The current repository contains conceptual/specification documents and an experimental Python security/reference package. The Compute Core's execution mechanisms and native host integrations remain subject to the roadmap's reproducible exit criteria.
