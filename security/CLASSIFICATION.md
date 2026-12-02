# Information Classification and Storage Rules

**Status:** repository handling policy proposal.

## Classification levels

| Level | Name | Examples | Permitted location |
|---|---|---|---|
| P0 | Public | Architecture summaries, public interfaces, non-sensitive test data | Public PACF repository |
| P1 | Internal | Unreleased implementation details, internal planning, non-public review notes | Access-controlled private workspace/repository |
| P2 | Restricted | Sensitive threat analysis, high-impact operational procedures, security review material | Need-to-know encrypted storage with access logging |
| P3 | Secret | Passwords, tokens, private keys, signing keys, recovery codes, session credentials | Dedicated secret manager or protected key store; never source control |

## Rules

1. The PACF repository is public. Only P0 content may be committed here.
2. A private Git repository is not, by itself, a secret manager. P3 values must not be committed even to private repositories.
3. Do not store a decryption key beside the encrypted material it protects.
4. Do not include real secret values in examples, screenshots, logs, issue reports, test fixtures, or crash dumps.
5. When uncertain, classify upward and keep the material out of Git until reviewed.
6. If a secret is committed or shared unintentionally, assume it is exposed: revoke/rotate it. Deleting the visible file or rewriting history does not reliably make the old secret safe.
7. Use synthetic credentials and fabricated datasets for tests.

## Future private design space

P1/P2 architecture material may be stored in an appropriately access-controlled, encrypted location once one is deliberately established. This public repository only records the handling policy; it does not create a private vault or guarantee confidentiality.

## Accidental exposure response

Stop further distribution, revoke affected credentials, rotate dependent credentials, review access/audit records, remove the secret from active branches and artifacts, and assess whether repository history or forks may retain copies. Record the incident without copying the exposed value into the report.
