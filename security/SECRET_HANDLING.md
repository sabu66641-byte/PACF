# Secret Handling and Credential Lifecycle

**Status:** policy requirements; no secret-management service is configured by this document.

## Never store secrets in Git

Do not commit:
- passwords, access tokens, API keys, session cookies, or private credentials;
- private signing/encryption keys, recovery keys, seed phrases, or one-time recovery codes;
- production connection strings or credentials embedded in configuration;
- real user data or unredacted diagnostic bundles.

This rule applies to public and private repositories, branches, tags, pull requests, releases, build artifacts, and commit history.

## Approved storage direction

Use a dedicated secret manager, managed key service, or OS-protected credential store appropriate to the deployment. Access should be granted by identity and least privilege, audited, rotated, and revoked when no longer needed.

Encrypted files are not automatically safe: the decryption key must be controlled separately, and access to ciphertext, backups, and recovery material must be considered.

## Application access

- Fetch credentials only at runtime through an approved identity path.
- Keep secret values out of command-line arguments, URLs, logs, traces, crash reports, and telemetry.
- Avoid copying credentials into task metadata or execution-plan caches.
- Use short-lived, narrowly scoped credentials where supported.
- Do not expose secret material to optional modules unless strictly required and explicitly authorized.

## Rotation and incident handling

If a credential may have been exposed, revoke or rotate it immediately and review dependent services. Do not rely on deleting a commit or rewriting Git history. Review access records and identify copies in forks, caches, CI logs, artifacts, and local clones.

## Repository safeguards

The repository's ignore rules are intended as an accident-prevention layer only. They do not protect a file after it has already been force-added, committed, uploaded elsewhere, or copied into a log. Review staged changes before every commit.

## Safe examples

Use obvious placeholders such as `REPLACE_WITH_LOCAL_VALUE`; never use a real-looking token or a production endpoint with embedded credentials. Keep `.env.example` limited to variable names and non-secret descriptions.
