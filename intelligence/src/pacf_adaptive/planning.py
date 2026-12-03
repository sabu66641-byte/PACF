"""Constrained planner interfaces; learned policies never bypass the safety shield."""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import math
import random
from typing import Protocol

from pacf_protocol import TelemetryEvent


class ActionKind(StrEnum):
    KEEP_BASELINE = "keep_baseline"
    SELECT_RESOURCE = "select_resource"
    DEFER_WITHIN_DEADLINE = "defer_within_deadline"


@dataclass(frozen=True, slots=True)
class PlannerObservation:
    contract_fingerprint: str
    features: tuple[float, ...]
    eligible_resources: tuple[str, ...]
    can_defer: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.contract_fingerprint, str) or not self.contract_fingerprint or len(self.contract_fingerprint) > 128:
            raise ValueError("contract_fingerprint must be a bounded non-empty string")
        if not isinstance(self.features, tuple) or len(self.features) > 128:
            raise ValueError("features must be a tuple containing at most 128 values")
        if any(type(value) not in (int, float) or not math.isfinite(value) for value in self.features):
            raise ValueError("features must contain finite numeric values")
        if not isinstance(self.eligible_resources, tuple) or len(self.eligible_resources) > 256:
            raise ValueError("eligible_resources must be a bounded tuple")
        if any(not isinstance(item, str) or not item or len(item) > 120 for item in self.eligible_resources):
            raise ValueError("resource identifiers must be bounded non-empty strings")
        if len(set(self.eligible_resources)) != len(self.eligible_resources):
            raise ValueError("eligible_resources cannot contain duplicates")
        if type(self.can_defer) is not bool:
            raise TypeError("can_defer must be bool")


class TelemetryFeatureAdapter:
    """Convert a validated CC event to bounded features without inventing missing metrics."""
    def from_event(self, event: TelemetryEvent, *,
                   eligible_resources: tuple[str, ...], can_defer: bool = False) -> PlannerObservation:
        if not isinstance(event, TelemetryEvent):
            raise TypeError("event must be a TelemetryEvent")
        known = (
            event.compute_ms is not None,
            event.transfer_bytes is not None,
            event.queue_wait_ms is not None,
            event.peak_memory_bytes is not None,
            event.energy_joules is not None,
        )
        features = (
            event.elapsed_ms,
            float(event.compute_ms or 0.0),
            float(event.transfer_bytes or 0),
            float(event.queue_wait_ms or 0.0),
            float(event.peak_memory_bytes or 0),
            float(event.energy_joules or 0.0),
            *(1.0 if flag else 0.0 for flag in known),
            1.0 if event.outcome == "completed" else 0.0,
        )
        return PlannerObservation(event.contract_fingerprint, features, eligible_resources, can_defer)


@dataclass(frozen=True, slots=True)
class PlannerAction:
    kind: ActionKind
    resource_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.kind, ActionKind):
            raise TypeError("kind must be an ActionKind")
        if self.kind is ActionKind.SELECT_RESOURCE:
            if not isinstance(self.resource_id, str) or not self.resource_id or len(self.resource_id) > 120:
                raise ValueError("SELECT_RESOURCE requires a bounded resource_id")
        elif self.resource_id is not None:
            raise ValueError("resource_id is only valid for SELECT_RESOURCE")


class Policy(Protocol):
    def propose(self, observation: PlannerObservation) -> PlannerAction: ...


@dataclass(frozen=True, slots=True)
class PlannerDecision:
    action: PlannerAction
    accepted: bool
    used_fallback: bool
    reason: str


class DeterministicSafetyShield:
    def validate(self, observation: PlannerObservation, action: PlannerAction) -> bool:
        if not isinstance(observation, PlannerObservation) or not isinstance(action, PlannerAction):
            return False
        if action.kind is ActionKind.KEEP_BASELINE:
            return True
        if action.kind is ActionKind.SELECT_RESOURCE:
            return action.resource_id in observation.eligible_resources
        if action.kind is ActionKind.DEFER_WITHIN_DEADLINE:
            return observation.can_defer
        return False


class ConstrainedPlanner:
    def __init__(self, policy: Policy | None = None, shield: DeterministicSafetyShield | None = None) -> None:
        self.policy = policy
        self.shield = shield or DeterministicSafetyShield()

    def decide(self, observation: PlannerObservation) -> PlannerDecision:
        baseline = PlannerAction(ActionKind.KEEP_BASELINE)
        if self.policy is None:
            return PlannerDecision(baseline, True, True, "deterministic_baseline_no_policy")
        try:
            proposed = self.policy.propose(observation)
        except Exception:
            return PlannerDecision(baseline, False, True, "policy_error_baseline_fallback")
        if not self.shield.validate(observation, proposed):
            return PlannerDecision(baseline, False, True, "safety_shield_rejected_proposal")
        return PlannerDecision(proposed, True, False, "proposal_within_prevalidated_action_set")


@dataclass(frozen=True, slots=True)
class ReplayTransition:
    state: tuple[float, ...]
    action: PlannerAction
    reward: float
    next_state: tuple[float, ...]
    terminated: bool

    def __post_init__(self) -> None:
        for name in ("state", "next_state"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or len(values) > 128:
                raise ValueError(f"{name} must be a bounded tuple")
            if any(type(value) not in (int, float) or not math.isfinite(value) for value in values):
                raise ValueError(f"{name} must contain finite numeric values")
        if not isinstance(self.action, PlannerAction):
            raise TypeError("action must be PlannerAction")
        if type(self.reward) not in (int, float) or not math.isfinite(self.reward) or abs(self.reward) > 1_000_000:
            raise ValueError("reward must be finite and bounded")
        if type(self.terminated) is not bool:
            raise TypeError("terminated must be bool")


class ReplayBuffer:
    """Bounded FIFO replay with O(1) overwrite after the buffer becomes full."""

    def __init__(self, capacity: int = 10_000) -> None:
        if type(capacity) is not int or capacity < 1 or capacity > 1_000_000:
            raise ValueError("capacity must be an integer from 1 to 1,000,000")
        self.capacity = capacity
        self._items: list[ReplayTransition] = []
        self._next_overwrite = 0

    def append(self, transition: ReplayTransition) -> None:
        if not isinstance(transition, ReplayTransition):
            raise TypeError("transition must be ReplayTransition")
        if len(self._items) < self.capacity:
            self._items.append(transition)
            return
        self._items[self._next_overwrite] = transition
        self._next_overwrite = (self._next_overwrite + 1) % self.capacity

    def sample(self, batch_size: int, *, seed: int) -> tuple[ReplayTransition, ...]:
        size = len(self._items)
        if type(batch_size) is not int or batch_size < 1 or batch_size > size:
            raise ValueError("batch_size must be between 1 and the current buffer size")
        if type(seed) is not int:
            raise TypeError("seed must be an integer")
        indices = random.Random(seed).sample(range(size), batch_size)
        oldest = self._next_overwrite if size == self.capacity else 0
        return tuple(self._items[(oldest + index) % size] for index in indices)

    def __len__(self) -> int:
        return len(self._items)
