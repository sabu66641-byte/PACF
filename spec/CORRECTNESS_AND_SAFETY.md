# Correctness and Safety Invariants

**Status:** initial requirements; implementation and formalization remain future work.

These invariants constrain every PACF optimization.

## 1. Correctness before optimization

- No computation is skipped solely because a heuristic predicts that its output will not change.
- Reuse requires validated identity, dependency versions, and validity conditions.
- Approximation requires a declared metric, error bound, and task-level permission.
- If correctness cannot be established, use exact recomputation or the host baseline.
- A result that arrives after its validity window must not be published as current.

## 2. State authority

- Provisional output must be explicitly marked.
- Provisional output must not silently mutate authoritative state.
- Collision, financial, security, and other correctness-critical operations must not use approximate execution unless a separately reviewed contract proves it safe.
- Reconciliation must respect task semantics; adding a numeric delta is not generally valid for nonlinear or stateful tasks.

## 3. Isolation and permissions

- PACF must not bypass OS process, memory, device, or user permission boundaries.
- Host runtime remains responsible for its security model and device access.
- Tasks must not gain capabilities merely by being scheduled on another execution node.
- Untrusted metadata is data, never trusted executable instructions.

## 4. Resource safety

- Every asynchronous task has a resource budget and cancellation policy.
- Background refinement must yield or stop when it threatens foreground deadlines or host stability.
- PACF's monitoring and decision overhead must be measured.
- Idle mode should avoid unnecessary polling, allocations, and background computation.
- Memory growth and graph expansion must be bounded.

## 5. Self-evolution constraints

- Candidate plans are generated within explicit limits.
- Candidate plans are tested separately from the authoritative execution path.
- Adoption requires correctness and performance evidence.
- Every adopted plan has versioned provenance and a rollback path.
- No unrestricted self-modifying code is part of this design.

## 6. Required evidence

For each optimization, record:
- workload and reference implementation,
- input/dependency versions,
- output comparison and error metrics,
- latency distribution (at least p50 and p95; p99 when meaningful),
- CPU/GPU time and utilization,
- bytes moved and synchronization cost,
- peak and steady-state RAM/VRAM,
- energy when measurable,
- PACF active overhead and idle footprint,
- fallback behavior and failure tests.
