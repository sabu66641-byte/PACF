"""Deterministic, layered defensive policy and action shielding.

This module makes local policy decisions only. It does not attack, scan, or
send traffic to a source that triggered an alert.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum, StrEnum
import math
from typing import FrozenSet


class DefenseAction(StrEnum):
    ALLOW = "allow"
    MONITOR = "monitor"
    RATE_LIMIT = "rate_limit"
    QUARANTINE_LOCAL_COMPONENT = "quarantine_local_component"
    DENY = "deny"
    MANUAL_REVIEW = "manual_review"


@dataclass(frozen=True, slots=True)
class DefenseContext:
    request_id: str
    payload_size: int
    max_payload_size: int
    schema_valid: bool
    authenticated: bool
    authorized: bool
    integrity_valid: bool
    rate_within_limit: bool
    call_order_valid: bool = True
    anomaly_score: float = 0.0
    repeated_policy_violations: int = 0
    local_component_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.request_id, str) or not self.request_id or len(self.request_id) > 240:
            raise ValueError("request_id must be a non-empty string of at most 240 characters")
        if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in self.request_id):
            raise ValueError("request_id cannot contain control characters")
        if type(self.payload_size) is not int or type(self.max_payload_size) is not int:
            raise TypeError("payload sizes must be integers")
        if self.payload_size < 0 or self.max_payload_size <= 0:
            raise ValueError("payload sizes must be non-negative and max > 0")
        for field_name in ("schema_valid", "authenticated", "authorized", "integrity_valid", "rate_within_limit", "call_order_valid"):
            if type(getattr(self, field_name)) is not bool:
                raise TypeError(f"{field_name} must be bool")
        if self.local_component_id is not None:
            if not isinstance(self.local_component_id, str) or not self.local_component_id or len(self.local_component_id) > 160:
                raise ValueError("local_component_id must be a non-empty bounded string")
            if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in self.local_component_id):
                raise ValueError("local_component_id cannot contain control characters")
        if not math.isfinite(self.anomaly_score) or not 0.0 <= self.anomaly_score <= 1.0:
            raise ValueError("anomaly_score must be finite and in [0, 1]")
        if type(self.repeated_policy_violations) is not int or self.repeated_policy_violations < 0:
            raise ValueError("repeated_policy_violations must be a non-negative integer")


@dataclass(frozen=True, slots=True)
class DefenseDecision:
    action: DefenseAction
    reason_codes: tuple[str, ...]
    request_id: str
    local_component_id: str | None = None


class DefenseEngine:
    """Applies ordered checks; hard failures dominate statistical signals."""

    def __init__(
        self,
        *,
        monitor_threshold: float = 0.45,
        rate_limit_threshold: float = 0.70,
        quarantine_threshold: float = 0.92,
        repeated_violation_limit: int = 4,
    ) -> None:
        thresholds = (monitor_threshold, rate_limit_threshold, quarantine_threshold)
        if not all(math.isfinite(x) and 0.0 <= x <= 1.0 for x in thresholds):
            raise ValueError("thresholds must be finite and in [0, 1]")
        if not monitor_threshold < rate_limit_threshold < quarantine_threshold:
            raise ValueError("thresholds must be strictly increasing")
        if repeated_violation_limit < 1:
            raise ValueError("repeated_violation_limit must be positive")
        self.monitor_threshold = monitor_threshold
        self.rate_limit_threshold = rate_limit_threshold
        self.quarantine_threshold = quarantine_threshold
        self.repeated_violation_limit = repeated_violation_limit

    def evaluate(self, context: DefenseContext) -> DefenseDecision:
        # Reject foreign/native pointer-like objects before touching attributes.
        # Identity, capabilities and integrity values must come from a trusted
        # host adapter; callers cannot pass arbitrary duck-typed request objects.
        if not isinstance(context, DefenseContext):
            raise TypeError("context must be a host-validated DefenseContext")
        reasons: list[str] = []

        # Layer 1: bounded input/schema validation.
        if not context.schema_valid:
            return DefenseDecision(DefenseAction.DENY, ("invalid_schema",), context.request_id)
        if context.payload_size > context.max_payload_size:
            return DefenseDecision(DefenseAction.DENY, ("payload_limit_exceeded",), context.request_id)
        if not context.call_order_valid:
            return DefenseDecision(DefenseAction.DENY, ("invalid_call_order",), context.request_id)

        # Layer 2: authentication and authorization. Statistical scores never
        # override these deterministic checks.
        if not context.authenticated:
            return DefenseDecision(DefenseAction.DENY, ("authentication_required",), context.request_id)
        if not context.authorized:
            return DefenseDecision(DefenseAction.DENY, ("capability_denied",), context.request_id)

        # Layer 3: integrity. A failed integrity check is fenced locally.
        if not context.integrity_valid:
            if context.local_component_id:
                return DefenseDecision(
                    DefenseAction.QUARANTINE_LOCAL_COMPONENT,
                    ("integrity_failure", "fence_local_component"),
                    context.request_id,
                    context.local_component_id,
                )
            return DefenseDecision(DefenseAction.DENY, ("integrity_failure",), context.request_id)

        # Layer 4: deterministic rate and repeat-violation controls.
        if not context.rate_within_limit:
            reasons.append("rate_limit_exceeded")
        if context.repeated_policy_violations >= self.repeated_violation_limit:
            reasons.append("repeated_policy_violations")
            if context.local_component_id:
                return DefenseDecision(
                    DefenseAction.QUARANTINE_LOCAL_COMPONENT,
                    tuple(reasons + ["fence_local_component"]),
                    context.request_id,
                    context.local_component_id,
                )
            return DefenseDecision(DefenseAction.DENY, tuple(reasons), context.request_id)

        # Layer 5: anomaly score is advisory and can only select a predefined
        # response. It cannot request destructive or privileged operations.
        if context.anomaly_score >= self.quarantine_threshold:
            reasons.append("high_anomaly_score")
            if context.local_component_id:
                return DefenseDecision(
                    DefenseAction.QUARANTINE_LOCAL_COMPONENT,
                    tuple(reasons + ["fence_local_component"]),
                    context.request_id,
                    context.local_component_id,
                )
            return DefenseDecision(DefenseAction.MANUAL_REVIEW, tuple(reasons), context.request_id)
        if context.anomaly_score >= self.rate_limit_threshold or not context.rate_within_limit:
            reasons.append("elevated_risk")
            return DefenseDecision(DefenseAction.RATE_LIMIT, tuple(reasons), context.request_id)
        if context.anomaly_score >= self.monitor_threshold:
            reasons.append("observe_anomaly")
            return DefenseDecision(DefenseAction.MONITOR, tuple(reasons), context.request_id)
        return DefenseDecision(DefenseAction.ALLOW, ("all_checks_passed",), context.request_id)


class SafeAction(IntEnum):
    BASELINE = 0
    INCREASE_OBSERVATION = 1
    REDUCE_OPTIONAL_BACKGROUND_WORK = 2
    INCREASE_VERIFICATION_BUDGET = 3
    PREFER_VERIFIED_STANDBY = 4
    REQUEST_OPERATOR_REVIEW = 5


@dataclass(frozen=True, slots=True)
class ShieldContext:
    hard_invariant_failure: bool = False
    unknown_or_untrusted_state: bool = False
    background_work_present: bool = False
    verification_budget_available: bool = False
    standby_verified_and_fenced: bool = False
    failover_allowed_by_task_contract: bool = False
    operator_review_required: bool = False

    def __post_init__(self) -> None:
        for field_name in (
            "hard_invariant_failure",
            "unknown_or_untrusted_state",
            "background_work_present",
            "verification_budget_available",
            "standby_verified_and_fenced",
            "failover_allowed_by_task_contract",
            "operator_review_required",
        ):
            if type(getattr(self, field_name)) is not bool:
                raise TypeError(f"{field_name} must be bool")


class PolicyShield:
    """Deterministic allow-list for any learned planner's action proposals."""

    def allowed_actions(self, context: ShieldContext) -> FrozenSet[SafeAction]:
        if not isinstance(context, ShieldContext):
            raise TypeError("context must be a ShieldContext issued by the policy adapter")
        allowed = {SafeAction.BASELINE}
        if context.operator_review_required or context.hard_invariant_failure:
            allowed.add(SafeAction.REQUEST_OPERATOR_REVIEW)
            return frozenset(allowed)
        if context.unknown_or_untrusted_state:
            allowed.add(SafeAction.REQUEST_OPERATOR_REVIEW)
            return frozenset(allowed)
        allowed.add(SafeAction.INCREASE_OBSERVATION)
        if context.background_work_present:
            allowed.add(SafeAction.REDUCE_OPTIONAL_BACKGROUND_WORK)
        if context.verification_budget_available:
            allowed.add(SafeAction.INCREASE_VERIFICATION_BUDGET)
        if context.standby_verified_and_fenced and context.failover_allowed_by_task_contract:
            allowed.add(SafeAction.PREFER_VERIFIED_STANDBY)
        return frozenset(allowed)

    def validate(self, proposal: SafeAction | int, context: ShieldContext) -> SafeAction:
        if isinstance(proposal, bool) or not isinstance(proposal, (int, SafeAction)):
            raise TypeError("action identifiers must be integers or SafeAction values")
        try:
            action = SafeAction(proposal)
        except ValueError as exc:
            raise PermissionError("unknown action template") from exc
        allowed = self.allowed_actions(context)
        if action not in allowed:
            raise PermissionError(f"action {action.name} is outside the approved action set")
        return action
