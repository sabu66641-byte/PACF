# Contributing to PACF

Thank you for helping develop PACF. PACF is an independent research project; keep its scope and repository separate from PStudio.

## Before proposing implementation

1. Read the project [README](README.md), [Architecture](docs/ARCHITECTURE.md), and relevant specifications.
2. State the problem, intended behavior, assumptions, and non-goals.
3. Identify correctness risks, data movement, synchronization costs, and PACF's own overhead.
4. Prefer a small, measurable experiment over a broad unverified implementation.

## Engineering expectations

- Do not describe a proposed capability as implemented.
- Preserve a correctness-first fallback.
- Make approximation opt-in and bounded by an explicit contract.
- Never skip work based only on a heuristic when correctness depends on it.
- Measure against the same workload without PACF.
- Report hardware, runtime, workload, warm-up, repetitions, and statistical summaries.
- Track memory, CPU/GPU overhead, transfer volume, latency, and idle footprint.
- Keep the core minimal; optional capabilities should not be loaded without need.
- Avoid adding dependencies without documenting their size, role, and alternatives.

## Changes

Use focused changes with clear commit messages. Include tests or a reproducible experiment for behavior changes. Document limitations and rollback behavior.

## Project boundary

Do not merge PStudio-specific engine or renderer code into PACF merely because it could be a future integration target. Any cross-project integration must be explicit, separately specified, and tracked in both projects without conflating their implementation status.
