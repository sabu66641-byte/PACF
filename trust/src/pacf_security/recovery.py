"""Bounded recovery state machine that emits proposals but performs no side effects."""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class RecoveryStage(StrEnum):
    HEALTHY = "healthy"
    SUSPECT = "suspect"
    FENCED = "fenced"
    VERIFYING = "verifying"
    STAGING = "staging"
    TESTING = "testing"
    CANARY = "canary"
    PROMOTED = "promoted"
    ROLLED_BACK = "rolled_back"
    MANUAL_HOLD = "manual_hold"


class RecoveryAction(StrEnum):
    NONE = "none"
    FENCE_TARGET = "fence_target"
    VERIFY_ARTIFACT = "verify_artifact"
    RESTORE_TO_STAGING = "restore_to_staging"
    RUN_HEALTH_CHECKS = "run_health_checks"
    RUN_CANARY = "run_canary"
    PROMOTE_VERIFIED_VERSION = "promote_verified_version"
    ROLLBACK_STAGING = "rollback_staging"
    REQUEST_MANUAL_REVIEW = "request_manual_review"


@dataclass(frozen=True, slots=True)
class RecoveryEvidence:
    independent_signal_count: int = 0
    deterministic_invariant_failure: bool = False
    artifact_authentic: bool = False
    artifact_integrity_valid: bool = False
    compatible: bool = False
    fresh: bool = False
    health_checks_passed: bool = False
    canary_passed: bool = False

    def __post_init__(self) -> None:
        if type(self.independent_signal_count) is not int or not 0 <= self.independent_signal_count <= 32:
            raise ValueError("independent_signal_count must be between 0 and 32")
        for name in ("deterministic_invariant_failure", "artifact_authentic", "artifact_integrity_valid",
                     "compatible", "fresh", "health_checks_passed", "canary_passed"):
            if type(getattr(self, name)) is not bool:
                raise TypeError(f"{name} must be bool")


@dataclass(frozen=True, slots=True)
class RecoveryProposal:
    previous_stage: RecoveryStage
    next_stage: RecoveryStage
    action: RecoveryAction
    reason: str
    requires_external_authority: bool = True


class RecoveryCoordinator:
    """Plan only: host/Security Core authority must execute and verify each side effect."""
    def __init__(self, *, max_transitions: int = 12) -> None:
        if type(max_transitions) is not int or not 1 <= max_transitions <= 64:
            raise ValueError("max_transitions must be between 1 and 64")
        self.stage = RecoveryStage.HEALTHY
        self.max_transitions = max_transitions
        self._transitions = 0

    def start(self, evidence: RecoveryEvidence) -> RecoveryProposal:
        if self.stage is not RecoveryStage.HEALTHY:
            raise RuntimeError("recovery can only start from HEALTHY")
        confirmed = evidence.deterministic_invariant_failure or evidence.independent_signal_count >= 2
        if not confirmed:
            raise PermissionError("anomaly score alone is insufficient to start recovery")
        return self._move(RecoveryStage.SUSPECT, RecoveryAction.NONE, "corroborated_health_event")

    def advance(self, evidence: RecoveryEvidence) -> RecoveryProposal:
        if self.stage in (RecoveryStage.HEALTHY, RecoveryStage.PROMOTED, RecoveryStage.ROLLED_BACK, RecoveryStage.MANUAL_HOLD):
            raise RuntimeError("recovery is not active")
        if self._transitions >= self.max_transitions:
            return self._move(RecoveryStage.MANUAL_HOLD, RecoveryAction.REQUEST_MANUAL_REVIEW, "transition_limit_reached")
        if self.stage is RecoveryStage.SUSPECT:
            return self._move(RecoveryStage.FENCED, RecoveryAction.FENCE_TARGET, "fence_suspect_component")
        if self.stage is RecoveryStage.FENCED:
            return self._move(RecoveryStage.VERIFYING, RecoveryAction.VERIFY_ARTIFACT, "verify_independent_recovery_artifact")
        if self.stage is RecoveryStage.VERIFYING:
            verified = (evidence.artifact_authentic and evidence.artifact_integrity_valid
                        and evidence.compatible and evidence.fresh)
            if not verified:
                return self._move(RecoveryStage.MANUAL_HOLD, RecoveryAction.REQUEST_MANUAL_REVIEW,
                                  "artifact_provenance_integrity_compatibility_or_freshness_unverified")
            return self._move(RecoveryStage.STAGING, RecoveryAction.RESTORE_TO_STAGING, "verified_artifact_stage_only")
        if self.stage is RecoveryStage.STAGING:
            return self._move(RecoveryStage.TESTING, RecoveryAction.RUN_HEALTH_CHECKS, "run_bounded_staging_checks")
        if self.stage is RecoveryStage.TESTING:
            if not evidence.health_checks_passed:
                return self._move(RecoveryStage.ROLLED_BACK, RecoveryAction.ROLLBACK_STAGING, "staging_health_checks_failed")
            return self._move(RecoveryStage.CANARY, RecoveryAction.RUN_CANARY, "staging_checks_passed")
        if self.stage is RecoveryStage.CANARY:
            if not evidence.canary_passed:
                return self._move(RecoveryStage.ROLLED_BACK, RecoveryAction.ROLLBACK_STAGING, "canary_validation_failed")
            return self._move(RecoveryStage.PROMOTED, RecoveryAction.PROMOTE_VERIFIED_VERSION, "canary_passed_promotion_proposed")
        raise RuntimeError("unsupported recovery stage")

    def _move(self, target: RecoveryStage, action: RecoveryAction, reason: str) -> RecoveryProposal:
        previous = self.stage
        self.stage = target
        self._transitions += 1
        return RecoveryProposal(previous, target, action, reason, True)
