# PACF Security Core

**Role:** mandatory foundational architecture supporting the Compute Core  
**Status:** security design baseline; host integrations and independent assurance remain incomplete

## 1. Purpose and relationship to PACF

PACF's primary purpose is computation optimization. The **Security Core** is the indispensable foundation that protects the trust, authority, integrity, and host boundaries required for that computation to be safe.

The Security Core does not replace or redefine the Compute Core. It ensures that computational decisions operate on validated inputs, authorized resources, trustworthy execution paths, and results whose integrity and provenance have been checked.

Security is not optional and must never be weakened for performance. At the same time, PACF must not be described as primarily a security product or as a kernel-level security boundary.

## 2. Protected boundaries

The host OS/runtime remains authoritative for process identity, memory isolation, user permissions, device access, and privileged operations. PACF can validate and mediate requests, but it cannot replace host enforcement or bypass it.

| Domain | Trust assumption | Authority |
|---|---|---|
| Application/task producer | Inputs and task metadata are untrusted | May request computation, not grant itself permissions |
| Compute Core | Internal optimization logic; still subject to contracts and verification | May choose among valid plans, not change authority |
| Security Core | Security-critical validation and policy enforcement | Validate, authorize with host evidence, deny, fence, and audit |
| Host adapter | Separately reviewed integration with narrow host grants | Only the explicit capability granted by the host |
| Host OS/runtime | Final authority for process, memory, identity, and device access | Enforces isolation and permissions |
| Driver/device | Accessible only through permitted host facilities | Executes within host-enforced grants |

A component does not become trusted simply because it is part of PACF or runs in the same process.

## 3. Security responsibilities

### 3.1 Request and contract admission

- Accept bounded, versioned inputs.
- Reject malformed encodings, unsupported versions, duplicate or ambiguous fields, and over-limit payloads.
- Treat the Computation Contract as task semantics, not as proof of caller authority.
- Reject self-asserted fields such as authenticated=true, is_admin=true, trusted=true, or caller-supplied capability grants.

### 3.2 Identity and authorization

- Obtain caller identity and permission evidence from a trusted host integration.
- Bind authorization to the actual process/session, operation, resource, scope, and lifetime.
- Deny unknown operations, capabilities, or ambiguous authority.
- Never allow a scheduling or placement decision to widen a capability.

### 3.3 Execution and adapter integrity

- Dispatch only through registered, compatible, host-authorized adapters.
- Validate opaque handles through their owning host adapter; never dereference application-supplied pointers.
- Preserve host isolation for CPU, GPU, memory, storage, and other devices.
- Bound resource use and side effects.
- Fence failed, untrusted, or stale adapters and coordinators.

### 3.4 Result and state integrity

- Validate result schema, bounds, ownership, version, provenance, integrity metadata, and freshness before authoritative publication.
- Protect cache entries, checkpoints, replicas, plans, and model artifacts against stale or untrusted state.
- Restore only artifacts verified against an independent trust source.
- Keep provisional output distinct from authoritative output.

### 3.5 Audit, privacy, and supply chain

- Record bounded decision evidence and causal lineage without recording secrets.
- Minimize telemetry and restrict retention/access.
- Validate the provenance of optional modules, plans, models, checkpoints, and releases.
- Use negative regression testing, fuzzing, SAST, dependency/SBOM checks, reproducible builds, signatures, and native sanitizers when native code exists.

## 4. Relationship with Compute Core

The Security Core constrains and validates the computational mechanisms; it does not select the optimization objective.

| Compute Core mechanism | Security Core responsibility |
|---|---|
| Computation Contract | Validate input boundaries and obtain authority evidence separately |
| CNF and result reuse | Verify provenance, dependency versions, proof-checker trust, and invalidation |
| Causal Data Fabric | Authenticate change sources and protect dependency metadata |
| Stationary Data / Compute Fabric | Preserve ownership, host permission, handle validity, and adapter scope |
| Precision and approximation | Prevent task metadata or a model from weakening required correctness |
| CRP / TCF | Prevent stale or provisional output from becoming authoritative |
| Redundancy and recovery | Verify replica/checkpoint provenance, epochs, ownership, and integrity |
| Learning and self-evolution | Keep policy, trust roots, validators, and permissions outside learner control |

No security gate may be removed because a workload is expensive. No optimizer may modify the security gate because it predicts a performance benefit.

## 5. Mandatory invariants

1. Host OS/runtime permissions remain the final authority.
2. Requests cannot self-authenticate or self-authorize.
3. Unknown or inconclusive authority is denied for protected operations.
4. No adapter side effect occurs before the required validation and authorization sequence.
5. Resource placement, replication, and coordinator changes do not widen authority.
6. No application-supplied pointer or raw kernel/DMA address is treated as a valid resource handle.
7. Unverified, stale, malformed, or out-of-contract results are not published as authoritative.
8. Anomaly scores are evidence, not proof of compromise or authority for destructive action.
9. Learning and self-evolution cannot change trust roots, authorization policy, or independent validation.
10. Security telemetry excludes secrets and is bounded in size, access, and retention.

These are design requirements. Each must eventually map to executable validation, host-enforced controls, tests, or other independent evidence.

## 6. Failure behavior

When identity, authorization, ownership, adapter integrity, provenance, or result validity is uncertain, stop the protected operation. A baseline fallback is permitted only when it is explicitly authorized and preserves the task contract; fallback is not a privilege escalation path.

Contain failures with bounded cancellation, fencing, and verified recovery. Do not execute arbitrary commands supplied by an application, anomaly detector, failed adapter, or learned model.

## 7. Scope and non-goals

The Security Core is not a replacement for the host OS, kernel, hypervisor, driver, or hardware memory protection; an invisible interception layer for applications that have not integrated with PACF; a permission or device-access bypass; an authorization system based on IP addresses, user-agent strings, or application-asserted identity flags; or a guarantee that PACF is vulnerability-free or production-secure.

The host remains the authority. PACF's responsibility is to preserve that authority while providing inspectable, bounded mediation.

## 8. Maturity

See [Boundary Model](../docs/BOUNDARY_MODEL.md), [Threat Model](THREAT_MODEL.md), and [Security Assurance](../docs/SECURITY_ASSURANCE.md).

The repository currently has documented boundary contracts and CI assurance for the Python reference surfaces. Native pointer/ABI/device behavior, host-backed identity and authorization, production audit storage, deployment fault injection, and independent security review remain incomplete. A passing Python test suite is not proof of production security.
