"""PACF Intelligence Foundation: bounded, verified adaptive planning."""
from .evaluation import (
    EvaluationStatus, PlanEvaluation, PlanRunMetrics, evaluate_candidate,
)
from .dataset import DatasetSplit, OfflineDataset, OfflineSample
from .authority import (
    AIC_AUTONOMOUS_GRANT, AuthorityBudget, AuthorityDecision, AuthorityGrant,
    Capability, CapabilityAuthority,
)
from .autonomy import (
    AutonomyReport, AutonomousImprovementEngine, ExperimentBudget,
    EvidenceVerifier, SandboxExperimentRunner, ExperimentEvidence,
    ImprovementFinding, VerifiedEpisodicMemory, VerifiedEpisodicPolicy,
)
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
    "AIC_AUTONOMOUS_GRANT", "AuthorityBudget", "AuthorityDecision", "AuthorityGrant",
    "Capability", "CapabilityAuthority", "AutonomyReport", "AutonomousImprovementEngine",
    "ExperimentBudget", "ExperimentEvidence", "EvidenceVerifier", "SandboxExperimentRunner", "ImprovementFinding",
    "VerifiedEpisodicMemory", "VerifiedEpisodicPolicy",
]
__version__ = "0.3.0"
