# ADR 0001: Platform-neutral foundation

- **Status:** Accepted as an initial design direction
- **Date:** 2026-12-02

## Context

PACF is intended to explore a common adaptive-computation layer across web, game, AI, simulation, and desktop workloads. Binding the core to one operating system, GPU vendor, graphics API, or application would undermine that goal.

## Decision

1. Define a platform-neutral task and result model first.
2. Keep OS/runtime-specific operations behind capability-based adapters.
3. Treat host OS security, isolation, drivers, and hardware access as responsibilities of the host.
4. Prototype on one machine with logical execution nodes before relying on multiple physical devices.
5. Keep the always-present core small and load optional capabilities on demand.

## Consequences

### Positive

- The conceptual model can be tested independently of one vendor API.
- Host adapters can be developed incrementally.
- A single-machine prototype can validate core semantics before distributed execution.

### Trade-offs

- The abstraction may not expose every platform-specific optimization.
- Adapter design and capability negotiation add complexity.
- Platform neutrality does not guarantee equal performance or feature availability on every system.

## Revisit when

A measured prototype demonstrates that a specific abstraction prevents a meaningful optimization, or when a host platform exposes a capability that cannot be represented safely by the current contracts.
