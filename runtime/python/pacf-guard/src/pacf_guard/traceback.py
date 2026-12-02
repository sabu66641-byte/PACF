"""Tamper-evident event lineage and conservative technical attribution.

The hash chain detects modification inside the retained ledger. It is not
proof against a compromised host or a privileged attacker who can rewrite the
entire ledger; anchor checkpoints externally for stronger guarantees.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import StrEnum
import hashlib
import hmac
import json
import threading
from typing import Iterable


class EvidenceKind(StrEnum):
    MTLS_PRINCIPAL = "mtls_principal"
    SIGNED_WORKLOAD_TOKEN = "signed_workload_token"
    PROCESS_ATTESTATION = "process_attestation"
    RESOURCE_OWNERSHIP = "resource_ownership"
    NETWORK_METADATA = "network_metadata"
    USER_AGENT = "user_agent"


@dataclass(frozen=True, slots=True)
class AttributionEvidence:
    kind: EvidenceKind
    technical_principal: str | None
    verified: bool
    independent_source: str
    note_code: str

    def __post_init__(self) -> None:
        if not isinstance(self.kind, EvidenceKind):
            raise TypeError("kind must be an EvidenceKind")
        if type(self.verified) is not bool:
            raise TypeError("verified must be bool")
        if not isinstance(self.independent_source, str) or not self.independent_source or not isinstance(self.note_code, str) or not self.note_code:
            raise ValueError("evidence source and note code are required strings")
        if any(ord(ch) < 0x20 or ord(ch) == 0x7F for value in (self.independent_source, self.note_code) for ch in value):
            raise ValueError("evidence metadata cannot contain control characters")
        if self.technical_principal is not None:
            if not isinstance(self.technical_principal, str) or len(self.technical_principal) > 160:
                raise ValueError("technical_principal must be a bounded string")
            if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in self.technical_principal):
                raise ValueError("technical_principal cannot contain control characters")
        if len(self.independent_source) > 160 or len(self.note_code) > 80:
            raise ValueError("evidence metadata is too long")


@dataclass(frozen=True, slots=True)
class AttributionReport:
    technical_principal: str | None
    confidence: float
    supporting_sources: tuple[str, ...]
    limitations: tuple[str, ...]


class AttributionEngine:
    """Attributes events to technical service identities, never to a person."""

    _TRUST_WEIGHTS = {
        EvidenceKind.MTLS_PRINCIPAL: 0.55,
        EvidenceKind.SIGNED_WORKLOAD_TOKEN: 0.55,
        EvidenceKind.PROCESS_ATTESTATION: 0.25,
        EvidenceKind.RESOURCE_OWNERSHIP: 0.15,
        EvidenceKind.NETWORK_METADATA: 0.0,
        EvidenceKind.USER_AGENT: 0.0,
    }

    def assess(self, evidence: Iterable[AttributionEvidence]) -> AttributionReport:
        grouped: dict[str, dict[str, float]] = {}
        for evidence_index, item in enumerate(evidence):
            if evidence_index >= 256:
                raise ValueError("attribution evidence exceeds the 256-record bound")
            if not item.verified or item.technical_principal is None:
                continue
            weight = self._TRUST_WEIGHTS[item.kind]
            if weight <= 0.0:
                continue
            if item.technical_principal not in grouped and len(grouped) >= 64:
                raise ValueError("technical-principal cardinality exceeds the 64-principal bound")
            source_map = grouped.setdefault(item.technical_principal, {})
            if item.independent_source not in source_map and len(source_map) >= 16:
                raise ValueError("independent evidence-source count exceeds the 16-source bound")
            source_map[item.independent_source] = max(
                source_map.get(item.independent_source, 0.0), weight
            )

        if not grouped:
            return AttributionReport(
                technical_principal=None,
                confidence=0.0,
                supporting_sources=(),
                limitations=(
                    "No independently verified technical identity evidence was supplied.",
                    "Network metadata and user-agent strings are contextual signals, not identity proof.",
                    "No conclusion about an individual's identity, intent, or culpability is possible.",
                ),
            )

        ranked = sorted(
            grouped.items(),
            key=lambda pair: sum(pair[1].values()),
            reverse=True,
        )
        principal, sources = ranked[0]
        weights = sorted(sources.values(), reverse=True)
        confidence = 0.0
        remaining = 1.0
        for weight in weights:
            confidence += remaining * weight
            remaining *= 1.0 - weight
        confidence = min(confidence, 0.95)
        if len(ranked) > 1:
            runner_up = sum(ranked[1][1].values())
            winner = sum(sources.values())
            if runner_up >= winner * 0.75:
                confidence *= 0.65
        return AttributionReport(
            technical_principal=principal,
            confidence=round(confidence, 4),
            supporting_sources=tuple(sorted(sources)),
            limitations=(
                "This is technical-principal attribution, not attribution to a natural person.",
                "Credential compromise, shared workloads, and host compromise can invalidate identity assumptions.",
                "Confidence is an evidence summary, not a probability of guilt or malicious intent.",
            ),
        )


@dataclass(frozen=True, slots=True)
class AuditEvent:
    event_id: str
    timestamp: str
    actor_ref: str
    action: str
    resource_ref: str
    decision: str
    parent_event_id: str | None = None
    reason_codes: tuple[str, ...] = ()

    @classmethod
    def create(
        cls,
        *,
        event_id: str,
        actor_ref: str,
        action: str,
        resource_ref: str,
        decision: str,
        parent_event_id: str | None = None,
        reason_codes: tuple[str, ...] = (),
    ) -> "AuditEvent":
        return cls(
            event_id=event_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
            actor_ref=actor_ref,
            action=action,
            resource_ref=resource_ref,
            decision=decision,
            parent_event_id=parent_event_id,
            reason_codes=reason_codes,
        )

    def __post_init__(self) -> None:
        for name in ("event_id", "timestamp", "actor_ref", "action", "resource_ref", "decision"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value or len(value) > 240:
                raise ValueError(f"{name} must be a non-empty string of at most 240 characters")
            if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
                raise ValueError(f"{name} cannot contain control characters")
        if self.parent_event_id is not None:
            if not isinstance(self.parent_event_id, str) or not self.parent_event_id or len(self.parent_event_id) > 240:
                raise ValueError("parent_event_id must be a bounded non-empty string")
            if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in self.parent_event_id):
                raise ValueError("parent_event_id cannot contain control characters")
        if len(self.reason_codes) > 16 or any(
            not isinstance(code, str)
            or not code
            or len(code) > 80
            or any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in code)
            for code in self.reason_codes
        ):
            raise ValueError("reason_codes must contain at most 16 bounded strings without control characters")


@dataclass(frozen=True, slots=True)
class LedgerEntry:
    event: AuditEvent
    previous_hash: str
    entry_hash: str


def _canonical_event(event: AuditEvent) -> bytes:
    return json.dumps(
        asdict(event), sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


class HashChainLedger:
    """Thread-safe, append-only in-memory audit ledger with parent lineage."""

    GENESIS = "0" * 64

    def __init__(self, *, max_entries: int = 10_000) -> None:
        if not 1 <= max_entries <= 100_000:
            raise ValueError("max_entries must be within 1..100000")
        self._max_entries = max_entries
        self._entries: list[LedgerEntry] = []
        self._by_id: dict[str, LedgerEntry] = {}
        self._lock = threading.RLock()

    def append(self, event: AuditEvent) -> LedgerEntry:
        with self._lock:
            if event.event_id in self._by_id:
                raise ValueError("duplicate event_id")
            if len(self._entries) >= self._max_entries:
                raise OverflowError("audit ledger capacity reached; export/rotate externally")
            if event.parent_event_id is not None and event.parent_event_id not in self._by_id:
                raise ValueError("parent event must exist before child event")
            previous = self._entries[-1].entry_hash if self._entries else self.GENESIS
            digest = hashlib.sha256(bytes.fromhex(previous) + _canonical_event(event)).hexdigest()
            entry = LedgerEntry(event=event, previous_hash=previous, entry_hash=digest)
            self._entries.append(entry)
            self._by_id[event.event_id] = entry
            return entry

    def verify(self) -> bool:
        with self._lock:
            previous = self.GENESIS
            seen: set[str] = set()
            for entry in self._entries:
                if entry.previous_hash != previous or entry.event.event_id in seen:
                    return False
                expected = hashlib.sha256(
                    bytes.fromhex(previous) + _canonical_event(entry.event)
                ).hexdigest()
                if not hmac.compare_digest(expected, entry.entry_hash):
                    return False
                if entry.event.parent_event_id is not None and entry.event.parent_event_id not in seen:
                    return False
                seen.add(entry.event.event_id)
                previous = entry.entry_hash
            return len(seen) == len(self._by_id)

    def traceback(self, event_id: str) -> tuple[AuditEvent, ...]:
        """Return causal ancestors from root to the selected event."""
        with self._lock:
            if event_id not in self._by_id:
                raise KeyError(event_id)
            path: list[AuditEvent] = []
            current: AuditEvent | None = self._by_id[event_id].event
            while current is not None:
                path.append(current)
                parent = current.parent_event_id
                current = self._by_id[parent].event if parent is not None else None
            path.reverse()
            return tuple(path)

    @property
    def head_hash(self) -> str:
        with self._lock:
            return self._entries[-1].entry_hash if self._entries else self.GENESIS

    def snapshot(self) -> tuple[LedgerEntry, ...]:
        with self._lock:
            return tuple(self._entries)
