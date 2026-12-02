import unittest
from dataclasses import replace
from pacf_core import (
    BaselineExecutor, CNFDecision, CausalDataFabric, ComputationContract, ComputeResource,
    ComputationalNecessityField, CorrectnessClass, CostEstimate, InputVersion,
    NoFeasiblePlanError, ProofChecker, ResourceBudget, ResultRecord, select_resource,
)

class ContractTests(unittest.TestCase):
    def test_contract_normalizes_inputs_and_fingerprint(self):
        a = ComputationContract.create(task_id="sum", semantic_version="1", inputs=[InputVersion("b","2"),InputVersion("a","1")], output_schema="int")
        b = ComputationContract.create(task_id="sum", semantic_version="1", inputs=[InputVersion("a","1"),InputVersion("b","2")], output_schema="int")
        self.assertEqual(a.inputs, b.inputs); self.assertEqual(a.fingerprint, b.fingerprint)
    def test_duplicate_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            ComputationContract.create(task_id="sum", semantic_version="1", inputs=[InputVersion("a","1"),InputVersion("a","2")], output_schema="int")
    def test_bounded_approximation_requires_error_contract(self):
        with self.assertRaises(ValueError):
            ComputationContract.create(task_id="x", semantic_version="1", inputs=[], output_schema="float", correctness=CorrectnessClass.BOUNDED_APPROXIMATION)

class CNFTests(unittest.TestCase):
    def setUp(self):
        self.contract = ComputationContract.create(task_id="sum", semantic_version="1", inputs=[InputVersion("left","v1"),InputVersion("right","v3")], output_schema="integer", valid_until=100.0)
        self.result = ResultRecord("r-1","sum","1",self.contract.fingerprint,self.contract.inputs,10.0,90.0)
        self.checker = ProofChecker(); self.proof = self.checker.issue(self.contract,self.result,now=20.0)
    def test_valid_proof_permits_reuse(self):
        out = ComputationalNecessityField(self.checker).decide(self.contract,current_inputs=self.contract.inputs,prior_result=self.result,proof=self.proof,now=30.0)
        self.assertEqual(out.decision,CNFDecision.REUSE_VALID_RESULT)
    def test_unknown_dependency_forces_exact_execution(self):
        out = ComputationalNecessityField().decide(self.contract,current_inputs=None,prior_result=self.result,proof=self.proof,now=30.0)
        self.assertEqual(out.decision,CNFDecision.EXECUTE_EXACT)
    def test_changed_dependency_forces_exact_execution(self):
        current=(InputVersion("left","v2"),InputVersion("right","v3"))
        out=ComputationalNecessityField().decide(self.contract,current_inputs=current,prior_result=self.result,proof=self.proof,now=30.0)
        self.assertEqual(out.decision,CNFDecision.EXECUTE_EXACT)
    def test_expired_result_cannot_be_reused(self):
        out=ComputationalNecessityField().decide(self.contract,current_inputs=self.contract.inputs,prior_result=self.result,proof=self.proof,now=91.0)
        self.assertEqual(out.decision,CNFDecision.EXECUTE_EXACT)
    def test_tampered_proof_cannot_be_reused(self):
        out=ComputationalNecessityField().decide(self.contract,current_inputs=self.contract.inputs,prior_result=self.result,proof=replace(self.proof,proof_digest="0"*64),now=30.0)
        self.assertEqual(out.decision,CNFDecision.EXECUTE_EXACT)

class CausalTests(unittest.TestCase):
    def test_impact_radius_propagates_transitively(self):
        graph=CausalDataFabric()
        for node in ("input","stage-a","stage-b","unrelated"): graph.add_node(node)
        graph.add_dependency("input","stage-a"); graph.add_dependency("stage-a","stage-b")
        result=graph.impact_radius(("input",))
        self.assertEqual(result.affected_nodes,("stage-a","stage-b")); self.assertFalse(result.requires_full_recompute)
    def test_unknown_node_forces_full_recompute(self):
        self.assertTrue(CausalDataFabric().impact_radius(("unknown",)).requires_full_recompute)
    def test_cycles_are_rejected(self):
        graph=CausalDataFabric(); graph.add_node("a"); graph.add_node("b"); graph.add_dependency("a","b")
        with self.assertRaises(ValueError): graph.add_dependency("b","a")

class ExecutionAndFabricTests(unittest.TestCase):
    def setUp(self):
        self.contract=ComputationContract.create(task_id="work",semantic_version="1",inputs=[],output_schema="int",resource_budget=ResourceBudget(max_compute_seconds=5,max_memory_bytes=1024,max_transfer_bytes=256))
    def test_baseline_executor_runs_operation(self):
        result=BaselineExecutor().execute(self.contract,lambda:42)
        self.assertEqual(result.output,42); self.assertEqual(result.contract_fingerprint,self.contract.fingerprint); self.assertGreaterEqual(result.elapsed_seconds,0)
    def test_resource_selector_chooses_lowest_feasible_cost(self):
        resources=(ComputeResource("cpu","cpu",frozenset({"compute"}),1024),ComputeResource("gpu","gpu",frozenset({"compute"}),4096))
        estimates={"cpu":CostEstimate(2.0),"gpu":CostEstimate(1.0,transfer_seconds=0.2,transfer_bytes=128)}
        self.assertEqual(select_resource(self.contract,resources,estimates).resource_id,"gpu")
    def test_resource_selector_rejects_budget_violation(self):
        resources=(ComputeResource("gpu","gpu",frozenset({"compute"}),4096),)
        with self.assertRaises(NoFeasiblePlanError): select_resource(self.contract,resources,{"gpu":CostEstimate(1.0,transfer_bytes=257)})

if __name__ == "__main__": unittest.main()
