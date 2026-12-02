# CRP — Continuous Refinement Pipeline and TCF — Temporal Computation Fabric

**Status:** specification draft; not implemented.

## Purpose

CRP manages refinement from an allowed provisional result toward a verified result. TCF determines whether a result is still useful and valid when it becomes available. They are complementary: computational precision alone does not guarantee temporal usefulness.

## Result states

`REQUESTED → VALIDATED → EXECUTING → PROVISIONAL → VERIFIED → PUBLISHED`

Alternative terminal or side states include `EXPIRED`, `REJECTED`, `CANCELLED`, and `RECOMPUTED`. Not every task uses every state.

## CRP stages

1. **Instant Approximation:** produce an early result only when the contract allows it. Attach confidence information, error bounds, dependency versions, provenance, and validity metadata.
2. **Async Verification:** verify against authoritative inputs/reference semantics within an explicit resource budget.
3. **Progressive Compute Continuation:** continue from stored intermediate state only when the algorithm has a valid resumable continuation contract.
4. **Silent Reconciliation:** keep the visible provisional result unchanged only when the verified difference is inside the declared contract and no authoritative correction is required.
5. **Adaptive Correction:** refine or selectively recompute according to task semantics. Numeric delta application is not assumed valid for nonlinear, stateful, or path-dependent computations.

## TCF temporal checks

At publication time, validate:

- input and dependency versions still match,
- the result has not passed its validity window,
- its deadline/freshness contract is satisfied,
- its consumer still needs the result,
- the result's authority level permits publication.

A mathematically precise result can be operationally stale. Stale results must be discarded, retained only for history, or used to inform a new computation—not presented as current.

## Resource and isolation limits

Async work has bounded CPU/GPU time, memory, queue depth, and concurrency. It must yield or cancel when foreground work or host stability is threatened. Verification runs in a separate authority context and cannot mutate protected state simply because it is a verifier.

## Failure behavior

If verification cannot finish before the deadline, return the contract-permitted provisional result with its status clearly marked, or return no result/use the baseline. Never silently promote an unverified value to authoritative status.

## Validation criteria

Test stale-result rejection, invalidation during verification, cancellation, resource starvation, nonlinear reconciliation, and foreground interference. Measure p50/p95/p99 latency where meaningful, error, memory, and PACF overhead.
