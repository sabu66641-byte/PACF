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

## Phase 9 — Health telemetry and anomaly detection

- [ ] Define a privacy-minimized, versioned health-event schema.
- [ ] Implement deterministic invariant and integrity checks first.
- [ ] Prototype EWMA/CUSUM and rolling median/MAD for selected metrics.
- [ ] Define hysteresis, unknown-signal behavior, and response severity.
- [ ] Test false positives, workload drift, missing telemetry, and poisoned baselines.
- [ ] Measure detector CPU, memory, energy, and detection delay.

**Exit criteria:** supported fault/drift scenarios are detected with documented false-positive/false-negative behavior and bounded overhead; hard invariant failures trigger deterministic containment.

## Phase 10 — Redundancy and fault tolerance

- [ ] Define task-level RPO/RTO and redundancy-profile contracts.
- [ ] Implement versioned checkpoints and integrity validation for a limited task type.
- [ ] Simulate active worker, coordinator, and storage failures with logical nodes on one machine.
- [ ] Add epochs/leases and stale-writer fencing.
- [ ] Test duplicate delivery and side-effect idempotency/deduplication.
- [ ] Measure recovery time, recovery point, storage/transfer amplification, and foreground interference.

**Exit criteria:** a documented fault model is recovered within measured RPO/RTO without conflicting authoritative publication or violating task correctness. Single-machine simulation does not count as protection against host-wide failure.

## Phase 11 — Constrained reinforcement learning

- [ ] Define a finite, schema-validated set of reversible action templates.
- [ ] Implement an independent deterministic safety shield and baseline policy.
- [ ] Build offline replay/simulation datasets with provenance and privacy filtering.
- [ ] Compare a compact initial contextual policy against fixed heuristics.
- [ ] Run shadow evaluation before any canary action.
- [ ] Add out-of-distribution abstention, rollback, poisoning, and reward-hacking tests.
- [ ] Measure model inference overhead, fairness, correctness, and net utility.

**Exit criteria:** the learner demonstrates repeatable benefit on held-out workloads, never violates hard invariants, and falls back safely under uncertainty or model failure. It cannot control security policy, trust roots, or recovery authority.

## Phase 12 — Advanced defensive reference runtime and integration

- [x] Create a separate, optional Python reference package for bounded local defense policy and active-defense dispatch.
- [x] Add EWMA, CUSUM, and rolling median/MAD detector prototypes with cardinality limits.
- [x] Add causal event traceback, bounded hash-chain ledger, and technical-principal evidence summaries.
- [x] Add bounded local decoy leases and an allow-listed adapter for an existing local Tor SOCKS5 proxy.
- [x] Add a pure-Python Double-DQN prototype behind an independent deterministic action shield.
- [x] Add a numeric-telemetry-only GAN prototype and a capped classical quantum state-vector simulator.
- [x] Add 39 local unit tests, a demonstration, usage documentation, and a Python 3.11–3.13 CI workflow.
- [ ] Run the CI matrix on GitHub and review all resulting artifacts.
- [ ] Add host-backed identity, durable audit storage, signed model/artifact provenance, and deployment-level fault-injection tests before production use.
- [ ] Benchmark package size, import cost, peak/steady-state memory, CPU use, idle footprint, false positives, and learning quality against deterministic baselines.

**Exit criteria:** CI passes on all supported Python versions; the package remains optional and bounded; security review confirms all host permission checks remain authoritative; held-out evaluation validates any ML benefit; production claims are deferred until independent review and deployment testing.

**Current status:** reference implementation and local tests exist. The CI workflow is committed but has not yet been confirmed by a completed GitHub Actions run. This phase is not production-complete.

## Cross-phase requirements

- PACF overhead and idle footprint are first-class metrics.
- Correctness is never traded away silently for speed.
- A no-PACF deterministic baseline remains available.
- Physical heterogeneous hardware comes after a single-machine prototype is reliable.
- Platform adapters are added incrementally; no OS/GPU vendor is assumed universally available.
- Redundancy must account for correlated failure domains, not merely process count.
- Anomaly scores are not treated as proof of compromise or as authorization.
- RL training is optional/offline; runtime inference is bounded and demand-loaded.
- No phase is declared 100% from documentation alone.
