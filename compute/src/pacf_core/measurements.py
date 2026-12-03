"""Optional, host-supplied measurements for Compute Core execution."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Protocol


@dataclass(frozen=True, slots=True)
class MeasurementSnapshot:
    """Measured resource data. None means unknown, never zero by assumption."""
    compute_ms: float | None = None
    transfer_bytes: int | None = None
    queue_wait_ms: float | None = None
    peak_memory_bytes: int | None = None
    energy_joules: float | None = None
    synchronization_ms: float | None = None
    contention_ms: float | None = None
    memory_pressure_ms: float | None = None
    planning_overhead_ms: float | None = None
    pacf_active_overhead_ms: float | None = None
    pacf_idle_overhead_ms: float | None = None

    def __post_init__(self) -> None:
        for name in (
            "compute_ms", "queue_wait_ms", "energy_joules",
            "synchronization_ms", "contention_ms", "memory_pressure_ms",
            "planning_overhead_ms", "pacf_active_overhead_ms", "pacf_idle_overhead_ms",
        ):
            value = getattr(self, name)
            if value is not None and (
                type(value) not in (int, float) or not math.isfinite(value) or value < 0
            ):
                raise ValueError(f"{name} must be finite and non-negative or None")
        for name in ("transfer_bytes", "peak_memory_bytes"):
            value = getattr(self, name)
            if value is not None and (type(value) is not int or value < 0):
                raise ValueError(f"{name} must be a non-negative integer or None")


class MeasurementProvider(Protocol):
    """Host/backend adapter contract for real counters and platform-specific metrics.

    Optional timing components cover compute, queue, synchronization, contention,
    memory pressure, planning, and PACF active/idle overhead. Hardware providers may
    also report transferred bytes, peak memory, and energy. Unknown values stay None.
    begin() returns an opaque token; finish(token) reports observed values only.
    """
    def begin(self) -> object: ...
    def finish(self, token: object) -> MeasurementSnapshot: ...


__all__ = ["MeasurementSnapshot", "MeasurementProvider"]
