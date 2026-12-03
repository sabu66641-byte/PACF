# Contributing to PACF

PACF is an independent computation-architecture project. Keep it separate from PStudio.

## Before implementation

1. Read the [Compute Foundation](compute/README.md), [Trust Foundation](trust/README.md), and [Roadmap](docs/ROADMAP.md).
2. State the intended behavior, assumptions, correctness contract, and non-goals.
3. Identify compute, transfer, synchronization, memory, and PACF overhead.
4. Prefer a small, measurable implementation over additional explanatory documents.

## Four foundations and shared interface

Preserve the repository layout and responsibility order in README.md: compute/, intelligence/, trust/, causal/, then interface/. Do not reintroduce a combined three-Core directory layout. The common interface is the composition boundary, not another foundation.

## Engineering expectations

- Put computation contracts, CNF, locality, placement, execution, and measurements in compute/; keep Causal Data Fabric in causal/.
- Put admission, trust, and recovery-state implementation in trust/; keep host identity and permissions authoritative in the host OS/runtime.
- Keep intelligence experiments and optional learned models in intelligence/; keep cross-foundation schemas and composition in interface/.
- Never skip work on a heuristic alone; reuse requires a verifiable proof record.
- Keep an exact deterministic baseline and safe fallback.
- Make approximation explicit and bounded by a task contract.
- Test correctness, failure behavior, resource bounds, and regressions.
- Measure against the same workload without PACF; report latency, memory, transfer, energy where measurable, and active/idle overhead.
- Do not describe a proposed capability as implemented or validated.

## Changes

Use focused changes and clear commit messages. Update code, tests, relevant CI, and the small set of canonical design documents together. Avoid duplicate specifications and unnecessary Markdown files. Include reproducible tests or experiments and document limitations and rollback behavior.

Do not merge PStudio-specific engine or renderer code into PACF without an explicit, separately reviewed integration decision.
