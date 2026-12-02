# PACF

**PACF** is an independent research and engineering project exploring an adaptive computing foundation: a layer that reasons about whether work is necessary, what data is affected, where computation should happen, how much precision is required, and whether a result is still useful when it arrives.

> PACF is a separate project from PStudio. It is not PStudio's renderer, engine subsystem, or feature branch.

## Project status

**Stage:** Initial architecture and specification phase.

The repository contains architecture, task contracts, core technology specifications, security requirements, and an experimental Python defensive reference package (`runtime/python/pacf-guard`). The package contains tested reference components, but it is not a production runtime or independently audited security platform. Automated self-healing, distributed redundancy, production anomaly response, and production RL deployment are not implemented.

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
7. **Resilience:** use task-appropriate redundancy, integrity-checked checkpoints, and fenced failover under declared failure assumptions.
8. **Health intelligence:** combine deterministic invariant checks with bounded statistical anomaly detection.
9. **Constrained learning:** use reinforcement learning only to propose pre-approved reversible execution choices behind an independent deterministic safety shield.
10. **Safe evolution:** test candidate plans and retain rollback paths; do not permit uncontrolled self-modifying behavior.
11. **Lightweight core:** keep the always-present core small, load optional capabilities on demand, and measure PACF's own overhead.
12. **Platform independence:** keep the conceptual task model independent of a specific OS, GPU vendor, or application.
13. **Verified recovery:** recover only from independently verified known-good artifacts; never grant self-repair unrestricted authority.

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
| Redundancy Fabric | Manage versioned replicas, checkpoints, standby workers, and failover contracts |
| Anomaly Detection | Detect invariant violations, health regressions, and workload drift |
| Constrained RL Controller | Optimize pre-approved reversible execution choices |
| PACF Guard | Experimental defensive reference modules and research simulators |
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
│   ├── 0001-platform-neutral-foundation.md
│   └── 0002-resilience-and-constrained-learning.md
├── core/
│   ├── README.md
│   ├── CNF.md
│   ├── CAUSAL_DATA_FABRIC.md
│   ├── STATIONARY_DATA_ARCHITECTURE.md
│   ├── ESSENCE_PRECISION.md
│   ├── CRP_TCF.md
│   ├── PRECISION_DEBT.md
│   ├── DYNAMIC_HIERARCHY.md
│   ├── REDUNDANCY.md
│   ├── ANOMALY_DETECTION.md
│   ├── REINFORCEMENT_LEARNING.md
│   └── SELF_EVOLUTION.md
├── docs/
│   ├── ARCHITECTURE.md
│   ├── ROADMAP.md
│   └── ADVANCED_TECHNOLOGIES.md
├── security/
│   ├── README.md
│   ├── CLASSIFICATION.md
│   ├── THREAT_MODEL.md
│   ├── TRUST_BOUNDARIES.md
│   ├── SELF_HEALING.md
│   ├── INTEGRITY_RECOVERY.md
│   └── SECRET_HANDLING.md
├── runtime/
│   └── python/pacf-guard/
│       ├── src/pacf_guard/
│       ├── tests/
│       └── examples/
└── spec/
    ├── TASK_MODEL.md
    ├── CORRECTNESS_AND_SAFETY.md
    └── CORE_INVARIANTS.md
```

## Security and confidentiality boundary

The PACF GitHub repository is public. Only public-safe architecture and security requirements belong here. Never commit credentials, private keys, recovery codes, private user data, or genuinely restricted design material. The `security/CLASSIFICATION.md` document defines the handling levels; `.gitignore` is only an accident-prevention aid, not a security boundary.

The Python reference package contains limited prototype implementations of local defense policy, statistical detectors, event lineage, technical-principal evidence summaries, bounded decoy leases, a Tor proxy policy adapter, Double DQN, numeric-telemetry GAN, and a classical quantum state-vector simulator. These components are not independently audited. They do not provide production-grade security, anonymous-routing guarantees, distributed redundancy, automated self-healing, or real quantum hardware.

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
- replication/storage amplification,
- anomaly detector and RL inference overhead,
- idle footprint and energy use.

Numerical limits are not declared as achieved until a prototype is measured. Optional capabilities should be modular and demand-loaded where practical. RL training remains offline or in a separately budgeted toolchain; the minimal runtime does not train a model continuously.

## Current next steps

1. Continue Phase 0: define platform-neutral task and result contracts.
2. Define validity, dependency-version, precision, deadline, capability, and resilience semantics.
3. Build a small deterministic baseline executor and benchmark/fault-injection harness.
4. Prototype invariant checks and compact anomaly statistics, then redundancy with simulated logical failure domains.
5. Evaluate constrained learning only after safe action templates, offline replay, an independent safety shield, and baseline comparison exist.

See [Architecture](docs/ARCHITECTURE.md), [Roadmap](docs/ROADMAP.md), [Core Technology](core/README.md), [Security Architecture](security/README.md), [Advanced Technologies](docs/ADVANCED_TECHNOLOGIES.md), [PACF Guard package](runtime/python/pacf-guard/README.md), [Task Model](spec/TASK_MODEL.md), and [Correctness & Safety](spec/CORRECTNESS_AND_SAFETY.md).

## Scope boundary: PACF vs PStudio

PACF and PStudio have separate repositories, goals, codebases, roadmaps, and progress reports.

- **PACF:** adaptive computing architecture and universal execution-layer research.
- **PStudio:** independent game-engine project.

A future integration between them may be explored explicitly, but neither project is considered implemented by the other's code. Do not copy project status, milestones, or implementation claims across repositories.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). At this early stage, design proposals and small reproducible prototypes are preferred over premature large-scale implementation.
