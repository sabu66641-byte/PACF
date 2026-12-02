# Self-Healing Runtime and Safe Recovery

**Status:** architectural specification; no healing agent or recovery code is implemented.

## Objective

Restore PACF to a known-good, verified operating state after a detected fault without widening privileges, destroying evidence, or allowing untrusted input to rewrite the runtime.

**Self-healing means verified recovery, not autonomous self-modification.**

## Fault classes

- Integrity failure: artifact, manifest, cache, or checkpoint does not match trusted metadata.
- Availability failure: component crash, timeout, deadlock indicator, or resource limit breach.
- Contract failure: invariant or output validation fails.
- Configuration failure: unsupported or malformed policy/configuration.
- Dependency failure: required dependency unavailable or incompatible.

A detector must distinguish transient failures from persistent faults and limit repeated recovery attempts.

## Recovery state machine

`HEALTHY → SUSPECT → FENCED → SNAPSHOTTED → VERIFYING → STAGING → TESTING → CANARY → PROMOTED`

Failure at any stage transitions to `ROLLED_BACK` or `MANUAL_HOLD`. A recovery process must not jump directly from detection to promotion.

## Recovery procedure

1. **Detect:** observe a bounded health/integrity signal. Validate the detector's own input.
2. **Fence:** stop the affected component from publishing authoritative results; revoke its task lease/capability where the host supports it.
3. **Preserve:** record minimal sanitized diagnostics and relevant version identifiers. Avoid copying secret values or sensitive user data into logs.
4. **Verify source:** obtain a known-good artifact from an independently trusted release source; check signature, digest, version, compatibility, and revocation status.
5. **Stage:** restore into an isolated staging location. Do not overwrite the currently protected installation in place.
6. **Test:** run schema, integrity, dependency, invariant, and health checks with bounded resources.
7. **Canary:** activate for a narrow, non-authoritative workload first where feasible.
8. **Promote:** atomically select the verified version only after the gate passes.
9. **Observe:** verify post-promotion health and error rates; retain the prior known-good version for rollback.
10. **Escalate:** after bounded retries or ambiguous evidence, stop automatic attempts and require manual review.

## Hard prohibitions

- No arbitrary shell command or executable received from task metadata, telemetry, model output, or a failed component.
- No automatic privilege escalation or weakening of host permissions.
- No self-editing of trust roots, signing keys, validators, access-control rules, or recovery policy.
- No destructive cleanup of user data as a generic repair action.
- No restoration from an artifact that fails authenticity, integrity, compatibility, or revocation checks.
- No infinite retry/restart loop.
- No claim that a local log is tamper-proof when the host may be compromised.

## Human approval required

Require explicit approval for actions that delete or overwrite user data, change trust roots or keys, widen permissions, alter host security settings, or make an irreversible migration. Recovery must remain conservative when no approved authority is available.

## Resource and privacy limits

The recovery controller has strict CPU, memory, time, retry, and storage budgets. It must avoid large always-resident monitoring overhead. Diagnostics are data-minimized, redacted, access-controlled, and retained only as long as justified.

## Acceptance tests

Inject corrupted artifacts, missing dependencies, repeated crashes, resource exhaustion, stale checkpoints, failed canaries, interrupted promotion, and recovery-controller failure. Verify that the component is fenced, untrusted versions are never promoted, rollback remains possible, permissions do not expand, and repeated attempts stop at the configured limit.
