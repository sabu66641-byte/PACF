"""Bounded telemetry interfaces and an in-memory reference sink."""
from __future__ import annotations

from collections import deque
from threading import Lock
from typing import Protocol

from .schema import TelemetryEvent


class TelemetrySink(Protocol):
    def emit(self, event: TelemetryEvent) -> None: ...


class InMemoryTelemetrySink:
    """Bounded, process-local sink. Production persistence/export is host-adapter work."""
    def __init__(self, capacity: int = 10_000) -> None:
        if type(capacity) is not int or not 1 <= capacity <= 1_000_000:
            raise ValueError("capacity must be an integer from 1 to 1,000,000")
        self._events: deque[TelemetryEvent] = deque(maxlen=capacity)
        self._lock = Lock()

    def emit(self, event: TelemetryEvent) -> None:
        if not isinstance(event, TelemetryEvent):
            raise TypeError("event must be a TelemetryEvent")
        with self._lock:
            self._events.append(event)

    def snapshot(self) -> tuple[TelemetryEvent, ...]:
        with self._lock:
            return tuple(self._events)

    def __len__(self) -> int:
        with self._lock:
            return len(self._events)
