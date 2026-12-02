# Dynamic Hierarchy / Floating Core

**Status:** specification draft; not implemented.

## Purpose

Allow coordination and aggregation roles to move as workload conditions change, instead of fixing one GPU, CPU, or process as the permanent central node.

## Concepts

- **Execution Node:** a logical participant with declared capabilities and resource limits.
- **Coordinator Lease:** a time-bounded authority to coordinate one task epoch.
- **Hierarchy Epoch:** a version that identifies the active topology and prevents stale coordinators from publishing.
- **Floating Core:** the current coordination role, which may migrate when measured total cost supports it.
- **Topology Plan:** a bounded, inspectable description of participants, ownership, and communication paths.

## Migration protocol

1. Observe a sustained bottleneck or failure signal.
2. Generate a candidate topology using current capability and cost information.
3. Validate data ownership, task contracts, permissions, and migration cost.
4. Establish a new epoch and coordinator lease.
5. Transfer only required state using authenticated, versioned channels.
6. Verify the new coordinator before allowing publication.
7. Retire the old lease; reject messages from expired epochs.
8. Roll back to the prior safe topology if validation fails.

## Safety constraints

- At most one valid coordinator may publish authoritative results for a task epoch.
- A role change never grants new data or device permissions.
- Avoid split-brain through lease expiry, epoch checks, and host-supported synchronization.
- Topology churn must be rate-limited.
- If coordinator state is ambiguous, stop publication and recover through the host-authorized baseline path.

## Validation criteria

Begin with multiple logical nodes simulated on one machine. Test node loss, delayed messages, stale epochs, concurrent migration requests, coordinator restart, and topology churn. Measure whether the benefit exceeds migration and coordination costs.
