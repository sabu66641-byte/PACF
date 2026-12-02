# PACF Threat Model

**Status:** initial threat model; requires review as the architecture and implementation evolve.

## Assets to protect

- Task inputs, outputs, and authoritative application state.
- Data ownership, access permissions, and dependency/version metadata.
- Execution plans, policy configuration, and module provenance.
- Cached results, checkpoints, and recovery artifacts.
- Signing/trust metadata and release integrity.
- User privacy, telemetry, and diagnostic records.
- Host stability, resource availability, and PACF's own integrity.

## Trust assumptions

The host OS/runtime remains the authority for process isolation, memory protection, user permissions, driver access, and device access. PACF cannot assume that a task, cache record, optional module, remote node, or telemetry event is trustworthy merely because it arrived through a PACF interface.

## Threat actors and failure sources

- Malicious or compromised task producer.
- Malformed or stale task/dependency metadata.
- Compromised optional module or host adapter.
- Corrupted cache, checkpoint, or persisted execution plan.
- Compromised build/release dependency or signing credential.
- Faulty or compromised remote execution node.
- Resource-exhaustion inputs and accidental software defects.
- Unauthorized access to logs, traces, or private data.

## Main threat scenarios

| Scenario | Required defensive behavior |
|---|---|
| Stale or forged dependency state causes an invalid cache reuse | Verify versions/provenance; invalidate conservatively; baseline recompute |
| Task metadata attempts to grant itself capabilities | Ignore self-asserted authority; enforce host-issued scoped capabilities |
| Candidate plan weakens correctness or access policy | Independent policy gate rejects it; validator is not self-modifiable |
| Corrupted checkpoint is restored | Verify signature/hash, schema, version, and state invariants before restore |
| Malicious module consumes unbounded resources | Host-enforced quotas, timeouts, cancellation, and isolation |
| Coordinator split-brain publishes conflicting results | Epoch/lease fencing; one authoritative publisher; halt on ambiguity |
| Telemetry leaks inputs or credentials | Data minimization, redaction, access control, bounded retention |
| Recovery uses an attacker-supplied binary | Restore only a verified artifact from an independently trusted release source |

## Required controls

- Least privilege and deny-by-default capability checks.
- Strict schema validation and resource bounds at every input boundary.
- Authenticated provenance for modules, plans, checkpoints, and releases.
- Version-aware cache invalidation and conservative fallback.
- Independent validation for self-evolution and self-healing.
- Bounded resource use and explicit cancellation.
- Audit records that exclude secret values.
- Tested rollback and incident-response procedures.

## Residual risks

A compromised host OS, stolen trusted signing key, flawed cryptographic implementation, supply-chain compromise, or malicious trusted release can defeat application-level assumptions. PACF must state these limits rather than claim complete security.

## Review triggers

Update this model when new adapters, remote execution, persistence, plugin loading, self-healing, self-evolution, or privilege-bearing features are introduced.
