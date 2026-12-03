"""PACF Compute Core: executable foundations, separate from Security Core."""
from .cnf import (
    CNFDecision, CNFOutcome, ComputationEliminationProof, InMemoryResultStore,
    ResultStore, StoredResult, ComputationalNecessityField, ProofChecker,
    ResultRecord, sha256_output_digest,
)
from .contracts import ComputationContract, CorrectnessClass, InputVersion, ResourceBudget
from .execution import (
    BaselineExecutor, CancellationToken, ExecutionCancelled, ExecutionContext,
    ExecutionDeadlineExceeded, ExecutionResult,
)
from .placement import ComputeResource, CostEstimate, NoFeasiblePlanError, PlacementPlan, select_resource
from .locality import (
    DataResidency, MovementEstimate, NoTransferRouteError, ResidentComputeCell,
    TransferLink, UnknownDataResidencyError, estimate_data_movement,
)
from .stores import SQLiteResultStore
from .measurements import MeasurementProvider, MeasurementSnapshot
from .benchmark import (
    BenchmarkComparison, BenchmarkCorrectnessError, BenchmarkHarness, BenchmarkStats,
)
from pacf_protocol import InMemoryTelemetrySink, TelemetryEvent, TelemetrySink

__all__ = [
    "BaselineExecutor", "CancellationToken", "CNFDecision", "CNFOutcome",
    "BenchmarkComparison", "BenchmarkCorrectnessError", "BenchmarkHarness", "BenchmarkStats",
"ComputationContract", "ComputationEliminationProof",
    "ComputationalNecessityField", "ComputeResource", "CostEstimate", "CorrectnessClass",
    "DataResidency", "ExecutionCancelled", "ExecutionContext", "ExecutionDeadlineExceeded",
    "ExecutionResult", "InputVersion", "InMemoryResultStore",
    "InMemoryTelemetrySink", "MeasurementProvider", "MeasurementSnapshot",
    "MovementEstimate", "NoFeasiblePlanError", "NoTransferRouteError",
    "PlacementPlan", "ProofChecker", "ResidentComputeCell",
    "ResourceBudget", "ResultRecord", "ResultStore", "SQLiteResultStore", "StoredResult", "TelemetryEvent",
    "TelemetrySink", "TransferLink", "UnknownDataResidencyError",
    "estimate_data_movement", "select_resource", "sha256_output_digest",
]
__version__ = "0.5.0"
