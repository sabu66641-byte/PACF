"""Strict versioned JSON wire codec for PACF inter-Core records."""
from __future__ import annotations

from dataclasses import fields, is_dataclass
from enum import StrEnum
import json
from typing import TypeAlias

from .schema import (
    SCHEMA_VERSION,
    CommandRequest,
    CoreId,
    ExecutionResult,
    ExecutionStatus,
    MessageEnvelope,
    MessageType,
    PermissionTokenRef,
    RiskAssessment,
    TelemetryEvent,
)

MAX_WIRE_BYTES = 1_048_576
MAX_JSON_NESTING = 32


class ProtocolDecodeError(ValueError):
    """Raised when a wire record is malformed, unsupported, or exceeds limits."""


def _check_json_nesting(data: bytes) -> None:
    """Bound container nesting before invoking the recursive standard JSON parser."""
    depth = 0
    in_string = False
    escaped = False
    for byte in data:
        if in_string:
            if escaped:
                escaped = False
            elif byte == 0x5C:
                escaped = True
            elif byte == 0x22:
                in_string = False
            continue
        if byte == 0x22:
            in_string = True
        elif byte in (0x7B, 0x5B):
            depth += 1
            if depth > MAX_JSON_NESTING:
                raise ProtocolDecodeError("wire JSON exceeds the nesting-depth limit")
        elif byte in (0x7D, 0x5D):
            depth -= 1
            if depth < 0:
                raise ProtocolDecodeError("wire JSON has unbalanced containers")


ProtocolRecord: TypeAlias = (
    PermissionTokenRef
    | CommandRequest
    | MessageEnvelope
    | ExecutionResult
    | RiskAssessment
    | TelemetryEvent
)

_RECORD_TYPES: dict[str, type] = {
    "permission_token_ref": PermissionTokenRef,
    "command_request": CommandRequest,
    "message_envelope": MessageEnvelope,
    "execution_result": ExecutionResult,
    "risk_assessment": RiskAssessment,
    "telemetry_event": TelemetryEvent,
}
_TYPE_NAMES = {record_type: name for name, record_type in _RECORD_TYPES.items()}


def _to_wire_value(value: object) -> object:
    if isinstance(value, StrEnum):
        return value.value
    if is_dataclass(value) and not isinstance(value, type):
        return {item.name: _to_wire_value(getattr(value, item.name)) for item in fields(value)}
    if isinstance(value, tuple):
        return [_to_wire_value(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise TypeError(f"unsupported protocol field value: {type(value).__name__}")


def encode_record(record: ProtocolRecord) -> bytes:
    """Encode a validated protocol record as deterministic, bounded UTF-8 JSON.

    The schema version and record discriminator are included in every wire value.
    This provides serialization and structural validation, not authentication.
    """
    record_type = _TYPE_NAMES.get(type(record))
    if record_type is None:
        raise TypeError("record must be an exact supported PACF protocol record type")
    wire = {
        "schema_version": SCHEMA_VERSION,
        "record_type": record_type,
        "payload": _to_wire_value(record),
    }
    encoded = json.dumps(
        wire,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    if len(encoded) > MAX_WIRE_BYTES:
        raise ValueError("encoded protocol record exceeds the wire size limit")
    return encoded


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def _reject_non_finite(value: str) -> None:
    raise ValueError(f"non-finite JSON number is not permitted: {value}")


def _strict_fields(record_type: type, payload: object) -> dict[str, object]:
    if not isinstance(payload, dict):
        raise ValueError("record payload must be a JSON object")
    expected = {item.name for item in fields(record_type)}
    actual = set(payload)
    if actual != expected:
        missing = sorted(expected - actual)
        unknown = sorted(actual - expected)
        raise ValueError(f"record fields mismatch; missing={missing}, unknown={unknown}")
    return payload


def _decode_payload(record_type: type, payload: object) -> ProtocolRecord:
    values = _strict_fields(record_type, payload)
    if record_type is PermissionTokenRef:
        values["scopes"] = tuple(values["scopes"]) if isinstance(values["scopes"], list) else values["scopes"]
    elif record_type is CommandRequest:
        auth = _strict_fields(PermissionTokenRef, values["authorization"])
        if isinstance(auth["scopes"], list):
            auth["scopes"] = tuple(auth["scopes"])
        values["authorization"] = PermissionTokenRef(**auth)
    elif record_type is MessageEnvelope:
        values["source_core"] = CoreId(values["source_core"])
        values["message_type"] = MessageType(values["message_type"])
    elif record_type is ExecutionResult:
        values["status"] = ExecutionStatus(values["status"])
    elif record_type is RiskAssessment:
        values["evidence_refs"] = (
            tuple(values["evidence_refs"])
            if isinstance(values["evidence_refs"], list)
            else values["evidence_refs"]
        )
    return record_type(**values)


def decode_record(data: bytes) -> ProtocolRecord:
    """Decode and validate a bounded protocol record; reject ambiguity and extra fields."""
    if not isinstance(data, bytes):
        raise TypeError("wire data must be bytes")
    if not data or len(data) > MAX_WIRE_BYTES:
        raise ProtocolDecodeError("wire data is empty or exceeds the size limit")
    _check_json_nesting(data)
    try:
        wire = json.loads(
            data.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_non_finite,
        )
        if not isinstance(wire, dict) or set(wire) != {"schema_version", "record_type", "payload"}:
            raise ValueError("wire envelope must contain exactly schema_version, record_type, and payload")
        if wire["schema_version"] != SCHEMA_VERSION:
            raise ValueError("unsupported protocol schema version")
        record_type = _RECORD_TYPES.get(wire["record_type"])
        if record_type is None:
            raise ValueError("unknown protocol record type")
        return _decode_payload(record_type, wire["payload"])
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError, KeyError, RecursionError) as exc:
        raise ProtocolDecodeError(str(exc)) from exc


__all__ = [
    "MAX_WIRE_BYTES",
    "MAX_JSON_NESTING",
    "ProtocolDecodeError",
    "ProtocolRecord",
    "encode_record",
    "decode_record",
]
