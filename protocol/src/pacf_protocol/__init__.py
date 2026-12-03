"""PACF shared protocol contracts and wire codec for the three Cores."""
from .schema import (
    SCHEMA_VERSION, CommandRequest, CoreId, ExecutionResult, ExecutionStatus,
    MessageEnvelope, MessageType, PermissionTokenRef, RiskAssessment, TelemetryEvent,
    canonical_digest,
)
from .telemetry import InMemoryTelemetrySink, TelemetrySink
from .codec import (
    MAX_WIRE_BYTES, MAX_JSON_NESTING, ProtocolDecodeError, ProtocolRecord, decode_record, encode_record,
)

__all__ = [
    "SCHEMA_VERSION", "CommandRequest", "CoreId", "ExecutionResult", "ExecutionStatus",
    "MessageEnvelope", "MessageType", "PermissionTokenRef", "RiskAssessment",
    "TelemetryEvent", "canonical_digest", "InMemoryTelemetrySink", "TelemetrySink",
    "MAX_WIRE_BYTES", "MAX_JSON_NESTING", "ProtocolDecodeError", "ProtocolRecord", "decode_record", "encode_record",
]
