# PACF Security Core

**Role:** mandatory foundational security architecture for the Compute Core  
**Status:** design baseline; implementation and independent assurance are incomplete

PACF's primary objective is computational optimization. The Security Core protects the inputs, authority, execution paths, host interfaces, artifacts, and results required for that optimization to remain correct and safe.

This directory contains public-safe security architecture and governance documents. It must not contain passwords, API tokens, private keys, recovery codes, confidential customer data, or genuinely restricted implementation details. The repository is public.

## Start here

- [Security Core architecture](SECURITY_CORE.md) — purpose, responsibilities, invariants, and relationship to Compute Core.
- [Threat Model](THREAT_MODEL.md) — assets, trust assumptions, threat scenarios, and residual risk.
- [Trust Boundaries](TRUST_BOUNDARIES.md) — trust domains and boundary requirements.
- [Information Classification](CLASSIFICATION.md) — public-safe information handling.
- [Secret Handling](SECRET_HANDLING.md) — secret-management requirements.
- [Self-Healing and Recovery](SELF_HEALING.md) — safe recovery boundaries.
- [Integrity and Recovery](INTEGRITY_RECOVERY.md) — artifact integrity and restoration.

Related cross-cutting assurance:
- [Boundary Model](../docs/BOUNDARY_MODEL.md)
- [Boundary Request Envelope](../spec/BOUNDARY_ENVELOPE.md)
- [Security Assurance Gates](../docs/SECURITY_ASSURANCE.md)

## Security principles

1. Deny by default; grant only the minimum host-authorized capability for the required task, resource, scope, and duration.
2. Preserve host OS process, memory, identity, user-permission, and device-access boundaries.
3. Treat task descriptions, cache entries, telemetry, learned policies, plans, and adapters as untrusted until validated.
4. Verify provenance and integrity before executing, publishing, or restoring artifacts.
5. Keep trust roots, authorization policy, and independent validators outside the authority of self-optimization.
6. Fail closed when protected authority or correctness is uncertain.
7. Make recovery bounded, observable, auditable, and reversible.
8. Keep secrets outside source control and ordinary telemetry.

## Reference-code boundary

The optional [PACF Guard package](../runtime/python/pacf-guard/README.md) provides limited local-defense and research prototypes. It does not implement the full Security Core and does not replace host authentication, authorization, process/device isolation, key management, durable audit storage, or independent security review.

## Current assurance boundary

Negative regression tests, bounded fuzz targets, SAST, dependency auditing, SBOM generation, reproducible builds, and Sigstore signing are wired for the current Python reference surfaces. Native ASan/UBSan/TSan execution is pending native C/C++ sources and test targets. Host-backed identity, device/ABI integration, deployment fault injection, and independent review remain open requirements.

Security is a foundational release gate, not the top-level product purpose. Its controls remain mandatory regardless of performance targets.
