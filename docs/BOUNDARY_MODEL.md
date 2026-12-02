# PACF Security Core — Boundary Model

**Scope:** supporting security architecture for the PACF Compute Core  
**Status:** architecture contract proposal; concrete host adapter interfaces are still being implemented

## 1. Purpose and position

PACF's primary purpose is adaptive computation optimization. The **Security Core** is the mandatory foundation that preserves trust, authority, integrity, and host boundaries while the Compute Core plans and performs work.

This document defines that supporting boundary model. It does not redefine PACF as primarily a trust-boundary or security product.

PACF does not replace the kernel, hypervisor, device drivers, hardware memory protection, or the host identity provider. The host OS/runtime remains the final authority for privileged operations, memory isolation, device access, and process permissions.

~~~text
Application / workload (untrusted request)
                 |
                 v
+-----------------------------------------------+
| SECURITY CORE — ADMISSION                     |
| bounded envelope -> parse -> host identity -> |
| capability authorization -> contract checks  |
+-----------------------------------------------+
                 |
                 v
+-----------------------------------------------+
| COMPUTE CORE — PRIMARY                        |
| CNF -> causal impact -> placement -> precision|
| -> execution -> verification / refinement     |
+-----------------------------------------------+
                 |
                 v
+-----------------------------------------------+
| SECURITY CORE — DISPATCH / RESULT ASSURANCE   |
| adapter scope -> host mediation -> result gate|
| provenance / integrity -> bounded audit       |
+-----------------------------------------------+
                 |
                 v
Host OS / Runtime / Driver APIs
                 |
                 v
CPU / GPU / Memory / Storage / Network / Accelerators
~~~

The diagram is logical. Every protected operation still uses host-enforced permissions. The Compute Core cannot directly bypass the Security Core or use the diagram to claim raw driver/device access.

## 2. What the Security Core owns

1. **Request normalization:** accept bounded, versioned inputs and map them to supported request contracts.
2. **Boundary validation:** validate operation identifiers, schema versions, sizes, encoding, ordering, resource references, and deadlines before dispatch.
3. **Identity handoff:** obtain authenticated principal information from a trusted host adapter. An application payload cannot assert its own authentication status.
4. **Capability enforcement:** check that the verified principal has the requested capability for the exact resource, operation, scope, and time window.
5. **Platform mediation:** select a compatible OS/runtime/device adapter without changing the caller's authority.
6. **Fault containment:** reject invalid operations, contain faulty adapters, and prevent untrusted results from becoming authoritative.
7. **Result verification:** validate output schema, ownership, freshness, integrity metadata, and lineage before publication.
8. **Audit lineage:** record bounded, privacy-minimized causality and decision evidence without storing secrets.

## 3. Trust domains

| Domain | Trust assumption | Authority |
|---|---|---|
| Application | Untrusted input, including well-behaved applications | May request operations, not grant itself permission |
| Compute Core | Optimization logic constrained by task contracts | May choose a valid plan, not grant authority |
| Security Core | Security-critical parser and policy boundary | Validate, authorize using host evidence, route, deny, and audit |
| Host adapter | Separately versioned and reviewed integration code | Only the explicitly granted host capability |
| Host OS/runtime | Authoritative for process, memory, user, and device permissions | Final privilege and isolation enforcement |
| Driver/hardware | Reachable only through permitted host facilities | Device-specific operations within host grants |

A component does not become trusted merely because it is inside PACF's process or was loaded by PACF. Optional adapters and modules need independent provenance, narrow capabilities, resource limits, and version checks.

## 4. Mandatory protected-operation path

Every supported application-to-host operation must traverse this order:

1. **Frame:** accept a bounded message; reject truncation and over-limit payloads.
2. **Parse:** decode the defined wire format; reject malformed encodings, forbidden NUL/control injection, invalid lengths, duplicate fields, and unsupported versions.
3. **Identify:** ask the host identity provider to authenticate the actual calling process/session. Never trust identity or privilege booleans supplied in the request body.
4. **Authorize:** evaluate the required capability against the host-verified principal, operation, target resource, scope, and expiry.
5. **Validate semantics:** check operation state, call ordering, resource ownership, ABI version, handle validity, and task contract.
6. **Constrain resources:** apply memory, CPU/GPU, transfer, concurrency, and time budgets.
7. **Route:** invoke only a registered adapter compatible with the target platform and operation.
8. **Verify response:** validate status, output bounds, result version, integrity/provenance, and side-effect contract.
9. **Return and trace:** expose only the contract-approved result; append bounded audit lineage.

A failure at any stage stops protected dispatch. Unknown or inconclusive authority is a denial, not implicit permission. A fallback is permitted only when it is separately authorized and preserves the task contract.

## 5. Capability and resource model

- Use explicit operation identifiers and typed parameters, not shell command strings.
- Treat a request as a request, not as authority.
- Capabilities are host-issued and scoped to a principal, operation, resource, and lifetime.
- Application-provided flags such as authenticated=true, authorized=true, is_admin=true, or trusted=true are never identity evidence.
- Opaque resource handles must be resolved and validated by their owning host adapter. Never dereference an application-supplied pointer.
- A platform adapter cannot widen the capability it receives.
- Unknown operations and unknown capability names are denied by default.
- A Compute Core placement or topology change cannot change a capability's scope.

## 6. Hardware and OS mediation

PACF provides platform-neutral contracts and adapts them to supported host interfaces. Platform-specific code belongs behind adapter contracts.

- Application code does not get direct privileged driver or device access through PACF.
- Device access uses host-granted contexts/handles and retains host isolation semantics.
- CPU/GPU memory references are validated for owner, lifetime, size, alignment, and mapping state by the native host layer.
- Cross-device transfers require explicit source/destination capabilities and budget accounting.
- ABI and protocol versions are negotiated; incompatible versions fail closed.
- A route change, scheduler decision, or replica selection never increases authority.

## 7. Response and failure semantics

Each operation declares whether it is read-only, idempotent, transactional, or side-effecting. Retries are permitted only when the contract proves that repeating the operation is safe or the receiver enforces deduplication.

Responses must not leak raw host pointers, kernel structures, credentials, or secret material. Internal errors are mapped to stable error categories; diagnostic detail is separately authorized and redacted.

If an adapter crashes, times out, returns a malformed result, or loses its trust status, PACF fences that adapter's work and refuses to publish unverified results. Recovery uses the verified path; it does not execute commands received from a failed adapter.

## 8. Security is a release gate

The Security Core is not considered implemented just because a diagram or interface exists. Each adapter must be covered by negative security regression tests, coverage-guided fuzz targets for its parser and request boundary, static analysis and dependency/SBOM checks, native sanitizer builds for C/C++ code, reproducible build and artifact-signature verification, and platform-specific permission and fault-injection tests.

The Python pacf_guard package is a reference implementation for policy and testing. Its DefenseContext is a policy-test structure; production authentication must be supplied by a trusted host adapter. Python unit tests do not substitute for native pointer/lifetime or device-isolation tests.

## 9. Non-goals and constraints

PACF is not an operating-system kernel or hypervisor replacement; a driver, firmware, or device-privilege bypass; a universal ability to intercept applications that have not integrated with its API; permission to infer identity from IP addresses or user-agent strings; permission to execute arbitrary commands in response to an anomaly; or a guarantee that every OS or accelerator can expose the same feature set.

The Security Core protects PACF's computation architecture while respecting the host's authority. It is a foundational role, not PACF's primary objective.
