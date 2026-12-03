# PACF Intelligence Foundation — Adaptive Intelligence Core (AIC)

**位置づけ：知能基盤。** Compute Foundationが計算を最適化し、Trust Foundationが信頼境界とAuto Recoveryを独立して担います。AICは計算計画の改善と学習を支援します。

## 責務

- Constrained Reinforcement Learning：有限の行動空間に対する学習済みpolicyの接続、評価、段階的導入。
- Experience Replay：上限付きの経験データ保持。現在の実装はメモリ内FIFOで、学習器そのものではありません。
- Adaptive Planning：Compute FoundationとTrust Foundationが既に適格とした候補から計画を提案。
- Safe Adaptation：baseline、independent safety shield、shadow/canary、rollbackを維持。

## 実装レイアウト

```text
intelligence/
├── README.md
├── pyproject.toml
├── src/pacf_adaptive/
│   ├── __init__.py
│   ├── planning.py   # policy interface, action schema, safety shield, replay buffer
│   ├── evaluation.py # exact-result gate and multi-objective plan comparison
│   └── dataset.py    # bounded, versioned offline learning data
└── tests/
    └── test_adaptive.py
```

## 共通インターフェースとの接続

AICは `pacf_protocol.TelemetryEvent` を `TelemetryFeatureAdapter` で固定長の数値特徴へ変換できます。入力ペイロードや個人情報は学習特徴に含めません。エネルギーなど未計測の値は「0を計測した」と誤認しないよう、別のknownフラグで表します。

## Planning / reinforcement-learning boundary

`Policy` is an adapter contract for a future DQN, PPO, or other deep-RL implementation. `PlannerObservation` is bounded and contains only finite numeric features plus resource IDs already marked eligible by upstream cores. `PlannerAction` is a closed action schema: keep the deterministic baseline, select an already eligible resource, or defer only when the computation contract explicitly permits it.

`DeterministicSafetyShield` is independent of the learned policy and reward function. Invalid, ineligible, malformed, or failing policy proposals fall back to `KEEP_BASELINE`. The policy cannot create resources, bypass CNF, change task correctness, expand permissions, or execute commands.

`ReplayBuffer` is a bounded in-memory FIFO experience store with seeded sampling. It is a data foundation only: **no neural network, DQN/PPO optimizer, training loop, model persistence, or trained model is included yet.** Training must be added as an optional, separately evaluated component; the lightweight core has no mandatory ML dependency.

## Autonomous improvement and sample efficiency

The current lightweight implementation adds a verified episodic policy before introducing neural DQN/PPO training:

- Exact-context decisions can reuse two independently measured, verified episodes.
- Similar contexts require at least four episodes across at least three workload families, a bounded context distance, and positive conservative lower confidence bounds across every consistently measured cost dimension.
- Unknown measurements remain unknown; a measured regression in latency, CPU, transfer, memory, or energy blocks the candidate.
- Replay is balanced across workload families. Out-of-distribution observations and unsupported actions return to the deterministic baseline.
- The event-driven improvement engine can diagnose insufficient evidence, OOD contexts, rejected evidence, and missing net gains; it can test only finite eligible PlannerActions through a host-injected sandbox runner.

This is a small contextual case-memory policy, not a trained neural network or proof that all DRL sample-efficiency problems are solved. It is the low-cost first policy and a warm-start/evidence layer for later optional neural training.

## Autonomous authority

AIC receives a fixed least-privilege grant in code: aggregate telemetry read, verified experience read/append, bounded sandbox experiments, offline policy learning, candidate proposal, and model staging. It cannot promote models, execute production work directly, modify Compute contracts/CNF proof rules/Trust policy, grant permissions, access raw payloads, execute arbitrary code, access arbitrary networks, or delete audit history. The per-cycle budget is 80 ms CPU, 8 MiB per-call memory, two sandbox experiments, and sixteen experience appends. Only the Trust host controller can reset the quota window.

The grant is an application-level policy contract, not an OS security boundary. Production must enforce the same limits in the Trust Foundation and host sandbox. AIC may automatically learn and stage bounded candidate policies, but it cannot self-authorize deployment or change its own authority.

## Neuro-Symbolic Active World-RL research track

The proposal-derived architecture is specified in [NEURO_SYMBOLIC_ACTIVE_WORLD_RL.md](NEURO_SYMBOLIC_ACTIVE_WORLD_RL.md). It extends AIC without changing PACF's priority hierarchy: Compute Foundation remains the primary computation objective, Trust Foundation remains the independent trust foundation, and AIC remains advisory.

The initial evaluator is exact-only. It admits a candidate to offline learning only when contract identity and workload identity match, the upstream Compute Foundation contract/resource gate passes, and the output digest matches the deterministic baseline. It returns separate measured savings for elapsed time, process CPU, transfer bytes, memory, and energy. It does not invent scalar reward weights or approve deployment. Unknown counters remain unknown.

World models, causal interventions, MCTS, intrinsic-curiosity curriculum, LLM reasoning, and DQN/PPO training remain research stages, not implemented capabilities. Sim-to-Real is not an AIC objective for PACF's current compute-optimization domain. Each requires its own resource budget, evidence, and rollback gates.

The offline dataset stores only bounded fingerprints, closed-schema planner actions, and exact-result measurements. Each record requires an explicit successful Compute Foundation contract/resource-gate result before admission. It supports canonical JSONL export/import with schema version and record digest, explicit record/byte limits, duplicate rejection, and deterministic workload-family holdout splits. The included store is in-memory: JSONL must be exported to a separately managed durable store for persistence. Hashes detect accidental or unsophisticated tampering, not an attacker with the ability to rewrite both records and hashes; signed provenance remains future work.


## Invariants

- AIC suggestions never outrank Compute Foundation correctness contracts.
- AIC cannot grant or expand authority, alter trust roots, weaken Trust Foundation policy, or modify its own validator.
- Model output, replay data, and telemetry are untrusted.
- The learned policy is advisory; a deterministic shield and baseline remain available.
- AIC may provide advisory observations; recovery state transitions and all side-effect authorization remain in the Trust Foundation.
- No untrusted telemetry or model output becomes an executable command.
- Learning and recovery overhead must be measured; optional models should be demand-loaded.

## Run tests

The deterministic synthetic sample-efficiency comparison is also run in CI:

```bash
python benchmarks/benchmark_autonomy.py
```



```bash
cd intelligence
python -m pip install -e .
python -m unittest discover -s tests -v
```

Python 3.11+, standard library only. This is an initial reference foundation, not production deep-RL or production self-healing.
