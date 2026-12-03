import unittest

from pacf_security import RecoveryAction, RecoveryCoordinator, RecoveryEvidence, RecoveryStage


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



if __name__ == "__main__":
    unittest.main()
