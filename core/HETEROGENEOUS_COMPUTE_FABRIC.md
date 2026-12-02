# PACF Heterogeneous Compute Fabric

**Status:** foundational specification; placement and distributed execution are not implemented

## 1. Purpose

The Heterogeneous Compute Fabric distributes eligible work across different kinds of computing resources while considering each resource's capabilities, current load, data locality, transfer cost, and task semantics.

It develops the original load-sharing idea into a platform-neutral model. The purpose is not to maximize the number of devices or divide every task equally. It is to make the combined system produce the required result at lower total cost without weakening correctness.

## 2. From load sharing to adaptive topology

The first design explored a powerful central GPU coordinating several surrounding GPUs and CPUs. That structure is useful as an initial mental model, but it must not become a permanent architectural constraint.

PACF generalizes the structure into logical roles:

- **Coordinator:** builds or updates a bounded execution plan and tracks the current plan epoch.
- **Compute worker:** executes a task partition or stage under a declared capability and resource budget.
- **Resident-data worker:** executes near the data it owns or is authorized to access.
- **Aggregator:** combines partial outputs only when the task defines valid aggregation semantics.
- **Standby or replica:** participates only when the task's recovery/availability contract requires it.

These are roles, not fixed hardware identities. A CPU, GPU, accelerator, or logical worker may take different roles for different tasks. Dynamic Hierarchy / Floating Core may later move coordination responsibilities when measurements justify doing so.

## 3. Resource capability description

A resource descriptor should expose only validated, bounded scheduling information:

- resource kind and supported operation classes;
- supported data types, precision modes, and required features;
- available compute capacity and queue/load estimates;
- memory capacity and current working-set pressure;
- data residency and locality domain;
- transfer paths, bandwidth estimates, and synchronization costs;
- measurable energy or thermal constraints where the host exposes them;
- availability, health, and version/epoch metadata.

A descriptor is not an authority grant. Device access, memory handles, and cross-process references remain under host OS/runtime control and the Security Core boundary.

Unknown or stale resource information must not be treated as proof that a device is safe, available, or compatible.

## 4. Placement and partitioning

A placement plan must satisfy the task contract before it is scored.

The planner may consider capability fit, data locality, safe partitionability, transfer and synchronization cost, contention and fairness, memory pressure, deadline/freshness, and recovery cost.

Partition only when the contract defines how partial results can be combined and how ordering, precision, and side effects are preserved. Equal-sized partitions are not assumed optimal.

## 5. Total-cost model

Candidate plans can be compared with a workload-specific estimate such as:

~~~text
C_total = C_compute + C_transfer + C_sync + C_memory
          + C_contention + C_energy + C_recovery + C_PACF
~~~

The terms must be measured or estimated using declared units and confidence. Do not compare unlike quantities without a documented normalization model. Hard constraints—correctness, authorization, maximum memory, deadline, freshness, and error bounds—are applied before cost ranking and cannot be traded away by weights.

A more powerful GPU can lose to a smaller local processor when data movement and coordination dominate. Conversely, transfer to an accelerator can be preferable when the compute savings exceed total movement and synchronization cost.

## 6. Data locality and movement

The fabric coordinates with [Stationary Data Architecture](STATIONARY_DATA_ARCHITECTURE.md):

- keep data resident when local execution is cheaper and valid;
- move only the required input/output ranges when that reduces total cost;
- fuse compatible operations near data to avoid unnecessary intermediate materialization;
- account for replication, coherence, eviction, and reload;
- treat stale or unauthorized replicas as unavailable.

The design objective is **minimum necessary movement**, not literal zero movement. Data is never moved to bypass ownership or host permission boundaries.

## 7. Topology adaptation

A static hierarchy can create a bottleneck or concentrate failure. A future adaptive topology may select a coordinator based on workload, locality, and measured cost; change worker grouping when queue pressure or data location changes; use coordination epochs/leases to fence stale coordinators; avoid topology churn when its cost exceeds the expected benefit; and retain a deterministic single-node or baseline execution route.

A topology change may redistribute work but may not widen any task's capabilities or authority.

## 8. Initial implementation boundary

Begin with one physical machine and multiple simulated logical nodes. This allows partitioning, scheduling, transfer-cost models, coordinator changes, and failure cases to be tested without claiming multi-device or multi-host deployment.

Add real heterogeneous adapters only after baseline semantics, the measurement harness, and the single-machine model are reproducible. Physical device availability, ABI behavior, memory mapping, and isolation each require their own host-specific validation.

## 9. Validation criteria

Use representative workloads and compare against a single-resource baseline. Tests must cover capability mismatch and unsupported precision; uneven device capacities and skewed partitions; data-local versus transfer-and-compute decisions; transfer and synchronization dominating compute savings; concurrent load, starvation, and foreground interference; memory pressure, cancellation, and unavailable workers; stale coordinator epochs and duplicate partial results; aggregation correctness and deterministic ordering; resource descriptor staleness and adapter failure; and PACF planning and idle overhead.

Report net end-to-end benefit, not peak accelerator throughput alone. No gain is assumed until the same workload and correctness contract demonstrate it.
