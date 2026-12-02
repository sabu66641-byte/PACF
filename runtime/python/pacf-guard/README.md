# PACF Guard — defensive reference implementation

This is a small, dependency-free Python reference package for selected PACF resilience and security mechanisms. It is deliberately a bounded prototype, not a complete production security platform.

## Implemented components

| Component | Implementation | Boundary |
|---|---|---|
| Defense in depth | Ordered input, authorization, integrity, rate, and anomaly checks | Deterministic checks dominate learned/statistical scores |
| Active defense | Local response dispatcher: deny, rate-limit, monitor, fence local component, notify operator | No counterattack, remote scanning, exploit, or retaliation support |
| Traceback | Parent-linked event lineage and SHA-256 hash-chained in-memory ledger | Tamper-evident in-process; not immutable against a compromised host |
| Attribution | Evidence aggregation for technical service/workload principals | Does not identify people or infer guilt/intent |
| Tarpit | Bounded in-memory decoy-session lease manager | No sockets, remote connection holding, or third-party delay |
| Onion routing | Allow-listed adapter for an existing local Tor SOCKS5 proxy | No custom relay network, circuit creation, or destination discovery |
| Deep RL | Small pure-Python Double-DQN planner over fixed action templates | Independent deterministic shield; offline/replay first |
| GAN | Small pure-Python GAN for normalized numeric telemetry test samples | No packets, payloads, executable code, or credential generation |
| Qubits/entanglement | Capped classical state-vector simulator | Simulation only; no quantum hardware or quantum security claims |

## Install and test

Requires Python 3.11 or newer. The core package uses only the Python standard library.

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

The optional Tor adapter uses a separate Tor installation and the optional `requests[socks]` extra:

```bash
python -m pip install -e '.[privacy]'
```

PACF does not install or manage a Tor daemon. Configure an allow-list of exact HTTPS hostnames and a local SOCKS5 proxy. The adapter disables ambient proxy environment settings and does not follow redirects.

## Security invariants

- No automated response sends traffic to, scans, exploits, or retaliates against a remote source.
- Anomaly scores do not prove compromise and cannot authorize destructive or privileged actions.
- RL only ranks actions allowed by `PolicyShield`; the shield is deterministic and not trainable by the agent.
- Unsafe RL transitions are rejected from replay; hard safety rules are not represented as reward penalties.
- GAN training uses only bounded numeric telemetry vectors normalized to `[-1, 1]`.
- Tarpit leases are in-memory, capped by count and lifetime, and do not hold network connections.
- Attribution reports technical principal references, not natural-person identity or culpability.
- The quantum module is a classical simulator, not a quantum computer.
- Cryptographic primitives are not invented here. The event ledger's hash chain is not a substitute for externally signed/WORM audit storage.

## Limitations

No code can guarantee maximum security. Production deployment requires a threat model, independent review, host-enforced isolation, secure identity/key management, monitored release provenance, persistence semantics, integration tests, and incident response. These reference components are not independently audited and are not suitable for safety-critical decisions.

## Unit-test baseline

The reference package currently passes 38 unit tests locally. The tests cover policy ordering, local active-defense dispatch, event-chain integrity and lineage, technical-principal attribution boundaries, bounded decoy leases, Tor destination policy, anomaly detectors, shielded Double DQN training, telemetry-only GAN generation, and Bell-pair simulation. The CI workflow reruns the suite across supported Python versions.
