"""PACF shared protocol contracts, compatibility negotiation, and telemetry sinks."""
from .schema import (
    SCHEMA_VERSION, CommandRequest, CoreId, ExecutionResult, ExecutionStatus,
    MessageEnvelope, MessageType, PermissionTokenRef, RiskAssessment, TelemetryEvent,
    canonical_digest,
)
from .telemetry import (
    InMemoryTelemetrySink, SQLiteTelemetrySink, StoredTelemetry, TelemetrySink,
)
from .codec import (
    MAX_WIRE_BYTES, MAX_JSON_NESTING, ProtocolDecodeError, ProtocolRecord, decode_record, encode_record,
)
from .negotiation import (
    SUPPORTED_RECORD_TYPES, NegotiatedProtocol, ProtocolNegotiationError,
    ProtocolOffer, negotiate,
)

__all__ = [
    "SCHEMA_VERSION", "CommandRequest", "CoreId", "ExecutionResult", "ExecutionStatus",
    "MessageEnvelope", "MessageType", "PermissionTokenRef", "RiskAssessment",
    "TelemetryEvent", "canonical_digest", "InMemoryTelemetrySink", "SQLiteTelemetrySink",
    "StoredTelemetry", "TelemetrySink", "MAX_WIRE_BYTES", "MAX_JSON_NESTING",
    "ProtocolDecodeError", "ProtocolRecord", "decode_record", "encode_record",
    "SUPPORTED_RECORD_TYPES", "NegotiatedProtocol", "ProtocolNegotiationError",
    "ProtocolOffer", "negotiate",
]
