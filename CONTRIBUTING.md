# Contributing to PACF

PACF is an independent computation-architecture project. Keep it separate from PStudio.

## Before implementation

1. Read the [Compute Core](core/README.md), [Security Core](security/README.md), and [Roadmap](docs/ROADMAP.md).
2. State the intended behavior, assumptions, correctness contract, and non-goals.
3. Identify compute, transfer, synchronization, memory, and PACF overhead.
4. Prefer a small, measurable implementation over additional explanatory documents.

## Engineering expectations

- Put computational implementation in core/; do not treat Markdown as implementation.
- Put security-boundary implementation and tests in security/; keep host identity and permissions authoritative in the host OS/runtime.
- Keep optional experiments separate from the always-present core.
- Never skip work on a heuristic alone; reuse requires a verifiable proof record.
- Keep an exact deterministic baseline and safe fallback.
- Make approximation explicit and bounded by a task contract.
- Test correctness, failure behavior, resource bounds, and regressions.
- Measure against the same workload without PACF; report latency, memory, transfer, energy where measurable, and active/idle overhead.
- Do not describe a proposed capability as implemented or validated.

## Changes

Use focused changes and clear commit messages. Update code, tests, relevant CI, and the small set of canonical design documents together. Avoid duplicate specifications and unnecessary Markdown files. Include reproducible tests or experiments and document limitations and rollback behavior.

Do not merge PStudio-specific engine or renderer code into PACF without an explicit, separately reviewed integration decision.
