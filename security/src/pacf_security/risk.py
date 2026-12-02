"""Optional AIC risk-scoring hook for Security Core admission."""
from __future__ import annotations

from enum import StrEnum
from typing import TYPE_CHECKING, Protocol

from pacf_protocol import RiskAssessment

if TYPE_CHECKING:
    from .admission import RequestEnvelope


class RiskReviewRequired(PermissionError):
    """Request requires review due to an AIC risk signal."""


class RiskScorer(Protocol):
    def assess(self, envelope: RequestEnvelope, *, now: float) -> RiskAssessment: ...


class RiskDisposition(StrEnum):
    ACCEPT_SIGNAL = "accept_signal"
    REVIEW = "review"


class StaticSafeRiskScorer:
    """Deterministic placeholder returning a low-risk signal; not a security control."""
    def assess(self, envelope: RequestEnvelope, *, now: float) -> RiskAssessment:
        return RiskAssessment(
            assessment_id=f"static-safe:{envelope.request_id}",
            source_model="static-safe-placeholder",
            score=0.0,
            confidence=1.0,
            assessed_at=now,
            expires_at=now + 30.0,
            evidence_refs=(),
        )


class RiskSignalGate:
    """Convert a fresh score into ACCEPT_SIGNAL or REVIEW; never grants permission."""
    def __init__(self, *, review_threshold: float = 0.85, minimum_confidence: float = 0.5) -> None:
        for name, value in (("review_threshold", review_threshold), ("minimum_confidence", minimum_confidence)):
            if type(value) not in (int, float) or not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be in [0, 1]")
        self.review_threshold = float(review_threshold)
        self.minimum_confidence = float(minimum_confidence)

    def evaluate(self, assessment: RiskAssessment, *, now: float) -> RiskDisposition:
        if not isinstance(assessment, RiskAssessment):
            return RiskDisposition.REVIEW
        if type(now) not in (int, float):
            return RiskDisposition.REVIEW
        if assessment.assessed_at > now or assessment.expires_at < now:
            return RiskDisposition.REVIEW
        if assessment.confidence < self.minimum_confidence or assessment.score >= self.review_threshold:
            return RiskDisposition.REVIEW
        return RiskDisposition.ACCEPT_SIGNAL
