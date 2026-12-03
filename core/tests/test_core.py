import json
import sqlite3
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from pacf_core import (
    BaselineExecutor, CancellationToken, CNFDecision, CausalDataFabric,
    ComputationContract, ComputeResource, ComputationalNecessityField,
    CorrectnessClass, CostEstimate, DataResidency, ExecutionCancelled,
    ExecutionContext, ExecutionDeadlineExceeded, InMemoryResultStore, InputVersion,
    NoFeasiblePlanError, NoTransferRouteError, ProofChecker, ResidentComputeCell,
    ResourceBudget, ResultRecord, SQLiteResultStore, TransferLink, UnknownDataResidencyError,
    MeasurementSnapshot, BenchmarkHarness, BenchmarkCorrectnessError,
    estimate_data_movement, select_resource, sha256_output_digest,
)


class ContractTests(unittest.TestCase):
    def test_contract_normalizes_inputs_and_fingerprint(self):
        a = ComputationContract.create(task_id="sum", semantic_version="1", inputs=[InputVersion("b", "2"), InputVersion("a", "1")], output_schema="int")
        b = ComputationContract.create(task_id="sum", semantic_version="1", inputs=[InputVersion("a", "1"), InputVersion("b", "2")], output_schema="int")
        self.assertEqual(a.inputs, b.inputs)
        self.assertEqual(a.fingerprint, b.fingerprint)

    def test_duplicate_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            ComputationContract.create(task_id="sum", semantic_version="1", inputs=[InputVersion("a", "1"), InputVersion("a", "2")], output_schema="int")

    def test_bounded_approximation_requires_error_contract(self):
        with self.assertRaises(ValueError):
            ComputationContract.create(task_id="x", semantic_version="1", inputs=[], output_schema="float", correctness=CorrectnessClass.BOUNDED_APPROXIMATION)

    def test_total_time_and_energy_budgets_are_part_of_fingerprint(self):
        base = ComputationContract.create(task_id="x", semantic_version="1", inputs=[], output_schema="int")
        limited = ComputationContract.create(task_id="x", semantic_version="1", inputs=[], output_schema="int", resource_budget=ResourceBudget(max_total_seconds=3.0, max_energy_joules=10.0))
        self.assertNotEqual(base.fingerprint, limited.fingerprint)
        with self.assertRaises(ValueError):
            ResourceBudget(max_total_seconds=0)


class CNFTests(unittest.TestCase):
    def setUp(self):
        self.contract = ComputationContract.create(task_id="sum", semantic_version="1", inputs=[InputVersion("left", "v1"), InputVersion("right", "v3")], output_schema="integer", valid_until=100.0)
        self.output_bytes = b'{"sum":4}'
        self.result = ResultRecord(
            "r-1", "sum", "1", self.contract.fingerprint, self.contract.inputs,
            10.0, 90.0, sha256_output_digest(self.output_bytes),
        )
        self.checker = ProofChecker()
        self.proof = self.checker.issue(self.contract, self.result, now=20.0)

    def test_valid_proof_permits_reuse_only_with_matching_serialized_output(self):
        out = ComputationalNecessityField(self.checker).decide(
            self.contract, current_inputs=self.contract.inputs, prior_result=self.result,
            proof=self.proof, serialized_output=self.output_bytes, now=30.0,
        )
        self.assertEqual(out.decision, CNFDecision.REUSE_VALID_RESULT)
        self.assertEqual(out.output_bytes, self.output_bytes)

    def test_metadata_only_reuse_is_not_permitted(self):
        out = ComputationalNecessityField(self.checker).decide(
            self.contract, current_inputs=self.contract.inputs,
            prior_result=self.result, proof=self.proof, now=30.0,
        )
        self.assertEqual(out.decision, CNFDecision.EXECUTE_EXACT)
        self.assertEqual(out.reason, "serialized_output_unavailable")

    def test_unknown_dependency_forces_exact_execution(self):
        out = ComputationalNecessityField().decide(self.contract, current_inputs=None, prior_result=self.result, proof=self.proof, serialized_output=self.output_bytes, now=30.0)
        self.assertEqual(out.decision, CNFDecision.EXECUTE_EXACT)

    def test_changed_dependency_forces_exact_execution(self):
        current = (InputVersion("left", "v2"), InputVersion("right", "v3"))
        out = ComputationalNecessityField().decide(self.contract, current_inputs=current, prior_result=self.result, proof=self.proof, serialized_output=self.output_bytes, now=30.0)
        self.assertEqual(out.decision, CNFDecision.EXECUTE_EXACT)

    def test_expired_result_cannot_be_reused(self):
        out = ComputationalNecessityField().decide(self.contract, current_inputs=self.contract.inputs, prior_result=self.result, proof=self.proof, serialized_output=self.output_bytes, now=91.0)
        self.assertEqual(out.decision, CNFDecision.EXECUTE_EXACT)

    def test_tampered_proof_cannot_be_reused(self):
        out = ComputationalNecessityField().decide(
            self.contract, current_inputs=self.contract.inputs, prior_result=self.result,
            proof=replace(self.proof, proof_digest="0" * 64),
            serialized_output=self.output_bytes, now=30.0,
        )
        self.assertEqual(out.decision, CNFDecision.EXECUTE_EXACT)

    def test_output_digest_helper_hashes_exact_bytes(self):
        self.assertEqual(sha256_output_digest(b"abc"), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
        with self.assertRaises(TypeError):
            sha256_output_digest("abc")

    def test_output_digest_is_required_to_issue_reuse_proof(self):
        legacy = replace(self.result, output_digest=None)
        self.assertIsNone(self.checker.issue(self.contract, legacy, now=20.0))

    def test_tampered_output_digest_invalidates_proof(self):
        tampered = replace(self.result, output_digest="b" * 64)
        out = ComputationalNecessityField(self.checker).decide(
            self.contract, current_inputs=self.contract.inputs, prior_result=tampered,
            proof=self.proof, serialized_output=self.output_bytes, now=30.0,
        )
        self.assertEqual(out.decision, CNFDecision.EXECUTE_EXACT)

    def test_malformed_current_inputs_fail_closed(self):
        out = ComputationalNecessityField().decide(self.contract, current_inputs=("left",), prior_result=self.result, proof=self.proof, serialized_output=self.output_bytes, now=30.0)
        self.assertEqual(out.reason, "dependency_state_malformed")

    def test_result_store_binds_reuse_to_saved_bytes(self):
        store = InMemoryResultStore(capacity=2)
        store.put(self.result, self.output_bytes)
        out = ComputationalNecessityField(self.checker).decide_from_store(
            self.contract, current_inputs=self.contract.inputs, result_id=self.result.result_id,
            proof=self.proof, result_store=store, now=30.0,
        )
        self.assertEqual(out.decision, CNFDecision.REUSE_VALID_RESULT)
        self.assertEqual(out.output_bytes, self.output_bytes)

    def test_result_store_rejects_mismatched_bytes(self):
        store = InMemoryResultStore()
        with self.assertRaises(ValueError):
            store.put(self.result, b"tampered")

    def test_missing_or_corrupted_store_entry_falls_back_to_exact(self):
        store = InMemoryResultStore()
        missing = ComputationalNecessityField().decide_from_store(
            self.contract, current_inputs=self.contract.inputs, result_id="missing",
            proof=self.proof, result_store=store, now=30.0,
        )
        self.assertEqual(missing.decision, CNFDecision.EXECUTE_EXACT)
        store.put(self.result, self.output_bytes)
        stored = store._records[self.result.result_id]
        object.__setattr__(stored, "output_bytes", b"tampered")
        corrupted = ComputationalNecessityField().decide_from_store(
            self.contract, current_inputs=self.contract.inputs, result_id=self.result.result_id,
            proof=self.proof, result_store=store, now=30.0,
        )
        self.assertEqual(corrupted.decision, CNFDecision.EXECUTE_EXACT)

    def test_result_store_does_not_silently_replace_or_evict(self):
        store = InMemoryResultStore(capacity=1)
        store.put(self.result, self.output_bytes)
        with self.assertRaises(KeyError):
            store.put(self.result, self.output_bytes)
        other = replace(self.result, result_id="r-2")
        with self.assertRaises(OverflowError):
            store.put(other, self.output_bytes)

    def test_result_store_enforces_per_record_and_total_byte_budgets(self):
        too_small = InMemoryResultStore(capacity=2, max_result_bytes=8, max_total_bytes=16)
        with self.assertRaises(ValueError):
            too_small.put(self.result, self.output_bytes)
        bounded = InMemoryResultStore(capacity=2, max_result_bytes=9, max_total_bytes=9)
        bounded.put(self.result, self.output_bytes)
        self.assertEqual(bounded.bytes_used, len(self.output_bytes))
        other = replace(self.result, result_id="r-2")
        with self.assertRaises(OverflowError):
            bounded.put(other, self.output_bytes)
        self.assertEqual(len(bounded), 1)
        self.assertEqual(bounded.bytes_used, len(self.output_bytes))

    def test_result_store_rejects_inconsistent_byte_limits(self):
        with self.assertRaises(ValueError):
            InMemoryResultStore(max_result_bytes=10, max_total_bytes=9)

    def test_sqlite_store_persists_verified_result_across_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "results.sqlite3"
            with SQLiteResultStore(database) as store:
                store.put(self.result, self.output_bytes)
                self.assertEqual(store.bytes_used, len(self.output_bytes))
                self.assertEqual(len(store), 1)
            with SQLiteResultStore(database) as reopened:
                outcome = ComputationalNecessityField(self.checker).decide_from_store(
                    self.contract,
                    current_inputs=self.contract.inputs,
                    result_id=self.result.result_id,
                    proof=self.proof,
                    result_store=reopened,
                    now=30.0,
                )
                self.assertEqual(outcome.decision, CNFDecision.REUSE_VALID_RESULT)
                self.assertEqual(outcome.output_bytes, self.output_bytes)

    def test_sqlite_store_rejects_tampered_persisted_output(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "results.sqlite3"
            with SQLiteResultStore(database) as store:
                store.put(self.result, self.output_bytes)
            with sqlite3.connect(database) as connection:
                connection.execute(
                    "UPDATE pacf_result_store_records SET output_bytes = ?, output_size = ? WHERE result_id = ?",
                    (sqlite3.Binary(b"tampered"), len(b"tampered"), self.result.result_id),
                )
            with SQLiteResultStore(database) as reopened:
                self.assertIsNone(reopened.get(self.result.result_id))
                outcome = ComputationalNecessityField(self.checker).decide_from_store(
                    self.contract,
                    current_inputs=self.contract.inputs,
                    result_id=self.result.result_id,
                    proof=self.proof,
                    result_store=reopened,
                    now=30.0,
                )
                self.assertEqual(outcome.decision, CNFDecision.EXECUTE_EXACT)

    def test_sqlite_store_enforces_aggregate_capacity_transactionally(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "results.sqlite3"
            with SQLiteResultStore(
                database, capacity=3, max_result_bytes=9, max_total_bytes=9
            ) as store:
                store.put(self.result, self.output_bytes)
                other = replace(self.result, result_id="r-2")
                with self.assertRaises(OverflowError):
                    store.put(other, self.output_bytes)
                self.assertEqual(len(store), 1)
                self.assertEqual(store.bytes_used, len(self.output_bytes))

    def test_sqlite_store_enforces_aggregate_metadata_budget(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "results.sqlite3"
            with SQLiteResultStore(
                database, capacity=2, max_total_metadata_bytes=1
            ) as store:
                with self.assertRaises(OverflowError):
                    store.put(self.result, self.output_bytes)
                self.assertEqual(len(store), 0)
                self.assertEqual(store.bytes_used, 0)
                self.assertEqual(store.metadata_bytes_used, 0)

    def test_sqlite_store_rejects_existing_rows_over_reopened_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "results.sqlite3"
            with SQLiteResultStore(database) as store:
                store.put(self.result, self.output_bytes)
            with self.assertRaises(ValueError):
                SQLiteResultStore(database, max_total_bytes=8)

    def test_sqlite_store_rejects_duplicate_ids_and_closed_access(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "results.sqlite3"
            store = SQLiteResultStore(database)
            store.put(self.result, self.output_bytes)
            with self.assertRaises(KeyError):
                store.put(self.result, self.output_bytes)
            store.close()
            with self.assertRaises(RuntimeError):
                store.get(self.result.result_id)

    def test_sqlite_store_fails_closed_on_malformed_persisted_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "results.sqlite3"
            with SQLiteResultStore(database) as store:
                store.put(self.result, self.output_bytes)
            with sqlite3.connect(database) as connection:
                connection.execute(
                    "UPDATE pacf_result_store_records SET record_json = ? WHERE result_id = ?",
                    ('{"unexpected": true}', self.result.result_id),
                )
            with SQLiteResultStore(database) as reopened:
                self.assertIsNone(reopened.get(self.result.result_id))

    def test_proof_checker_returns_false_for_corrupted_proof_object(self):
        corrupted = replace(self.proof)
        object.__setattr__(corrupted, "proof_digest", 123)
        self.assertFalse(self.checker.verify(self.contract, self.result, corrupted, now=30.0))


class CausalTests(unittest.TestCase):
    def setUp(self):
        self.graph = CausalDataFabric()
        self.graph.add_node("input", version="v1")
        self.graph.add_node("stage-a")
        self.graph.add_node("stage-b")
        self.graph.add_node("stage-c")
        self.graph.add_node("unrelated")
        self.graph.add_dependency("input", "stage-a")
        self.graph.add_dependency("input", "stage-c")
        self.graph.add_dependency("stage-a", "stage-b")

    def test_impact_radius_propagates_transitively(self):
        result = self.graph.impact_radius(("input",))
        self.assertEqual(result.affected_nodes, ("stage-a", "stage-b", "stage-c"))
        self.assertFalse(result.requires_full_recompute)

    def test_unknown_node_forces_full_recompute(self):
        self.assertTrue(CausalDataFabric().impact_radius(("unknown",)).requires_full_recompute)

    def test_cycles_are_rejected(self):
        with self.assertRaises(ValueError):
            self.graph.add_dependency("stage-b", "input")

    def test_recompute_frontier_returns_safe_topological_order(self):
        result = self.graph.recompute_frontier(("input",))
        self.assertEqual(result.first_wave, ("stage-a", "stage-c"))
        self.assertEqual(result.recompute_order, ("stage-a", "stage-b", "stage-c"))
        self.assertFalse(result.requires_full_recompute)

    def test_versioned_change_uses_compare_and_swap_and_increments_sequence(self):
        result = self.graph.record_change("input", expected_previous_version="v1", new_version="v2")
        self.assertEqual(result.change_sequence, 1)
        self.assertEqual(self.graph.current_version("input"), "v2")
        self.assertEqual(result.recompute_order, ("stage-a", "stage-b", "stage-c"))

    def test_stale_change_history_forces_full_recompute_without_mutation(self):
        result = self.graph.record_change("input", expected_previous_version="stale", new_version="v3")
        self.assertTrue(result.requires_full_recompute)
        self.assertEqual(result.reason, "stale_or_unknown_version_history")
        self.assertEqual(self.graph.current_version("input"), "v1")


class ExecutionAndFabricTests(unittest.TestCase):
    def setUp(self):
        self.contract = ComputationContract.create(task_id="work", semantic_version="1", inputs=[], output_schema="int", resource_budget=ResourceBudget(max_compute_seconds=5, max_memory_bytes=1024, max_transfer_bytes=256))

    def test_baseline_executor_runs_operation(self):
        result = BaselineExecutor().execute(self.contract, lambda: 42)
        self.assertEqual(result.output, 42)
        self.assertEqual(result.contract_fingerprint, self.contract.fingerprint)
        self.assertGreaterEqual(result.elapsed_seconds, 0)

    def test_pre_cancelled_operation_is_rejected(self):
        token = CancellationToken()
        token.cancel()
        with self.assertRaises(ExecutionCancelled):
            BaselineExecutor().execute(self.contract, lambda: 42, context=ExecutionContext(token))

    def test_cooperative_operation_can_cancel_at_checkpoint(self):
        token = CancellationToken()
        def operation(context):
            token.cancel()
            context.checkpoint()
        with self.assertRaises(ExecutionCancelled):
            BaselineExecutor().execute_cooperative(self.contract, operation, context=ExecutionContext(token))

    def test_expired_deadline_is_rejected_before_work(self):
        with self.assertRaises(ExecutionDeadlineExceeded):
            BaselineExecutor().execute(self.contract, lambda: 42, context=ExecutionContext(deadline_at=0.0))

    def test_baseline_enforces_total_time_budget(self):
        contract = ComputationContract.create(
            task_id="bounded", semantic_version="1", inputs=[], output_schema="int",
            resource_budget=ResourceBudget(max_compute_seconds=5.0, max_total_seconds=0.5),
        )
        with patch("pacf_core.execution.monotonic", side_effect=[10.0, 10.0, 10.6, 10.7]):
            with self.assertRaises(ExecutionDeadlineExceeded):
                BaselineExecutor().execute_cooperative(
                    contract, lambda context: context.checkpoint(),
                )

    def test_resource_selector_chooses_lowest_total_cost(self):
        resources = (ComputeResource("cpu", "cpu", frozenset({"compute"}), 1024), ComputeResource("gpu", "gpu", frozenset({"compute"}), 4096))
        estimates = {"cpu": CostEstimate(1.0, queue_wait_seconds=1.5), "gpu": CostEstimate(1.2, transfer_seconds=0.1)}
        self.assertEqual(select_resource(self.contract, resources, estimates).resource_id, "gpu")

    def test_resource_selector_enforces_concurrency_capacity(self):
        resources = (ComputeResource("busy", "cpu", frozenset({"compute"}), 1024, max_concurrency=2, active_tasks=2),)
        with self.assertRaises(NoFeasiblePlanError):
            select_resource(self.contract, resources, {"busy": CostEstimate(1.0)})

    def test_plan_caps_concurrency_to_available_slots_and_contract(self):
        contract = ComputationContract.create(task_id="parallel", semantic_version="1", inputs=[], output_schema="int", resource_budget=ResourceBudget(max_concurrency=4))
        resources = (ComputeResource("cpu", "cpu", frozenset({"compute"}), 1024, max_concurrency=3, active_tasks=2),)
        plan = select_resource(contract, resources, {"cpu": CostEstimate(1.0)})
        self.assertEqual(plan.concurrency_limit, 1)

    def test_resource_selector_enforces_total_time_budget(self):
        contract = ComputationContract.create(task_id="work", semantic_version="1", inputs=[], output_schema="int", resource_budget=ResourceBudget(max_compute_seconds=5, max_memory_bytes=1024, max_transfer_bytes=256, max_total_seconds=2.0))
        resources = (ComputeResource("cpu", "cpu", frozenset({"compute"}), 1024),)
        with self.assertRaises(NoFeasiblePlanError):
            select_resource(contract, resources, {"cpu": CostEstimate(1.5, transfer_seconds=0.6)})

    def test_resource_selector_enforces_energy_budget_and_unknown_energy(self):
        contract = ComputationContract.create(task_id="work", semantic_version="1", inputs=[], output_schema="int", resource_budget=ResourceBudget(max_energy_joules=5.0))
        resources = (ComputeResource("cpu", "cpu", frozenset({"compute"}), 1024),)
        with self.assertRaises(NoFeasiblePlanError):
            select_resource(contract, resources, {"cpu": CostEstimate(1.0)})

    def test_cost_estimate_rejects_finite_components_with_infinite_total(self):
        with self.assertRaises(ValueError):
            CostEstimate(
                compute_seconds=1.0,
                transfer_seconds=1e308,
                synchronization_seconds=1e308,
            )


class LocalityTests(unittest.TestCase):
    def setUp(self):
        self.inputs = (InputVersion("a", "v1"), InputVersion("b", "v2"))
        self.cells = (
            ResidentComputeCell("cell-cpu", "cpu", 2048, (DataResidency("a", "v1", "cpu", 100),)),
            ResidentComputeCell("cell-gpu", "gpu", 2048, (DataResidency("b", "v2", "gpu", 200),)),
        )
        self.links = (TransferLink("cpu", "gpu", 1000.0, 0.01), TransferLink("gpu", "cpu", 500.0, 0.02))

    def test_estimate_data_movement_prefers_exact_local_residency(self):
        result = estimate_data_movement(self.inputs, "cpu", self.cells, self.links)
        self.assertEqual(result.local_inputs, ("a",))
        self.assertEqual(result.moved_inputs, ("b",))
        self.assertEqual(result.transfer_bytes, 200)
        self.assertAlmostEqual(result.transfer_seconds, 0.42)

    def test_unknown_version_fails_closed(self):
        with self.assertRaises(UnknownDataResidencyError):
            estimate_data_movement((InputVersion("a", "old"),), "cpu", self.cells, self.links)

    def test_missing_transfer_route_is_not_assumed_free(self):
        with self.assertRaises(NoTransferRouteError):
            estimate_data_movement(self.inputs, "remote", self.cells, self.links)

    def test_locality_estimate_is_used_by_resource_selector(self):
        contract = ComputationContract.create(task_id="mixed", semantic_version="1", inputs=self.inputs, output_schema="int", resource_budget=ResourceBudget(max_transfer_bytes=500))
        resources = (ComputeResource("cpu", "cpu", frozenset({"compute"}), 4096), ComputeResource("gpu", "gpu", frozenset({"compute"}), 4096))
        locality = {
            "cpu": estimate_data_movement(self.inputs, "cpu", self.cells, self.links),
            "gpu": estimate_data_movement(self.inputs, "gpu", self.cells, self.links),
        }
        plan = select_resource(contract, resources, {"cpu": CostEstimate(0.3), "gpu": CostEstimate(0.3)}, locality=locality)
        self.assertEqual(plan.resource_id, "gpu")
        self.assertEqual(plan.movement.transfer_bytes, 100)



class MeasurementAndBenchmarkTests(unittest.TestCase):
    def test_measurement_provider_values_are_emitted_to_telemetry(self):
        from pacf_protocol import InMemoryTelemetrySink

        class Provider:
            def begin(self):
                return "token"

            def finish(self, token):
                self.assert_token = token
                return MeasurementSnapshot(
                    compute_ms=2.5, transfer_bytes=64, queue_wait_ms=0.2,
                    peak_memory_bytes=1024, energy_joules=None,
                    synchronization_ms=0.1, contention_ms=0.05,
                    memory_pressure_ms=0.2, planning_overhead_ms=0.03,
                    pacf_active_overhead_ms=0.04, pacf_idle_overhead_ms=0.01,
                )

        provider = Provider()
        sink = InMemoryTelemetrySink()
        contract = ComputationContract.create(
            task_id="measured", semantic_version="1", inputs=[], output_schema="int"
        )
        result = BaselineExecutor(
            sink, measurement_provider=provider
        ).execute(contract, lambda: 7)
        event = sink.snapshot()[0]
        self.assertEqual(result.output, 7)
        self.assertEqual(event.compute_ms, 2.5)
        self.assertEqual(event.transfer_bytes, 64)
        self.assertEqual(event.queue_wait_ms, 0.2)
        self.assertEqual(event.peak_memory_bytes, 1024)
        self.assertIsNone(event.energy_joules)
        self.assertEqual(result.measurements.synchronization_ms, 0.1)
        self.assertEqual(result.measurements.contention_ms, 0.05)
        self.assertEqual(result.measurements.memory_pressure_ms, 0.2)
        self.assertEqual(result.measurements.planning_overhead_ms, 0.03)
        self.assertEqual(result.measurements.pacf_active_overhead_ms, 0.04)
        self.assertEqual(result.measurements.pacf_idle_overhead_ms, 0.01)
        self.assertEqual(provider.assert_token, "token")

    def test_measurement_provider_failure_does_not_change_computation(self):
        from pacf_protocol import InMemoryTelemetrySink

        class BrokenProvider:
            def begin(self):
                raise RuntimeError("counter unavailable")

            def finish(self, token):
                raise AssertionError("finish must not run")

        sink = InMemoryTelemetrySink()
        contract = ComputationContract.create(
            task_id="measured-fallback", semantic_version="1", inputs=[], output_schema="int"
        )
        result = BaselineExecutor(
            sink, measurement_provider=BrokenProvider()
        ).execute(contract, lambda: 11)
        self.assertEqual(result.output, 11)
        self.assertIsNone(sink.snapshot()[0].compute_ms)

    def test_measurement_snapshot_rejects_invalid_counters(self):
        with self.assertRaises(ValueError):
            MeasurementSnapshot(transfer_bytes=-1)
        with self.assertRaises(ValueError):
            MeasurementSnapshot(compute_ms=float("nan"))

    def test_benchmark_compares_outputs_and_reports_statistics(self):
        harness = BenchmarkHarness(track_python_memory=True)
        comparison = harness.compare(
            lambda: {"value": 4},
            lambda: {"value": 4},
            serializer=lambda value: json.dumps(value, sort_keys=True).encode("utf-8"),
            warmup_iterations=1,
            iterations=3,
        )
        self.assertEqual(comparison.reference.output_digest, comparison.candidate.output_digest)
        self.assertEqual(comparison.reference.iterations, 3)
        self.assertGreaterEqual(comparison.reference.median_ms, 0.0)
        self.assertIsNotNone(comparison.reference.peak_python_bytes)

    def test_benchmark_rejects_candidate_output_mismatch(self):
        harness = BenchmarkHarness()
        with self.assertRaises(BenchmarkCorrectnessError):
            harness.compare(
                lambda: 1, lambda: 2,
                serializer=lambda value: str(value).encode("ascii"),
                warmup_iterations=0, iterations=1,
            )

    def test_idle_floor_is_reported_separately(self):
        result = BenchmarkHarness().measure_idle_floor(iterations=4)
        self.assertEqual(result.iterations, 4)
        self.assertEqual(result.output_digest, sha256_output_digest(b""))


if __name__ == "__main__":
    unittest.main()


class TelemetryIntegrationTests(unittest.TestCase):
    def test_executor_emits_structured_event_without_changing_result(self):
        from pacf_protocol import InMemoryTelemetrySink
        sink = InMemoryTelemetrySink(capacity=4)
        contract = ComputationContract.create(task_id="telemetry", semantic_version="1", inputs=[], output_schema="int")
        result = BaselineExecutor(sink).execute(contract, lambda: 9, correlation_id="request-9")
        self.assertEqual(result.output, 9)
        events = sink.snapshot()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].correlation_id, "request-9")
        self.assertEqual(events[0].contract_fingerprint, contract.fingerprint)
        self.assertEqual(events[0].outcome, "completed")

    def test_executor_emits_failure_event(self):
        from pacf_protocol import InMemoryTelemetrySink
        sink = InMemoryTelemetrySink()
        contract = ComputationContract.create(task_id="telemetry-fail", semantic_version="1", inputs=[], output_schema="int")
        with self.assertRaises(RuntimeError):
            BaselineExecutor(sink).execute(contract, lambda: (_ for _ in ()).throw(RuntimeError("failure")))
        self.assertEqual(sink.snapshot()[0].outcome, "failed")
