# PACF Threat Model

**Status:** initial threat model; requires review as the architecture and implementation evolve.

## Assets to protect

- Task inputs, outputs, and authoritative application state.
- Data ownership, access permissions, and dependency/version metadata.
- Execution plans, policy configuration, and module provenance.
- Cached results, checkpoints, replicas, and recovery artifacts.
- Signing/trust metadata and release integrity.
- User privacy, telemetry, diagnostic records, and training datasets.
- Host stability, resource availability, and PACF's own integrity.

## Trust assumptions

The host OS/runtime remains the authority for process isolation, memory protection, user permissions, driver access, and device access. PACF cannot assume that a task, cache record, optional module, remote node, replica, telemetry event, or learned model is trustworthy merely because it arrived through a PACF interface.

## Threat actors and failure sources

- Malicious or compromised task producer.
- Malformed or stale task/dependency metadata.
- Compromised optional module or host adapter.
- Corrupted cache, replica, checkpoint, or persisted execution plan.
- Compromised build/release dependency or signing credential.
- Faulty, partitioned, or compromised remote execution node.
- Poisoned telemetry or training data and manipulated reward signals.
- Resource-exhaustion inputs and accidental software defects.
- Unauthorized access to logs, traces, or private data.

## Boundary-specific threats

- **Confused deputy:** an application tricks PACF into using a host capability the caller does not hold.
- **Identity spoofing:** an envelope supplies `authenticated=true`, `is_admin=true`, or another self-asserted privilege marker.
- **Parser differential/smuggling:** two adapters interpret duplicate fields, control characters, length encodings, or version fields differently.
- **Resource/ABI boundary failure:** integer overflow, maximum-plus-one size, stale handle, invalid pointer, alignment error, or incompatible ABI crosses into native code.
- **Call-order violation:** a command or state transition is delivered before its required validation/authorization stage.
- **Adapter substitution:** untrusted metadata selects a different adapter, runtime, driver, or resource owner.
- **Response forgery:** a compromised adapter returns a stale, malformed, or unauthenticated result that is then published as authoritative.
- **CI or dependency compromise:** a malicious action, package, build dependency, or unsigned artifact enters the release path.

## Main threat scenarios

| Scenario | Required defensive behavior |
|---|---|
| Stale or forged dependency state causes an invalid cache reuse | Verify versions/provenance; invalidate conservatively; baseline recompute |
| Task metadata attempts to grant itself capabilities | Ignore self-asserted authority; enforce host-issued scoped capabilities |
| Candidate plan weakens correctness or access policy | Independent policy gate rejects it; validator is not self-modifiable |
| Corrupted checkpoint or replica is restored | Verify integrity, epoch, schema, version, freshness, and invariants before restore |
| Malicious module consumes unbounded resources | Host-enforced quotas, timeouts, cancellation, and isolation |
| Coordinator split-brain publishes conflicting results | Epoch/lease fencing; one authoritative publisher; halt on ambiguity |
| Telemetry leaks inputs or credentials | Data minimization, redaction, access control, bounded retention |
| Recovery uses an attacker-supplied binary | Restore only a verified artifact from an independently trusted release source |
| Correlated failures destroy all replicas | Declare the failure-domain limit; do not claim recovery from nonexistent copies |
| Poisoned telemetry biases anomaly baselines or RL | Exclude incident/untrusted data, preserve a deterministic baseline, require offline evaluation |
| RL reward hacking favors throughput while violating task contracts | Enforce hard constraints outside reward; reject action before execution |
| Stale or compromised RL model proposes an unsafe action | Verify model provenance and pass every action through the independent shield |
| Application asserts its own administrator/authenticated flag | Ignore it; obtain caller identity and capabilities from the host adapter |
| Oversized, NUL-containing, or reordered envelope reaches an adapter | Reject during bounded parsing before any side effect |
| Host pointer or unvalidated device handle comes from an app payload | Reject opaque reference; resolve only through its owning host adapter |
| Adapter returns a stale or malformed result | Fence the adapter result and reject publication |
| Compromised dependency or build tool enters an artifact | Block on SAST/CVE audit, create SBOM, reproducibly rebuild, and verify signature provenance |

## PACF Guard reference-package risks

- The local active-defense adapter is only as trustworthy as the host adapter supplied by the integrator; it must never be wired to arbitrary remote commands.
- Statistical anomaly scores can false-positive and must not be treated as proof of compromise.
- The in-memory hash-chain ledger can be rewritten by a sufficiently privileged host attacker; external signed/WORM anchoring is needed for stronger assurance.
- Technical-principal attribution can be invalidated by stolen credentials, shared workloads, or host compromise and must not be treated as personal attribution.
- The tarpit prototype allocates only bounded local in-memory leases; a network-facing decoy requires a separately isolated, reviewed service.
- The Tor adapter trusts a configured local Tor service and exact-host allow-list; it does not guarantee anonymity against endpoint, browser, DNS, traffic-correlation, or host compromise risks.
- DQN/GAN models can be poisoned, overfit, or behave unpredictably outside their evaluation distribution; neither may control trust roots, permissions, or authoritative recovery.
- The qubit/entanglement module is a classical simulator and has no quantum-security value.

## Required controls

- Least privilege and deny-by-default capability checks.
- Strict schema validation and resource bounds at every input boundary.
- Authenticated provenance for modules, plans, checkpoints, replicas, models, and releases.
- Version-aware cache invalidation and conservative fallback.
- Independent validation for self-evolution and self-healing.
- Bounded resource use and explicit cancellation.
- Statistical detector calibration and poisoning-resistant baseline updates.
- Replayable training/evaluation splits and model versioning.
- Audit records that exclude secret values.
- Tested rollback and incident-response procedures.
- Mandatory negative security regression tests and coverage-guided fuzzing for every ingress/parser boundary.
- SAST, dependency CVE scans, SBOM generation, reproducible artifacts, signature verification, and native sanitizer jobs where applicable.

## Residual risks

A compromised host OS, stolen trusted signing key, flawed cryptographic implementation, correlated infrastructure outage, supply-chain compromise, or malicious trusted release can defeat application-level assumptions. PACF must state these limits rather than claim complete security.

## Review triggers

Update this model when new adapters, remote execution, persistence, replication, machine learning, plugin loading, self-healing, self-evolution, privilege-bearing features, or new trust boundaries are introduced.
