"""PACF Compute Core: executable foundations, separate from Security Core."""
from .causal import CausalDataFabric, ImpactResult
from .cnf import CNFDecision, CNFOutcome, ComputationEliminationProof, ComputationalNecessityField, ProofChecker, ResultRecord
from .contracts import ComputationContract, CorrectnessClass, InputVersion, ResourceBudget
from .execution import BaselineExecutor, ExecutionResult
from .fabric import ComputeResource, CostEstimate, NoFeasiblePlanError, PlacementPlan, select_resource
__all__ = [
    "BaselineExecutor", "CNFDecision", "CNFOutcome", "CausalDataFabric", "ComputationContract",
    "ComputationEliminationProof", "ComputationalNecessityField", "ComputeResource", "CostEstimate",
    "CorrectnessClass", "ExecutionResult", "ImpactResult", "InputVersion", "NoFeasiblePlanError",
    "PlacementPlan", "ProofChecker", "ResourceBudget", "ResultRecord", "select_resource",
]
__version__ = "0.1.0"
