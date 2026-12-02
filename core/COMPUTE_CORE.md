# PACF Compute Core

**Role:** primary architecture  
**Status:** foundational specification; not a runtime implementation

## 1. Mission

The **Compute Core** is the primary part of PACF. Its purpose is to optimize computation as a complete system rather than merely make an individual processor execute faster.

It coordinates decisions about whether a computation is necessary, whether a prior result can be reused with a valid proof, which outputs are causally affected by a change, where data and computation should reside, how work should be distributed across heterogeneous resources, what precision is permitted, whether a result will still be fresh and useful when published, and how execution plans can improve safely.

The guiding question is not only **“How can this computation run faster?”** It is also **“Does this computation need to happen, and what is the least costly correct way to produce the required result?”**

## 2. Origin and design evolution

The initial design intuition came from the paper-cup load-sharing experiment: distributing a load across several supports can make a task more manageable than concentrating it on one point.

The first computational model explored a powerful central GPU coordinating several surrounding GPUs and CPUs. That model led to broader questions about how heterogeneous resources should share work, how data should be selected and transferred, and whether computation could instead happen close to data that is already resident.

The architecture has since generalized beyond a permanently central GPU:

1. **Load distribution:** share work across multiple compute resources instead of assuming one device must carry the entire load.
2. **Heterogeneous hierarchy:** coordinate CPUs, GPUs, and other supported accelerators according to their actual capabilities.
3. **Data-movement reduction:** avoid transferring data that is not needed by the consumer or computation.
4. **Data locality:** move computation toward resident data when doing so is cheaper and safe.
5. **Computation elimination:** prove when work can be omitted or a valid prior result reused.
6. **Adaptive execution:** continuously select among valid plans while preserving correctness, bounded resource use, and a deterministic fallback.

The paper-cup analogy motivates load distribution; it does not require equal partitioning. Work must be split according to task semantics, device capability, locality, transfer cost, and total system cost.

## 3. Architectural position

PACF has two named core areas with intentionally different roles:

- **Compute Core — primary:** owns computational decisions and optimization.
- **Security Core — foundational:** supplies trust, authorization, integrity, and boundary guarantees required for safe execution.

Security is mandatory and cannot be optimized away. It does not redefine PACF's primary mission as a security product. The Compute Core must use only host-authorized capabilities and must not alter trust policy, host privileges, or security roots.

~~~text
Applications and workloads
          |
          v
Security Core: bounded admission, identity and capability checks
          |
          v
+---------------------------------------------------------+
| PACF COMPUTE CORE                                       |
|                                                         |
| Computation Contract                                    |
|       |                                                 |
| CNF -> Causal Impact -> Plan Selection                  |
|       |                 |                               |
|       +-> Data Locality / Heterogeneous Compute Fabric  |
|       +-> Precision / Temporal Requirements             |
|       |                                                 |
| Execution -> Verification / Refinement -> Publication  |
|       |                                                 |
| Telemetry -> Bounded, validated plan improvement        |
+---------------------------------------------------------+
          |
          v
Security Core: adapter and result assurance
          |
          v
Host-authorized OS / runtime / device interfaces
~~~

This is a logical architecture. It does not imply that every task traverses every subsystem or that the diagram is already implemented.

## 4. Core design principles

### 4.1 Correctness is a hard constraint

A performance improvement is invalid if it changes the task's required semantics. Work may be omitted only when a valid proof or explicit task contract permits it. Approximation is never silently substituted for exact execution.

### 4.2 Optimize total cost, not one device metric

A plan must account for computation, data transfer, synchronization, memory pressure, energy where measurable, contention, recovery, and PACF's own overhead. A faster accelerator is not automatically the better choice.

### 4.3 Avoid unnecessary work before accelerating necessary work

CNF and causal invalidation should be considered before spending resources on recomputation. A cache hit or prediction alone is never proof that a result is valid.

### 4.4 Data movement is a cost, not an absolute prohibition

Prefer resident data and local computation when beneficial. Transfer, replication, or migration remains valid when required for correctness or when its total cost is lower.

### 4.5 Heterogeneity is explicit

Describe what each execution resource can do, what it costs, and where its data resides. Do not assume a particular GPU vendor, operating system, accelerator, or topology.

### 4.6 The optimization machinery must justify its own cost

Planning, telemetry, verification, replication, and learning consume resources. Their CPU/GPU time, memory, transfer, energy, initialization, and idle costs belong in the measurement model.

### 4.7 Keep a deterministic baseline

Every optional optimization needs a known baseline path, explicit fallback conditions, and a way to compare output correctness and net resource cost.

### 4.8 Improvement must be bounded and reversible

Adaptive plans and learned proposals are candidates, not authority. They must pass independent validation, remain inside declared contracts, and carry provenance and rollback information.

## 5. Main computational subsystems

| Subsystem | Responsibility | Existing specification |
|---|---|---|
| Computation Contract | Define task semantics, outputs, dependencies, precision, time, and resource constraints | [COMPUTATION_CONTRACT.md](COMPUTATION_CONTRACT.md) |
| Execution Model | Coordinate the decision, execution, verification, and adaptation lifecycle | [EXECUTION_MODEL.md](EXECUTION_MODEL.md) |
| Heterogeneous Compute Fabric | Distribute work across eligible resources and adapt logical topology | [HETEROGENEOUS_COMPUTE_FABRIC.md](HETEROGENEOUS_COMPUTE_FABRIC.md) |
| CNF | Prove whether work must run, can be reused, reduced, or omitted | [CNF.md](CNF.md) |
| Causal Data Fabric | Track dependencies, impact radius, and recomputation frontier | [CAUSAL_DATA_FABRIC.md](CAUSAL_DATA_FABRIC.md) |
| Stationary Data Architecture | Reduce avoidable data movement and compute near resident data | [STATIONARY_DATA_ARCHITECTURE.md](STATIONARY_DATA_ARCHITECTURE.md) |
| Essence / Precision | Select the minimum representation and precision allowed by the contract | [ESSENCE_PRECISION.md](ESSENCE_PRECISION.md) |
| CRP / TCF | Refine results and validate temporal usefulness and freshness | [CRP_TCF.md](CRP_TCF.md) |
| Precision Debt | Track accumulated approximation error and trigger refinement | [PRECISION_DEBT.md](PRECISION_DEBT.md) |
| Dynamic Hierarchy | Adapt coordination and aggregation roles without a permanent bottleneck | [DYNAMIC_HIERARCHY.md](DYNAMIC_HIERARCHY.md) |
| Redundancy | Preserve recoverability under explicit failure assumptions | [REDUNDANCY.md](REDUNDANCY.md) |
| Health / Anomaly | Detect workload drift and invariant violations with bounded overhead | [ANOMALY_DETECTION.md](ANOMALY_DETECTION.md) |
| Constrained Learning | Propose pre-approved reversible execution choices | [REINFORCEMENT_LEARNING.md](REINFORCEMENT_LEARNING.md) |
| Safe Self-Evolution | Validate and adopt bounded execution-plan improvements | [SELF_EVOLUTION.md](SELF_EVOLUTION.md) |

These documents describe conceptual or specified mechanisms. Their presence in the repository must not be interpreted as proof of implementation.

## 6. Relationship with Security Core

The Security Core is a mandatory foundation around the Compute Core. It protects the inputs, authority, adapters, execution results, artifacts, and audit trail used by computational optimization.

The Compute Core may select among already authorized resources and operations. It may not grant itself or a task new permissions, bypass host controls, modify trust roots, or treat a model score as authorization. Unknown identity, ownership, provenance, or permission state must fail closed or select an explicitly authorized baseline path.

See [Security Core](../security/SECURITY_CORE.md) and the [Boundary Model](../docs/BOUNDARY_MODEL.md).

## 7. Implementation sequence

1. Freeze the task/result contract and define a deterministic baseline.
2. Build a limited single-machine model with logical heterogeneous execution nodes.
3. Validate CNF and causal recomputation against a full-recompute oracle.
4. Measure locality and placement against transfer-and-compute alternatives.
5. Add contract-bounded precision and temporal refinement.
6. Add adaptation, redundancy, health monitoring, and constrained learning only behind independent validation and fallback.

Physical multi-device or multi-host deployment follows a reliable single-machine prototype; the architecture does not claim distributed hardware support merely because logical nodes can be modeled.

## 8. Maturity and evidence

- **Concept:** a research direction or design idea.
- **Specified:** behavior, constraints, and validation criteria are documented.
- **Prototyped:** code exists for a limited scope.
- **Validated:** reproducible tests demonstrate the stated behavior for that scope.
- **Production-integrated:** host/platform integrations and operational validation are complete for the stated environment.

At this stage, the new Compute Core foundation and existing computational subsystem documents are specifications, not an implemented adaptive runtime. A document, diagram, or passing documentation check does not satisfy a runtime roadmap exit criterion.
