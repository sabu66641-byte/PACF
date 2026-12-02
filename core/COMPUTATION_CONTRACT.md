# PACF Computation Contract

**Status:** foundational specification; wire format and executable types are not implemented

## 1. Purpose

The Computation Contract describes what a task is required to compute and the conditions under which PACF may change how that work is performed.

It is the shared semantic agreement between a task producer, the Compute Core, execution resources, and the consumer of the result. Optimizers must preserve this contract; they do not get to redefine it.

## 2. Contract contents

A task contract should declare the following logical fields. This is a platform-neutral model, not a finalized serialization schema.

### Identity and semantics

- **Contract version:** version of the contract schema.
- **Task identifier:** stable identity for the requested work.
- **Task semantic version:** version of the task's meaning, not merely its executable build.
- **Operation class:** compute-only, read-only, idempotent, transactional, or side-effecting.
- **Reference semantics:** the behavior against which optimized output can be checked.

### Inputs and dependencies

- **Input identities and versions:** stable identifiers for the actual source values or immutable snapshots.
- **Dependency set:** every known input or upstream result that can influence the output.
- **Ownership and provenance references:** references to the authority that owns or produced the data; references must be checked by the relevant host/security integration.
- **Availability and locality hints:** where data is currently resident and what access paths are eligible.
- **Freshness state:** the version or epoch that must still be current at publication.

A missing or uncertain dependency is not evidence that the dependency has no effect.

### Outputs and correctness

- **Output schema:** type, shape, version, size bounds, and publication rules.
- **Correctness class:** one of the classes below.
- **Determinism requirements:** whether output must be bitwise reproducible, semantically equivalent, or bounded by a declared metric.
- **Provenance requirements:** which input, dependency, plan, precision, and execution versions must accompany the result.

### Time requirements

- **Deadline:** the latest time at which the task can be useful, if any.
- **Validity window:** the interval during which the inputs and result may be treated as current.
- **Freshness rule:** the age/version conditions required for publication.
- **Cancellation behavior:** whether obsolete or no-longer-needed work may be stopped and how side effects are handled.

### Resource and placement constraints

- **Resource budget:** allowed CPU/GPU time, memory, queue depth, concurrency, and transfer volume. Energy or monetary budgets may be included where they can be measured reliably.
- **Eligible execution capabilities:** permitted operation classes and minimum device capabilities.
- **Locality requirements:** data-residency, affinity, or transfer constraints.
- **Isolation requirements:** constraints that the execution adapter must satisfy.
- **Fallback:** the deterministic reference or baseline route available when optimization is inconclusive.

### Approximation and refinement

- **Error metric:** the metric meaningful for the task, such as absolute/relative error or a domain-specific bound.
- **Maximum error:** the permitted bound, if approximation is allowed.
- **Accumulation rule:** how error propagates across later operations.
- **Provisional-result permission:** whether a non-authoritative early result may be exposed.
- **Refinement rule:** how and when to verify, refine, or recompute.

## 3. Correctness classes

| Class | Meaning | Optimization permission |
|---|---|---|
| EXACT | Defined reference semantics must be preserved | No semantic precision reduction; reuse or omission needs proof |
| BOUNDED_APPROXIMATION | A declared metric and maximum error are permitted | Approximation only within the task's explicit bound |
| PROVISIONAL | An early result may be useful before final verification | Must be labelled non-authoritative and carry validity metadata |
| ADVISORY | Output informs a consumer but does not mutate authoritative state | May use task-approved approximate methods; cannot silently acquire write authority |

The task owner or trusted application integration supplies the correctness class. PACF must not infer approximation permission from load, latency pressure, device availability, or model confidence.

## 4. Contract invariants

1. The contract is validated before it influences execution.
2. An optimization cannot weaken output semantics, authorization, ownership, or side-effect guarantees.
3. Every input that can affect the result is represented directly or through a verifiable dependency reference.
4. Unknown dependency or provenance state is handled conservatively.
5. Exact work remains exact unless a valid reuse/elimination proof shows that no new computation is needed.
6. Approximation requires a named metric, measurable bound, and fallback.
7. Provisional results remain visibly non-authoritative until verified.
8. A result is published only while its dependency versions and freshness contract remain valid.
9. Retries of side-effecting work require idempotency, transactional protection, or authoritative deduplication.
10. Resource limits include the overhead PACF adds to the task.

## 5. Trust boundary

Task payloads are untrusted data. A task cannot declare itself authenticated, grant its own capabilities, change the trust policy, or nominate an unverified adapter as authoritative.

The Security Core and host adapters validate identity, permissions, ownership, and protected resource references. The Computation Contract carries references to those decisions; it is not itself proof of authorization.

See [Security Core](../security/SECURITY_CORE.md) and [Boundary Model](../docs/BOUNDARY_MODEL.md).

## 6. Contract validation and compatibility

A future implementation should reject unsupported contract versions and unknown correctness classes rather than guessing. Version changes must define compatibility rules for task semantics, output schemas, and proof records.

A contract change that alters task meaning must change the task semantic version. Reusing a result across incompatible semantic versions is not allowed.

## 7. Validation criteria

A contract implementation must test:

- missing, duplicate, stale, and inconsistent identities or versions;
- omitted and unknown dependencies;
- invalid output schemas and result bounds;
- exact tasks presented with approximation settings;
- missing or unmeasurable error bounds;
- expired deadlines and stale freshness metadata;
- excessive or contradictory resource budgets;
- side-effecting tasks without retry/deduplication semantics;
- caller-provided identity or permission claims;
- unsupported contract versions and semantic-version changes.

The first executable contract should be deliberately small. Fields should be added only when a real subsystem needs them and can define validation and lifetime semantics.
