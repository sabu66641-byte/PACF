# PACF

PACF is a **cross-platform mediation and trust-boundary layer** between applications and the host execution environment: operating systems, runtimes, drivers, and hardware-access services.

Its job is to normalize requests, validate boundaries, apply host-verified capability policy, route operations through compatible adapters, verify returned results, and preserve provenance. PACF is a critical intermediary—not an application framework, not a kernel, and not a replacement for host security controls.

**Non-negotiable boundary rule:** applications cannot grant themselves permissions. PACF never bypasses the host OS, runtime, driver, or hardware isolation model. Unknown or invalid requests are rejected before dispatch.

The README is a stable project charter, not a feature catalogue or changelog. It should change only when PACF's mission or stable boundary contract changes.

## Architecture

See [Boundary Model](docs/BOUNDARY_MODEL.md) for trust domains, request routing, capability rules, host adapters, and failure semantics.

See [Architecture](docs/ARCHITECTURE.md) for subsystem placement, and [Security Assurance](docs/SECURITY_ASSURANCE.md) for required regression, fuzzing, static-analysis, sanitizer, supply-chain, and signing gates.

## Implementation status

The repository includes architecture specifications and an experimental Python reference package at [runtime/python/pacf-guard](runtime/python/pacf-guard/README.md). Reference tests do not establish production security. Native C/C++ host adapters and platform-specific permission integration require their own sanitizer and fault-injection coverage.

PACF is independent of PStudio. The projects have separate repositories, code, roadmaps, and implementation status.
