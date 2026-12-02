# PACF Roadmap

**Status:** proposed sequence. A phase is complete only when its exit criteria are demonstrated by reproducible tests.

## Phase 0 — Common execution foundation

- [ ] Define platform-neutral task, input, output, and result contracts.
- [ ] Define deterministic identity/version semantics.
- [ ] Define capability discovery and host-runtime adapter boundaries.
- [ ] Establish a baseline executor with no PACF optimizations.
- [ ] Establish correctness, performance, memory, and idle-overhead benchmarks.

**Exit criteria:** identical task workloads can run through the baseline interface and produce reproducible reference outputs.

## Phase 1 — CNF: necessity and reuse

- [ ] Implement explicit dependency/version validation.
- [ ] Implement safe result reuse.
- [ ] Define Computation Elimination Proof records.
- [ ] Add invalidation and adversarial tests.

**Exit criteria:** every skipped computation has an auditable proof and matches the reference output for the supported task class.

## Phase 2 — Causal Data Fabric

- [ ] Define dependency graph representation.
- [ ] Implement Impact Radius for a limited task type.
- [ ] Prototype compact causal change descriptions.
- [ ] Verify that affected outputs are never omitted.

**Exit criteria:** selective recomputation is correct and cheaper than baseline for at least one documented workload.

## Phase 3 — Stationary Data Architecture

- [ ] Measure data movement and locality costs.
- [ ] Prototype resident data and local execution.
- [ ] Add movement budget telemetry.
- [ ] Compare local execution with transfer-and-compute alternatives.

**Exit criteria:** demonstrated net benefit after transfer, synchronization, memory, and coordination costs.

## Phase 4 — Essence Gate and precision contracts

- [ ] Define exact and approximate task classes.
- [ ] Define error metrics and budgets.
- [ ] Prototype multi-resolution output for a safe task class.
- [ ] Add exact fallback and error-propagation checks.

**Exit criteria:** output remains within declared contract and net resource savings are measured.

## Phase 5 — CRP and TCF

- [ ] Define provisional and verified result states.
- [ ] Add freshness and deadline semantics.
- [ ] Prototype asynchronous verification under a strict budget.
- [ ] Test stale-result rejection and reconciliation.
- [ ] Measure interference with foreground work.

**Exit criteria:** useful provisional results are produced without violating task contracts or exceeding resource budgets.

## Phase 6 — Precision Debt Management

- [ ] Track approximation residuals and dependency propagation.
- [ ] Define refinement thresholds.
- [ ] Test accumulated error against exact reference execution.
- [ ] Recompute when error cannot be bounded.

**Exit criteria:** error remains within declared bounds across supported task sequences.

## Phase 7 — Dynamic Hierarchy

- [ ] Simulate multiple logical execution nodes on one machine.
- [ ] Model compute, transfer, synchronization, and failure costs.
- [ ] Prototype dynamic coordinator selection.
- [ ] Test topology churn and fallback.

**Exit criteria:** adaptive placement produces repeatable net benefit without unstable reconfiguration.

## Phase 8 — Safe self-evolution

- [ ] Generate bounded candidate execution plans.
- [ ] Replay representative workloads in an isolated validation path.
- [ ] Compare correctness, latency, memory, energy, and overhead.
- [ ] Adopt only validated plans and retain rollback metadata.

**Exit criteria:** automated plan changes are inspectable, reproducible, bounded, and reversible.

## Cross-phase requirements

- PACF overhead and idle footprint are first-class metrics.
- Correctness is never traded away silently for speed.
- A no-PACF baseline remains available.
- Physical heterogeneous hardware comes after a single-machine prototype is reliable.
- Platform adapters are added incrementally; no OS/GPU vendor is assumed universally available.
- No phase is declared 100% from documentation alone.
