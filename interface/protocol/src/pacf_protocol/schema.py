"""Versioned, platform-neutral wire contracts shared by PACF's three Cores."""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import hashlib
import json
import math
import re

SCHEMA_VERSION = "1.0"
_TOKEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,159}$")


class CoreId(StrEnum):
    SECURITY = "security_core"
    COMPUTE = "compute_core"
    ADAPTIVE = "adaptive_intelligence_core"


class MessageType(StrEnum):
    COMMAND_REQUEST = "command_request"
    AUTHORIZATION_DECISION = "authorization_decision"
    EXECUTION_RESULT = "execution_result"
    TELEMETRY_EVENT = "telemetry_event"
    RISK_ASSESSMENT = "risk_assessment"
    RECOVERY_PROPOSAL = "recovery_proposal"


class ExecutionStatus(StrEnum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    REVIEW_REQUIRED = "review_required"


def _token(value: object, field: str) -> None:
    if not isinstance(value, str) or not _TOKEN.fullmatch(value):
        raise ValueError(f"{field} must be a bounded protocol token")


def _finite(value: object, field: str, *, minimum: float = 0.0) -> None:
    if type(value) not in (int, float) or not math.isfinite(value) or value < minimum:
        raise ValueError(f"{field} must be finite and >= {minimum}")


def canonical_digest(value: object) -> str:
    """Digest canonical JSON-compatible data; not an authentication signature."""
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True, slots=True)
class PermissionTokenRef:
    """Opaque reference to host-issued authorization; never contains a bearer secret."""
    token_id: str
    issuer: str
    subject_ref: str
    scopes: tuple[str, ...]
    resource_ref: str
    expires_at: float
    signature_ref: str

    def __post_init__(self) -> None:
        for name in ("token_id", "issuer", "subject_ref", "resource_ref", "signature_ref"):
            _token(getattr(self, name), name)
        if not isinstance(self.scopes, tuple) or not self.scopes or len(self.scopes) > 32:
            raise ValueError("scopes must be a non-empty bounded tuple")
        for scope in self.scopes:
            _token(scope, "scope")
        if len(set(self.scopes)) != len(self.scopes):
            raise ValueError("scopes must be unique")
        _finite(self.expires_at, "expires_at")


@dataclass(frozen=True, slots=True)
class CommandRequest:
    operation_id: str
    resource_ref: str
    contract_fingerprint: str
    input_digest: str
    authorization: PermissionTokenRef

    def __post_init__(self) -> None:
        for name in ("operation_id", "resource_ref"):
            _token(getattr(self, name), name)
        for name in ("contract_fingerprint", "input_digest"):
            if not isinstance(getattr(self, name), str) or not re.fullmatch(r"[a-f0-9]{64}", getattr(self, name)):
                raise ValueError(f"{name} must be a lowercase SHA-256 hex digest")
        if not isinstance(self.authorization, PermissionTokenRef):
            raise TypeError("authorization must be a PermissionTokenRef")
        if self.authorization.resource_ref != self.resource_ref:
            raise ValueError("authorization resource scope must match command resource")
        if self.operation_id not in self.authorization.scopes:
            raise ValueError("authorization does not include the requested operation")


@dataclass(frozen=True, slots=True)
class MessageEnvelope:
    message_id: str
    correlation_id: str
    source_core: CoreId
    message_type: MessageType
    schema_version: str
    created_at: float
    payload_digest: str

    def __post_init__(self) -> None:
        for name in ("message_id", "correlation_id", "schema_version"):
            _token(getattr(self, name), name)
        if not isinstance(self.source_core, CoreId) or not isinstance(self.message_type, MessageType):
            raise TypeError("source_core and message_type must use protocol enums")
        _finite(self.created_at, "created_at")
        if not isinstance(self.payload_digest, str) or not re.fullmatch(r"[a-f0-9]{64}", self.payload_digest):
            raise ValueError("payload_digest must be a lowercase SHA-256 hex digest")
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError("unsupported protocol schema version")


@dataclass(frozen=True, slots=True)
class ExecutionResult:
    request_id: str
    contract_fingerprint: str
    status: ExecutionStatus
    output_digest: str | None
    elapsed_ms: float
    reason_code: str

    def __post_init__(self) -> None:
        _token(self.request_id, "request_id")
        _token(self.reason_code, "reason_code")
        if not isinstance(self.contract_fingerprint, str) or not re.fullmatch(r"[a-f0-9]{64}", self.contract_fingerprint):
            raise ValueError("contract_fingerprint must be a lowercase SHA-256 hex digest")
        if not isinstance(self.status, ExecutionStatus):
            raise TypeError("status must be an ExecutionStatus")
        if self.output_digest is not None and (
            not isinstance(self.output_digest, str)
            or not re.fullmatch(r"[a-f0-9]{64}", self.output_digest)
        ):
            raise ValueError("output_digest must be SHA-256 hex or None")
        _finite(self.elapsed_ms, "elapsed_ms")


@dataclass(frozen=True, slots=True)
class RiskAssessment:
    assessment_id: str
    source_model: str
    score: float
    confidence: float
    assessed_at: float
    expires_at: float
    evidence_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("assessment_id", "source_model"):
            _token(getattr(self, name), name)
        _finite(self.score, "score")
        _finite(self.confidence, "confidence")
        if self.score > 1 or self.confidence > 1:
            raise ValueError("risk score and confidence must be in [0, 1]")
        _finite(self.assessed_at, "assessed_at")
        _finite(self.expires_at, "expires_at")
        if self.expires_at < self.assessed_at:
            raise ValueError("expires_at cannot precede assessed_at")
        if not isinstance(self.evidence_refs, tuple) or len(self.evidence_refs) > 32:
            raise ValueError("evidence_refs must be a bounded tuple")
        for item in self.evidence_refs:
            _token(item, "evidence_ref")


@dataclass(frozen=True, slots=True)
class TelemetryEvent:
    event_id: str
    correlation_id: str
    contract_fingerprint: str
    occurred_at: float
    resource_class: str
    outcome: str
    elapsed_ms: float
    compute_ms: float | None
    transfer_bytes: int | None
    queue_wait_ms: float | None
    peak_memory_bytes: int | None
    energy_joules: float | None = None
    schema_version: str = SCHEMA_VERSION

    def __post_init__(self) -> None:
        for name in ("event_id", "correlation_id", "resource_class", "outcome", "schema_version"):
            _token(getattr(self, name), name)
        if not isinstance(self.contract_fingerprint, str) or not re.fullmatch(
            r"[a-f0-9]{64}", self.contract_fingerprint
        ):
            raise ValueError("contract_fingerprint must be a lowercase SHA-256 hex digest")
        for name in ("occurred_at", "elapsed_ms"):
            _finite(getattr(self, name), name)
        for name in ("compute_ms", "queue_wait_ms", "energy_joules"):
            value = getattr(self, name)
            if value is not None:
                _finite(value, name)
        for name in ("transfer_bytes", "peak_memory_bytes"):
            value = getattr(self, name)
            if value is not None and (type(value) is not int or value < 0):
                raise ValueError(f"{name} must be a non-negative integer or None")
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError("unsupported telemetry schema version")


__all__ = [
    "SCHEMA_VERSION", "CoreId", "MessageType", "ExecutionStatus", "PermissionTokenRef",
    "CommandRequest", "MessageEnvelope", "ExecutionResult", "RiskAssessment",
    "TelemetryEvent", "canonical_digest",
]
