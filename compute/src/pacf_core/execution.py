"""Deterministic baseline execution with cooperative cancellation and telemetry."""
from __future__ import annotations

from dataclasses import dataclass, field
from threading import Event
from time import monotonic, time
from typing import Callable, Generic, TypeVar
from uuid import uuid4
import math
import re

from pacf_protocol import TelemetryEvent, TelemetrySink
from .contracts import ComputationContract, CorrectnessClass
from .measurements import MeasurementProvider, MeasurementSnapshot

T = TypeVar("T")
_CORRELATION = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,159}$")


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
    measurements: MeasurementSnapshot | None = None


class BaselineExecutor:
    """Run EXACT reference work and optionally emit privacy-minimized telemetry."""
    def __init__(
        self,
        telemetry_sink: TelemetrySink | None = None,
        *,
        measurement_provider: MeasurementProvider | None = None,
    ) -> None:
        if telemetry_sink is not None and not callable(getattr(telemetry_sink, "emit", None)):
            raise TypeError("telemetry_sink must implement emit(event)")
        if measurement_provider is not None and (
            not callable(getattr(measurement_provider, "begin", None))
            or not callable(getattr(measurement_provider, "finish", None))
        ):
            raise TypeError("measurement_provider must implement begin() and finish(token)")
        self.telemetry_sink = telemetry_sink
        self.measurement_provider = measurement_provider

    def execute(self, contract: ComputationContract, operation: Callable[[], T], *,
                context: ExecutionContext | None = None,
                correlation_id: str | None = None) -> ExecutionResult[T]:
        if not callable(operation):
            raise TypeError("operation must be callable")
        return self._run(contract, lambda _context: operation(), context, correlation_id)

    def execute_cooperative(self, contract: ComputationContract,
                            operation: Callable[[ExecutionContext], T], *,
                            context: ExecutionContext | None = None,
                            correlation_id: str | None = None) -> ExecutionResult[T]:
        """Operation must call context.checkpoint() at safe interruption points."""
        return self._run(contract, operation, context, correlation_id)

    def _run(self, contract: ComputationContract, operation: Callable[[ExecutionContext], T],
             context: ExecutionContext | None, correlation_id: str | None) -> ExecutionResult[T]:
        if not isinstance(contract, ComputationContract):
            raise TypeError("contract must be a ComputationContract")
        if not callable(operation):
            raise TypeError("operation must be callable")
        if contract.correctness is not CorrectnessClass.EXACT:
            raise ValueError("the baseline executor accepts EXACT contracts only")
        if context is not None and not isinstance(context, ExecutionContext):
            raise TypeError("context must be an ExecutionContext")
        correlation_id = uuid4().hex if correlation_id is None else correlation_id
        if not isinstance(correlation_id, str) or not _CORRELATION.fullmatch(correlation_id):
            raise ValueError("correlation_id must be a bounded protocol token")

        started = monotonic()
        started_wall = time()
        budget = contract.resource_budget
        # In this baseline path, time inside the operation is wall-clock execution time.
        # Placement accounts for estimated transfer/queue/planning costs separately.
        deadlines = [started + budget.max_compute_seconds]
        if budget.max_total_seconds is not None:
            deadlines.append(started + budget.max_total_seconds)
        budget_deadline = min(deadlines)
        if context is None:
            effective_context = ExecutionContext(deadline_at=budget_deadline)
        else:
            deadline = context.deadline_at
            if deadline is None or budget_deadline < deadline:
                deadline = budget_deadline
            effective_context = ExecutionContext(context.cancellation_token, deadline)

        outcome = "completed"
        measurement_token: object | None = None
        measurement_started = False
        measurements: MeasurementSnapshot | None = None
        elapsed_seconds = 0.0
        try:
            effective_context.checkpoint()
            if self.measurement_provider is not None:
                try:
                    measurement_token = self.measurement_provider.begin()
                    measurement_started = True
                except Exception:
                    # A broken metrics adapter must not block required computation.
                    measurement_started = False
            output = operation(effective_context)
            effective_context.checkpoint()
            elapsed_seconds = monotonic() - started
        except ExecutionCancelled:
            outcome = "cancelled"
            raise
        except ExecutionDeadlineExceeded:
            outcome = "deadline_exceeded"
            raise
        except Exception:
            outcome = "failed"
            raise
        finally:
            if measurement_started and self.measurement_provider is not None:
                try:
                    observed = self.measurement_provider.finish(measurement_token)
                    if isinstance(observed, MeasurementSnapshot):
                        measurements = observed
                except Exception:
                    # Unknown counter data remains None; measurement failure is non-fatal.
                    measurements = None
            self._emit_telemetry(
                contract, correlation_id, started_wall,
                (monotonic() - started) * 1000.0, outcome, measurements,
            )
        return ExecutionResult(
            contract.task_id, contract.semantic_version, contract.fingerprint,
            output, elapsed_seconds, measurements=measurements,
        )

    def _emit_telemetry(
        self, contract: ComputationContract, correlation_id: str,
        occurred_at: float, elapsed_ms: float,
        outcome: str, measurements: MeasurementSnapshot | None,
    ) -> None:
        if self.telemetry_sink is None:
            return
        event = TelemetryEvent(
            event_id=uuid4().hex,
            correlation_id=correlation_id,
            contract_fingerprint=contract.fingerprint,
            occurred_at=occurred_at,
            resource_class="baseline_exact",
            outcome=outcome,
            elapsed_ms=max(0.0, elapsed_ms),
            compute_ms=measurements.compute_ms if measurements is not None else None,
            transfer_bytes=measurements.transfer_bytes if measurements is not None else None,
            queue_wait_ms=measurements.queue_wait_ms if measurements is not None else None,
            peak_memory_bytes=measurements.peak_memory_bytes if measurements is not None else None,
            energy_joules=measurements.energy_joules if measurements is not None else None,
        )
        # Observability failure must not change computation semantics or hide its error.
        try:
            self.telemetry_sink.emit(event)
        except Exception:
            pass
