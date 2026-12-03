import unittest
from pacf_protocol import TelemetryEvent
from pacf_adaptive import (
    EvaluationStatus, PlanRunMetrics, evaluate_candidate, OfflineDataset, OfflineSample,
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



class EvaluationTests(unittest.TestCase):
    def _run(self, plan_id, *, elapsed=100.0, cpu=80.0, transfer=4096,
             memory=8192, energy=4.0, output="c" * 64, workload="b" * 64):
        return PlanRunMetrics(
            contract_fingerprint="a" * 64,
            workload_fingerprint=workload,
            plan_id=plan_id,
            output_digest=output,
            elapsed_ms=elapsed,
            process_cpu_ms=cpu,
            transfer_bytes=transfer,
            peak_memory_bytes=memory,
            energy_joules=energy,
        )

    def test_exact_candidate_with_improvements_is_learning_eligible(self):
        baseline = self._run("baseline")
        candidate = self._run(
            "candidate", elapsed=80.0, cpu=60.0, transfer=2048,
            memory=4096, energy=3.0,
        )
        result = evaluate_candidate(
            baseline, candidate, candidate_within_contract=True,
        )
        self.assertEqual(result.status, EvaluationStatus.ELIGIBLE)
        self.assertTrue(result.learning_eligible)
        self.assertEqual(result.elapsed_ms_saved, 20.0)
        self.assertEqual(result.transfer_bytes_saved, 2048)
        self.assertTrue(result.pareto_dominates_baseline)

    def test_tradeoff_is_not_collapsed_to_a_scalar(self):
        baseline = self._run("baseline")
        candidate = self._run("candidate", elapsed=70.0, transfer=8192)
        result = evaluate_candidate(
            baseline, candidate, candidate_within_contract=True,
        )
        self.assertTrue(result.learning_eligible)
        self.assertGreater(result.elapsed_ms_saved, 0)
        self.assertLess(result.transfer_bytes_saved, 0)
        self.assertFalse(result.pareto_dominates_baseline)

    def test_output_mismatch_is_never_learning_eligible(self):
        result = evaluate_candidate(
            self._run("baseline"),
            self._run("candidate", output="d" * 64),
            candidate_within_contract=True,
        )
        self.assertEqual(result.status, EvaluationStatus.OUTPUT_MISMATCH)
        self.assertFalse(result.learning_eligible)
        self.assertIsNone(result.elapsed_ms_saved)

    def test_candidate_outside_contract_is_rejected(self):
        result = evaluate_candidate(
            self._run("baseline"), self._run("candidate"),
            candidate_within_contract=False,
        )
        self.assertEqual(result.status, EvaluationStatus.CONTRACT_REJECTED)
        self.assertFalse(result.learning_eligible)

    def test_contract_and_workload_mismatch_are_rejected(self):
        baseline = self._run("baseline")
        wrong_contract = PlanRunMetrics(
            "e" * 64, "b" * 64, "candidate", "c" * 64, 80.0,
        )
        wrong_workload = self._run("candidate", workload="f" * 64)
        self.assertEqual(
            evaluate_candidate(baseline, wrong_contract, candidate_within_contract=True).status,
            EvaluationStatus.CONTRACT_MISMATCH,
        )
        self.assertEqual(
            evaluate_candidate(baseline, wrong_workload, candidate_within_contract=True).status,
            EvaluationStatus.WORKLOAD_MISMATCH,
        )

    def test_unknown_metrics_are_not_fabricated(self):
        baseline = self._run("baseline", transfer=100)
        candidate = self._run("candidate", elapsed=90.0, transfer=None)
        result = evaluate_candidate(
            baseline, candidate, candidate_within_contract=True,
        )
        self.assertIsNone(result.transfer_bytes_saved)
        self.assertFalse(result.pareto_dominates_baseline)

    def test_both_unknown_metrics_do_not_block_elapsed_pareto_comparison(self):
        baseline = self._run("baseline", transfer=None, memory=None, energy=None)
        candidate = self._run(
            "candidate", elapsed=90.0, transfer=None, memory=None, energy=None,
        )
        result = evaluate_candidate(
            baseline, candidate, candidate_within_contract=True,
        )
        self.assertTrue(result.pareto_dominates_baseline)

    def test_invalid_run_measurements_are_rejected(self):
        with self.assertRaises(ValueError):
            self._run("bad", elapsed=float("nan"))
        with self.assertRaises(ValueError):
            self._run("bad", transfer=-1)
        with self.assertRaises(ValueError):
            PlanRunMetrics("not-a-digest", "b" * 64, "bad", "c" * 64, 1.0)


class ReplayBufferRingTests(unittest.TestCase):
    def test_full_buffer_overwrites_oldest_and_sampling_is_seeded(self):
        first = ReplayTransition((1.0,), PlannerAction(ActionKind.KEEP_BASELINE), 1.0, (2.0,), False)
        second = ReplayTransition((2.0,), PlannerAction(ActionKind.KEEP_BASELINE), 2.0, (3.0,), False)
        third = ReplayTransition((3.0,), PlannerAction(ActionKind.KEEP_BASELINE), 3.0, (4.0,), False)
        buffer = ReplayBuffer(capacity=2)
        buffer.append(first)
        buffer.append(second)
        buffer.append(third)
        sample_a = buffer.sample(2, seed=17)
        sample_b = buffer.sample(2, seed=17)
        self.assertEqual(sample_a, sample_b)
        self.assertCountEqual(sample_a, (second, third))



class OfflineDatasetTests(unittest.TestCase):
    def _sample(self, index=0, *, family=None, elapsed=90.0, output="c" * 64):
        baseline = PlanRunMetrics(
            "a" * 64, "b" * 64, "baseline", "c" * 64, 100.0,
            80.0, 4096, 8192, 4.0,
        )
        candidate = PlanRunMetrics(
            "a" * 64, "b" * 64, "candidate-" + str(index), output, elapsed,
            70.0, 2048, 4096, 3.0,
        )
        return OfflineSample(
            workload_group_fingerprint=family or (format(index + 1, "064x")),
            action=PlannerAction(ActionKind.SELECT_RESOURCE, "gpu-" + str(index % 2)),
            compute_core_gate_passed=True,
            baseline=baseline,
            candidate=candidate,
        )

    def test_sample_roundtrip_and_digest(self):
        sample = self._sample()
        restored = OfflineSample.from_json(sample.to_json())
        self.assertEqual(restored, sample)
        self.assertEqual(restored.sample_id, sample.sample_id)

    def test_sample_rejects_unknown_action_schema(self):
        import json
        record = json.loads(self._sample().to_json())
        record["action"]["kind"] = "run-arbitrary-command"
        # Recompute the outer record digest so schema validation, not the hash, rejects it.
        record.pop("sample_id")
        payload = dict(record)
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        import hashlib
        record["sample_id"] = hashlib.sha256(canonical).hexdigest()
        with self.assertRaises(ValueError):
            OfflineSample.from_json(json.dumps(record, sort_keys=True, separators=(",", ":")))

    def test_sample_rejects_incorrect_result(self):
        with self.assertRaises(ValueError):
            self._sample(output="d" * 64)

    def test_sample_requires_explicit_compute_core_gate(self):
        sample = self._sample()
        with self.assertRaises(ValueError):
            OfflineSample(
                workload_group_fingerprint=sample.workload_group_fingerprint,
                action=PlannerAction(ActionKind.SELECT_RESOURCE, "gpu-0"),
                compute_core_gate_passed=False,
                baseline=sample.baseline,
                candidate=sample.candidate,
            )

    def test_dataset_jsonl_roundtrip_and_deduplication(self):
        dataset = OfflineDataset()
        sample = self._sample()
        dataset.append(sample)
        restored = OfflineDataset.from_jsonl(dataset.to_jsonl())
        self.assertEqual(len(restored), 1)
        self.assertEqual(restored.to_jsonl(), dataset.to_jsonl())
        with self.assertRaises(KeyError):
            dataset.append(sample)

    def test_dataset_bounds_reject_without_eviction(self):
        dataset = OfflineDataset(max_records=1, max_total_bytes=4096, max_record_bytes=2048)
        dataset.append(self._sample(0))
        with self.assertRaises(OverflowError):
            dataset.append(self._sample(1))
        self.assertEqual(len(dataset), 1)

    def test_tampered_record_is_rejected(self):
        import json
        record = json.loads(self._sample().to_json())
        record["candidate"]["elapsed_ms"] = 1.0
        with self.assertRaises(ValueError):
            OfflineSample.from_json(json.dumps(record, separators=(",", ":"), sort_keys=True))

    def test_workload_families_do_not_cross_dataset_splits(self):
        dataset = OfflineDataset()
        for index in range(20):
            family = format((index // 2) + 100, "064x")
            dataset.append(self._sample(index, family=family))
        first = dataset.split(seed="split-v1")
        second = dataset.split(seed="split-v1")
        self.assertEqual(
            tuple(x.sample_id for x in first.train),
            tuple(x.sample_id for x in second.train),
        )
        owners = {}
        for name, rows in (
            ("train", first.train), ("validation", first.validation), ("test", first.test)
        ):
            for row in rows:
                previous = owners.setdefault(row.workload_group_fingerprint, name)
                self.assertEqual(previous, name)

    def test_dataset_rejects_blank_lines_and_bad_split_percentages(self):
        dataset = OfflineDataset()
        with self.assertRaises(ValueError):
            OfflineDataset.from_jsonl("\n")
        with self.assertRaises(ValueError):
            dataset.split(seed="x", train_percent=90, validation_percent=10)




if __name__ == "__main__":
    unittest.main()
