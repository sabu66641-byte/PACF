# Safe Self-Evolving Architecture

**Status:** specification draft; not implemented.

## Purpose

Improve PACF execution plans using measured feedback while keeping every change bounded, inspectable, and reversible.

Self-evolution changes declarative plans and policy parameters within approved limits. It does not mean unrestricted self-modifying code. A constrained reinforcement-learning controller may propose candidates, but it is not the authority that validates or activates them.

## Candidate lifecycle

`OBSERVE → PROPOSE → STATIC_CHECK → ISOLATED_REPLAY → COMPARE → APPROVE → CANARY → ADOPT`

Any failed or inconclusive stage transitions to `REJECTED` or `ROLLED_BACK`.

## Architecture Mutation Engine

The candidate generator may propose changes to:
- task placement,
- scheduling order within declared dependencies,
- cache/reuse policy within correctness proofs,
- bounded resource allocation,
- optional module activation,
- topology configuration,
- selection among task-authorized redundancy profiles.

It must not generate arbitrary privileged scripts, bypass permission checks, alter trust roots, weaken correctness contracts, or change its own validation authority.

## RL integration

See [Constrained Reinforcement Learning](REINFORCEMENT_LEARNING.md). The learner may select only from a finite, statically approved set of reversible action templates. All proposals pass through an independent deterministic safety shield. The shield and its policy are not trainable by the learner.

The learner is disabled or falls back to the deterministic baseline when state is out of distribution, telemetry is untrusted, inference exceeds its resource budget, or model integrity cannot be verified.

## Validation gate

A candidate must pass:
1. schema and policy validation,
2. capability/permission validation,
3. deterministic or controlled replay on representative workloads,
4. reference-output comparison and correctness checks,
5. latency, memory, energy, and data-movement comparison,
6. PACF-overhead, redundancy overhead, and idle-footprint comparison,
7. bounded canary observation with rollback readiness.

A performance gain is accepted only when it is reproducible and no correctness, safety, or resource invariant regresses.

## Provenance and rollback

Every adopted plan has a unique version, parent plan, generation reason, model/policy version if relevant, test workload references, validation results, approval policy, and rollback target. The active plan is selected atomically. Failed adoption restores the previous known-good plan.

## Validation criteria

Test adversarial telemetry, corrupted candidate records, repeated oscillating plans, invalid policy requests, process restart during adoption, reward hacking, distribution shift, policy poisoning, and rollback. Demonstrate that the candidate system cannot grant itself new privileges or bypass its independent validator.
