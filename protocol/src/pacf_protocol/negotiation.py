"""Explicit, dependency-free negotiation for PACF wire compatibility."""
from __future__ import annotations

from dataclasses import dataclass
import re

from .codec import MAX_WIRE_BYTES, ProtocolRecord
from .schema import SCHEMA_VERSION

_VERSION = re.compile(r"^(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)$")
_TOKEN = re.compile(r"^[A-Za-z][A-Za-z0-9._:/-]{0,63}$")
SUPPORTED_RECORD_TYPES = (
    "command_request",
    "execution_result",
    "message_envelope",
    "permission_token_ref",
    "risk_assessment",
    "telemetry_event",
)


class ProtocolNegotiationError(ValueError):
    """Raised when peers cannot agree on a safe common protocol."""


def _version_key(value: str) -> tuple[int, int]:
    if not isinstance(value, str):
        raise ValueError("protocol versions must be strings")
    match = _VERSION.fullmatch(value)
    if match is None:
        raise ValueError(f"invalid protocol version: {value!r}")
    return int(match.group(1)), int(match.group(2))


@dataclass(frozen=True, slots=True)
class ProtocolOffer:
    implementation_id: str
    versions: tuple[str, ...]
    record_types: tuple[str, ...] = SUPPORTED_RECORD_TYPES
    capabilities: tuple[str, ...] = ()
    max_wire_bytes: int = MAX_WIRE_BYTES

    def __post_init__(self) -> None:
        if not isinstance(self.implementation_id, str) or not _TOKEN.fullmatch(self.implementation_id):
            raise ValueError("implementation_id must be a bounded protocol token")
        for field_name in ("versions", "record_types", "capabilities"):
            value = getattr(self, field_name)
            if not isinstance(value, tuple) or not value or len(value) > 64:
                if field_name == "capabilities" and value == ():
                    continue
                raise ValueError(f"{field_name} must be a non-empty bounded tuple")
            if len(set(value)) != len(value):
                raise ValueError(f"{field_name} cannot contain duplicates")
        version_keys = [_version_key(version) for version in self.versions]
        if version_keys != sorted(version_keys):
            raise ValueError("versions must be ordered from oldest to newest")
        for record_type in self.record_types:
            if not isinstance(record_type, str) or not _TOKEN.fullmatch(record_type):
                raise ValueError("record_types must contain bounded tokens")
        for capability in self.capabilities:
            if not isinstance(capability, str) or not _TOKEN.fullmatch(capability):
                raise ValueError("capabilities must contain bounded tokens")
        if type(self.max_wire_bytes) is not int or not 1 <= self.max_wire_bytes <= MAX_WIRE_BYTES:
            raise ValueError(f"max_wire_bytes must be between 1 and {MAX_WIRE_BYTES}")

    @classmethod
    def local(cls, implementation_id: str, *,
              capabilities: tuple[str, ...] = ()) -> "ProtocolOffer":
        return cls(
            implementation_id=implementation_id,
            versions=(SCHEMA_VERSION,),
            record_types=SUPPORTED_RECORD_TYPES,
            capabilities=capabilities,
        )


@dataclass(frozen=True, slots=True)
class NegotiatedProtocol:
    schema_version: str
    record_types: tuple[str, ...]
    capabilities: tuple[str, ...]
    max_wire_bytes: int
    local_implementation: str
    remote_implementation: str


def negotiate(local: ProtocolOffer, remote: ProtocolOffer) -> NegotiatedProtocol:
    """Select the highest exact common schema and the strict intersection of features.

    A version is never guessed from its major number: peers must advertise the
    exact same schema version. Extensions are enabled only when both peers list them.
    """
    if not isinstance(local, ProtocolOffer) or not isinstance(remote, ProtocolOffer):
        raise TypeError("local and remote must be ProtocolOffer values")
    common_versions = sorted(set(local.versions) & set(remote.versions), key=_version_key)
    if not common_versions:
        raise ProtocolNegotiationError("peers have no exact common schema version")
    common_records = tuple(sorted(set(local.record_types) & set(remote.record_types)))
    if not common_records:
        raise ProtocolNegotiationError("peers have no common record types")
    return NegotiatedProtocol(
        schema_version=common_versions[-1],
        record_types=common_records,
        capabilities=tuple(sorted(set(local.capabilities) & set(remote.capabilities))),
        max_wire_bytes=min(local.max_wire_bytes, remote.max_wire_bytes),
        local_implementation=local.implementation_id,
        remote_implementation=remote.implementation_id,
    )


__all__ = [
    "SUPPORTED_RECORD_TYPES", "ProtocolNegotiationError", "ProtocolOffer",
    "NegotiatedProtocol", "negotiate",
]
