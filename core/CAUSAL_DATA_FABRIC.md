# Causal Data Fabric

**Status:** specification draft; not implemented.

## Purpose

Represent which data and computations causally influence which outputs, so a change can trigger the smallest *correct* recomputation region.

The fabric models causal dependencies, not merely file ownership or object references.

## Core concepts

- **Causal Node:** a versioned input, intermediate, task, or output.
- **Dependency Edge:** a typed, versioned relation stating that one node may influence another.
- **Impact Radius:** the conservative set of downstream results that may be affected by a change.
- **Causal Compression:** a compact description of changed identities, versions, ranges, and affected regions; authoritative source data remains available.
- **Recompute Frontier:** the boundary between valid reusable results and work that must be recomputed.

## Change propagation

1. Accept a change event with authenticated source identity and version.
2. Validate ordering and reject stale or duplicate events where applicable.
3. Resolve affected dependency edges.
4. Compute a conservative impact radius.
5. Mark affected cached results invalid before any reuse decision.
6. Recompute the required frontier and validate its outputs.
7. Publish only results whose dependency versions still match.

An overestimated impact radius costs performance. An underestimated one can produce incorrect output. The design therefore prefers conservative invalidation.

## Causal Compression constraints

A compressed change record may omit redundant detail only if the receiver can reconstruct the affected dependency semantics. It must retain stable identifiers, version transitions, range/partition scope, and provenance. Compression is not permission to discard source truth or security-relevant context.

## Scale and resource limits

Bound graph depth, fan-out, node count per task, update queue size, and retained history. Large graphs should be partitioned and materialized on demand. Expired graph segments can be compacted only after required invalidation and audit obligations are preserved.

## Failure behavior

If dependency history is missing, reordered beyond the supported window, or cannot be authenticated, mark the affected scope unknown and run a safe full or wider recomputation. Never treat missing edges as proof that no impact exists.

## Validation criteria

Test change propagation against a full-recompute oracle. For every generated mutation, the selected frontier must include every output that the reference model says could change. Measure graph maintenance overhead as well as saved computation.
