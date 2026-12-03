# PACF

PACF is an **adaptive computation architecture**. Its primary purpose is to reduce unnecessary computation and data movement, distribute necessary work across eligible heterogeneous resources, choose contract-valid precision and timing, and improve execution plans safely.

**Core principle:** computation is the primary objective. Security is an indispensable supporting foundation. Adaptive Intelligence improves planning and recovery, but never overrides correctness or trust boundaries.

## Three Core Architecture

- [protocol/](protocol/) — versioned inter-Core message and telemetry contracts shared by all three Cores.
- [core/](core/README.md) — **Compute Core**, the primary computation engine: necessity analysis, causal impact, placement, precision, and execution.
- [security/](security/README.md) — **Security Core**, the cross-cutting trust foundation: host-backed authority, boundary validation, integrity, audit, and recovery authorization.
- [adaptive/](adaptive/README.md) — **Adaptive Intelligence Core (AIC)**, constrained learning and recovery planning: reinforcement-learning integration, bounded experience replay, anomaly-informed adaptation, and self-repair proposals.
- [integration/](integration/README.md) — thin composition layer: protocol routing, SC-before-CC request execution, host adapter contracts, and CC telemetry delivery to AIC.
- [runtime/native/](runtime/native/README.md) — native runtime requirements; no native C/C++ runtime is claimed until it exists.
- [docs/ROADMAP.md](docs/ROADMAP.md) — implementation phases and evidence-based exit criteria.
- [adr/](adr/) — accepted architecture decisions.

## Core relationship

Compute Core remains the primary purpose. AIC proposes improvements to computational plans and recovery actions. Security Core independently validates trust, authority, and publication boundaries; the host OS/runtime retains final authority over process identity, memory isolation, permissions, and device access.

The integration layer is deliberately not a fourth Core. It depends on Protocol, CC, SC, and AIC; those packages never depend back on it. The in-process bus is a testable transport reference, not an authenticated network boundary.

A specification is not an implementation. The current Compute and Security packages are reference foundations. AIC currently provides a constrained policy/replay interface and a recovery proposal state machine; it does **not** include a trained deep-RL model or a production self-repair executor. Physical multi-device execution, native host adapters, a full distributed runtime, and production security/recovery integration remain separate work.

PACF is independent of PStudio. The projects have separate repositories, code, roadmaps, and implementation status.
