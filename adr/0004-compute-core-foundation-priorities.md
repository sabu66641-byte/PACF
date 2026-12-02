# ADR 0004: Compute Core foundation and priority order

- **Status:** Accepted implementation direction; first single-process reference foundations implemented
- **Date:** 2026-12-03

## Context

PACF's primary objective is to eliminate unnecessary computation and data movement while preserving task semantics, result integrity, freshness, and resource bounds. The initial Compute Core exposed several foundational gaps: placement did not enforce active concurrency, candidate ranking omitted queue and memory-pressure costs, the causal graph did not expose a recompute order, and baseline execution had no cancellation contract.

## Decision

1. Rank CNF correctness, total-cost/resource accounting, causal impact, locality, and execution control ahead of learned optimization or hardware-specific tuning.
2. Treat correctness, freshness, ownership, and resource ceilings as hard constraints. An unknown dependency or data location must not be treated as free or unchanged.
3. Compare elapsed cost using compute, transfer, synchronization, contention, queue wait, memory pressure, and planning overhead. Keep energy separate and apply it only as an explicit measured constraint/objective.
4. Cap placement concurrency to the minimum of the contract limit and current resource capacity; do not interpret a maximum as a minimum resource requirement.
5. Bind local CNF metadata checks to an output-byte digest, while explicitly retaining the requirement for a trusted persistent store, independent checker, and authenticated provenance before production reuse.
6. Model resident data by exact input version and explicit transfer-link cost. Do not claim data transfer, cache management, or hardware residency merely from a static estimate.
7. Use cooperative cancellation and monotonic deadlines at safe checkpoints. Do not claim arbitrary Python code can be forcibly interrupted.
8. Keep all new functionality deterministic and standard-library-only so AIC can later learn over stable, testable planner contracts without gaining authority over correctness or trust.

## Consequences

- The core can make better first-order decisions without pretending to have a distributed runtime.
- Conservative fallbacks may recompute more than strictly necessary when state is uncertain; this is preferred to incorrect result reuse.
- Measurements are still required to demonstrate real workload savings and to calibrate estimates.
- Persistent event history, trusted result storage, native cancellation, live data placement, and physical backends remain future work.
