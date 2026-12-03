"""PACF Adaptive Intelligence Core: constrained planning and recovery proposals."""
from .evaluation import (
    EvaluationStatus, PlanEvaluation, PlanRunMetrics, evaluate_candidate,
)
from .planning import (
    ActionKind, ConstrainedPlanner, DeterministicSafetyShield, PlannerAction,
    PlannerDecision, PlannerObservation, ReplayBuffer, ReplayTransition, TelemetryFeatureAdapter,
)
from .recovery import (
    RecoveryAction, RecoveryCoordinator, RecoveryEvidence, RecoveryProposal, RecoveryStage,
)

__all__ = [
    "EvaluationStatus", "PlanEvaluation", "PlanRunMetrics", "evaluate_candidate",
    "ActionKind", "ConstrainedPlanner", "DeterministicSafetyShield", "PlannerAction",
    "PlannerDecision", "PlannerObservation", "ReplayBuffer", "ReplayTransition",
    "TelemetryFeatureAdapter", "RecoveryAction", "RecoveryCoordinator", "RecoveryEvidence",
    "RecoveryProposal", "RecoveryStage",
]
__version__ = "0.2.0"
