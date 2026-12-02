import unittest

from pacf_guard.active_defense import ActiveDefenseDispatcher
from pacf_guard.defense import (
    DefenseAction,
    DefenseContext,
    DefenseEngine,
    PolicyShield,
    SafeAction,
    ShieldContext,
)


class FakeAdapter:
    def __init__(self):
        self.calls = []

    def record_monitoring_event(self, decision):
        self.calls.append(("monitor", decision.request_id))

    def rate_limit_request(self, request_id):
        self.calls.append(("rate_limit", request_id))

    def fence_local_component(self, component_id):
        self.calls.append(("fence", component_id))

    def deny_request(self, request_id):
        self.calls.append(("deny", request_id))

    def notify_operator(self, decision):
        self.calls.append(("notify", decision.request_id))


class DefenseTests(unittest.TestCase):
    def setUp(self):
        self.engine = DefenseEngine()

    def context(self, **changes):
        values = dict(
            request_id="req-1",
            payload_size=128,
            max_payload_size=1024,
            schema_valid=True,
            authenticated=True,
            authorized=True,
            integrity_valid=True,
            rate_within_limit=True,
        )
        values.update(changes)
        return DefenseContext(**values)

    def test_unauthenticated_is_denied_before_anomaly_score(self):
        result = self.engine.evaluate(self.context(authenticated=False, anomaly_score=1.0))
        self.assertEqual(result.action, DefenseAction.DENY)
        self.assertIn("authentication_required", result.reason_codes)

    def test_integrity_failure_fences_only_local_component(self):
        result = self.engine.evaluate(
            self.context(integrity_valid=False, local_component_id="worker-7")
        )
        self.assertEqual(result.action, DefenseAction.QUARANTINE_LOCAL_COMPONENT)
        adapter = FakeAdapter()
        ActiveDefenseDispatcher().dispatch(result, adapter)
        self.assertEqual(adapter.calls, [("fence", "worker-7")])

    def test_high_anomaly_without_component_requires_review(self):
        result = self.engine.evaluate(self.context(anomaly_score=0.99))
        self.assertEqual(result.action, DefenseAction.MANUAL_REVIEW)

    def test_dispatcher_uses_only_local_response_methods(self):
        adapter = FakeAdapter()
        decision = self.engine.evaluate(self.context(rate_within_limit=False))
        ActiveDefenseDispatcher().dispatch(decision, adapter)
        self.assertEqual(adapter.calls, [("rate_limit", "req-1")])

    def test_policy_shield_always_allows_baseline(self):
        allowed = PolicyShield().allowed_actions(ShieldContext(hard_invariant_failure=True))
        self.assertIn(SafeAction.BASELINE, allowed)
        self.assertNotIn(SafeAction.PREFER_VERIFIED_STANDBY, allowed)

    def test_policy_shield_requires_verified_fenced_standby_and_contract(self):
        shield = PolicyShield()
        context = ShieldContext(
            standby_verified_and_fenced=True,
            failover_allowed_by_task_contract=True,
        )
        self.assertEqual(
            shield.validate(SafeAction.PREFER_VERIFIED_STANDBY, context),
            SafeAction.PREFER_VERIFIED_STANDBY,
        )
        with self.assertRaises(PermissionError):
            shield.validate(
                SafeAction.PREFER_VERIFIED_STANDBY,
                ShieldContext(standby_verified_and_fenced=True),
            )

    def test_policy_shield_rejects_boolean_and_float_coercion(self):
        shield = PolicyShield()
        context = ShieldContext()
        with self.assertRaises(TypeError):
            shield.validate(True, context)
        with self.assertRaises(TypeError):
            shield.validate(1.0, context)


if __name__ == "__main__":
    unittest.main()
