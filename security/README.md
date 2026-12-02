# PACF Security Architecture

**Status:** security design baseline; controls are not yet implemented or independently audited.

This directory defines how PACF should protect trust boundaries, sensitive material, runtime integrity, and recovery behavior. It is not a certification or a claim of production security.

## Important repository visibility rule

The PACF repository is currently public. Therefore this directory contains only **public-safe security architecture**. Do not commit passwords, API tokens, private keys, recovery codes, confidential customer data, or genuinely restricted implementation details here.

See:
- [PACF Boundary Model](../docs/BOUNDARY_MODEL.md)
- [Security Assurance Gates](../docs/SECURITY_ASSURANCE.md)
- [Boundary Request Envelope](../spec/BOUNDARY_ENVELOPE.md)
- [Information Classification](CLASSIFICATION.md)
- [Threat Model](THREAT_MODEL.md)
- [Trust Boundaries](TRUST_BOUNDARIES.md)
- [Self-Healing and Recovery](SELF_HEALING.md)
- [Integrity and Recovery](INTEGRITY_RECOVERY.md)
- [Secret Handling](SECRET_HANDLING.md)

The core directory also defines [Redundancy](../core/REDUNDANCY.md), [Anomaly Detection](../core/ANOMALY_DETECTION.md), and [Constrained Reinforcement Learning](../core/REINFORCEMENT_LEARNING.md). Those mechanisms must remain subordinate to the security invariants in this directory.

## Security principles

1. Deny by default; grant the minimum capability needed for one task and duration.
2. Preserve host OS process, memory, device, and user-permission boundaries.
3. Treat task descriptions, cache entries, telemetry, learned policies, and candidate plans as untrusted input.
4. Verify provenance and integrity before executing or restoring artifacts.
5. Keep security policy and trust roots outside the authority of self-optimization.
6. Fail closed to an authorized baseline path when trust or correctness is uncertain.
7. Make recovery bounded, observable, auditable, and reversible.
8. Keep secrets outside source control, including public and private Git history.

## Reference-code boundary

The optional [PACF Guard package](../runtime/python/pacf-guard/README.md) provides limited local-defense and research prototypes. It does not replace host authentication, authorization, process/device isolation, key management, durable audit storage, Tor deployment controls, or independent security review. The hash-chain ledger is in-memory and not tamper-proof against a compromised host. Attribution refers only to technical principals, not people.

## Automated assurance gates

The CI policy and test suite are described in [Security Assurance](../docs/SECURITY_ASSURANCE.md). Negative regression tests and coverage-guided fuzz targets cover the current Python reference parsers. CodeQL/Bandit, dependency auditing, SBOM generation, reproducible builds, and Sigstore signing are wired as CI jobs. ASan/UBSan/TSan are pending until native code and native test targets exist; Python debug-allocator tests are not a substitute.

## Current maturity

These are requirements and design proposals. No self-healing agent, cryptographic verifier, sandbox, secret vault, signed release pipeline, anomaly detector, redundancy manager, or reinforcement-learning controller is implemented merely by adding these documents.
