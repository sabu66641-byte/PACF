# PACF

**PACF** is an independent research and engineering project exploring an adaptive computing foundation: a layer that reasons about whether work is necessary, what data is affected, where computation should happen, how much precision is required, and whether a result is still useful when it arrives.

> PACF is a separate project from PStudio. It is not PStudio's renderer, engine subsystem, or feature branch.

## Project status

**Stage:** Initial architecture and specification phase.

The repository contains architecture, task contracts, core technology specifications, and security requirements. It does not yet contain a production runtime, implemented self-healing system, or validated performance/security claims.

All capabilities described as goals or proposals are research targets, not implemented features.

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
10. **Verified recovery:** recover only from independently verified known-good artifacts; never grant self-repair unrestricted authority.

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
| Safe Self-Evolving Architecture | Generate, validate, and safely adopt bounded execution-plan improvements |
| Self-Healing Runtime | Detect faults and restore verified known-good state under strict authority limits |

These names describe the current conceptual architecture. Their interfaces and boundaries may change as the design is tested.

## Repository map

```text
.
├── README.md
├── CONTRIBUTING.md
├── SECURITY.md
├── .gitignore
├── adr/
│   └── 0001-platform-neutral-foundation.md
├── core/
│   ├── README.md
│   ├── CNF.md
│   ├── CAUSAL_DATA_FABRIC.md
│   ├── STATIONARY_DATA_ARCHITECTURE.md
│   ├── ESSENCE_PRECISION.md
│   ├── CRP_TCF.md
│   ├── PRECISION_DEBT.md
│   ├── DYNAMIC_HIERARCHY.md
│   └── SELF_EVOLUTION.md
├── docs/
│   ├── ARCHITECTURE.md
│   └── ROADMAP.md
├── security/
│   ├── README.md
│   ├── CLASSIFICATION.md
│   ├── THREAT_MODEL.md
│   ├── TRUST_BOUNDARIES.md
│   ├── SELF_HEALING.md
│   ├── INTEGRITY_RECOVERY.md
│   └── SECRET_HANDLING.md
└── spec/
    ├── TASK_MODEL.md
    ├── CORRECTNESS_AND_SAFETY.md
    └── CORE_INVARIANTS.md
```

## Security and confidentiality boundary

The PACF GitHub repository is public. Only public-safe architecture and security requirements belong here. Never commit credentials, private keys, recovery codes, private user data, or genuinely restricted design material. The `security/CLASSIFICATION.md` document defines the handling levels; `.gitignore` is only an accident-prevention aid, not a security boundary.

Security controls, signed artifact verification, secret storage, and self-healing are not implemented or independently audited merely because their specifications exist.

## Development status and evidence

PACF distinguishes four states:

- **Concept:** an idea being explored.
- **Specified:** behavior and constraints are documented.
- **Prototyped:** an implementation exists but is not yet fully validated.
- **Validated:** repeatable tests demonstrate the stated behavior against a baseline.

A roadmap checkbox or design document is not proof of implementation. Performance claims must include workload, hardware/software environment, baseline, correctness checks, and measured PACF overhead. Security claims require threat-driven tests and independent review.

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

1. Continue Phase 0: define platform-neutral task and result contracts.
2. Define validity, dependency-version, precision, deadline, and capability semantics.
3. Design a small baseline executor and threat-driven test harness.
4. Prototype one bounded feature at a time, with safe fallback and measured overhead.
5. Implement integrity verification and recovery only after trust boundaries and release provenance are testable.

See [Architecture](docs/ARCHITECTURE.md), [Roadmap](docs/ROADMAP.md), [Core Technology](core/README.md), [Security Architecture](security/README.md), [Task Model](spec/TASK_MODEL.md), and [Correctness & Safety](spec/CORRECTNESS_AND_SAFETY.md).

## Scope boundary: PACF vs PStudio

PACF and PStudio have separate repositories, goals, codebases, roadmaps, and progress reports.

- **PACF:** adaptive computing architecture and universal execution-layer research.
- **PStudio:** independent game-engine project.

A future integration between them may be explored explicitly, but neither project is considered implemented by the other's code. Do not copy project status, milestones, or implementation claims across repositories.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). At this early stage, design proposals and small reproducible prototypes are preferred over premature large-scale implementation.
