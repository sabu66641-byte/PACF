# Initial Task Model

**Status:** draft specification; not yet implemented.

PACF needs a common description of work that does not assume a particular OS, GPU API, programming language, or application domain.

## 1. Task

A task is a bounded unit of work with:

- stable task type identifier,
- versioned input references,
- declared dependencies,
- output schema and publication rules,
- correctness class,
- precision/error contract,
- deadline or freshness policy where relevant,
- resource and placement constraints,
- cancellation and fallback behavior.

A task description is declarative metadata. It is not executable code by itself.

## 2. Inputs and dependency identity

Each input reference should identify:
- authoritative owner or source,
- stable identity,
- content/version token,
- relevant range or partition,
- consistency requirements.

A cache key alone is not proof of validity. Reuse requires all relevant input and dependency versions plus task semantics to match.

## 3. Output contract

An output contract declares:
- expected schema,
- exactness or permitted approximation,
- measurable error metric and maximum bound,
- temporal validity / freshness,
- whether provisional publication is allowed,
- whether corrections may be published,
- whether output is externally observable or state-authoritative.

If a contract is absent or ambiguous, PACF must choose the conservative exact execution path or reject the optimization.

## 4. Correctness classes

Initial conceptual classes:

- **Exact:** output must match the task's defined reference semantics.
- **Bounded approximation:** deviations are allowed only under a declared metric and bound.
- **Provisional:** an early result may be exposed under explicit rules before verification.
- **Advisory:** result informs a consumer but does not authoritatively mutate critical state.

These are semantic categories, not a universal numerical accuracy scale.

## 5. Result lifecycle

Proposed states:

`Requested → Validated → Executing → (Provisional) → Verified → Published`

A result may instead be `Rejected`, `Expired`, `Cancelled`, or `Recomputed`.

A provisional result is not automatically authoritative. Consumers must know its state and contract.

## 6. Reuse and elimination

A result can be reused only if:
1. task semantics and version match,
2. every relevant input and dependency version is valid,
3. validity window has not expired,
4. output satisfies the current consumer's contract,
5. no invalidation event has occurred.

A task can be eliminated only if the same proof obligations are met or the task explicitly permits an equivalent reduced computation.

## 7. Resource placement

Placement decisions should compare total expected cost, including:
- compute time,
- data transfer bytes and latency,
- synchronization,
- memory pressure,
- energy,
- queueing and contention,
- failure/recovery cost,
- PACF's own decision overhead.

A faster device is not automatically the best placement.

## 8. Open design questions

- How should task identity be represented across languages?
- Which dependency graph operations are required in the minimum core?
- How are cancellation and partial results represented?
- What is the smallest useful capability-negotiation interface?
- How can contracts be expressive without making the core large?
