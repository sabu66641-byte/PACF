# PACF

PACF is an **adaptive computation architecture**. Its primary purpose is to reduce unnecessary computation and data movement, distribute necessary work across eligible heterogeneous resources, choose contract-valid precision and timing, and improve execution plans safely.

**Core principle:** computation is the primary objective. Security is an indispensable supporting foundation that protects PACF's inputs, authority, execution paths, host interfaces, results, and recovery.

## Repository structure

- [core/](core/README.md) — Compute Core architecture and executable Python implementation.
- [security/](security/README.md) — supporting Security Core architecture, boundary primitives, assurance, and the optional PACF Guard reference package.
- [runtime/native/](runtime/native/README.md) — native runtime requirements; no native C/C++ runtime is claimed until it exists.
- [docs/ROADMAP.md](docs/ROADMAP.md) — implementation phases and evidence-based exit criteria.
- [adr/](adr/) — accepted architecture decisions.

A specification is not an implementation. The Compute Core's first Python baseline is a single-process reference implementation; physical multi-device execution, native host adapters, a full distributed runtime, and production security integration remain separate work.

PACF is independent of PStudio. The projects have separate repositories, code, roadmaps, and implementation status.
