"""Small, pure-Python Double-DQN planner behind an independent policy shield.

The agent only ranks pre-approved SafeAction templates. It cannot perform
network operations, alter permissions, change correctness contracts, or
control recovery authority.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import math
import random
from itertools import islice
from typing import Iterable

from ._mlp import MLP
from .defense import PolicyShield, SafeAction, ShieldContext


@dataclass(frozen=True, slots=True)
class Experience:
    state: tuple[float, ...]
    action: SafeAction
    reward: float
    next_state: tuple[float, ...]
    done: bool
    next_allowed_actions: tuple[SafeAction, ...]


class DoubleDQNAgent:
    """Bounded discrete-action Double DQN; training belongs offline/replay."""

    def __init__(
        self,
        *,
        state_size: int,
        hidden_size: int = 24,
        action_count: int = len(SafeAction),
        learning_rate: float = 0.0005,
        gamma: float = 0.95,
        epsilon: float = 1.0,
        epsilon_min: float = 0.05,
        epsilon_decay: float = 0.995,
        replay_capacity: int = 4096,
        seed: int = 0,
    ) -> None:
        if not 1 <= state_size <= 128 or not 2 <= hidden_size <= 128 or action_count != len(SafeAction):
            raise ValueError("network dimensions exceed bounded action/state schema")
        if not 0.0 < learning_rate <= 0.1 or not 0.0 <= gamma <= 1.0:
            raise ValueError("invalid learning parameters")
        if not 0.0 <= epsilon_min <= epsilon <= 1.0 or not 0.0 < epsilon_decay <= 1.0:
            raise ValueError("invalid exploration parameters")
        if not 32 <= replay_capacity <= 50_000:
            raise ValueError("replay_capacity must be within 32..50000")
        # Bound replay memory by feature slots rather than entry count alone.
        # Each transition stores current and next state vectors.
        max_capacity_for_state = max(32, min(8192, 262_144 // (2 * state_size)))
        self.replay_capacity = min(replay_capacity, max_capacity_for_state)
        self.state_size = state_size
        self.action_count = action_count
        self.learning_rate = learning_rate
        self.gamma = gamma
        self.epsilon = epsilon
        self.epsilon_min = epsilon_min
        self.epsilon_decay = epsilon_decay
        self.rng = random.Random(seed)
        self.online = MLP([state_size, hidden_size, hidden_size, action_count], seed=seed)
        self.target = MLP([state_size, hidden_size, hidden_size, action_count], seed=seed + 1)
        self.target.soft_update_from(self.online, 1.0)
        self.replay: deque[Experience] = deque(maxlen=self.replay_capacity)
        self.rejected_unsafe_transitions = 0

    def _state(self, state: Iterable[float]) -> tuple[float, ...]:
        # Consume at most state_size + 1 items so an infinite/hostile iterable
        # cannot force unbounded allocation before dimensionality is checked.
        try:
            values = tuple(float(x) for x in islice(iter(state), self.state_size + 1))
        except TypeError as exc:
            raise ValueError("state must be a finite iterable of numeric features") from exc
        if len(values) != self.state_size or not all(math.isfinite(x) for x in values):
            raise ValueError("state has invalid size or non-finite features")
        if any(abs(x) > 1.0 for x in values):
            raise ValueError("state features must be normalized to [-1, 1]")
        return values

    def choose_action(
        self,
        state: Iterable[float],
        *,
        shield_context: ShieldContext,
        shield: PolicyShield | None = None,
        explore: bool = True,
    ) -> SafeAction:
        values = self._state(state)
        # Derive the action set directly from the deterministic shield.
        active_shield = shield or PolicyShield()
        allowed = tuple(sorted(active_shield.allowed_actions(shield_context), key=int))
        if not allowed or SafeAction.BASELINE not in allowed:
            raise PermissionError("the policy shield did not provide a safe baseline")
        if explore and self.rng.random() < self.epsilon:
            selected = self.rng.choice(allowed)
        else:
            q_values = self.online.predict(values)
            selected = max(allowed, key=lambda action: q_values[int(action)])
        if explore:
            self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)
        return selected

    def remember(
        self,
        *,
        state: Iterable[float],
        action: SafeAction,
        reward: float,
        next_state: Iterable[float],
        done: bool,
        shield_context: ShieldContext,
        next_shield_context: ShieldContext | None = None,
        shield: PolicyShield | None = None,
        safety_violation: bool = False,
    ) -> bool:
        """Store only transitions that already passed the deterministic shield."""
        if type(done) is not bool:
            raise TypeError("done must be bool")
        if safety_violation:
            self.rejected_unsafe_transitions += 1
            return False
        active_shield = shield or PolicyShield()
        current_allowed = active_shield.allowed_actions(shield_context)
        # Revalidate every transition through the same deterministic shield
        # used by action selection; bool/float coercion is deliberately denied.
        chosen = active_shield.validate(action, shield_context)
        if chosen not in current_allowed or SafeAction.BASELINE not in current_allowed:
            self.rejected_unsafe_transitions += 1
            return False
        reward_value = float(reward)
        if not math.isfinite(reward_value):
            raise ValueError("reward must be finite")
        next_context = next_shield_context or ShieldContext(unknown_or_untrusted_state=True)
        next_allowed = tuple(sorted(active_shield.allowed_actions(next_context), key=int))
        if not done and (not next_allowed or SafeAction.BASELINE not in next_allowed):
            raise ValueError("non-terminal transition must include baseline next action")
        self.replay.append(
            Experience(
                state=self._state(state),
                action=chosen,
                reward=max(-10.0, min(10.0, reward_value)),
                next_state=self._state(next_state),
                done=bool(done),
                next_allowed_actions=next_allowed,
            )
        )
        return True

    def train_step(self, *, batch_size: int = 32, target_tau: float = 0.02) -> float | None:
        if not 1 <= batch_size <= 256 or not 0.0 < target_tau <= 1.0:
            raise ValueError("batch_size must be within 1..256 and target_tau in (0, 1]")
        if len(self.replay) < batch_size:
            return None
        batch = self.rng.sample(list(self.replay), batch_size)
        losses: list[float] = []
        for item in batch:
            current_q, cache = self.online.forward_with_cache(item.state)
            target_value = item.reward
            if not item.done:
                next_online = self.online.predict(item.next_state)
                next_action = max(
                    item.next_allowed_actions,
                    key=lambda action: next_online[int(action)],
                )
                next_target = self.target.predict(item.next_state)[int(next_action)]
                target_value += self.gamma * next_target
            error = current_q[int(item.action)] - target_value
            losses.append(0.5 * error * error if abs(error) <= 1.0 else abs(error) - 0.5)
            gradient = [0.0] * self.action_count
            gradient[int(item.action)] = max(-1.0, min(1.0, error)) / batch_size
            self.online.backward(cache, gradient, learning_rate=self.learning_rate)
        self.target.soft_update_from(self.online, target_tau)
        return sum(losses) / len(losses)
