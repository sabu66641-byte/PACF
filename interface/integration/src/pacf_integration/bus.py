"""Transport-neutral in-process routing for the PACF Core protocol."""
from __future__ import annotations

from threading import RLock
from typing import Protocol

from pacf_protocol import (
    MAX_WIRE_BYTES, CoreId, MessageEnvelope, ProtocolRecord,
    decode_record, encode_record,
)


class CoreMessageHandler(Protocol):
    def __call__(self, source: CoreId, record: ProtocolRecord) -> object | None: ...


class CoreTransport(Protocol):
    def send(self, source: CoreId, destination: CoreId, record: ProtocolRecord) -> object | None: ...


class InProcessCoreBus:
    """Synchronous bounded router; it is not an authorization or trust boundary.

    There is no internal queue or worker thread. Messages are encoded and decoded
    through the public wire codec before dispatch, so handlers see the same
    validated shape as a future network/native transport.
    """

    def __init__(self, *, max_wire_bytes: int = MAX_WIRE_BYTES) -> None:
        if type(max_wire_bytes) is not int or not 256 <= max_wire_bytes <= MAX_WIRE_BYTES:
            raise ValueError("max_wire_bytes must be between 256 bytes and the protocol maximum")
        self.max_wire_bytes = max_wire_bytes
        self._handlers: dict[CoreId, CoreMessageHandler] = {}
        self._lock = RLock()

    def register(self, core: CoreId, handler: CoreMessageHandler) -> None:
        if not isinstance(core, CoreId):
            raise TypeError("core must be a CoreId")
        if not callable(handler):
            raise TypeError("handler must be callable")
        with self._lock:
            if core in self._handlers:
                raise KeyError(f"handler already registered for {core.value}")
            self._handlers[core] = handler

    def unregister(self, core: CoreId, handler: CoreMessageHandler | None = None) -> bool:
        if not isinstance(core, CoreId):
            raise TypeError("core must be a CoreId")
        with self._lock:
            current = self._handlers.get(core)
            if current is None or (handler is not None and current is not handler):
                return False
            del self._handlers[core]
            return True

    def send(self, source: CoreId, destination: CoreId, record: ProtocolRecord) -> object | None:
        if not isinstance(source, CoreId) or not isinstance(destination, CoreId):
            raise TypeError("source and destination must be CoreId values")
        wire = encode_record(record)
        if len(wire) > self.max_wire_bytes:
            raise ValueError("message exceeds this transport's configured wire limit")
        decoded = decode_record(wire)
        if isinstance(decoded, MessageEnvelope) and decoded.source_core is not source:
            raise ValueError("message envelope source does not match the transport source label")
        with self._lock:
            handler = self._handlers.get(destination)
        if handler is None:
            raise LookupError(f"no handler registered for {destination.value}")
        # The source label is transport metadata, not authenticated caller identity.
        return handler(source, decoded)

    @property
    def registered_cores(self) -> tuple[CoreId, ...]:
        with self._lock:
            return tuple(sorted(self._handlers, key=lambda item: item.value))


__all__ = ["CoreMessageHandler", "CoreTransport", "InProcessCoreBus"]
