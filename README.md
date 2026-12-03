# PACF

PACF is an **adaptive computation architecture**. Its primary purpose is to reduce unnecessary computation and data movement, distribute necessary work across eligible resources, and improve execution plans without weakening correctness.

**PACF Core is organized into the four foundations and the shared interface layer shown below.** The directory order and responsibility names follow the architecture map.

## PACF Core structure

1. **[Compute Foundation — 計算基盤](compute/README.md)**  
   Compute Core / CNF / Stationary Data Architecture. Owns computation contracts, necessity checks, result reuse, locality, resource placement, execution, and measurement.

2. **[Intelligence Foundation — 知能基盤](intelligence/README.md)**  
   Adaptive Intelligence Core (AIC) / World Model / Deep RL. Owns bounded planning, evaluation, learning data, and future adaptive models. World Models and deep-RL training remain staged capabilities, not currently implemented features.

3. **[Trust Foundation — 信頼性基盤](trust/README.md)**  
   Security / Auto Recovery. Owns admission, authority boundaries, risk controls, recovery state transitions, artifact validation, and independently authorized recovery actions.

4. **[Causal Foundation — 因果基盤](causal/README.md)**  
   Causal Data Fabric / Causal Inference. Owns dependency graphs, impact radius, recompute frontiers, and future causal-inference work. Unverified hypotheses never replace proof or correctness checks.

5. **[Common Interface & Integration Control — 共通インターフェース・統合制御](interface/README.md)**  
   Shared Protocol / Integration Layer / native boundary contracts. Owns versioned cross-foundation contracts and composition. It is not a fifth foundation and does not own computation, learning, or trust policy.

## Priority and authority

- **Computation is PACF's primary objective.** Optimize computation and data movement while preserving task semantics, correctness, freshness, precision, and resource constraints.
- **Trust remains independent.** Applications, planners, and learned models cannot self-authorize or modify trust roots.
- **Intelligence is advisory.** It may propose finite, eligible plans; deterministic gates and Compute Core verification remain authoritative.
- **Causal hypotheses require evidence.** Correlation, generated explanations, and model predictions are not causal proof.
- **Integration is one-way composition.** Foundations interact through shared contracts and injected adapters; they do not import each other's private implementation packages.

A specification is not an implementation. Each capability is reported as implemented only after tests and reproducible measurements demonstrate its exit criteria.

## Project boundaries

PACF is independent of PStudio. The projects have separate repositories, code, roadmaps, and implementation status.

See [Architecture](docs/ARCHITECTURE.md), [Roadmap](docs/ROADMAP.md), and [Architecture Decision Records](adr/).
