# Security Policy

PACF is an early-stage research and implementation project. It is not suitable for production or safety-critical workloads until the relevant host integrations and independent reviews are complete.

## Reporting a vulnerability

Please do not publish exploit details in a public issue. Use the private security contact mechanism configured on GitHub. Include the affected revision, environment, impact, and a minimal reproduction where safe.

## Repository handling

The repository is public. Never commit passwords, tokens, private keys, recovery codes, private user data, or restricted operational details. Follow [security/POLICY.md](security/POLICY.md).

## Architecture

PACF's main objective is computation optimization. Security Core is the indispensable supporting boundary; it must preserve host OS permissions and prevent applications, planners, and learned policies from self-authorizing. See [security/README.md](security/README.md) and [security/THREAT_MODEL.md](security/THREAT_MODEL.md).
