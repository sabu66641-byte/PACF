"""PACF Adaptive Intelligence Core: constrained planning and recovery proposals."""
from .evaluation import (
    EvaluationStatus, PlanEvaluation, PlanRunMetrics, evaluate_candidate,
)
from .dataset import DatasetSplit, OfflineDataset, OfflineSample
from .planning import (
    ActionKind, ConstrainedPlanner, DeterministicSafetyShield, PlannerAction,
    PlannerDecision, PlannerObservation, ReplayBuffer, ReplayTransition, TelemetryFeatureAdapter,
)

__all__ = [
    "EvaluationStatus", "PlanEvaluation", "PlanRunMetrics", "evaluate_candidate",
    "DatasetSplit", "OfflineDataset", "OfflineSample",
    "ActionKind", "ConstrainedPlanner", "DeterministicSafetyShield", "PlannerAction",
    "PlannerDecision", "PlannerObservation", "ReplayBuffer", "ReplayTransition",
    "TelemetryFeatureAdapter",
]
__version__ = "0.2.0"
