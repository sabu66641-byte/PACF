# Neuro-Symbolic Active World-RL for PACF

**Status:** accepted research direction; only the bounded evaluation substrate is implemented. No trained world model, LLM, MCTS planner, or deep-RL trainer is implied by this document.

## 1. Objective hierarchy

PACF is an adaptive computation architecture. Its primary objective remains reducing unnecessary computation and data movement while preserving exact task semantics, correctness, freshness, and resource bounds.

The Adaptive Intelligence Core (AIC) may improve plans, but is subordinate to the Compute Foundation and the independent Trust Foundation:

1. Compute Foundation determines task semantics, admissible operations, computation necessity, correctness requirements, and hard resource limits.
2. Trust Foundation and trusted host adapters retain authority over identity, permissions, trust roots, isolation, and security-sensitive side effects.
3. AIC predicts, ranks, and proposes improvements only within the already-admitted candidate space.

The learning system must optimize net benefit. Its measurement window includes model inference, feature extraction, planning, search, verification, data movement, and execution. A model that saves execution time but consumes more time or memory than it saves is not an optimization.

## 2. Architecture

```text
Compute Foundation contracts, CNF, eligible plans and verified telemetry
                              |
                              v
              Privacy-minimized feature adapter
                              |
             +----------------+----------------+
             |                |                |
             v                v                v
       World Model       Causal Memory    Optional LLM
       state/cost        tested edges     hypotheses only
       prediction        + provenance     + explanation
             |                |                |
             +----------------+----------------+
                              |
                              v
              Bounded counterfactual planner
             (top-K first; MCTS only if justified)
                              |
                              v
                Independent safety shield
                              |
                              v
               Compute Foundation validates and runs
                              |
                              v
           Exact result + measured cost evaluation
                              |
                              v
              Bounded replay / offline learning
                              |
                              +-------> next shadow proposal
```

This is a logical target architecture. The prediction, causal-memory, counterfactual, LLM, and training modules are not currently implemented. The LLM has no direct route to the safety shield, Compute Foundation executor, or Trust Foundation authority.

## 3. Component contracts

### 3.1 Symbolic-latent world model

Use a compact numerical state model for short-horizon predictions and a separate symbolic representation for candidate causes, preconditions, effects, and dependency changes.

- The numerical model predicts workload/system state and resource cost; it does not prove output correctness.
- Symbolic edges retain source, observation window, version, confidence, and validation status.
- A language-generated explanation is a hypothesis, not a confirmed causal edge.
- Unknown or out-of-distribution states widen uncertainty and force deterministic fallback.
- Model predictions never satisfy Computation Elimination Proof obligations.

Start with the smallest useful predictor of measured cost and resource pressure. Add complex latent models only after a simpler predictor is shown to be inadequate.

### 3.2 Causal inference and active intervention

Causal hypotheses are tested against replay, deterministic simulation, or isolated experiments whose scope has already been authorized. Do not probe production workloads with destructive or correctness-risking interventions.

An intervention record must distinguish observational correlation, a proposed causal relation, an intervention that was actually run, and an independently verified outcome.

The Causal Foundation remains authoritative for task dependency and impact analysis. AIC may suggest graph updates, but Compute Foundation validates them and unknown dependencies still trigger conservative recomputation.

### 3.3 Counterfactual planning

Generate candidates only from the finite action/plan schema already approved by Compute Foundation and Trust Foundation. Begin with bounded top-K one-step comparisons. Add Monte Carlo Tree Search only when measurements show that deeper search has positive net value.

All search budgets are explicit: maximum candidates, depth, expansions, wall time, memory, and inference calls. Simulated outcomes are ranking estimates only. A candidate must still pass the ordinary safety shield, contract validation, and exact-result check.

### 3.4 Active learning and curriculum

Use learning progress or expected reduction in epistemic uncertainty as an intrinsic signal. Do not reward raw prediction error by itself: unpredictable noise can otherwise dominate the curriculum.

Keep task utility and intrinsic information gain separate until a versioned reward profile is justified by experiments. Choose bounded tasks near the current competence boundary, but reject tasks that exceed the declared resource or safety budget. Curriculum generation must stop when its overhead exceeds the expected value of the information.

### 3.5 Language and LLM reasoning

LLMs are optional, on-demand research tools for summarizing telemetry, proposing explanations, translating validated structures into readable descriptions, and suggesting candidate experiments.

They must not run in the per-task hot path by default, turn free-form text directly into executable actions, grant authority or modify trust roots, convert generated explanations into facts without independent validation, or write directly to trusted causal history or Computation Elimination Proof records.

A small structured model or no LLM at all is the default for constrained deployments.

### 3.6 Domain priors and physical constraints

Use PACF-specific invariants first: contract validity, dependency ordering, bounded resource use, freshness, idempotency where specified, and exact fallback. Physical laws such as conservation or gravity belong only in an explicitly selected physical-simulation workload model. They are not universal priors for a general-purpose compute architecture.

## 4. Learning data and objective contract

An AIC training example is tied to a contract fingerprint and workload fingerprint, a finite pre-approved action identifier, baseline and candidate plan identifiers, exact output agreement for the initial exact-only evaluator, an explicit successful Compute Foundation contract/resource-gate result (the dataset record requires this gate flag), measured elapsed time and any available CPU/transfer/memory/energy values, and measurement provenance/schema version when persisted.

Unknown measurements remain unknown. A missing transfer counter is not zero bytes; a missing memory counter is not zero memory. The evaluation record reports a vector of improvements rather than choosing arbitrary weights between milliseconds, bytes, memory, and energy.

The first evaluator is exact-only. Bounded-approximation workloads require their own task-specific error metric and explicit error budget before they can contribute to a reward.

An outcome can be eligible for offline learning without being better than the baseline. This preserves negative examples. Eligibility does not authorize rollout or adoption. Incorrect, contract-invalid, mismatched, or unverified outcomes are excluded from the learning-eligible set and cannot override the deterministic planner.

## 5. Rollout and rollback

1. Offline: train or evaluate from bounded, versioned, provenance-aware records; keep workload families separated for holdout tests.
2. Shadow: compare proposed actions with the deterministic baseline without changing execution.
3. Canary: expose only a small, explicitly bounded share of eligible work after offline and shadow gates pass.
4. Promotion: require repeated correctness and net-benefit evidence across representative workloads.
5. Rollback: retain the last known-good model and deterministic baseline; reject stale, incompatible, unsigned, or unverified artifacts.

Model output, replay records, generated hypotheses, and predicted outcomes are untrusted inputs. The deterministic shield and Trust Foundation remain independent of the model being evaluated.

## 6. Resource and deployment policy

The always-present AIC path remains standard-library-only and bounded. Learning frameworks, world models, search, and LLM integrations are optional modules loaded only when requested and when the declared budget permits them.

For a constrained Render Free deployment, serve the API and small bounded inference only. Do not run continuous deep-RL training, large MCTS searches, or load a large LLM in the web-service process. Keep persistent artifacts and training datasets outside ephemeral process memory and verify integrity/version before loading. Use CI for deterministic tests, not as a substitute for a production training service.

The design must also run without Render-specific assumptions on a larger host later.

## 7. AIC implementation stages (independent sub-stages, not PACF global phase numbers)

| Stage | Scope | Exit evidence |
|---|---|---|
| AIC-S0 | Exact-result gate and multi-objective measured comparison | Unit tests; unknown metrics stay unknown; invalid candidates are ineligible |
| AIC-S1 | Versioned offline dataset and evaluation split | Reproducible replay, workload holdouts, bounded storage |
| AIC-S2 | Small cost/state world model | Calibration, uncertainty checks, OOD fallback, net inference overhead |
| AIC-S3 | Causal hypothesis memory and safe interventions | Provenance, intervention ledger, false-cause rejection |
| AIC-S4 | Bounded counterfactual planning | Candidate/depth/time caps; beat top-K baseline after search overhead |
| AIC-S5 | Information-gain curriculum | Measured learning progress; no noisy-TV domination; bounded task generation |
| AIC-S6 | Optional language reasoning | Structured outputs, provenance, no direct execution authority |
| AIC-S7 | Offline DQN/PPO integration and staged rollout | Deterministic baseline, shield, shadow/canary, rollback, robustness and overhead tests |

The order is intentional: build a trusted measurement and correctness substrate before adding expensive adaptive machinery. No stage is complete because its architecture is documented; completion requires tests and measured evidence.

## 8. Implemented foundation

The initial AIC evaluator compares a candidate only when contract and workload identities match, the upstream Compute Foundation contract/resource gate passes, and the output digest matches the deterministic baseline. It reports separate elapsed-time, process-CPU, transfer, memory, and energy savings. A Pareto signal is emitted only when the measured dimensions are comparable and none regresses. No scalar reward weights are invented.

The replay buffer uses fixed-capacity ring replacement so a full FIFO does not shift all retained transitions on every append. The evaluator is a data-quality and measurement foundation, not a learned model or trainer.