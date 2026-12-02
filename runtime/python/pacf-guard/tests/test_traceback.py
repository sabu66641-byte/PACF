import unittest
from dataclasses import replace

from pacf_guard.traceback import (
    AttributionEngine,
    AttributionEvidence,
    AuditEvent,
    EvidenceKind,
    HashChainLedger,
)


class TracebackTests(unittest.TestCase):
    def test_hash_chain_and_causal_trace(self):
        ledger = HashChainLedger()
        root = AuditEvent.create(
            event_id="e1", actor_ref="service:gateway", action="validate",
            resource_ref="task:12", decision="accepted",
        )
        child = AuditEvent.create(
            event_id="e2", actor_ref="service:scheduler", action="schedule",
            resource_ref="task:12", decision="queued", parent_event_id="e1",
        )
        ledger.append(root)
        ledger.append(child)
        self.assertTrue(ledger.verify())
        self.assertEqual([e.event_id for e in ledger.traceback("e2")], ["e1", "e2"])

    def test_hash_chain_detects_modified_event(self):
        ledger = HashChainLedger()
        event = AuditEvent.create(
            event_id="e1", actor_ref="service:a", action="read",
            resource_ref="cache:x", decision="accepted",
        )
        ledger.append(event)
        entry = ledger._entries[0]
        ledger._entries[0] = replace(entry, event=replace(event, decision="forged"))
        self.assertFalse(ledger.verify())

    def test_ledger_capacity_is_bounded(self):
        ledger = HashChainLedger(max_entries=1)
        ledger.append(AuditEvent.create(
            event_id="one", actor_ref="svc", action="read", resource_ref="r", decision="ok"
        ))
        with self.assertRaises(OverflowError):
            ledger.append(AuditEvent.create(
                event_id="two", actor_ref="svc", action="read", resource_ref="r", decision="ok"
            ))

    def test_duplicate_and_missing_parent_are_rejected(self):
        ledger = HashChainLedger()
        child = AuditEvent.create(
            event_id="e2", actor_ref="svc", action="x", resource_ref="r",
            decision="ok", parent_event_id="missing",
        )
        with self.assertRaises(ValueError):
            ledger.append(child)

    def test_attribution_requires_verified_technical_identity(self):
        report = AttributionEngine().assess([
            AttributionEvidence(
                kind=EvidenceKind.NETWORK_METADATA,
                technical_principal="198.51.100.2",
                verified=True,
                independent_source="edge-log",
                note_code="peer_observed",
            ),
        ])
        self.assertIsNone(report.technical_principal)
        self.assertEqual(report.confidence, 0.0)

    def test_attribution_evidence_count_is_bounded(self):
        evidence = [
            AttributionEvidence(
                kind=EvidenceKind.MTLS_PRINCIPAL,
                technical_principal="service:bounded",
                verified=True,
                independent_source=f"source-{index}",
                note_code="verified",
            )
            for index in range(257)
        ]
        with self.assertRaises(ValueError):
            AttributionEngine().assess(evidence)

    def test_attribution_reports_service_principal_not_person(self):
        report = AttributionEngine().assess([
            AttributionEvidence(
                kind=EvidenceKind.MTLS_PRINCIPAL,
                technical_principal="service:worker-a",
                verified=True,
                independent_source="mtls-gateway",
                note_code="cert_valid",
            ),
            AttributionEvidence(
                kind=EvidenceKind.PROCESS_ATTESTATION,
                technical_principal="service:worker-a",
                verified=True,
                independent_source="host-attestor",
                note_code="measurement_valid",
            ),
        ])
        self.assertEqual(report.technical_principal, "service:worker-a")
        self.assertIn("not attribution to a natural person", report.limitations[0])


    def test_audit_reason_codes_reject_control_characters(self):
        with self.assertRaises(ValueError):
            AuditEvent.create(
                event_id="safe-id",
                actor_ref="service:test",
                action="read",
                resource_ref="cache:item",
                decision="denied",
                reason_codes=("bad\\x00reason",),
            )

    def test_parent_event_id_rejects_control_characters(self):
        with self.assertRaises(ValueError):
            AuditEvent.create(
                event_id="child",
                actor_ref="service:test",
                action="read",
                resource_ref="cache:item",
                decision="denied",
                parent_event_id="bad\\nparent",
            )

if __name__ == "__main__":
    unittest.main()
