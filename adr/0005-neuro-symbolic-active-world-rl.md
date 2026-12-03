# ADR 0005: Neuro-Symbolic Active World-RL as a constrained AIC research track

- **Status:** Accepted research direction; evaluation foundation implemented, advanced models deferred
- **Date:** 2026-12-03

## Context

The proposed AIC evolution combines a symbolic-latent world model, causal reasoning, bounded counterfactual planning, information-gain-driven curriculum, optional language reasoning, and deep reinforcement learning. These techniques may improve PACF planning, but they can also add substantial compute, memory, data movement, and failure modes.

PACF's primary objective remains reducing unnecessary computation and data movement while preserving correctness. AIC is advisory and must not become a second authority or make its own overhead invisible.

## Decisions

1. Establish Neuro-Symbolic Active World-RL as an optional research track inside the Intelligence Foundation, not an additional foundation and not a replacement for the Compute Foundation.
2. Require the complete decision-to-result measurement window to include AIC feature extraction, policy inference, world-model prediction, planning/search, verification, data movement, and execution overhead.
3. Keep correctness, contract validity, dependency freshness, resource limits, identity, permissions, and publication conditions as hard gates outside reward functions.
4. Treat world-model outputs as predictions, counterfactuals as simulations, and LLM-generated causal explanations as hypotheses. None may satisfy CNF proof obligations or independently authorize an action.
5. Admit only finite candidate actions already approved by Compute Foundation and Trust Foundation. Begin with bounded top-K evaluation; add MCTS only when measured net value justifies the search overhead.
6. Use task utility and intrinsic learning progress/information gain as separately recorded signals. Do not use raw prediction error alone as curiosity reward, and do not abolish the task objective.
7. Keep elapsed time, CPU, transfer bytes, peak memory, and energy as separate measured objective dimensions initially. Introduce scalar reward weights only through an explicit, versioned, empirically calibrated profile.
8. Keep unknown telemetry unknown. Do not replace missing measurements with zero.
9. Use domain-specific priors. PACF system invariants are universal constraints; physical laws apply only to a corresponding physical-simulation workload.
10. Keep LLMs and ML frameworks optional and demand-loaded. They cannot directly execute actions, modify trust roots, or write trusted causal/proof records.
11. Roll out through offline evaluation, shadow mode, bounded canary, and rollback, retaining a deterministic baseline throughout.
12. Treat Render Free as a constrained API/light-inference host, not a continuous deep-RL training or large-model serving environment.

## Consequences

- The first implementation can improve evaluation quality without introducing a mandatory ML dependency.
- AIC can learn from valid negative outcomes while excluding incorrect or contract-invalid candidates.
- Pareto comparison avoids inventing trade-off weights before representative cost measurements exist.
- World models, causal interventions, MCTS, curiosity, LLM integration, and neural training remain incomplete until their own measurable exit criteria pass.