# PACF Architecture — Three Core Model

PACF has three independent core responsibilities with an explicit priority hierarchy:

1. **Compute Core — primary purpose:** eliminate unnecessary work, minimize data movement, and execute necessary computation under correctness, precision, time, and resource contracts.
2. **Security Core — indispensable trust foundation:** validate host-backed authority, protect boundaries and results, and retain independent control over security-sensitive operations.
3. **Adaptive Intelligence Core (AIC) — adaptation and recovery:** improve computational decisions through constrained learning and coordinate verifiable, reversible recovery proposals.

```text
                  Application / Workload
                           |
                           v
       +------------------------------------------+
       | SECURITY CORE                            |
       | request / authority / boundary checks    |
       +--------------------+---------------------+
                            |
             +--------------+---------------+
             |                              |
             v                              v
+---------------------------+   +---------------------------+
| COMPUTE CORE (PRIMARY)    |<->| ADAPTIVE INTELLIGENCE CORE|
| contract -> CNF -> causal |   | policy / replay / recovery|
| placement -> execute      |   | proposal / evaluation      |
| verify -> publish         |   | no direct trust authority |
+-------------+-------------+   +-------------+-------------+
              |                               |
              +---------------+---------------+
                              v
       +------------------------------------------+
       | SECURITY CORE + TRUSTED HOST ADAPTERS    |
       | independent validation / fencing / audit|
       +--------------------+---------------------+
                            v
                    Host OS / Runtime
```

The diagram is a logical relationship, not a claim that every adapter or distributed execution path exists. Security Core remains an independent cross-cutting authority boundary; AIC cannot grant permissions, weaken correctness, issue trusted recovery credentials, or directly promote artifacts.

## Shared inter-Core protocol

`protocol/` は3つのCoreが共有するバージョン付きスキーマです。Command、host-issued permission-token reference、authorization/result status、risk assessment、telemetry eventを定義します。トークン参照にbearer secretを埋め込まず、権限の発行・署名検証はSecurity Coreとtrusted host adapterの責務です。

CCは構造化TelemetryEventを発行し、AICはそのイベントから限定された数値特徴を作成します。SCはRiskScorer pluginからスコアを受け取れますが、AICのスコアは権限を付与せず、確定的な認可ルールを上書きしません。高リスク・期限切れ・信頼できない評価は実行許可ではなくreview holdへ送ります。


## Integration Layer and dependency direction

`integration/` is a thin composition package, not a fourth Core. The dependency graph is intentionally one-way:

```text
                 PACF Integration Layer
           /             |             \
       Protocol         CC             SC
          |                              |
          +------------------------------+
                         |
                         AIC
```

Protocol is the shared leaf dependency; CC, SC, and AIC depend on Protocol; Integration depends on those packages and owns composition. No Core imports Integration, and no Core imports another Core's implementation package. Cross-Core interaction uses Protocol records and injected adapter interfaces.

- `InProcessCoreBus` encodes and decodes every record through the shared wire codec, applies a strict message-size limit, and dispatches synchronously without a background queue.
- `PACFRuntime` enforces SC admission before calling a host execution adapter. The adapter must advertise the authorized resource; the runtime rejects a mismatch before execution.
- `HostExecutionAdapter` exposes API version, resources, isolation boundary, cancellation capability, metrics, and concurrency as an explicit contract. The included Python baseline adapter is in-process and does **not** offer hard cancellation.
- `FanoutTelemetrySink` can persist CC metrics and route the same event to an AIC endpoint. AIC produces an advisory planner decision; it does not execute or authorize the next action.

The source label on an in-process message is routing metadata, not authenticated caller identity. A production transport must add host-bound authentication, replay protection, back-pressure, durable delivery, and independent authorization. The composition package provides no remote network service or physical device backend.

## Core contracts

- **Compute Core:** owns computation contracts, CNF, causal dependency analysis, placement, precision, execution, and result correctness.
- **Security Core:** owns host-backed identity/capability validation, security policy, trusted provenance, fencing authority, and audit guarantees.
- **AIC:** owns policy interfaces, bounded learning data, candidate-plan evaluation, anomaly-informed recommendations, and recovery state-machine proposals. Side effects require separately authorized host/Security Core adapters.

## Data and control flow

1. Security Core validates the request boundary and host-derived authority.
2. Compute Core evaluates the computation contract and produces a deterministic baseline plan.
3. AIC may propose a finite, schema-validated alternative using bounded observations.
4. An independent deterministic shield rejects actions outside the already-authorized, contract-valid action set.
5. Compute Core validates and executes the selected plan; CNF proof obligations and exact fallback remain authoritative.
6. Results pass independent integrity, freshness, provenance, and publication checks.
7. AIC may propose recovery transitions after corroborated health events; Security Core/host adapters independently authorize and perform each side effect.

## Non-negotiable boundaries

- Correctness, authorization, ownership, and freshness are hard constraints, never reward weights.
- AIC policy output is untrusted input, including output from an internally hosted model.
- Statistical anomaly scores alone cannot authorize fencing, destructive actions, or promotion.
- Recovery artifacts require independently trusted provenance, integrity, compatibility, and freshness checks.
- A deterministic baseline and rollback path remain available.
- The host OS/runtime retains final authority for process identity, memory isolation, permissions, privileged operations, and device access.

See [Compute Core](../core/README.md), [Security Core](../security/README.md), and [Adaptive Intelligence Core](../adaptive/README.md) for implementation boundaries.
