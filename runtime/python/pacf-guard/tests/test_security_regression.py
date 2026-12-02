"""Negative security regression tests for PACF's application/host boundary."""

import ctypes
import unittest

from pacf_guard.defense import (
    DefenseAction,
    DefenseContext,
    DefenseEngine,
    PolicyShield,
    SafeAction,
    ShieldContext,
)
from pacf_guard.onion import TorProxyPolicy
from pacf_guard.traceback import AuditEvent, AttributionEvidence, EvidenceKind


class SecurityRegressionTests(unittest.TestCase):
    def setUp(self):
        self.engine = DefenseEngine()
        self.shield = PolicyShield()

    @staticmethod
    def context(**changes):
        values = dict(
            request_id="boundary-test",
            payload_size=1024,
            max_payload_size=1024,
            schema_valid=True,
            authenticated=True,
            authorized=True,
            integrity_valid=True,
            rate_within_limit=True,
        )
        values.update(changes)
        return DefenseContext(**values)

    def test_low_privilege_application_cannot_request_privileged_path(self):
        # A low-privilege host identity is denied even when an attacker marks
        # the request as anomalous or also supplies an integrity-failure flag.
        context = self.context(
            authenticated=True,
            authorized=False,
            integrity_valid=False,
            anomaly_score=1.0,
            local_component_id="protected-worker",
        )
        result = self.engine.evaluate(context)
        self.assertEqual(result.action, DefenseAction.DENY)
        self.assertIn("capability_denied", result.reason_codes)
        self.assertNotEqual(result.action, DefenseAction.QUARANTINE_LOCAL_COMPONENT)

    def test_unknown_privileged_command_templates_are_rejected(self):
        context = ShieldContext()
        for proposal in ("GRANT_ADMIN", "RUN_AS_ROOT", "EXEC_SHELL", "delete_all"):
            with self.subTest(proposal=proposal):
                with self.assertRaises(TypeError):
                    self.shield.validate(proposal, context)
        with self.assertRaises(PermissionError):
            self.shield.validate(10000, context)

    def test_unprivileged_state_cannot_select_verified_failover(self):
        context = ShieldContext(
            standby_verified_and_fenced=False,
            failover_allowed_by_task_contract=False,
        )
        with self.assertRaises(PermissionError):
            self.shield.validate(SafeAction.PREFER_VERIFIED_STANDBY, context)

    def test_maximum_payload_boundary_is_accepted(self):
        result = self.engine.evaluate(self.context(payload_size=1024, max_payload_size=1024))
        self.assertEqual(result.action, DefenseAction.ALLOW)

    def test_maximum_payload_plus_one_is_denied(self):
        result = self.engine.evaluate(self.context(payload_size=1025, max_payload_size=1024))
        self.assertEqual(result.action, DefenseAction.DENY)
        self.assertIn("payload_limit_exceeded", result.reason_codes)

    def test_null_and_control_characters_are_rejected_before_policy(self):
        for invalid in ("request\x00id", "request\nnext", "request\x1b[31m"):
            with self.subTest(invalid=repr(invalid)):
                with self.assertRaises(ValueError):
                    self.context(request_id=invalid)

    def test_pointer_like_foreign_object_is_rejected_without_dereference(self):
        invalid_pointer = ctypes.c_void_p(1)
        with self.assertRaises(TypeError):
            self.engine.evaluate(invalid_pointer)  # type: ignore[arg-type]

    def test_authorization_precedes_integrity_quarantine_side_effect(self):
        result = self.engine.evaluate(self.context(
            authenticated=False,
            authorized=False,
            integrity_valid=False,
            local_component_id="host-worker",
        ))
        self.assertEqual(result.action, DefenseAction.DENY)
        self.assertIsNone(result.local_component_id)

    def test_unexpected_command_order_is_rejected_before_identity_or_dispatch(self):
        result = self.engine.evaluate(self.context(
            call_order_valid=False,
            authenticated=True,
            authorized=True,
            integrity_valid=True,
        ))
        self.assertEqual(result.action, DefenseAction.DENY)
        self.assertIn("invalid_call_order", result.reason_codes)

    def test_policy_context_rejects_truthy_non_boolean_values(self):
        with self.assertRaises(TypeError):
            ShieldContext(background_work_present="yes")  # type: ignore[arg-type]

    def test_non_context_object_is_rejected(self):
        with self.assertRaises(TypeError):
            self.engine.evaluate({"authenticated": True})  # type: ignore[arg-type]

    def test_tor_url_rejects_null_byte_control_character_and_oversize(self):
        policy = TorProxyPolicy(allowed_hosts=frozenset({"updates.example.org"}))
        for url in (
            "https://updates.example.org/\x00hidden",
            "https://updates.example.org/\x1b",
            "https://updates.example.org/" + ("a" * 4100),
        ):
            with self.subTest(url_length=len(url)):
                with self.assertRaises(ValueError):
                    policy.validate_url(url)

    def test_tor_allowlist_rejects_non_string_host_entries(self):
        with self.assertRaises(TypeError):
            TorProxyPolicy(allowed_hosts=frozenset({123}))  # type: ignore[arg-type]

    def test_audit_event_rejects_null_and_control_characters(self):
        with self.assertRaises(ValueError):
            AuditEvent.create(
                event_id="id\x00forged",
                actor_ref="service:test",
                action="read",
                resource_ref="cache:item",
                decision="allowed",
            )

    def test_attribution_evidence_rejects_control_characters(self):
        with self.assertRaises(ValueError):
            AttributionEvidence(
                kind=EvidenceKind.MTLS_PRINCIPAL,
                technical_principal="service:test",
                verified=True,
                independent_source="source\x00forged",
                note_code="verified",
            )


if __name__ == "__main__":
    unittest.main()
