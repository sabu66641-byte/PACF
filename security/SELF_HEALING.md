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
- Replication failure: lag, stale replica, divergent version, missing quorum/lease, or checkpoint corruption.

A detector must distinguish transient failures from persistent faults and limit repeated recovery attempts. An anomaly score alone does not prove an attack or authorize destructive action.

## Recovery state machine

`HEALTHY → SUSPECT → FENCED → SNAPSHOTTED → VERIFYING → STAGING → TESTING → CANARY → PROMOTED`

Failure at any stage transitions to `ROLLED_BACK` or `MANUAL_HOLD`. A recovery process must not jump directly from detection to promotion.

## Recovery procedure

1. **Detect:** consume a versioned health event or deterministic invariant failure. Validate detector identity, event sequence, and evidence provenance.
2. **Fence:** stop the affected component from publishing authoritative results; revoke its task lease/capability where the host supports it.
3. **Select recovery source:** choose a replica/checkpoint only if its task epoch, dependency versions, schema, freshness, integrity, and provenance all pass validation. A replica is not trusted solely because it is available.
4. **Preserve:** record minimal sanitized diagnostics and relevant version identifiers. Avoid copying secret values or sensitive user data into logs.
5. **Verify source:** obtain a known-good artifact from an independently trusted release source; check signature, digest, version, compatibility, and revocation status.
6. **Stage:** restore into an isolated staging location. Do not overwrite the currently protected installation in place.
7. **Test:** run schema, integrity, dependency, invariant, and health checks with bounded resources.
8. **Canary:** activate for a narrow, non-authoritative workload first where feasible.
9. **Promote:** atomically select the verified version only after the gate passes and the previous writer is fenced.
10. **Observe:** verify post-promotion health and error rates; retain the prior known-good version for rollback.
11. **Escalate:** after bounded retries or ambiguous evidence, stop automatic attempts and require manual review.

## Redundancy integration

The redundancy manager supplies candidate replicas/checkpoints and reports their epochs, lag, provenance, and failure-domain relationship. The recovery controller independently verifies the candidate before restore. If all copies share the failed domain, diverge, or are untrusted, PACF must stop and report that recovery is unavailable rather than promote a questionable copy.

## Hard prohibitions

- No arbitrary shell command or executable received from task metadata, telemetry, model output, or a failed component.
- No automatic privilege escalation or weakening of host permissions.
- No self-editing of trust roots, signing keys, validators, access-control rules, or recovery policy.
- No destructive cleanup of user data as a generic repair action.
- No restoration from an artifact that fails authenticity, integrity, compatibility, freshness, or revocation checks.
- No infinite retry/restart loop.
- No claim that a local log is tamper-proof when the host may be compromised.

## Human approval required

Require explicit approval for actions that delete or overwrite user data, change trust roots or keys, widen permissions, alter host security settings, or make an irreversible migration. Recovery must remain conservative when no approved authority is available.

## Resource and privacy limits

The recovery controller has strict CPU, memory, time, retry, and storage budgets. It must avoid large always-resident monitoring overhead. Diagnostics are data-minimized, redacted, access-controlled, and retained only as long as justified.

## Acceptance tests

Inject corrupted artifacts, missing dependencies, repeated crashes, resource exhaustion, stale checkpoints, replica lag/divergence, correlated failure-domain loss, failed canaries, interrupted promotion, stale coordinator publication, and recovery-controller failure. Verify that the component is fenced, untrusted versions are never promoted, rollback remains possible, permissions do not expand, and repeated attempts stop at the configured limit.
