# PACF Redundancy and Fault-Tolerance Architecture

**Status:** architecture specification; no replication, consensus, or failover runtime is implemented.

## 1. Objective

Redundancy should preserve service continuity and recoverable state when a component or failure domain becomes unavailable. It must not mean copying everything everywhere. Every redundant copy adds storage, bandwidth, coordination, attack surface, and consistency cost; the policy must justify those costs against a task's availability and recovery contract.

Redundancy complements, but does not replace, correctness proofs, integrity validation, backups, or the host OS isolation model.

## 2. Redundancy domains

### Compute redundancy

- **Active-active:** independent workers execute eligible tasks concurrently or serve separate partitions.
- **Warm standby:** a verified worker is ready to take over after fencing the failed worker.
- **Cold standby:** a component is instantiated or loaded only after failure; lower idle cost, slower recovery.
- Duplicate execution is allowed only when task semantics permit it. Side-effecting tasks must be idempotent or use an explicit transactional/deduplication contract.

### Data and state redundancy

- **Authoritative state:** has a defined owner and consistency contract. Replicas are not independently authoritative.
- **Replicas:** versioned copies with explicit freshness, ownership, invalidation, and access policy.
- **Checkpoints:** consistent snapshots that include the required task epoch, dependency versions, and schema version.
- **Recovery snapshots:** immutable, integrity-checked points used to restore a known-good state. They are not a substitute for live replication or a backup policy.

### Control-plane redundancy

Replicate policy versions, task epochs, topology metadata, and coordinator lease state using a host-supported durable store or consensus service where required. The system must prevent two coordinators from publishing for the same authoritative epoch.

Secrets and signing keys are not copied as ordinary state. Follow the separate secret-handling and key-management policy.

## 3. Redundancy profiles

A task owner selects a profile according to its required Recovery Point Objective (RPO), Recovery Time Objective (RTO), freshness, and resource budget.

| Profile | Strategy | Intended trade-off |
|---|---|---|
| R0 — Recompute | No retained replica; recompute from authoritative inputs | Lowest storage cost; only for cheap/reproducible work |
| R1 — Checkpoint | Periodic or event-triggered checkpoint plus replay | Lower storage than continuous replication; non-zero recovery point |
| R2 — Warm standby | One independently placed, versioned standby | Faster takeover with moderate idle/replication cost |
| R3 — Multi-replica | Multiple replicas across independent failure domains | Higher availability potential and higher consistency/resource cost |

These are policy tiers, not guarantees. A profile is only valid when the deployment can actually provide the stated failure-domain separation and RPO/RTO.

## 4. Placement and failure domains

Where infrastructure permits, replicas should not share the same host, process, power domain, storage device, or network path when that shared dependency is the fault being mitigated. On a single machine, multiple processes do not protect against host-wide power loss, kernel failure, or physical damage; report this limitation clearly.

Placement must account for data locality, transfer cost, jurisdiction/privacy constraints, resource contention, and access permissions. Replication never grants a replica broader data access than the authoritative owner permits.

## 5. Consistency and leadership

- Authoritative task epochs, ownership, coordinator leases, and commit decisions require a consistency model strong enough to prevent conflicting publication.
- Derived caches may use weaker/eventual consistency only with versioned invalidation and explicit freshness limits.
- A coordinator lease must be fenced with a monotonically increasing epoch or equivalent host-supported mechanism. A node with an expired epoch must not publish.
- Quorum/consensus is used only for control decisions that need it; it is not imposed on every compute result.
- Initial failure model is crash/omission faults. Byzantine fault tolerance is not claimed; malicious replicas require a separately designed and validated trust model.

## 6. Side effects and duplicate execution

The system must not assume that "run on another worker" is safe for all tasks. External side effects require one of:
- idempotency keys enforced by the receiver,
- transactional commit/deduplication,
- an authoritative single-writer lease,
- or an explicit task contract proving duplicate execution is harmless.

Exactly-once effects cannot be promised merely by retrying or replicating compute. If commit status is ambiguous, reconcile with the authoritative receiver before retrying.

## 7. Integrity and recovery

Every persisted replica/checkpoint carries task identity, epoch, schema version, dependency versions, creation metadata, and integrity evidence. Validate it before promotion or restore. Recovery integrates with [Self-Healing](../security/SELF_HEALING.md): fence, verify, stage, test, canary, promote, observe, and retain rollback.

## 8. Resource-aware degradation

When under pressure, PACF may reduce optional replication for low-criticality, recomputable work, but only if the task's declared availability and recovery contract still holds. It must not silently downgrade durability for authoritative state. If the contract cannot be maintained, stop accepting new work or report degraded availability.

Redundancy is demand-loaded and budgeted. Track storage amplification, network bytes, checkpoint CPU time, recovery time, failover rate, and PACF overhead. Keep idle replicas asleep where the RTO permits.

## 9. Validation criteria

- Kill active workers during execution and during commit.
- Simulate loss of a host/failure domain and stale replicas.
- Inject delayed, duplicated, reordered, and missing messages.
- Force coordinator split-brain attempts and stale-epoch publications.
- Interrupt checkpoint creation and recovery promotion.
- Test duplicate delivery of side-effecting tasks.
- Measure achieved RPO/RTO, correctness, storage/network amplification, energy, and foreground interference.

A profile is not considered validated until its failure assumptions and measured RPO/RTO are published for the tested deployment.
