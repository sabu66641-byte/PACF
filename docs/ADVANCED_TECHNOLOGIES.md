# PACF Advanced Defensive and Research Technologies

**Status:** reference implementation and architecture note. Runtime modules are experimental and not independently audited.

The package is intentionally separate from the minimal PACF core. Importing `pacf_guard` is optional; applications that do not use it should pay no memory or runtime cost.

## Component map

| Requirement | Module | What is executable now | Explicit boundary |
|---|---|---|---|
| Defense in depth | `defense.py` | Ordered schema, authentication, authorization, integrity, rate, and anomaly policy checks | Host identity and permission validation must be supplied by a trusted host adapter |
| Active defense | `active_defense.py` | Local deny, rate-limit, monitoring, local fencing, and operator-review dispatch | No retaliation, counterattack, exploit, remote scan, or arbitrary command execution |
| Traceback / attribution | `traceback.py` | Parent-linked event lineage, bounded SHA-256 hash chain, technical-principal evidence summary | In-memory chain is not immutable against a compromised host; attribution is not human identification or guilt assessment |
| Tarpit | `tarpit.py` | Bounded, expiring, pseudonymous in-memory decoy leases | No socket listener, remote connection holding, or third-party resource exhaustion |
| Onion routing | `onion.py` | HTTPS allow-list adapter for an existing loopback Tor SOCKS5 proxy | Does not implement Tor, relay discovery, custom circuits, or destination discovery |
| Anomaly detection | `anomaly.py` | EWMA, two-sided CUSUM, rolling median/MAD, bounded metric cardinality | Scores are evidence only; they do not make authorization or destructive-action decisions |
| Deep reinforcement learning | `dqn.py` | Pure-Python Double DQN with two hidden layers, online/target networks, replay buffer, Huber gradient, and shield-derived action set | Offline/replay first; finite action templates only; no policy or permission mutation |
| GAN | `gan.py` | Small pure-Python GAN with generator and discriminator networks for normalized numeric telemetry | Training data must be aggregated/non-sensitive; not for packet, exploit, credential, or executable generation |
| Qubits / entanglement | `quantum.py` | Classical state-vector simulator with X, H, CNOT, measurement, and two-qubit concurrence | Does not create physical qubits, quantum speedup, or quantum-secure cryptography |

## Data and decision flow

1. A host adapter validates real identity, permissions, payload size, and integrity.
2. Deterministic policy checks run before statistical anomaly assessment.
3. An anomaly report may influence a predefined local response but cannot grant authority.
4. The active-defense dispatcher invokes only narrow local host-adapter methods.
5. Events are linked to their causal parent and appended to a bounded hash chain.
6. A learned planner derives its action set directly from `PolicyShield`; no caller-provided arbitrary action list is accepted.
7. GAN-generated samples remain isolated test data and cannot update trusted production baselines automatically.
8. The quantum simulator is a research sandbox with a strict qubit-count limit.

## Example: local defense decision

```python
from pacf_guard.defense import DefenseContext, DefenseEngine

engine = DefenseEngine()
decision = engine.evaluate(DefenseContext(
    request_id="req-42",
    payload_size=120,
    max_payload_size=4096,
    schema_valid=True,
    authenticated=True,
    authorized=True,
    integrity_valid=True,
    rate_within_limit=True,
    anomaly_score=0.2,
))
print(decision.action, decision.reason_codes)
```

## Example: constrained Double DQN

```python
from pacf_guard.defense import PolicyShield, ShieldContext
from pacf_guard.dqn import DoubleDQNAgent

shield = PolicyShield()
context = ShieldContext(background_work_present=True)
agent = DoubleDQNAgent(state_size=4, seed=7)
action = agent.choose_action(
    [0.1, 0.0, -0.2, 0.4],
    shield_context=context,
    shield=shield,
    explore=False,
)
# The agent cannot select outside the action set produced by the shield.
print(action.name)
```

## Example: Bell pair simulation

```python
from pacf_guard.quantum import bell_pair

circuit, counts = bell_pair(seed=10)
print(circuit.statevector)
print(circuit.two_qubit_concurrence())  # approximately 1.0
print(counts)  # only 00 and 11 outcomes
```

## Security and correctness gates before production

- Replace the in-memory ledger with host-controlled durable storage and externally signed/WORM checkpoints.
- Supply real authentication, capability validation, trusted time, and process/device isolation through host adapters.
- Review thresholds per workload and evaluate false-positive/false-negative rates on held-out data.
- Treat attribution evidence as technical provenance only; credential theft and host compromise remain residual risks.
- Put decoy leases behind a dedicated isolated decoy service; never use them to hold external clients' connections.
- Use a separately installed, independently maintained Tor service; enforce allow-listed destinations and egress policy at the host/network boundary.
- Validate DQN and GAN on held-out workloads; protect data provenance, avoid baseline poisoning, and keep training outside the runtime core.
- Use a real quantum backend only through a separately reviewed adapter; do not use the simulator for cryptographic claims.
- Run fault injection, resource-exhaustion tests, dependency review, threat modeling, and independent security review before any production claim.

## Status discipline

A passing unit test demonstrates only the tested code path. It does not establish high availability, attack resistance, attribution certainty, anonymous routing guarantees, real-world quantum behavior, or production readiness.
