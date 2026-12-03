# PACF Integration Layer

This package is the thin composition layer for the three existing Cores. It is not a fourth Core and does not own computation, authorization policy, or learning.

## Composition

- `PACFRuntime`: Security Core admission first, then explicit host-adapter capability matching, then Compute Core execution.
- `HostExecutionAdapter`: stable extension contract for resource mapping, isolation, cancellation capabilities, counters, and concurrency.
- `BaselineHostAdapter`: in-process Python reference for the logical `host:python` resource. It is cooperative-only and declares `hard_cancel=False`.
- `InProcessCoreBus`: synchronous, bounded protocol round-trip routing. No worker threads, hidden queue, or network listener.
- `FanoutTelemetrySink`: tries every configured destination and reports combined failure after all attempts.
- `ComputeTelemetryToAIC` + `AdaptiveTelemetryEndpoint`: routes CC telemetry to AIC for bounded feature conversion and an advisory planner decision.

## Dependency direction

```text
protocol (shared leaf)
  ├── core
  ├── security
  ├── adaptive
  └── integration (depends on all three)
```

The Cores never import Integration or one another's package implementation. They interact through versioned protocol records and injected ports.

## Trust and runtime limits

The caller-supplied request envelope is not identity proof. The reference grant path relies on the injected host identity provider and Security Core's deterministic scope check. For opaque `PermissionTokenRef` admission, an injected `HostPermissionVerifier` is mandatory; it must use host-held trust material to verify issuer, signature, audience, revocation, and caller/session binding. If the verifier is absent, throws, or rejects, execution is not called. PACF does not ship signing keys or a production crypto/key-management backend. AIC risk signals can place a request on review hold but cannot grant permission.

The bus source label is not an authenticated identity. Production transports must add host-bound authentication, replay protection, authorization, durable delivery, and back-pressure. The included baseline adapter cannot terminate arbitrary blocking Python code; a process/native adapter must implement and truthfully declare hard cancellation. This package does not yet implement remote networking or physical CPU/GPU execution.

## Install and test

Install packages in dependency order for the monorepo:

```bash
python -m pip install --no-deps -e ../protocol
python -m pip install --no-deps -e ../core
python -m pip install --no-deps -e ../security
python -m pip install --no-deps -e ../adaptive
python -m pip install --no-deps -e .
python -X faulthandler -m unittest discover -s tests -v
```

All runtime packages use the Python standard library only; packaging declares the internal package dependencies for normal external installation.
