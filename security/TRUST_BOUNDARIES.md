# Trust Boundaries and Capability Model

**Status:** design requirements; not implemented.

## Boundary map

1. **Application ↔ PACF API:** applications request tasks; they do not define PACF's trust policy.
2. **Task producer ↔ task validator:** task declarations and input metadata are untrusted until schema, identity, and permission checks pass.
3. **PACF core ↔ optional module:** optional modules receive narrow interfaces and explicit capabilities; loading a module does not make it trusted.
4. **PACF ↔ host OS/runtime:** the host remains the final authority for process, memory, device, identity, and operating-system permissions.
5. **PACF ↔ storage/cache:** persisted records may be stale, corrupted, or maliciously modified; validate before use.
6. **PACF ↔ remote execution node:** remote results require authenticated identity, task epoch, provenance, and output-contract validation.
7. **Build/release pipeline ↔ runtime:** artifacts require verifiable provenance and integrity before activation.

## Capability model

A capability should be:
- issued by an authority recognized by the host integration,
- scoped to a specific operation and resource,
- limited by time/epoch and where practical by invocation,
- non-transferable unless an explicit delegation rule exists,
- revocable,
- auditable without exposing secret material.

Task metadata may request a capability but cannot grant one. A scheduler decision cannot bypass host permissions.

## Deny-by-default behavior

If capability identity, scope, expiration, or provenance cannot be verified, deny the operation. Do not fall back to a more privileged adapter. The safe fallback must operate within the same or narrower permission boundary.

## Isolation

Use host-supported process/container/sandbox facilities where available. PACF's logical execution cells are not a substitute for OS-enforced isolation. Shared memory, DMA, GPU contexts, and device APIs must follow the host's access controls.

## Validation criteria

Tests must prove that malformed requests, stale capabilities, cross-task reuse, revoked access, compromised optional modules, and stale remote-node epochs cannot expand authority.
