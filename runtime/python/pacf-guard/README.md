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

## Negative security regression tests

The package includes boundary-focused negative tests in `tests/test_security_regression.py`. They check that forbidden actions are rejected before dispatch, including:
- a low-privilege caller requesting an operation outside its capability;
- commands submitted outside the required validation/authorization order;
- unknown privilege-like command names and action IDs;
- failover without a verified/fenced standby and an explicit task contract;
- exact maximum payload acceptance and maximum-plus-one rejection;
- NUL/control characters in identifiers and metadata;
- pointer-like foreign objects rejected by type before dereference;
- invalid identity/policy types and malformed or oversized destination URLs.

Run the regression suite:

```bash
python -X faulthandler -m unittest discover -s tests -v
```

The tests validate the Python reference boundary only. The booleans in `DefenseContext` are test/adapter inputs, not authentication. Production identity and capabilities must be supplied by a trusted host adapter bound to the actual caller process/session.

## Coverage-guided fuzzing

The `fuzz/` directory contains Atheris targets (Atheris is a Python coverage-guided fuzzer built on libFuzzer) for defense requests, URL policy parsing, and audit/attribution metadata.

Install and run a short local session:

```bash
python -m pip install atheris==3.1.0
python fuzz/fuzz_defense.py fuzz/corpus/defense -max_total_time=60 -max_len=8192
python fuzz/fuzz_onion_policy.py fuzz/corpus/onion_policy -max_total_time=60 -max_len=8192
python fuzz/fuzz_traceback.py fuzz/corpus/traceback -max_total_time=60 -max_len=8192
```

CI runs short fuzz smoke tests on pull requests and a bounded nightly session for all three targets. Fuzzer crashes and reproductions are retained as CI artifacts. Fuzzing explores inputs; it does not prove that all inputs are safe.

```text
Python debug allocator / faulthandler != ASan / UBSan / TSan
```

Native sanitizers detect classes of native memory/undefined-behavior and concurrency defects. This package currently has no native C/C++ runtime, so native sanitizer coverage is explicitly pending rather than falsely marked passed.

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

The package currently contains 56 unit-test cases, including 15 dedicated negative security regression cases. The passing status for this expanded suite is determined by the active CI run, not inferred from the test count. The tests cover policy ordering, local active-defense dispatch, event-chain integrity and lineage, technical-principal attribution boundaries, bounded decoy leases, Tor destination policy, anomaly detectors, shielded Double DQN training, telemetry-only GAN generation, and Bell-pair simulation. The CI workflow reruns the suite across supported Python versions.
