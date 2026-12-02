# PACF

**PACF** is an independent research and engineering project exploring an adaptive computing foundation: a layer that reasons about whether work is necessary, what data is affected, where computation should happen, how much precision is required, and whether a result is still useful when it arrives.

> PACF is a separate project from PStudio. It is not PStudio's renderer, engine subsystem, or feature branch.

## Project status

**Stage:** Initial repository scaffold / concept-to-specification phase.

The repository currently establishes the project's identity, design principles, architecture notes, roadmap, and initial execution contracts. It does not yet contain a production runtime or validated performance claims.

All capabilities described as goals or proposals below are research targets, not implemented features.

## Vision

PACF aims to become a **Universal Execution Intelligence Layer** that can work beneath many kinds of applications—web applications, game engines, AI systems, simulations, and desktop software—while cooperating with the host operating system and its runtime APIs.

Its central question is not only:

> How can this computation run faster?

It is also:

> Does this computation need to run at all, what is the smallest correct work that satisfies the request, and where and when should that work happen?

PACF is not initially intended to replace an operating system. The practical direction is to integrate above existing OS/runtime facilities while preserving their security, compatibility, and hardware-access responsibilities.

## Core design principles

1. **Computational necessity:** avoid work only when its result can be safely proven unnecessary or reusable.
2. **Causal impact:** track which outputs can be affected by a change.
3. **Data locality:** reduce unnecessary data movement; move computation toward resident data when beneficial.
4. **Precision integrity:** adapt precision only within explicit correctness and error contracts.
5. **Temporal relevance:** consider deadlines, freshness, and whether late results remain useful.
6. **Adaptive distribution:** select execution placement based on total compute, transfer, synchronization, and energy costs.
7. **Safe evolution:** test candidate execution plans and retain rollback paths; do not permit uncontrolled self-modifying behavior.
8. **Lightweight core:** keep the always-present core small, load optional capabilities on demand, and measure PACF's own overhead.
9. **Platform independence:** keep the conceptual task model independent of a specific OS, GPU vendor, or application.

## Conceptual subsystems

| Subsystem | Responsibility |
|---|---|
| CNF — Computational Necessity Field | Decide whether work is necessary and whether reuse or safe elimination is valid |
| Causal Data Fabric | Represent dependencies, change impact, and compact causal updates |
| Stationary Data Architecture | Keep data resident and place compute near it where beneficial |
| Essence Gate / Multi-Resolution Essence | Select the information and precision required by a task contract |
| CRP — Continuous Refinement Pipeline | Produce provisional results and refine them asynchronously when safe |
| TCF — Temporal Computation Fabric | Track result freshness, deadlines, and temporal validity |
| Precision Debt Management | Track approximation error and trigger refinement or exact recomputation |
| Dynamic Hierarchy / Floating Core | Adapt execution topology without assuming a permanent central processor |
| Self-Evolving Architecture | Generate, validate, and safely adopt improved execution plans |

These names describe the current conceptual architecture. Their interfaces and boundaries may change as the design is tested.

## Repository map

```text
.
├── README.md
├── CONTRIBUTING.md
├── SECURITY.md
├── .gitignore
├── docs/
│   ├── ARCHITECTURE.md
│   └── ROADMAP.md
├── spec/
│   ├── TASK_MODEL.md
│   └── CORRECTNESS_AND_SAFETY.md
└── adr/
    └── 0001-platform-neutral-foundation.md
```

## Development status and evidence

PACF distinguishes four states:

- **Concept:** an idea being explored.
- **Specified:** behavior and constraints are documented.
- **Prototyped:** an implementation exists but is not yet fully validated.
- **Validated:** repeatable tests demonstrate the stated behavior against a baseline.

A roadmap checkbox or design document is not proof of implementation. Performance claims must include workload, hardware/software environment, baseline, correctness checks, and measured PACF overhead.

## Lightweight-core requirement

PACF must not become a large or continuously resident burden. The design should separate:

- distributable package size,
- loaded code size,
- initialization peak memory,
- steady-state RAM and VRAM,
- CPU/GPU overhead while active,
- idle footprint and energy use.

Numerical limits are not declared as achieved until a prototype is measured. Optional capabilities should be modular and demand-loaded where practical.

## Current next steps

1. Define a platform-neutral task and result contract.
2. Define validity, dependency-version, precision, and deadline semantics.
3. Build a small single-machine prototype before attempting heterogeneous hardware.
4. Measure correctness, runtime overhead, memory footprint, and idle behavior against a no-PACF baseline.
5. Expand only after the previous stage is reproducible.

See [Architecture](docs/ARCHITECTURE.md), [Roadmap](docs/ROADMAP.md), [Task Model](spec/TASK_MODEL.md), and [Correctness & Safety](spec/CORRECTNESS_AND_SAFETY.md).

## Scope boundary: PACF vs PStudio

PACF and PStudio have separate repositories, goals, codebases, roadmaps, and progress reports.

- **PACF:** adaptive computing architecture and universal execution-layer research.
- **PStudio:** independent game-engine project.

A future integration between them may be explored explicitly, but neither project is considered implemented by the other's code. Do not copy project status, milestones, or implementation claims across repositories.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). At this early stage, design proposals and small reproducible prototypes are preferred over premature large-scale implementation.
