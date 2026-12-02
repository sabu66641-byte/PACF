# Artifact Integrity, Provenance, and Recovery

**Status:** design requirements; no signing or attestation pipeline is implemented.

## Artifact identity

Every releasable runtime, module, execution plan, and recovery artifact should have a manifest that identifies:
- artifact name and immutable version,
- cryptographic digest of exact bytes,
- build/source revision,
- dependency and schema versions,
- supported platform/ABI constraints,
- creation and expiry metadata where relevant,
- signer identity and signature metadata,
- revocation status reference.

A checksum detects accidental corruption only when the expected checksum is trustworthy. Authenticity requires a signature or equivalent authenticated provenance anchored in a separately protected trust root.

## Signing design

Use established, maintained cryptographic libraries and platform-supported key storage. Do not invent a custom cryptographic algorithm or signature format.

Separate root trust, release signing, and runtime verification roles. Keep high-value signing keys offline or in a managed key service where practical. Support key rotation, expiry, revocation, and recovery when a signer is compromised. High-impact trust-root changes should require an independent review/approval path.

## Verification gates

Before loading or restoring an artifact:
1. Validate manifest schema and size bounds.
2. Verify signer identity and signature against trusted metadata.
3. Verify digest against exact artifact bytes.
4. Check version, compatibility, and dependency constraints.
5. Check revocation and anti-rollback policy.
6. Run required integrity and behavior tests in isolation.
7. Record the artifact provenance and verification outcome.

If any required check is unavailable or inconclusive, do not promote the artifact.

## Rollback safety

Rollback must select a previously verified known-good version, not merely the previous filename. Keep recovery metadata outside the component being repaired where possible. Protect against accidental downgrade to a known-vulnerable version through version policy or a host-supported monotonic state.

## Build provenance

Future release automation should produce reviewable source/build provenance, dependency inventory (SBOM), and test results. Prefer reproducible builds where practical. Treat third-party dependencies as part of the attack surface and pin/verify them through a controlled update process.

## Validation criteria

Test modified artifacts, incorrect manifests, expired/revoked signers, version downgrade, missing dependency, interrupted install, and unavailable trust services. Demonstrate that failed checks cannot reach the active runtime.
