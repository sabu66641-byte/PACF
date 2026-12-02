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
- [x] Add the original 39 local unit tests, a demonstration, usage documentation, and a Python 3.11–3.13 CI workflow.
- [ ] Add host-backed identity, durable audit storage, signed model/artifact provenance, and deployment-level fault-injection tests before production use.
- [ ] Benchmark package size, import cost, peak/steady-state memory, CPU use, idle footprint, false positives, and learning quality against deterministic baselines.

**Exit criteria:** the package remains optional and bounded; host permissions remain authoritative; held-out evaluation validates any ML benefit; production claims are deferred until independent review and deployment testing.

**Current status:** reference implementation exists. The original Python 3.11–3.13 unit-test matrix passed before this security-assurance update. The expanded negative/regression, SAST, fuzzing, supply-chain, reproducibility, and signing workflows are tracked in Phase 13.

## Phase 13 — Boundary security assurance and adversarial verification

- [x] Add 15 dedicated negative security regression tests for privilege denial, strict allow-listed action IDs, exact payload boundaries, maximum-plus-one, NUL/control characters, foreign pointer-like objects, invalid policy types, malformed URLs, invalid command order, and audit metadata.
- [x] Run the regression suite in CI on Python 3.11, 3.12, and 3.13 with development diagnostics, debug allocator, and faulthandler.
- [x] Add coverage-guided Atheris/libFuzzer targets and seed corpora for defense envelopes, URL policy parsing, and audit/attribution metadata.
- [x] Schedule nightly fuzzing with bounded time, input length, per-input timeout, process memory, and crash-artifact retention.
- [x] Add CodeQL security-extended and Bandit SAST jobs.
- [x] Add strict dependency vulnerability auditing and CycloneDX SBOM generation.
- [x] Add pinned build backend, fixed source epoch, byte-for-byte double-build check, checksums, and Sigstore keyless signing for trusted main/tag builds.
- [x] Add an ASan/UBSan and separate TSan workflow that explicitly reports pending until native C/C++ sources and CMake test targets exist.
- [ ] Validate every new assurance workflow on GitHub Actions and review reports/artifacts.
- [ ] Add native fuzz targets and run sanitizer suites once C/C++ host adapters are introduced.
- [ ] Add independent-builder reproducibility and signature verification in the release consumer path.
- [ ] Add host integration tests proving actual OS process identity, capability enforcement, driver/device access, ABI and pointer ownership boundaries.
- [ ] Maintain reviewed threat-model coverage for each supported OS/runtime/device adapter.

**Exit criteria:** all applicable blocking CI jobs pass; nightly fuzzing runs with preserved crash artifacts; dependency audit/SBOM and signed build provenance are verified; native sanitizer coverage is required when native sources exist; host permission boundaries are exercised in integration tests. A missing native project is marked pending, never reported as sanitizer success.

**Current status:** the test cases, CI workflows, and specifications are committed on the security branch. GitHub Actions validation is pending. The native sanitizer job is deliberately pending until a native runtime exists.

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
