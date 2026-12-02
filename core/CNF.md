# CNF — Computational Necessity Field

**Status:** specification draft; not implemented.

## Purpose

CNF decides whether a requested computation must run, can reuse a valid result, can be reduced under an explicit contract, or must use the baseline executor.

CNF is a proof-gated decision mechanism, not a prediction engine that is allowed to silently skip work.

## Decision outcomes

- `EXECUTE_EXACT`: run the reference-compatible exact path.
- `REUSE_VALID_RESULT`: reuse a result whose complete validity conditions are satisfied.
- `EXECUTE_REDUCED`: execute an explicitly permitted subset or resolution.
- `EXECUTE_APPROXIMATE`: use only a task-authorized approximation with a measurable error bound.
- `REJECT_OR_FALLBACK`: reject an invalid request or use the safe host/baseline path.

## Computation Elimination Proof

A skip/reuse decision must carry a verifiable proof record containing:

1. Task type and semantic version.
2. Identity and version of every relevant input.
3. Identity/version of every dependency that can affect the output.
4. Output contract and consumer requirements.
5. Validity window and invalidation conditions.
6. Provenance of the candidate prior result.
7. The exact rule that permits reuse or elimination.
8. Proof checker version and decision timestamp/epoch.

A cache hit, matching filename, timestamp similarity, or model confidence is not sufficient by itself.

## Invalidation

Invalidate a proof when any relevant input/dependency changes, the task semantics change, the validity window expires, the result is corrupted, an upstream trust state changes, or the consumer asks for a stricter contract.

Unknown dependency state means **not proven valid**.

## Lightweight implementation direction

Use compact identifiers and version tokens; avoid retaining full dependency graphs in the always-resident core. Materialize only the relevant proof scope, then release transient metadata. Cache proof summaries only while their invalidation rules remain enforceable.

## Security and failure behavior

- Treat task metadata and cache metadata as untrusted until validated.
- Never let an external task provide its own trusted proof checker or alter trust policy.
- Bound proof size, traversal depth, time, and memory.
- If checking is inconclusive, execute the baseline path.
- Record why a skip occurred so it can be audited and reproduced.

## Validation criteria

A future implementation must show that every skipped computation has an auditable proof and produces the same result as the reference executor for the supported task class. Adversarial tests must cover stale versions, missing dependencies, hash collisions at the identity layer, corrupted cache entries, expired results, and task-version changes.
