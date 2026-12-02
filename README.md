# PACF

PACF is an **adaptive computation architecture** designed to make computation more necessary, efficient, and effective across heterogeneous computing resources.

Its primary purpose is computational optimization: determine whether work needs to run, reduce unnecessary recomputation and data movement, choose an appropriate execution location and precision, respect time and freshness requirements, and improve execution plans through bounded validation.

**Core principle:** computation is the primary objective. Security is an indispensable foundational layer that protects the data, execution paths, host interfaces, and optimization decisions on which the Compute Core depends.

PACF is not an operating-system kernel, hypervisor, driver, or permission-bypass mechanism. The host OS/runtime remains authoritative for process isolation, identity, privileges, memory, and device access. PACF must preserve those controls while optimizing computation.

The repository separates these responsibilities:
- **[Compute Core](core/COMPUTE_CORE.md):** PACF's primary architecture for computation necessity, causality, placement, data locality, precision, time, execution, and safe adaptation.
- **[Security Core](security/SECURITY_CORE.md):** the underlying trust, authorization, boundary, integrity, and audit foundation.

## Architecture

See [PACF Architecture](docs/ARCHITECTURE.md) for how the two areas work together. The [Compute Core index](core/README.md) links the computational specifications; the [Security Core index](security/README.md) links the supporting security model and assurance documents.

## Implementation status

The repository contains architecture specifications and an experimental Python reference package at [runtime/python/pacf-guard](runtime/python/pacf-guard/README.md). A specification is not a runtime implementation. The Python reference package covers selected defensive and research surfaces only; it does not implement the Compute Core or establish production security.

Native execution, host adapters, platform integrations, and the computational mechanisms remain subject to their individual roadmap exit criteria and reproducible validation.

PACF is independent of PStudio. The projects have separate repositories, code, roadmaps, and implementation status.
