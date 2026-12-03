# ADR 0006: PACF Four-Foundation Hierarchy and Shared Interface

- **Status:** Accepted
- **Date:** 2026-12-03
- **Supersedes:** ADR 0003 (three-Core grouping only)

## Context

The repository accumulated responsibilities across Compute Core, Security Core, Adaptive Intelligence Core, Causal Data Fabric, and Integration. The previous three-Core layout obscured the independent ownership of causal dependency information and placed Auto Recovery implementation under AIC even though recovery authority and irreversible side effects must remain part of the independent trust boundary.

The canonical structure must match the PACF Core responsibility map and keep the original primary objective visible: reduce unnecessary computation and data movement without weakening correctness.

## Decision

Organize PACF Core in this exact conceptual order:

1. **Compute Foundation — 計算基盤:** Compute Core, CNF, and Stationary Data Architecture.
2. **Intelligence Foundation — 知能基盤:** Adaptive Intelligence Core (AIC), World Model, and Deep RL.
3. **Trust Foundation — 信頼性基盤:** Security and Auto Recovery.
4. **Causal Foundation — 因果基盤:** Causal Data Fabric and Causal Inference.
5. **Common Interface & Integration Control — 共通インターフェース・統合制御:** shared Protocol, routing, host adapters, and integration.

The repository directories are compute/, intelligence/, trust/, causal/, and interface/ respectively. The interface/ directory contains protocol/, integration/, and runtime/native/.

## Responsibility boundaries

- Compute owns contracts, CNF, exact fallback, locality, placement, execution, measurements, and benchmarks.
- Intelligence owns finite advisory plans, bounded experience data, evaluation, and future learning models. It cannot authorize actions or weaken correctness.
- Trust owns Security admission and Auto Recovery state transitions. Recovery side effects remain independently host-authorized and verified.
- Causal owns the dependency DAG, versioned change history, impact radius, recompute frontier, and future causal-inference modules. Hypotheses are not proof.
- Interface owns shared wire contracts and thin composition. It is not another foundation and does not own domain policy.

The four foundations do not import one another's private implementation packages. Cross-foundation interactions use versioned public contracts and injected ports. The integration layer may compose the public interfaces of each foundation.

## Migration and compatibility

Preserve existing Python import package names where possible during this structural reorganization: pacf_core, pacf_adaptive, and pacf_security remain the compatibility-facing module names. The Causal Data Fabric receives its independent pacf_causal package. Protocol v1.0 wire identifiers remain unchanged; directory naming must not silently alter the wire schema.

Move the Causal Data Fabric implementation and tests from Compute into the Causal Foundation. Rename the Compute resource-selection module from fabric.py to placement.py to remove ambiguity with Causal Data Fabric. Move RecoveryCoordinator and its tests from AIC into the Trust Foundation. Preserve behavior and regression coverage.

## Required verification

- All four foundation test suites pass on Python 3.11, 3.12, and 3.13.
- Interface protocol tests and full integration tests pass.
- AST dependency tests confirm no private cross-foundation imports and no foundation imports Integration.
- All workflow path filters and working directories match the new layout.
- Existing protocol v1.0 conformance vectors remain byte/schema compatible.
- No capability is marked implemented merely because its directory or design document exists.

## Consequences

- The architecture map, repository tree, package ownership, and CI boundaries use the same names.
- AIC is no longer responsible for recovery state transitions; Trust owns them while AIC may supply advisory signals.
- Causal Data Fabric has one explicit home, separate from Compute execution and resource placement.
- Existing import names are retained where feasible to avoid unnecessary API breakage.
- The primary Compute objective and independent trust authority remain explicit.
