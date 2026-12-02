# PACF Core Invariants

**Status:** cross-system requirements; formal proofs and executable enforcement are future work.

These invariants apply to all core systems, host adapters, optional modules, redundancy, anomaly detection, and future self-healing/self-evolving components.

## Correctness

1. No computation is omitted unless a valid proof or explicit task contract permits it.
2. No cached or provisional result is authoritative without satisfying its current consumer contract.
3. Unknown dependency, provenance, validity, or error state is treated conservatively.
4. Exact tasks remain exact; approximations require explicit permission and measurable bounds.
5. Stale results are never published as current.

## Authority and isolation

6. Task metadata cannot grant itself capabilities.
7. PACF cannot bypass host OS process, memory, device, or user permission boundaries.
8. Scheduling or moving a task cannot widen its authority.
9. One task epoch has at most one valid authority to publish authoritative output.
10. Untrusted data is not executable policy or code.

## Recovery, redundancy, and learning

11. Self-healing may restore only artifacts verified against an independent trust source.
12. Self-evolution cannot modify its own trust roots, independent validator, or permission policy.
13. Failed or inconclusive validation selects a known-safe baseline or stops safely.
14. Every adopted execution-plan change has provenance and a rollback path.
15. Destructive or privilege-widening recovery actions require explicit human approval.
16. A replica is never authoritative solely because it is reachable; version, epoch, freshness, integrity, and ownership must be validated.
17. A stale or fenced coordinator cannot publish authoritative results.
18. Duplicate execution of a side-effecting task requires idempotency, transactional deduplication, or an authoritative single-writer contract.
19. Anomaly scores cannot by themselves authorize destructive actions, permission changes, or trust-root changes.
20. A learned policy can select only pre-approved action templates and cannot alter the safety shield or task correctness contract.
21. Out-of-distribution state, failed model verification, or inference timeout selects the deterministic baseline.
22. Model weights, training data provenance, action schema, and policy versions are auditable and rollback-capable.

## Resource safety

23. Every background operation has bounded CPU, memory, time, queue, and retry budgets.
24. PACF's own overhead and idle footprint are measured as part of total cost.
25. Failure to enforce a resource bound cancels or contains the optimization.
26. Recovery, replication, monitoring, and learning cannot run as unbounded always-on work.
27. Redundancy level must satisfy the task's declared RPO/RTO and resource budget; it cannot be silently downgraded.

## Privacy and auditability

28. Secrets and private user data are excluded from normal telemetry, logs, and training sets.
29. Security events record enough metadata for review without recording secret values.
30. Diagnostic retention and access are bounded and documented.

## Enforcement model

Each invariant must eventually map to one or more of:
- API/type-level constraint,
- runtime guard,
- host-enforced permission,
- signature/provenance verification,
- deterministic test,
- fault-injection test,
- audit assertion.

A prose invariant is not proof of enforcement. The implementation roadmap must identify its enforcement point and test before claiming completion.
