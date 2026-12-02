# PACF Core Invariants

**Status:** cross-system requirements; formal proofs and executable enforcement are future work.

These invariants apply to all core systems, host adapters, optional modules, and future self-healing/self-evolving components.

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

## Recovery and change

11. Self-healing may restore only artifacts verified against an independent trust source.
12. Self-evolution cannot modify its own trust roots, independent validator, or permission policy.
13. Failed or inconclusive validation selects a known-safe baseline or stops safely.
14. Every adopted execution-plan change has provenance and a rollback path.
15. Destructive or privilege-widening recovery actions require explicit human approval.

## Resource safety

16. Every background operation has bounded CPU, memory, time, queue, and retry budgets.
17. PACF's own overhead and idle footprint are measured as part of total cost.
18. Failure to enforce a resource bound cancels or contains the optimization.
19. Recovery and monitoring cannot run as unbounded always-on work.

## Privacy and auditability

20. Secrets and private user data are excluded from normal telemetry and logs.
21. Security events record enough metadata for review without recording secret values.
22. Diagnostic retention and access are bounded and documented.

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
