# PACF Core Technology

**Status:** architecture specifications; no runtime implementation is implied.

This directory records the root mechanisms that define PACF. It is deliberately separate from PStudio and from the security-governance documents in `security/`.

## Core decision cycle

```text
Task + Contract
    |
    v
CNF: Is work necessary and provably reusable?
    |
    v
Causal Data Fabric: What can this change affect?
    |
    v
Stationary Data: Where should data and compute reside?
    |
    v
Essence / Precision Gate: What is the minimum valid result?
    |
    v
CRP + TCF: Can a provisional result be verified in time?
    |
    v
Publish only while valid; otherwise refine or recompute
    |
    v
Telemetry -> bounded, validated plan evolution
```

This is a conceptual flow, not a requirement that every task execute every stage. The scheduler may bypass irrelevant stages only when the task contract permits it.

## Technology index

| Document | Root responsibility |
|---|---|
| [CNF](CNF.md) | Prove when computation can be reused, reduced, or omitted |
| [Causal Data Fabric](CAUSAL_DATA_FABRIC.md) | Track dependencies and change impact |
| [Stationary Data Architecture](STATIONARY_DATA_ARCHITECTURE.md) | Reduce unnecessary data movement and place compute near data |
| [Essence and Precision](ESSENCE_PRECISION.md) | Select the minimum information and precision allowed by the contract |
| [CRP and TCF](CRP_TCF.md) | Verify, refine, and assess temporal usefulness of results |
| [Precision Debt](PRECISION_DEBT.md) | Bound approximation error and trigger exact refinement |
| [Dynamic Hierarchy](DYNAMIC_HIERARCHY.md) | Adapt execution topology without a permanent central bottleneck |
| [Safe Self-Evolution](SELF_EVOLUTION.md) | Validate and adopt bounded execution-plan improvements |

## Global constraints

1. Correctness and declared task semantics take precedence over resource savings.
2. No heuristic alone may authorize skipping work.
3. Every optimization defines validity, invalidation, resource budgets, fallback, and measurable evidence.
4. PACF must account for its own CPU, memory, bandwidth, energy, and idle overhead.
5. Untrusted task metadata is never executable authority.
6. Optional capabilities are demand-loaded; the core remains small.
7. Every change that affects execution behavior must be inspectable and reversible.

## Evidence labels

- **Concept:** research idea.
- **Specified:** behavior and constraints documented.
- **Prototyped:** code exists, but validation is incomplete.
- **Validated:** reproducible tests support the stated behavior.

All documents here are currently **Specified/Conceptual**. Nothing in this directory means the subsystem is implemented or production-secure.
