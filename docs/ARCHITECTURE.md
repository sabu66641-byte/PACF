# PACF Architecture — Four Foundations and Shared Interface

PACF Core follows the exact hierarchy used in the repository README and architecture map:

1. **Compute Foundation — 計算基盤:** Compute Core / CNF / Stationary Data Architecture.
2. **Intelligence Foundation — 知能基盤:** Adaptive Intelligence Core (AIC) / World Model / Deep RL.
3. **Trust Foundation — 信頼性基盤:** Security / Auto Recovery.
4. **Causal Foundation — 因果基盤:** Causal Data Fabric / Causal Inference.
5. **Common Interface & Integration Control — 共通インターフェース・統合制御:** shared Protocol and Integration Layer.

The fifth item is the common integration boundary, not an additional foundation.

```text
                         PACF Core
                            |
      +---------------------+---------------------+
      |                     |                     |
      v                     v                     v
+---------------+   +----------------+   +----------------+
| COMPUTE       |   | INTELLIGENCE    |   | TRUST          |
| FOUNDATION    |   | FOUNDATION      |   | FOUNDATION     |
| Compute Core  |   | AIC / World     |   | Security       |
| CNF           |   | Model / DRL     |   | Auto Recovery  |
| Data Arch.    |   |                |   |                |
+---------------+   +----------------+   +----------------+
                            |
                            v
                   +----------------+
                   | CAUSAL         |
                   | FOUNDATION     |
                   | Causal Data    |
                   | Fabric /       |
                   | Inference      |
                   +----------------+
                            |
                            v
       +----------------------------------------------+
       | COMMON INTERFACE & INTEGRATION CONTROL       |
       | versioned Protocol / routing / host adapters |
       +----------------------------------------------+
                            |
                            v
                   Host OS / Runtime
```

The text diagram is a responsibility map, not a mandatory runtime call sequence. The common interface is the shared boundary for cross-foundation communication; it does not collapse the independent foundations into one package.

## Foundation ownership

### 1. Compute Foundation

Owns computation contracts, correctness classes, resource budgets, CNF and verified result reuse, stationary data/locality descriptors, resource placement, baseline execution, measurements, and benchmarks.

The deterministic exact path remains authoritative. A computation may be eliminated only when the relevant contract and proof checks permit reuse. AIC predictions, Causal Inference hypotheses, and heuristic scores cannot satisfy CNF proof obligations.

Implementation: compute/ (Python package import name: pacf_core).

### 2. Intelligence Foundation

AIC owns constrained observations, finite planner actions, independent policy shielding, experience replay, exact-result evaluation, bounded offline datasets, and future World Model / DRL integrations.

AIC is advisory. It cannot grant permissions, change correctness contracts, create eligible resources, alter the trust root, or directly execute privileged actions. Training, world-model prediction, MCTS, LLM reasoning, and autonomous curriculum are introduced only after their compute and memory overhead is shown to have positive net value.

Implementation: intelligence/ (Python package import name: pacf_adaptive).

### 3. Trust Foundation

Owns request admission, host-backed identity and permission verification contracts, risk gates, security policies, audit boundaries, and Auto Recovery orchestration.

RecoveryCoordinator emits bounded proposals and state transitions only. Fencing, restoring files, restarting services, artifact promotion, and other side effects require an independent trusted host adapter, fresh authorization, and artifact verification. AIC can provide evidence or advisory signals but cannot authorize recovery.

Implementation: trust/ (Python package import name: pacf_security; optional defensive research package remains separately scoped under trust/python/pacf-guard).

### 4. Causal Foundation

Owns the Causal Data Fabric: bounded dependency DAGs, versioned change events, transitive impact radius, and topological recompute frontiers. It is separated from Compute Core so that causal structure has one clear owner.

Causal Inference, intervention selection, and counterfactual causal validation are research extensions unless their implementations and tests exist. LLM explanations and observational correlations remain hypotheses. Unknown or stale dependency history requires conservative full recomputation.

Implementation: causal/ (Python package import name: pacf_causal).

## Common Interface & Integration Control

interface/ contains:

- protocol/: versioned wire records, schema, negotiation, conformance vectors, and telemetry contracts. Protocol is a shared leaf dependency.
- integration/: composition, synchronous routing, host adapter contracts, and telemetry fan-out. It may depend on all four foundations; foundations must not import Integration.
- runtime/native/: native boundary and sanitizer requirements for future host/runtime adapters.

The v1.0 protocol's existing CoreId values are wire-level compatibility identifiers. They do not dictate repository directory names or redefine the four-foundation ownership map.

## Dependency direction

```text
                     interface/protocol
                      (shared leaf)
           +-----------+-----------+-----------+
           |           |           |           |
           v           v           v           v
        compute   intelligence    trust      causal

       interface/integration imports the public contracts
       and injected adapters needed to compose the foundations.
       No foundation imports another foundation's private package.
       No foundation imports interface/integration.
```

Integration is deliberately thin. It owns composition, not business rules, computation policy, trust authority, causal truth, or the learning objective.

## End-to-end control boundaries

1. An application request reaches the host boundary and Trust Foundation admission.
2. Compute Foundation validates the computation contract and determines the deterministic baseline and CNF obligations.
3. Causal Foundation supplies validated dependency impact information where required; unknown history forces conservative handling.
4. Intelligence Foundation may propose an action only within the already admitted finite candidate set.
5. The independent deterministic safety and correctness gates validate the proposed plan.
6. Compute Foundation executes and verifies the result.
7. Trust Foundation and the host independently validate result integrity, provenance, publication, and any recovery side effects.
8. Measurements flow through the shared interface to bounded evaluation and future offline learning.

## Non-negotiable invariants

- Computation optimization is PACF's primary objective; security is an indispensable independent foundation.
- Correctness, authority, ownership, freshness, and resource limits are hard constraints, never reward weights.
- AI models and generated text are untrusted inputs, including internally hosted models.
- Causal explanations are hypotheses until independently tested.
- Unknown or stale dependency state falls back conservatively.
- Deterministic baseline, exact fallback, and rollback remain available.
- Host OS/runtime retains final authority for process identity, memory isolation, permissions, privileged operations, and device access.
- Measure PACF active and idle overhead; optimization is accepted only when net benefit is demonstrated.

See the individual foundation READMEs and docs/ROADMAP.md for implementation status and exit evidence.
