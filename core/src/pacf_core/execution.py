"""Deterministic baseline execution with cooperative cancellation and deadlines."""
from __future__ import annotations

from dataclasses import dataclass, field
from threading import Event
from time import monotonic
from typing import Callable, Generic, TypeVar
import math

from .contracts import ComputationContract, CorrectnessClass

T = TypeVar("T")


class ExecutionCancelled(RuntimeError):
    """Raised when a caller explicitly cancels an execution."""


class ExecutionDeadlineExceeded(TimeoutError):
    """Raised when a computation exceeds its contract execution budget."""


class CancellationToken:
    """Thread-safe cooperative cancellation signal."""
    def __init__(self) -> None:
        self._event = Event()

    def cancel(self) -> None:
        self._event.set()

    @property
    def cancelled(self) -> bool:
        return self._event.is_set()


@dataclass(frozen=True, slots=True)
class ExecutionContext:
    cancellation_token: CancellationToken = field(default_factory=CancellationToken)
    deadline_at: float | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.cancellation_token, CancellationToken):
            raise TypeError("cancellation_token must be a CancellationToken")
        if self.deadline_at is not None and (
            type(self.deadline_at) not in (int, float) or not math.isfinite(self.deadline_at)
        ):
            raise ValueError("deadline_at must be a finite monotonic timestamp or None")

    def checkpoint(self) -> None:
        """Call at safe points inside long-running cooperative operations."""
        if self.cancellation_token.cancelled:
            raise ExecutionCancelled("computation was cancelled")
        if self.deadline_at is not None and monotonic() >= self.deadline_at:
            raise ExecutionDeadlineExceeded("computation deadline exceeded")

    @property
    def remaining_seconds(self) -> float | None:
        if self.deadline_at is None:
            return None
        return max(0.0, self.deadline_at - monotonic())


@dataclass(frozen=True, slots=True)
class ExecutionResult(Generic[T]):
    task_id: str
    semantic_version: str
    contract_fingerprint: str
    output: T
    elapsed_seconds: float
    execution_mode: str = "baseline_exact"


class BaselineExecutor:
    """Run exact reference work; cooperative operations may observe the context."""

    def execute(
        self,
        contract: ComputationContract,
        operation: Callable[[], T],
        *,
        context: ExecutionContext | None = None,
    ) -> ExecutionResult[T]:
        if not callable(operation):
            raise TypeError("operation must be callable")
        return self._run(contract, lambda _context: operation(), context)

    def execute_cooperative(
        self,
        contract: ComputationContract,
        operation: Callable[[ExecutionContext], T],
        *,
        context: ExecutionContext | None = None,
    ) -> ExecutionResult[T]:
        """Run an operation that calls context.checkpoint() at safe interruption points."""
        return self._run(contract, operation, context)

    @staticmethod
    def _run(
        contract: ComputationContract,
        operation: Callable[[ExecutionContext], T],
        context: ExecutionContext | None,
    ) -> ExecutionResult[T]:
        if not isinstance(contract, ComputationContract):
            raise TypeError("contract must be a ComputationContract")
        if not callable(operation):
            raise TypeError("operation must be callable")
        if contract.correctness is not CorrectnessClass.EXACT:
            raise ValueError("the baseline executor accepts EXACT contracts only")
        if context is not None and not isinstance(context, ExecutionContext):
            raise TypeError("context must be an ExecutionContext")

        started = monotonic()
        budget_deadline = started + contract.resource_budget.max_compute_seconds
        if context is None:
            effective_context = ExecutionContext(deadline_at=budget_deadline)
        else:
            deadline = context.deadline_at
            if deadline is None or budget_deadline < deadline:
                deadline = budget_deadline
            effective_context = ExecutionContext(context.cancellation_token, deadline)

        effective_context.checkpoint()
        output = operation(effective_context)
        effective_context.checkpoint()
        elapsed = monotonic() - started
        return ExecutionResult(
            contract.task_id,
            contract.semantic_version,
            contract.fingerprint,
            output,
            elapsed,
        )
