"""PACF Compute Core: executable foundations, separate from Security Core."""
from .causal import CausalDataFabric, ImpactResult, RecomputeFrontier
from .cnf import (
    CNFDecision, CNFOutcome, ComputationEliminationProof,
    ComputationalNecessityField, ProofChecker, ResultRecord, sha256_output_digest,
)
from .contracts import ComputationContract, CorrectnessClass, InputVersion, ResourceBudget
from .execution import (
    BaselineExecutor, CancellationToken, ExecutionCancelled, ExecutionContext,
    ExecutionDeadlineExceeded, ExecutionResult,
)
from .fabric import ComputeResource, CostEstimate, NoFeasiblePlanError, PlacementPlan, select_resource
from .locality import (
    DataResidency, MovementEstimate, NoTransferRouteError, ResidentComputeCell,
    TransferLink, UnknownDataResidencyError, estimate_data_movement,
)

__all__ = [
    "BaselineExecutor", "CancellationToken", "CNFDecision", "CNFOutcome",
    "CausalDataFabric", "ComputationContract", "ComputationEliminationProof",
    "ComputationalNecessityField", "ComputeResource", "CostEstimate", "CorrectnessClass",
    "DataResidency", "ExecutionCancelled", "ExecutionContext", "ExecutionDeadlineExceeded",
    "ExecutionResult", "ImpactResult", "InputVersion", "MovementEstimate",
    "NoFeasiblePlanError", "NoTransferRouteError", "PlacementPlan", "ProofChecker",
    "RecomputeFrontier", "ResidentComputeCell", "ResourceBudget", "ResultRecord",
    "TransferLink", "UnknownDataResidencyError", "estimate_data_movement", "select_resource",
    "sha256_output_digest",
]
__version__ = "0.2.0"
