# Stationary Data Architecture

**Status:** specification draft; not implemented.

## Purpose

Reduce avoidable data movement by placing computation near resident data when that is cheaper and safe. The objective is not literal zero movement: replication or transfer can be optimal when it reduces total cost or is required for consistency.

## Components

### Resident Compute Cell

A bounded execution capability associated with a data owner, memory region, or locality domain. A cell receives only explicitly granted task capabilities; residency does not grant authority over neighboring data.

### Predictive Placement

Estimate likely future access and prepare data placement only when expected savings exceed transfer, replication, coherence, memory-pressure, and invalidation costs. Predictions never override access permissions or freshness requirements.

### Boundary Fusion

Combine compatible operations near the data boundary to reduce intermediate materialization and synchronization. Fusion must preserve observable task semantics and error contracts.

### Movement Budget

Track bytes read/written/transferred, copy count, transfer latency, synchronization, remote accesses, replication cost, and eviction/reload cost.

## Placement objective

Compare total expected cost:

`C_total = C_compute + C_transfer + C_sync + C_memory + C_energy + C_contention + C_recovery + C_PACF`

A faster accelerator is not automatically the best location. If the data is large, sensitive, or expensive to move, local execution may win; if a local resource is saturated, transfer may be preferable.

## Security constraints

- Data owner and host permissions remain authoritative.
- A compute cell receives least-privilege, scoped access.
- Cross-process and cross-device boundaries must not be bypassed.
- Sensitive data must not be copied into telemetry or diagnostic snapshots.
- Replicas require versioning, access control, invalidation, and secure disposal policies.
- Placement changes cannot expand a task's privileges.

## Failure behavior

On uncertain ownership, stale replica state, denied capability, or failed coherence checks, stop the optimized path and return to an authorized host execution path. Do not silently read an older replica.

## Validation criteria

Measure net benefit after accounting for data transfer, synchronization, memory pressure, energy, cache-coherence cost, and PACF overhead. Demonstrate correctness against a baseline for the supported workload.
