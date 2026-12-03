# PACF Integration Layer

This package is the shared Interface & Integration Control layer for the four foundations. It is not a fifth foundation and does not own computation, learning, trust policy, or causal truth.

## Composition

- `PACFRuntime`: Trust Foundation admission first, then explicit host-adapter capability matching, then Compute Foundation execution.
- `HostExecutionAdapter`: stable extension contract for resource mapping, isolation, cancellation capabilities, counters, and concurrency.
- `BaselineHostAdapter`: in-process Python reference for the logical `host:python` resource. It is cooperative-only and declares `hard_cancel=False`.
- `InProcessCoreBus`: synchronous, bounded protocol round-trip routing. No worker threads, hidden queue, or network listener.
- `FanoutTelemetrySink`: tries every configured destination and reports combined failure after all attempts.
- `ComputeTelemetryToAIC` + `AdaptiveTelemetryEndpoint`: routes Compute Foundation telemetry to Intelligence Foundation for bounded feature conversion and an advisory planner decision.

## Dependency direction

```text
interface/protocol (shared leaf)
  ├── compute
  ├── intelligence
  ├── trust
  ├── causal
  └── interface/integration (thin composition)
```

The four foundations never import Integration or one another's private package implementation. They interact through versioned protocol records and injected ports. Integration is the only composition layer.

## Trust and runtime limits

The caller-supplied request envelope is not identity proof. The reference grant path relies on the injected host identity provider and Trust Foundation's deterministic scope check. For opaque `PermissionTokenRef` admission, an injected `HostPermissionVerifier` is mandatory; it must use host-held trust material to verify issuer, signature, audience, revocation, and caller/session binding. If the verifier is absent, throws, or rejects, execution is not called. PACF does not ship signing keys or a production crypto/key-management backend. Intelligence Foundation / AIC risk signals can place a request on review hold but cannot grant permission.

The bus source label is not an authenticated identity. Production transports must add host-bound authentication, replay protection, authorization, durable delivery, and back-pressure. The included baseline adapter cannot terminate arbitrary blocking Python code; a process/native adapter must implement and truthfully declare hard cancellation. This package does not yet implement remote networking or physical CPU/GPU execution.

## Install and test

Install packages in dependency order for the monorepo:

```bash
python -m pip install --no-deps -e ../protocol
python -m pip install --no-deps -e ../../compute
python -m pip install --no-deps -e ../../trust
python -m pip install --no-deps -e ../../intelligence
python -m pip install --no-deps -e ../../causal
python -m pip install --no-deps -e .
python -X faulthandler -m unittest discover -s tests -v
```

All runtime packages use the Python standard library only; packaging declares the internal package dependencies for normal external installation.
