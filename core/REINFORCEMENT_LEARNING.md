# PACF Constrained Reinforcement Learning Controller

**Status:** architecture specification; no reinforcement-learning agent or training pipeline is implemented.

## 1. Role in PACF

Reinforcement learning (RL) is adopted as an optional optimization mechanism for selecting among pre-approved execution plans under changing workloads. It is not a replacement for CNF proofs, deterministic safety rules, host permissions, integrity verification, or the self-healing validator.

The controller may optimize *how* an allowed task is scheduled or placed. It may never decide that an unproven computation can be skipped or that an unsafe action is permitted.

## 2. Initial deployment strategy

Use a staged approach:

1. **Offline simulator/replay:** train and evaluate against recorded or synthetic workloads, with sensitive data removed.
2. **Shadow mode:** observe live non-sensitive telemetry and propose actions without applying them.
3. **Canary mode:** apply only low-impact, reversible actions to a small workload slice.
4. **Bounded production mode:** permit only actions that passed deterministic validation, with continuous monitoring and immediate baseline fallback.

For the first compact implementation, use a bounded discrete action space and a small contextual policy / contextual-bandit-style learner as the initial stepping stone. This is a deliberately limited first controller, not a claim that a contextual bandit alone solves long-horizon RL. Advance to sequential constrained RL only when the simulator, reward attribution, and safety evaluation are reliable.

Training should happen offline or in a separately budgeted optional toolchain, not as an always-running task inside PACF's minimal runtime. Runtime inference must be compact, deterministic in resource bounds, and demand-loaded.

## 3. State representation

Candidate state features include:
- task class and declared contract class,
- queue depth and deadline slack,
- CPU/GPU/accelerator capability and current utilization,
- data locality and estimated transfer/synchronization cost,
- recent latency distribution and retry/failure rates,
- memory pressure and replication lag,
- current topology and redundancy profile,
- anomaly detector health/severity.

Exclude raw user data, credentials, content payloads, and direct identifiers. Use coarse, bounded, non-sensitive aggregates. Unknown or out-of-distribution state triggers abstention and baseline execution.

## 4. Allowed action templates

The policy may choose only from a statically enumerated, schema-validated set, such as:
- select an eligible execution node for a task,
- choose an allowed scheduling priority within declared limits,
- adjust concurrency within host-provided bounds,
- select a pre-approved prefetch or cache policy,
- select a redundancy profile that still satisfies the task's declared RPO/RTO and resource constraints,
- allocate bounded background verification/refinement budget,
- choose among precision modes already explicitly allowed by the task contract.

Actions are proposals. A deterministic policy shield validates capability, dependency, correctness, temporal, resource, privacy, and rollback constraints before execution.

## 5. Forbidden action space

The learner cannot:
- grant, widen, or delegate permissions;
- alter trust roots, signing keys, validators, or security policy;
- change task correctness classes or error bounds;
- override CNF Computation Elimination Proof requirements;
- approve its own model, training data, or policy update;
- choose arbitrary code, shell commands, modules, or recovery artifacts;
- delete authoritative data or perform irreversible recovery;
- publish provisional output as authoritative;
- disable anomaly detection, audit, or rollback controls.

No reward value can compensate for violating a hard constraint. Safety constraints are feasibility gates, not penalties in a weighted reward function.

## 6. Objective and reward design

Within the feasible action set, optimize useful completed work and total cost. A candidate utility may combine normalized throughput, deadline satisfaction, latency, data movement, energy, and resource contention:

`U = w1 * useful_throughput + w2 * deadline_success - w3 * latency_cost - w4 * movement_cost - w5 * energy_cost - w6 * contention_cost`

Weights are workload-specific, versioned, and evaluated on held-out scenarios. The utility is considered only after all hard correctness, permission, isolation, freshness, and resource constraints pass. Do not reward raw task count, cache hit rate, or skipped work in isolation.

Include delayed cost and recovery penalties so a short-term speedup cannot hide later recomputation, error, failover, or synchronization cost. Evaluate fairness across task classes to avoid starving low-volume work.

## 7. Safety shield and fallback

The action pipeline is:

`OBSERVE → POLICY PROPOSAL → DETERMINISTIC SHIELD → EXECUTE REVERSIBLY → MEASURE → ACCEPT OR ROLLBACK`

If the shield rejects an action, state is out of distribution, model confidence is insufficient, inference exceeds its budget, or the model is unavailable, use the deterministic baseline policy.

The safety shield is independently implemented and must not be updated by the learner. For safety-critical tasks, learning-based actions are disabled unless a separately reviewed formal contract permits a narrow use.

## 8. Learning, poisoning, and change control

- Train from versioned, provenance-checked datasets and controlled simulation/replay.
- Keep training/evaluation splits by workload and time to prevent leakage.
- Exclude incident, corrupted, and unverified telemetry from training.
- Detect distribution shift and stop/adapt only through a separately validated process.
- Version model weights, features, reward definition, action schema, evaluation results, and parent model.
- Sign or otherwise authenticate released model artifacts.
- Promote only after offline evaluation, shadow testing, canary evaluation, and rollback preparation.
- Never allow the runtime agent to rewrite its own safety shield or trust configuration.

## 9. Evaluation criteria

Compare against fixed heuristics and a no-RL baseline on identical workloads. Report useful throughput, p50/p95/p99 latency where meaningful, deadline misses, correctness, data movement, energy, RAM/VRAM, model inference overhead, fairness/starvation, failover behavior, action rejection rate, and rollback frequency.

Test reward hacking, workload shift, adversarial telemetry, missing features, corrupted model files, inference timeout, and policy oscillation. RL is accepted only if it gives reproducible net benefit without any hard-invariant regression.
