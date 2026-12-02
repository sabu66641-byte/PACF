# Security Policy

PACF is an early-stage research project. It is not currently suitable for production or safety-critical workloads.

## Reporting a vulnerability

Please do not publish exploit details in a public issue. Contact the repository owner privately through the security contact mechanism configured on GitHub. Include affected revision, environment, impact, and a minimal reproduction where safe.

## Security principles

- PACF must not bypass host OS security boundaries or application permissions.
- Execution placement must respect process, device, and memory isolation.
- Untrusted tasks and metadata must not be treated as executable instructions.
- Candidate self-optimization plans must be bounded, inspectable, testable, and reversible.
- A failed validation must retain the known-safe execution path.
- Do not use PACF for safety-critical decisions until independently validated for that use.
