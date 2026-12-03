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

    def __post_init__(self) -> None:
        for name in ("compute_ms", "queue_wait_ms", "energy_joules"):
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

    begin() returns an opaque token. finish(token) must report only observed values.
    Providers must be non-blocking or account for their own overhead separately.
    """
    def begin(self) -> object: ...
    def finish(self, token: object) -> MeasurementSnapshot: ...


__all__ = ["MeasurementSnapshot", "MeasurementProvider"]
