# ADR 0003: Three Core Architecture with Adaptive Intelligence Core

- **Status:** Superseded by ADR 0006; retained as historical decision record
- **Date:** 2026-12-03

## Supersession note

The original three-Core grouping is no longer the repository's organizing architecture. ADR 0006 replaces it with four foundations—Compute, Intelligence, Trust, and Causal—plus the shared Interface & Integration Control layer. The correctness, authority, and deterministic-fallback constraints in this record remain in force; Auto Recovery is now owned by the Trust Foundation, while AIC remains advisory.

## Original context

PACF needs a clear separation between computation, trust enforcement, and system adaptation. Deep reinforcement learning and autonomous recovery are important parallel development areas, but neither may override correctness or host authority.

## Decision

1. Retain **Compute Core** as PACF's primary purpose and computational engine.
2. Retain **Security Core** as an indispensable, independent, cross-cutting trust foundation. It is not the product's primary objective.
3. Establish **Adaptive Intelligence Core (AIC)** as the third core, responsible for constrained learning interfaces, adaptive planning, bounded experience data, health-informed recommendations, and recovery coordination.
4. AIC may propose only finite, schema-validated actions over resources and operations already authorized and deemed eligible by the other cores.
5. AIC cannot grant permissions, modify trust roots, weaken correctness contracts, bypass CNF proof requirements, or directly perform privileged recovery actions.
6. Keep deterministic planning, independent safety shielding, offline/replay evaluation, shadow mode, bounded canary, and rollback as mandatory safeguards.
7. Keep ML frameworks optional and demand-loaded. The initial package must remain standard-library-only.
8. Recovery proposals require independent Security Core/host authorization and verification before any side effect.

## Initial implementation scope

The AIC Python reference package provides bounded planner schemas, a policy adapter protocol, deterministic action shielding, a bounded in-memory replay buffer, and a finite recovery proposal state machine. It does not include a trained deep-RL model, optimizer/training loop, persistent replay store, host recovery adapter, or production self-healing executor.

## Consequences

- The three core responsibilities are independently testable and have explicit authority boundaries.
- Compute remains the primary objective; AIC improves it without becoming an unconstrained controller.
- Model and recovery integration add testing and telemetry costs, which must be measured before deployment.
- No performance, reliability, or security improvement is assumed until benchmarks and fault-injection tests demonstrate it.
