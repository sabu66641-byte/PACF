# Security Policy

PACF is an early-stage research project. It is not currently suitable for production or safety-critical workloads.

## Reporting a vulnerability

Please do not publish exploit details in a public issue. Contact the repository owner privately through the security contact mechanism configured on GitHub. Include affected revision, environment, impact, and a minimal reproduction where safe.

## Security architecture

The [security directory](security/README.md) contains the public-safe threat model, trust-boundary requirements, information-classification rules, secret-handling policy, integrity verification design, and self-healing recovery specification.

The repository is public. Do not commit passwords, tokens, private keys, recovery codes, private user data, or restricted implementation details. See [Information Classification](security/CLASSIFICATION.md).

## Security principles

- PACF must not bypass host OS security boundaries or application permissions.
- Execution placement must respect process, device, and memory isolation.
- Untrusted tasks and metadata must not be treated as executable instructions.
- Candidate self-optimization plans must be bounded, inspectable, testable, and reversible.
- Self-healing may restore only independently verified artifacts and must not modify its own trust roots or validators.
- A failed validation must retain the known-safe execution path or stop safely.
- Do not use PACF for safety-critical decisions until independently validated for that use.

## Maturity statement

These documents define intended controls only. PACF does not yet include an implemented secure runtime, automated self-healing, signing pipeline, or independent security audit.
