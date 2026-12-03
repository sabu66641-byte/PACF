# PACF Roadmap

A phase is complete only when its exit criteria are demonstrated by reproducible tests and measurements. Architecture documents are not implementation evidence.

## Four foundation ownership

- **Compute Foundation (primary):** Phases 0–1 and 3–8 own computation contracts, CNF, locality, precision, temporal execution, and heterogeneous planning.
- **Intelligence Foundation (AIC):** Phases 9 and 11 own bounded adaptation, evaluation, and constrained reinforcement-learning integration. AIC proposes; it does not independently authorize or execute actions.
- **Trust Foundation (Security + Auto Recovery):** Phase 10, Phases 12–13, and controls across every phase own host-backed authority, integrity, provenance, assurance, recovery state transitions, and authorization of sensitive side effects.
- **Causal Foundation:** Phase 2 owns Causal Data Fabric, dependency history, impact radius, and recompute-frontier semantics. Causal hypotheses remain distinct from proven dependencies.
- **Common Interface & Integration Control:** shared Protocol, telemetry contracts, routing, and host adapters compose the four foundations without absorbing their ownership.

## Shared interface foundation — Protocol, telemetry, and risk hook

- [x] Add a shared, versioned protocol package for commands, opaque host-issued permission references, authorization/result states, and risk assessments.
- [x] Add bounded structured telemetry events and a process-local reference sink.
- [x] Emit baseline execution telemetry from Compute Core and expose a bounded AIC feature adapter.
- [x] Add an optional Security Core risk-scorer plugin interface and a deterministic low-risk placeholder.
- [x] Add a strict, deterministic, bounded JSON wire codec with explicit record types, schema-version checks, and a maximum nesting depth.
- [x] Add exact schema-version negotiation and capability/record-type intersection.
- [x] Publish a language-neutral JSON Schema and versioned conformance vectors for all six wire record types.
- [x] Add a bounded SQLite telemetry store with cursor-based reads and explicit overflow behavior.
- [x] Add a thin Integration Layer with synchronous protocol routing, SC-before-CC host-adapter composition, and CC-to-AIC advisory telemetry delivery.
- [x] Define a host-injected PermissionTokenVerifier contract and wire token admission through SC and Integration; absent/rejecting verifiers fail closed.
- [ ] Implement concrete host-held signature/revocation verification, external telemetry export, and real OS/device hardware-counter adapters.
- [ ] Add calibrated AIC anomaly models and operational review workflows.

**Current status:** exact-version negotiation, language-neutral schema, conformance vectors, strict JSON codec, bounded in-memory telemetry, and durable local SQLite telemetry storage exist. The Integration Layer wires the reference flow, but the in-process route is not an authenticated transport. Token references are not credentials; a host-verifier interface exists, but concrete host signature/revocation verification is not implemented. SQLite is durable storage, not a signed audit log. Hardware counters remain provider-supplied and unknown until a host/device adapter measures them. Extended synchronization/contention/active-idle measurements are retained in local `ExecutionResult.measurements`; the stable v1.0 wire event intentionally remains unchanged. Risk scoring remains advisory.

## Phase 0 — Compute foundation and baseline

- [x] Define a versioned, platform-neutral Computation Contract and its fingerprint.
- [x] Define input/dependency identity, output schema, correctness class, and compute/memory/transfer/concurrency/optional energy budgets.
- [x] Implement a deterministic EXACT baseline execution entry point.
- [x] Add cooperative cancellation and monotonic-deadline checkpoints to the baseline execution API.
- [x] Enforce the stricter of max_compute_seconds, max_total_seconds, and a caller-supplied earlier deadline in the baseline execution path.
- [x] Model eligible logical resources and choose a feasible single-resource plan under compute, total-time, memory, transfer, energy, and concurrency limits.
- [x] Define a host measurement-provider contract for compute/transfer/queue/memory/energy plus synchronization/contention/memory-pressure/planning and PACF active/idle overhead; unknown values stay `None`.
- [x] Add a dependency-free benchmark harness that checks exact serialized output equality while recording first-call latency, median, p95, process CPU, and optional Python-allocation peak.
- [x] Define the host execution adapter contract, including resource capabilities, isolation boundary, hard-cancel declaration, metrics, and concurrency.
- [x] Add the reference four-foundation composition and message-routing layer behind the shared interface.
- [ ] Implement production host/device providers for transfer, synchronization, contention, memory pressure, energy, and PACF active/idle overhead.
- [ ] Implement process/native isolation adapters that can enforce cancellation of non-cooperative operations.
- [ ] Run reproducible workload benchmarks on actual supported host/device backends and compare active/idle footprint.

**Current status:** the platform-neutral composition, measurement, and benchmark contracts now exist. The Python baseline remains in-process and cooperative-only. Host/device metrics are supplied by future adapters; unknown values are not fabricated. The harness is available for same-host comparisons but does not itself establish a performance gain. Phase 0's portable reference foundation is substantially implemented; production host integration and measured hardware exit criteria remain open.

## Phase 1 — CNF: necessity and reuse

- [x] Implement task/input/contract-version matching for a prior result.
- [x] Bind the local reuse proof record to an explicit SHA-256 digest of serialized output bytes.
- [x] Require the actual serialized output bytes to match the recorded digest before returning a reusable result.
- [x] Add a bounded immutable in-memory ResultStore reference with per-result and aggregate byte limits, no silent overwrite/eviction, and digest checks at insertion and read.
- [x] Add a SQLite-backed durable local ResultStore reference with transactional inserts, byte/entry limits, restart persistence, and read-time digest checks.
- [x] Reject missing/malformed/tampered output bytes and digests, stale results, malformed dependency state, and tampered proof metadata with exact fallback.
- [ ] Bind proof issuance and output-byte verification to an authenticated, trusted persistent store and independently trusted checker.
- [ ] Add signed provenance, durable invalidation, and adversarial full-recompute-oracle tests.

**Current status:** conservative local reference logic verifies actual output bytes before reuse and returns the same verified bytes to the caller. Both process-local and SQLite-backed stores enforce entry and output-byte budgets (16 MiB per result and 256 MiB total by default), reject overwrites, and do not silently evict. SQLite also caps serialized metadata at 1 MiB per result and 256 MiB in aggregate by default. SQLite provides durability and transactional consistency, not authentication: the database is not signed or encrypted and is not a trusted provenance anchor. The unkeyed proof digest is not a signature or formal proof; authenticated provenance and independent verification remain open.

## Phase 2 — Causal Foundation: Causal Data Fabric

- [x] Implement a bounded prerequisite-to-dependent DAG representation and cycle rejection.
- [x] Implement transitive impact-radius calculation.
- [x] Add versioned compare-and-swap change events and topological recompute-frontier planning.
- [x] Force conservative full-recompute fallback for unknown nodes or stale/unknown version history.
- [ ] Add persistent change-event history, Causal Compression, and durable Recompute Frontier.
- [ ] Verify every mutation against a full-recompute oracle and measure net savings.

**Current status:** version and graph state remain in-memory. Selective recomputation equivalence and savings have not been proven against a full-recompute oracle.

## Phase 3 — Stationary Data Architecture

- [x] Add Resident Compute Cell descriptors with exact input versions and bounded capacity.
- [x] Estimate transfer bytes/time from explicit residency and directed link descriptors; unknown data location or route fails closed.
- [x] Allow placement selection to include locality-derived transfer cost.
- [ ] Add live residency updates, eviction/coherence policy, and measured movement telemetry.
- [ ] Prototype boundary fusion and predictive placement with explicit invalidation.
- [ ] Compare local execution with transfer-and-compute alternatives on reproducible workloads.

**Current status:** static placement reference model only. It does not transfer data, manage a live resident cache, or access physical devices.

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

## Phase 8 — Safe self-evolution (Compute Foundation + Intelligence Foundation)

- [ ] Generate bounded candidate execution plans from fixed schemas.
- [ ] Validate via isolated replay, reference comparison, and shadow mode.
- [ ] Adopt only independently validated plans with provenance and rollback.

## Phase 9 — AIC health telemetry and anomaly detection

- [ ] Define a privacy-minimized, versioned health-event schema.
- [ ] Implement deterministic invariant checks before statistical detectors.
- [ ] Add EWMA/CUSUM/rolling median-MAD with calibrated thresholds and bounded overhead.
- [ ] Keep anomaly scores out of authorization decisions; corroborate signals before recovery proposals.

## Phase 10 — Trust-owned recovery with AIC advisory coordination

- [x] Add an initial bounded recovery proposal state machine with staging, verification gates, manual hold, canary, and rollback states.
- [ ] Define task-level RPO/RTO and redundancy contracts.
- [ ] Implement versioned checkpoints and integrity checks for a limited task type.
- [ ] Simulate logical worker, coordinator, and storage failures.
- [ ] Add epoch fencing, idempotency, deduplication, and recovery measurements.
- [ ] Implement independently authorized host/Security Core recovery adapters and durable audit.

**Current status:** Trust Foundation owns the bounded recovery proposal state machine and does not execute production recovery side effects. AIC may provide advisory observations; the host/Trust authority must independently authorize each side effect.

## Phase 11 — AIC constrained deep reinforcement learning

- [x] Define finite, schema-validated planner actions and an independent deterministic safety shield.
- [x] Add a bounded in-memory experience replay foundation and policy adapter interface.
- [ ] Implement an optional DQN/PPO or other deep-RL trainer with versioned model artifacts.
- [ ] Train offline/replay first, then shadow and bounded canary; retain deterministic baseline.
- [ ] Test distribution shift, poisoning, reward hacking, rollback, fairness, and inference overhead.

**Current status:** finite planner contracts, a deterministic shield, bounded replay, privacy-minimized telemetry features, and an exact-result multi-objective evaluator exist. The evaluator does not scalarize reward or approve rollout. No neural network, optimizer, training loop, trained world model, LLM, MCTS planner, or trained model artifact is included.

### Phase 11 research extension — Neuro-Symbolic Active World-RL

This extension is subordinate to the Compute Foundation objective and does not create a fifth foundation. AIC sub-stages AIC-S0–AIC-S7 are internal work units, not PACF-wide phase numbers.

**AIC-S0 — verified evaluation substrate**
- [x] Compare a candidate only against the same contract and workload identity.
- [x] Require the upstream Compute Core contract/resource gate and exact output-digest agreement before offline-learning eligibility.
- [x] Report elapsed-time, process-CPU, transfer-byte, peak-memory, and energy deltas independently; preserve unknown measurements.
- [x] Provide a Pareto-dominance signal without inventing scalar reward weights.
- [x] Make full replay-buffer FIFO replacement O(1) while retaining seeded sampling.

**AIC-S1 — versioned offline dataset**
- [x] Define schema-versioned records with contract/workload/action identity and canonical record digests.
- [x] Add bounded JSONL import/export, duplicate rejection, explicit record/byte limits, and deterministic workload-family holdout splits.
- [x] Keep measured outcomes distinct from simulator outcomes and model predictions in the current exact-measurement-only record type.
- [ ] Add authenticated provenance, durable external storage, retention policy, replay-poisoning controls, and source-separated simulated/model-prediction datasets.


**AIC-S2 — compact world model**
- [ ] Predict measured workload state and resource cost with calibrated uncertainty.
- [ ] Detect out-of-distribution observations and fall back to the deterministic planner.
- [ ] Demonstrate that model inference cost is lower than the net value it enables.

**AIC-S3 — causal hypothesis memory**
- [ ] Store cause/effect candidates with provenance, confidence, version, and validation state.
- [ ] Test hypotheses using replay or isolated, pre-authorized interventions.
- [ ] Keep Causal Data Fabric dependency truth and CNF proof obligations independent.

**AIC-S4 — bounded counterfactual planning**
- [ ] Rank a small top-K set of pre-approved plans before attempting tree search.
- [ ] Add strict candidate, depth, expansion, memory, wall-time, and model-call budgets.
- [ ] Demonstrate net benefit over top-K and deterministic baselines after all search overhead.

**AIC-S5 — information-gain curriculum**
- [ ] Measure learning progress/epistemic uncertainty reduction rather than raw prediction error alone.
- [ ] Keep task utility and intrinsic learning signals separately versioned.
- [ ] Bound generated task difficulty, compute budget, and curriculum overhead.

**AIC-S6 — optional language reasoning**
- [ ] Add an on-demand LLM adapter for explanations and causal hypotheses only.
- [ ] Validate structured output, provenance, injection resistance, and strict no-execution authority.
- [ ] Benchmark its token, latency, memory, and data-transfer overhead.

**AIC-S7 — offline deep-RL and staged rollout**
- [ ] Add an optional trainer for the finite planner action space and versioned model artifacts.
- [ ] Train offline/replay first; compare with deterministic and non-neural baselines.
- [ ] Add shadow, bounded canary, rollback, and tests for drift, poisoning, reward hacking, and inference overhead.

## Phase 12 — Trust Foundation: optional Python defensive/research reference package

- [x] Preserve the existing optional PACF Guard package and its bounded local-defense/research prototypes.
- [x] Preserve its regression tests, fuzz targets, and Python CI.
- [ ] Add host-backed identity, durable audit storage, signed artifact provenance, and deployment-level fault injection before production use.
- [ ] Benchmark import cost, package size, memory, CPU, idle footprint, false positives, and learning quality.

**Current status:** experimental reference package; separate from production Trust Foundation integration.

## Phase 13 — Trust Foundation: security assurance and adversarial verification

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
