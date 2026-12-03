# PACF Adaptive Intelligence Core (AIC)

**位置づけ：適応・学習・復旧計画を担当する第3の独立Core。** Compute Coreが計算を最適化し、Security Coreが信頼境界を守る。AICは計算計画の改善と、安全な復旧の調整を担います。

## 責務

- Constrained Reinforcement Learning：有限の行動空間に対する学習済みpolicyの接続、評価、段階的導入。
- Experience Replay：上限付きの経験データ保持。現在の実装はメモリ内FIFOで、学習器そのものではありません。
- Adaptive Planning：Compute CoreとSecurity Coreが既に適格とした候補から計画を提案。
- Autonomous Recovery Planning：異常の裏付けを確認し、隔離・検証・staging・テスト・canary・rollbackの状態遷移を提案。
- Safe Adaptation：baseline、independent safety shield、shadow/canary、rollbackを維持。

## 実装レイアウト

```text
adaptive/
├── README.md
├── pyproject.toml
├── src/pacf_adaptive/
│   ├── __init__.py
│   ├── planning.py   # policy interface, action schema, safety shield, replay buffer
│   ├── evaluation.py # exact-result gate and multi-objective plan comparison
│   └── recovery.py   # bounded recovery state machine; proposals only
└── tests/
    └── test_adaptive.py
```

## 3-Core共通基盤との接続

AICは `pacf_protocol.TelemetryEvent` を `TelemetryFeatureAdapter` で固定長の数値特徴へ変換できます。入力ペイロードや個人情報は学習特徴に含めません。エネルギーなど未計測の値は「0を計測した」と誤認しないよう、別のknownフラグで表します。

## Planning / reinforcement-learning boundary

`Policy` is an adapter contract for a future DQN, PPO, or other deep-RL implementation. `PlannerObservation` is bounded and contains only finite numeric features plus resource IDs already marked eligible by upstream cores. `PlannerAction` is a closed action schema: keep the deterministic baseline, select an already eligible resource, or defer only when the computation contract explicitly permits it.

`DeterministicSafetyShield` is independent of the learned policy and reward function. Invalid, ineligible, malformed, or failing policy proposals fall back to `KEEP_BASELINE`. The policy cannot create resources, bypass CNF, change task correctness, expand permissions, or execute commands.

`ReplayBuffer` is a bounded in-memory FIFO experience store with seeded sampling. It is a data foundation only: **no neural network, DQN/PPO optimizer, training loop, model persistence, or trained model is included yet.** Training must be added as an optional, separately evaluated component; the lightweight core has no mandatory ML dependency.

## Neuro-Symbolic Active World-RL research track

The proposal-derived architecture is specified in [NEURO_SYMBOLIC_ACTIVE_WORLD_RL.md](NEURO_SYMBOLIC_ACTIVE_WORLD_RL.md). It extends AIC without changing PACF's priority hierarchy: Compute Core remains the primary computation objective, Security Core remains the independent trust foundation, and AIC remains advisory.

The initial evaluator is exact-only. It admits a candidate to offline learning only when contract identity and workload identity match, the upstream Compute Core contract/resource gate passes, and the output digest matches the deterministic baseline. It returns separate measured savings for elapsed time, process CPU, transfer bytes, memory, and energy. It does not invent scalar reward weights or approve deployment. Unknown counters remain unknown.

World models, causal interventions, MCTS, intrinsic-curiosity curriculum, LLM reasoning, and DQN/PPO training are research stages, not implemented capabilities. Each requires its own resource budget, evidence, and rollback gates.

The offline dataset stores only bounded fingerprints, closed-schema planner actions, and exact-result measurements. Each record requires an explicit successful Compute Core contract/resource-gate result before admission. It supports canonical JSONL export/import with schema version and record digest, explicit record/byte limits, duplicate rejection, and deterministic workload-family holdout splits. The included store is in-memory: JSONL must be exported to a separately managed durable store for persistence. Hashes detect accidental or unsophisticated tampering, not an attacker with the ability to rewrite both records and hashes; signed provenance remains future work.

## Recovery boundary

`RecoveryCoordinator` implements a bounded state machine and emits `RecoveryProposal` values. It does not fence processes, restore files, restart services, promote artifacts, or call a shell. Every side effect requires an independent Security Core/host adapter with its own authorization and artifact verification.

A deterministic invariant failure or at least two independent corroborating signals are required to start recovery; a lone anomaly score is insufficient. Unverified authenticity, integrity, compatibility, or freshness moves the process to `MANUAL_HOLD`. Failed health/canary checks lead to rollback proposals. Transitions are bounded.

## Invariants

- AIC suggestions never outrank Compute Core correctness contracts.
- AIC cannot grant or expand authority, alter trust roots, weaken Security Core policy, or modify its own validator.
- Model output, replay data, and telemetry are untrusted.
- The learned policy is advisory; a deterministic shield and baseline remain available.
- Recovery is staged, verified, reversible, and externally authorized.
- No untrusted telemetry or model output becomes an executable command.
- Learning and recovery overhead must be measured; optional models should be demand-loaded.

## Run tests

```bash
cd adaptive
python -m pip install -e .
python -m unittest discover -s tests -v
```

Python 3.11+, standard library only. This is an initial reference foundation, not production deep-RL or production self-healing.
