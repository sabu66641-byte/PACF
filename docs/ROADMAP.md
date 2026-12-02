# PACF Roadmap

A phase is complete only when its exit criteria are demonstrated by reproducible tests and measurements. Architecture documents are not implementation evidence.

## Three Core ownership

- **Compute Core (primary):** Phases 0–8 own computation contracts, necessity, causal impact, locality, precision, temporal execution, and heterogeneous planning.
- **Security Core (supporting trust foundation):** Phases 12–13 and controls across every phase own host-backed authority, integrity, provenance, assurance, and authorization of sensitive side effects.
- **Adaptive Intelligence Core (AIC):** Phases 9–11 own health-informed adaptation, recovery coordination, and constrained reinforcement-learning integration. AIC proposes; it does not independently authorize or execute privileged actions.

## Phase 0 — Compute foundation and baseline

- [x] Define a versioned, platform-neutral Computation Contract (initial Python reference contract).
- [x] Define input/dependency identity, output schema, correctness class, and basic resource-budget semantics.
- [x] Implement a deterministic exact baseline execution entry point.
- [x] Model eligible logical resources and select a single-resource plan under hard limits.
- [ ] Define the full total-cost measurement harness, including transfer, synchronization, memory, contention, energy, and PACF overhead.
- [ ] Define enforceable cancellation/deadline semantics and production host/runtime adapter contracts.
- [ ] Establish reproducible correctness, performance, memory, startup, and idle-overhead benchmarks.

**Current status:** initial executable foundation exists in core/src/pacf_core. It is a single-process reference implementation, not a distributed runtime. Phase 0 is not complete.

## Phase 1 — CNF: necessity and reuse

- [x] Implement exact task/input/contract-version matching for a prior result.
- [x] Define a Computation Elimination Proof record and a deterministic metadata checker.
- [x] Add tests for changed inputs, unknown dependencies, expired results, and tampered proof metadata.
- [ ] Bind proof issuance to a trusted result store and independently trusted checker.
- [ ] Add persistent invalidation, provenance, and adversarial full-recompute-oracle tests.

**Current status:** conservative local reference logic exists. The proof record is not cryptographically signed or a formal proof; production-grade provenance and durable invalidation remain open.

## Phase 2 — Causal Data Fabric

- [x] Implement a bounded prerequisite-to-dependent DAG representation.
- [x] Implement transitive impact-radius calculation and cycle rejection.
- [x] Force conservative full-recompute fallback for unknown dependency history.
- [ ] Add versioned change events, Causal Compression, and explicit Recompute Frontier.
- [ ] Verify every mutation against a full-recompute oracle and measure net savings.

**Current status:** initial graph and tests exist; selective recomputation has not been proven cheaper than full recomputation.

## Phase 3 — Stationary Data Architecture

- [ ] Implement Resident Compute Cell and locality descriptors.
- [ ] Add movement-budget telemetry and measured transfer costs.
- [ ] Prototype boundary fusion and predictive placement with explicit invalidation.
- [ ] Compare local execution with transfer-and-compute alternatives.

**Exit criteria:** demonstrate net end-to-end benefit after transfer, synchronization, memory, coherence, and PACF overhead.

## Phase 4 — Essence Gate and precision contracts

- [ ] Implement exact, bounded-approximation, provisional, and advisory execution policies.
- [ ] Define task-specific error metrics and propagation budgets.
- [ ] Prototype safe multi-resolution output with exact fallback.

**Exit criteria:** every approximation remains inside its explicit contract and demonstrates net resource savings.

## Phase 5 — CRP and TCF

- [ ] Implement provisional/verified result states and publication rules.
- [ ] Add deadline, freshness, and dependency-version validation.
- [ ] Prototype bounded asynchronous verification and refinement.
- [ ] Test stale-result rejection, cancellation, and foreground interference.

## Phase 6 — Precision Debt Management

- [ ] Track approximation residuals through supported dependency operations.
- [ ] Define conservative refinement thresholds and exact recomputation fallback.
- [ ] Validate long task sequences against exact reference execution.

## Phase 7 — Dynamic Hierarchy and heterogeneous placement

- [ ] Extend single-resource placement to simulated multi-node partitioning.
- [ ] Model compute, transfer, synchronization, locality, contention, and failure costs.
- [ ] Add coordinator epochs/leases, migration, and stale-writer fencing.
- [ ] Demonstrate net benefit over a stable single-node baseline.

## Phase 8 — Safe self-evolution (Compute Core + AIC)

- [ ] Generate bounded candidate execution plans from fixed schemas.
- [ ] Validate via isolated replay, reference comparison, and shadow mode.
- [ ] Adopt only independently validated plans with provenance and rollback.

## Phase 9 — AIC health telemetry and anomaly detection

- [ ] Define a privacy-minimized, versioned health-event schema.
- [ ] Implement deterministic invariant checks before statistical detectors.
- [ ] Add EWMA/CUSUM/rolling median-MAD with calibrated thresholds and bounded overhead.
- [ ] Keep anomaly scores out of authorization decisions; corroborate signals before recovery proposals.

## Phase 10 — AIC-coordinated recovery and fault tolerance

- [x] Add an initial bounded recovery proposal state machine with staging, verification gates, manual hold, canary, and rollback states.
- [ ] Define task-level RPO/RTO and redundancy contracts.
- [ ] Implement versioned checkpoints and integrity checks for a limited task type.
- [ ] Simulate logical worker, coordinator, and storage failures.
- [ ] Add epoch fencing, idempotency, deduplication, and recovery measurements.
- [ ] Implement independently authorized host/Security Core recovery adapters and durable audit.

**Current status:** AIC emits bounded proposals only. It does not execute recovery operations or provide production self-healing. Security Core/host authority must independently authorize each side effect.

## Phase 11 — AIC constrained deep reinforcement learning

- [x] Define finite, schema-validated planner actions and an independent deterministic safety shield.
- [x] Add a bounded in-memory experience replay foundation and policy adapter interface.
- [ ] Implement an optional DQN/PPO or other deep-RL trainer with versioned model artifacts.
- [ ] Train offline/replay first, then shadow and bounded canary; retain deterministic baseline.
- [ ] Test distribution shift, poisoning, reward hacking, rollback, fairness, and inference overhead.

**Current status:** integration contracts and replay storage exist; no neural network, optimizer, training loop, or trained model is included.

## Phase 12 — Optional Python defensive/research reference package

- [x] Preserve the existing optional PACF Guard package and its bounded local-defense/research prototypes.
- [x] Preserve its regression tests, fuzz targets, and Python CI.
- [ ] Add host-backed identity, durable audit storage, signed artifact provenance, and deployment-level fault injection before production use.
- [ ] Benchmark import cost, package size, memory, CPU, idle footprint, false positives, and learning quality.

**Current status:** experimental reference package; separate from the complete production Security Core.

## Phase 13 — Security assurance and adversarial verification

- [x] Keep negative security regression tests and bounded Atheris fuzz targets.
- [x] Keep CodeQL/Bandit, dependency audit, SBOM, reproducible build, checksum, and Sigstore workflow gates.
- [x] Keep native sanitizer CI pending/skipped until native C/C++ sources and CMake tests exist.
- [ ] Add native parser/ABI fuzz targets and execute ASan/UBSan/TSan when native adapters are introduced.
- [ ] Verify signatures/provenance in the release consumer path and compare independent builders.
- [ ] Test real host-backed identity, permissions, device/ABI ownership, and deployment failure boundaries.
- [ ] Add adversarial tests for AIC policy/model provenance and recovery proposal integration.

## Cross-phase requirements

- Computation is PACF's primary purpose; security is the indispensable supporting foundation; AIC improves adaptation and recovery.
- Correctness, authorization, ownership, and freshness are hard constraints, never weighted away for speed or reward.
- Keep a deterministic baseline and conservative fallback.
- Physical heterogeneous hardware follows a reproducible single-machine prototype.
- Measure PACF's own active overhead and idle footprint, including AIC inference/replay/recovery overhead.
- No phase is complete from documentation alone.
