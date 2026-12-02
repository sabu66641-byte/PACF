# Information and Secret Handling Policy

The PACF GitHub repository is public. Only public-safe architecture, interfaces, synthetic test data, and non-sensitive implementation details may be committed.

## Information classes

| Class | Contents | Storage |
|---|---|---|
| P0 Public | Architecture summaries, public interfaces, synthetic test data | Public PACF repository |
| P1 Internal | Unreleased implementation details and non-public review notes | Access-controlled private workspace |
| P2 Restricted | Sensitive threat analysis and high-impact operational procedures | Need-to-know encrypted storage with access logging |
| P3 Secret | Passwords, tokens, private keys, signing keys, recovery codes, credentials | Dedicated secret manager or protected key store; never Git |

A private Git repository is not a secret manager. P3 values must not be committed to public or private source control, branches, tags, pull requests, release artifacts, logs, screenshots, fixtures, or crash dumps. Never store a decryption key beside the ciphertext it protects.

## Credential lifecycle

- Obtain credentials at runtime through an approved identity path.
- Prefer short-lived, narrowly scoped credentials.
- Keep secret values out of command-line arguments, URLs, logs, traces, telemetry, task metadata, and execution-plan caches.
- Expose credentials to optional modules only when strictly required and explicitly authorized.
- If a secret may have been exposed, revoke/rotate it and inspect dependent services and copies in CI logs, artifacts, forks, and caches.
- Deleting a file or rewriting Git history does not make an exposed secret safe again.

Use obvious placeholders in examples and synthetic data in tests. Ignore rules are only an accident-prevention measure; review staged changes before every commit.
