"""Atheris/libFuzzer target for event metadata and attribution inputs."""

from __future__ import annotations

import sys
from pathlib import Path

import atheris

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

with atheris.instrument_imports():
    from pacf_guard.traceback import (
        AttributionEngine,
        AttributionEvidence,
        AuditEvent,
        EvidenceKind,
        HashChainLedger,
    )


def TestOneInput(data: bytes) -> None:
    if len(data) > 8192:
        return
    text = bytes(data).decode("utf-8", errors="replace")
    values = (text.split("\x1f", 5) + [""] * 6)[:6]
    fields = [value[:240] for value in values]

    try:
        root = AuditEvent.create(
            event_id=fields[0] or "fuzz-root",
            actor_ref=fields[1] or "service:fuzzer",
            action=fields[2] or "inspect",
            resource_ref=fields[3] or "resource:fuzz",
            decision=fields[4] or "observed",
        )
        child_id = ("child-" + (fields[0] or "fuzz"))[:240]
        child = AuditEvent.create(
            event_id=child_id,
            actor_ref=fields[1] or "service:fuzzer",
            action=fields[2] or "inspect-child",
            resource_ref=fields[3] or "resource:fuzz",
            decision=fields[4] or "observed",
            parent_event_id=root.event_id,
            reason_codes=(fields[5][:80],) if fields[5] else (),
        )
        ledger = HashChainLedger(max_entries=2)
        ledger.append(root)
        ledger.append(child)
        if not ledger.verify():
            raise AssertionError("freshly appended event ledger failed verification")
        ledger.traceback(child.event_id)

        evidence = AttributionEvidence(
            kind=EvidenceKind.MTLS_PRINCIPAL,
            technical_principal=fields[1] or "service:fuzzer",
            verified=bool(data[:1] and data[0] & 1),
            independent_source=fields[2] or "fuzz-source",
            note_code=fields[5][:80] or "fuzz-note",
        )
        AttributionEngine().assess((evidence,))
    except (TypeError, ValueError, OverflowError):
        # Parser and schema rejections are expected; unexpected exceptions
        # remain visible to Atheris as crashes.
        return


def main() -> None:
    atheris.Setup(sys.argv, TestOneInput)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
