"""Local active-defense dispatcher with no retaliation or remote action support."""

from __future__ import annotations

from typing import Protocol

from .defense import DefenseAction, DefenseDecision


class LocalDefenseAdapter(Protocol):
    """A host adapter must implement these narrowly scoped local operations."""

    def record_monitoring_event(self, decision: DefenseDecision) -> None: ...
    def rate_limit_request(self, request_id: str) -> None: ...
    def fence_local_component(self, component_id: str) -> None: ...
    def deny_request(self, request_id: str) -> None: ...
    def notify_operator(self, decision: DefenseDecision) -> None: ...


class ActiveDefenseDispatcher:
    """Execute only local, predefined defensive responses.

    There is intentionally no method for counter-scanning, exploiting,
    retaliating against, or sending traffic to a remote source.
    """

    def dispatch(self, decision: DefenseDecision, adapter: LocalDefenseAdapter) -> str:
        action = decision.action
        if action is DefenseAction.ALLOW:
            return "allowed"
        if action is DefenseAction.MONITOR:
            adapter.record_monitoring_event(decision)
            return "monitoring_recorded"
        if action is DefenseAction.RATE_LIMIT:
            adapter.rate_limit_request(decision.request_id)
            return "local_rate_limit_requested"
        if action is DefenseAction.QUARANTINE_LOCAL_COMPONENT:
            if not decision.local_component_id:
                adapter.notify_operator(decision)
                return "manual_review_missing_component_id"
            adapter.fence_local_component(decision.local_component_id)
            return "local_component_fenced"
        if action is DefenseAction.DENY:
            adapter.deny_request(decision.request_id)
            return "request_denied"
        if action is DefenseAction.MANUAL_REVIEW:
            adapter.notify_operator(decision)
            return "operator_notified"
        raise ValueError(f"unsupported defensive action: {action}")
