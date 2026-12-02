import unittest
from pacf_protocol import TelemetryEvent
from pacf_adaptive import (
    ActionKind, ConstrainedPlanner, PlannerAction, PlannerObservation, ReplayBuffer,
    ReplayTransition, TelemetryFeatureAdapter, RecoveryAction, RecoveryCoordinator,
    RecoveryEvidence, RecoveryStage,
)


class FixedPolicy:
    def __init__(self, action=None, error=False):
        self.action, self.error = action, error
    def propose(self, observation):
        if self.error:
            raise RuntimeError("model unavailable")
        return self.action


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.observation = PlannerObservation("a" * 64, (0.2, 0.8), ("cpu-0", "gpu-0"), True)

    def test_no_policy_uses_baseline(self):
        result = ConstrainedPlanner().decide(self.observation)
        self.assertEqual(result.action.kind, ActionKind.KEEP_BASELINE)
        self.assertTrue(result.used_fallback)

    def test_eligible_resource_proposal_is_accepted(self):
        action = PlannerAction(ActionKind.SELECT_RESOURCE, "gpu-0")
        result = ConstrainedPlanner(FixedPolicy(action)).decide(self.observation)
        self.assertEqual(result.action, action)
        self.assertTrue(result.accepted)

    def test_ineligible_resource_is_rejected_to_baseline(self):
        action = PlannerAction(ActionKind.SELECT_RESOURCE, "untrusted-node")
        result = ConstrainedPlanner(FixedPolicy(action)).decide(self.observation)
        self.assertFalse(result.accepted)
        self.assertTrue(result.used_fallback)
        self.assertEqual(result.action.kind, ActionKind.KEEP_BASELINE)

    def test_defer_requires_explicit_contract_permission(self):
        action = PlannerAction(ActionKind.DEFER_WITHIN_DEADLINE)
        no_defer = PlannerObservation("b" * 64, (), ("cpu",), False)
        self.assertFalse(ConstrainedPlanner(FixedPolicy(action)).decide(no_defer).accepted)
        self.assertTrue(ConstrainedPlanner(FixedPolicy(action)).decide(self.observation).accepted)

    def test_policy_error_falls_back(self):
        result = ConstrainedPlanner(FixedPolicy(error=True)).decide(self.observation)
        self.assertTrue(result.used_fallback)
        self.assertEqual(result.reason, "policy_error_baseline_fallback")

    def test_replay_buffer_is_bounded_and_seeded(self):
        buffer = ReplayBuffer(capacity=2)
        transition = ReplayTransition((1.0,), PlannerAction(ActionKind.KEEP_BASELINE), 0.5, (2.0,), False)
        for _ in range(3):
            buffer.append(transition)
        self.assertEqual(len(buffer), 2)
        self.assertEqual(buffer.sample(1, seed=7), buffer.sample(1, seed=7))

    def test_replay_rejects_non_finite_values(self):
        with self.assertRaises(ValueError):
            ReplayTransition((float("nan"),), PlannerAction(ActionKind.KEEP_BASELINE), 0.0, (), False)


class RecoveryTests(unittest.TestCase):
    def test_anomaly_score_alone_cannot_start_recovery(self):
        with self.assertRaises(PermissionError):
            RecoveryCoordinator().start(RecoveryEvidence(independent_signal_count=1))

    def test_deterministic_failure_can_start_recovery(self):
        coordinator = RecoveryCoordinator()
        proposal = coordinator.start(RecoveryEvidence(deterministic_invariant_failure=True))
        self.assertEqual(proposal.next_stage, RecoveryStage.SUSPECT)

    def test_full_verified_recovery_path(self):
        coordinator = RecoveryCoordinator()
        coordinator.start(RecoveryEvidence(independent_signal_count=2))
        self.assertEqual(coordinator.advance(RecoveryEvidence()).action, RecoveryAction.FENCE_TARGET)
        coordinator.advance(RecoveryEvidence())
        verified = RecoveryEvidence(artifact_authentic=True, artifact_integrity_valid=True, compatible=True, fresh=True)
        self.assertEqual(coordinator.advance(verified).next_stage, RecoveryStage.STAGING)
        coordinator.advance(verified)
        self.assertEqual(coordinator.advance(RecoveryEvidence(health_checks_passed=True)).next_stage, RecoveryStage.CANARY)
        final = coordinator.advance(RecoveryEvidence(canary_passed=True))
        self.assertEqual(final.next_stage, RecoveryStage.PROMOTED)
        self.assertTrue(final.requires_external_authority)

    def test_unverified_artifact_enters_manual_hold(self):
        coordinator = RecoveryCoordinator()
        coordinator.start(RecoveryEvidence(deterministic_invariant_failure=True))
        coordinator.advance(RecoveryEvidence())
        coordinator.advance(RecoveryEvidence())
        result = coordinator.advance(RecoveryEvidence(artifact_authentic=True))
        self.assertEqual(result.next_stage, RecoveryStage.MANUAL_HOLD)
        self.assertEqual(result.action, RecoveryAction.REQUEST_MANUAL_REVIEW)

    def test_failed_health_check_rolls_back(self):
        coordinator = RecoveryCoordinator()
        coordinator.start(RecoveryEvidence(independent_signal_count=2))
        coordinator.advance(RecoveryEvidence())
        coordinator.advance(RecoveryEvidence())
        verified = RecoveryEvidence(artifact_authentic=True, artifact_integrity_valid=True, compatible=True, fresh=True)
        coordinator.advance(verified)
        coordinator.advance(verified)
        result = coordinator.advance(RecoveryEvidence(health_checks_passed=False))
        self.assertEqual(result.next_stage, RecoveryStage.ROLLED_BACK)

    def test_terminal_state_cannot_advance(self):
        coordinator = RecoveryCoordinator()
        coordinator.start(RecoveryEvidence(deterministic_invariant_failure=True))
        coordinator.advance(RecoveryEvidence())
        coordinator.advance(RecoveryEvidence())
        result = coordinator.advance(RecoveryEvidence())
        self.assertEqual(result.next_stage, RecoveryStage.MANUAL_HOLD)
        with self.assertRaises(RuntimeError):
            coordinator.advance(RecoveryEvidence())


class TelemetryAdapterTests(unittest.TestCase):
    def test_cc_telemetry_maps_to_bounded_aic_features(self):
        event = TelemetryEvent("event-1", "request-1", "a" * 64, 10.0, "gpu", "completed",
                               12.0, 10.0, 2048, 1.0, 4096, None)
        observation = TelemetryFeatureAdapter().from_event(
            event, eligible_resources=("gpu:0",), can_defer=True,
        )
        self.assertEqual(observation.contract_fingerprint, "a" * 64)
        self.assertEqual(observation.features[2], 2048.0)
        self.assertEqual(observation.features[10], 0.0)
        self.assertEqual(observation.eligible_resources, ("gpu:0",))

    def test_unmeasured_telemetry_stays_unknown(self):
        event = TelemetryEvent("event-2", "request-2", "b" * 64, 11.0, "cpu", "completed",
                               4.0, None, None, None, None, None)
        observation = TelemetryFeatureAdapter().from_event(event, eligible_resources=("cpu:0",))
        self.assertEqual(observation.features[1:6], (0.0, 0.0, 0.0, 0.0, 0.0))
        self.assertEqual(observation.features[6:11], (0.0, 0.0, 0.0, 0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
