# PACF Boundary Model

**Status:** architecture contract proposal. Concrete adapter interfaces are still being implemented.

## 1. Purpose

PACF is a **cross-platform mediation and trust-boundary layer** between applications and the host execution environment: operating systems, runtimes, drivers, and hardware-access services.

PACF is not merely a performance optimizer. Its critical responsibility is to mediate requests across incompatible trust, ABI, resource, and platform boundaries without allowing one side to impersonate or bypass another.

```text
Untrusted application processes
        |
        | versioned request envelope
        v
+-------------------------------------------------------+
| PACF TRUST BOUNDARY                                   |
|                                                       |
| ingress -> schema/bounds -> host identity ->          |
| capability authorization -> route/ABI adapter ->     |
| response validation -> provenance/trace              |
+-------------------------------------------------------+
        |
        | narrowly scoped host-authorized adapter calls
        v
Host OS / Runtime / Driver APIs
        |
        v
CPU / GPU / Memory / Storage / Network / Accelerators
```

This is a logical boundary model. PACF does not replace the kernel, hypervisor, device drivers, hardware memory protection, or the host's identity provider. The host remains the final authority for privileged operations, memory isolation, device access, and process permissions.

## 2. What PACF owns

1. **Request normalization:** translate application-specific inputs into a versioned, platform-neutral request contract.
2. **Boundary validation:** validate operation identifiers, schema versions, sizes, encoding, ordering, resource references, and deadlines before dispatch.
3. **Identity handoff:** obtain authenticated principal information from the trusted host adapter. An application payload cannot assert its own authentication status.
4. **Capability enforcement:** check that the verified principal has the requested capability for the exact resource, operation, scope, and time window.
5. **Platform mediation:** select a compatible OS/runtime/device adapter without changing the caller's authority.
6. **Fault containment:** reject invalid operations, contain faulty adapters, and prevent an untrusted result from becoming authoritative.
7. **Result verification:** validate output schema, ownership, freshness, integrity metadata, and lineage before returning it.
8. **Audit lineage:** record bounded, privacy-minimized causality and decision evidence without storing secrets.

## 3. Trust domains

| Domain | Trust assumption | Authority |
|---|---|---|
| Application | Untrusted input, including well-behaved applications | May request operations, not grant itself permission |
| PACF ingress | Security-critical parser and policy boundary | Validate, authorize using host evidence, route, deny |
| PACF adapter | Separately versioned and reviewed integration code | Only the explicitly granted host capability |
| Host OS/runtime | Authoritative for process, memory, user, and device permissions | Final privilege and isolation enforcement |
| Driver/hardware | Reachable only through permitted host facilities | Device-specific operations within host grants |

A component does not become trusted merely because it is inside PACF's process or was loaded by PACF. Optional adapters and modules need independent provenance, narrow capabilities, resource limits, and version checks.

## 4. Mandatory request path

Every supported application-to-host operation must traverse this order:

1. **Frame:** accept a bounded message, reject truncation and over-limit payloads.
2. **Parse:** decode the defined wire format; reject malformed encodings, NUL/control injection where forbidden, invalid lengths, duplicate fields, and unsupported versions.
3. **Identify:** ask the host identity provider to authenticate the actual calling process/session. Never trust identity or privilege booleans supplied in the request body.
4. **Authorize:** evaluate the required capability against the host-verified principal, operation, target resource, scope, and expiry.
5. **Validate semantics:** check operation state, call ordering, resource ownership, ABI version, handle validity, and task contract.
6. **Constrain resources:** apply memory, CPU/GPU, transfer, concurrency, and time budgets.
7. **Route:** invoke only a registered adapter compatible with the target platform and operation.
8. **Verify response:** validate status, output bounds, result version, integrity/provenance, and any side-effect contract.
9. **Return and trace:** expose only the contract-approved result; append bounded audit lineage.

A failure at any stage stops dispatch. Do not attempt a more privileged fallback. Unknown or inconclusive state is a denial or a safe baseline path, not implicit permission.

## 5. Capability and command model

- Use explicit operation identifiers and typed parameters, not shell command strings.
- Treat a request as a request, not as authority.
- Capabilities are host-issued and scoped to a principal, operation, resource, and lifetime.
- Application-provided flags such as `authenticated=true`, `authorized=true`, `is_admin=true`, or `trusted=true` are never identity evidence.
- Opaque resource handles must be resolved and validated by their owning host adapter. Never dereference an application-supplied pointer.
- A platform adapter cannot widen the capability it receives.
- Unknown operations and unknown capability names are denied by default.

## 6. Hardware and OS mediation

PACF should provide stable platform-neutral contracts and adapt them to supported host interfaces. Platform-specific code belongs behind adapter contracts.

- Application code does not get direct privileged driver or device access through PACF.
- Device access uses host-granted contexts/handles and retains host isolation semantics.
- CPU/GPU memory references are validated for owner, lifetime, size, alignment, and mapping state by the native host layer.
- Cross-device transfers require explicit source/destination capabilities and budget accounting.
- ABI and protocol versions are negotiated; incompatible versions fail closed.
- A route change, scheduler decision, or replica selection never increases authority.

## 7. Response and failure semantics

Each operation declares whether it is read-only, idempotent, transactional, or side-effecting. Retries are permitted only when the contract proves that repeating the operation is safe or the receiver enforces deduplication.

Responses must not leak raw host pointers, kernel structures, credentials, or secret material. Internal errors are mapped to stable error categories; diagnostic detail is separately authorized and redacted.

If an adapter crashes, times out, returns a malformed result, or loses its trust status, PACF fences that adapter's work and refuses to publish unverified results. Recovery uses the verified self-healing path; it does not run commands received from the failed adapter.

## 8. Security is a release gate

The trust boundary is not considered implemented just because a diagram or interface exists. Each adapter must be covered by:

- negative security regression tests,
- coverage-guided fuzz targets for its parser and request boundary,
- static analysis and dependency/SBOM checks,
- native sanitizer builds for C/C++ code,
- reproducible build and artifact-signature verification,
- platform-specific permission and fault-injection tests.

The Python `pacf_guard` package is a reference implementation for policy and testing. Its `DefenseContext` is a policy-test structure; production authentication must be supplied by a trusted host adapter. Python unit tests do not substitute for native pointer/lifetime or device-isolation tests.

## 9. Non-goals and constraints

PACF is not:
- an operating-system kernel or hypervisor replacement;
- a driver, firmware, or device-privilege bypass;
- a universal ability to intercept applications that have not integrated with its API;
- permission to infer identity from IP addresses or user-agent strings;
- permission to execute arbitrary commands in response to an anomaly;
- a guarantee that every OS or accelerator can expose the same feature set.

The design goal is a secure, inspectable, platform-neutral mediation contract with explicit adapters, not an invisible privilege-escalation layer.
