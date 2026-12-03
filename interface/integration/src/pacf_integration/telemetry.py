"""Telemetry fan-out and the optional Compute-to-AIC protocol bridge."""
from __future__ import annotations

from typing import Callable, Protocol

from pacf_adaptive import (
    AutonomousImprovementEngine, ConstrainedPlanner, PlannerDecision,
    TelemetryFeatureAdapter,
)
from pacf_adaptive.autonomy import SandboxExperimentRunner, AutonomyReport
from pacf_protocol import CoreId, ProtocolRecord, TelemetryEvent, TelemetrySink

from .bus import InProcessCoreBus


class TelemetryFanoutError(RuntimeError):
    """One or more telemetry destinations failed after all destinations were attempted."""

    def __init__(self, failures: tuple[Exception, ...]) -> None:
        super().__init__(f"{len(failures)} telemetry destination(s) failed")
        self.failures = failures


class TelemetryDestination(Protocol):
    def emit(self, event: TelemetryEvent) -> None: ...


class FanoutTelemetrySink:
    """Best-effort fan-out that tries every destination and reports aggregate failure."""

    def __init__(self, destinations: tuple[TelemetryDestination, ...]) -> None:
        if not isinstance(destinations, tuple) or not destinations:
            raise ValueError("destinations must be a non-empty tuple")
        if any(not callable(getattr(item, "emit", None)) for item in destinations):
            raise TypeError("every destination must implement emit(event)")
        self.destinations = destinations

    def emit(self, event: TelemetryEvent) -> None:
        if not isinstance(event, TelemetryEvent):
            raise TypeError("event must be a TelemetryEvent")
        failures: list[Exception] = []
        for destination in self.destinations:
            try:
                destination.emit(event)
            except Exception as exc:
                failures.append(exc)
        if failures:
            raise TelemetryFanoutError(tuple(failures))


class ComputeTelemetryToAIC:
    """Route validated CC telemetry to an AIC endpoint through the shared bus."""

    def __init__(self, bus: InProcessCoreBus) -> None:
        if not isinstance(bus, InProcessCoreBus):
            raise TypeError("bus must be an InProcessCoreBus")
        self.bus = bus

    def emit(self, event: TelemetryEvent) -> None:
        if not isinstance(event, TelemetryEvent):
            raise TypeError("event must be a TelemetryEvent")
        self.bus.send(CoreId.COMPUTE, CoreId.ADAPTIVE, event)


class AdaptiveTelemetryEndpoint:
    """Turn telemetry into advisory AIC planner decisions; never execute actions."""

    def __init__(
        self,
        planner: ConstrainedPlanner,
        *,
        eligible_resources: tuple[str, ...] = (),
        on_decision: Callable[[PlannerDecision], None] | None = None,
        autonomy_engine: AutonomousImprovementEngine | None = None,
        sandbox_runner: SandboxExperimentRunner | None = None,
        on_report: Callable[[AutonomyReport], None] | None = None,
    ) -> None:
        if not isinstance(planner, ConstrainedPlanner):
            raise TypeError("planner must be a ConstrainedPlanner")
        if not isinstance(eligible_resources, tuple):
            raise TypeError("eligible_resources must be a tuple")
        if any(not isinstance(item, str) or not item for item in eligible_resources):
            raise ValueError("eligible resource identifiers must be non-empty strings")
        if len(set(eligible_resources)) != len(eligible_resources):
            raise ValueError("eligible_resources cannot contain duplicates")
        if on_decision is not None and not callable(on_decision):
            raise TypeError("on_decision must be callable or None")
        if autonomy_engine is not None and not callable(getattr(autonomy_engine, "run_cycle", None)):
            raise TypeError("autonomy_engine must implement run_cycle(observation, runner=...)")
        if sandbox_runner is not None and not callable(getattr(sandbox_runner, "evaluate", None)):
            raise TypeError("sandbox_runner must implement evaluate(observation, action, budget=...)")
        if sandbox_runner is not None and autonomy_engine is None:
            raise ValueError("a sandbox runner requires an autonomy engine")
        if on_report is not None and not callable(on_report):
            raise TypeError("on_report must be callable or None")
        self.planner = planner
        self.eligible_resources = eligible_resources
        self.on_decision = on_decision
        self.autonomy_engine = autonomy_engine
        self.sandbox_runner = sandbox_runner
        self.on_report = on_report
        self._adapter = TelemetryFeatureAdapter()
        self.last_decision: PlannerDecision | None = None
        self.last_autonomy_report: AutonomyReport | None = None

    def __call__(self, source: CoreId, record: ProtocolRecord) -> None:
        if source is not CoreId.COMPUTE or not isinstance(record, TelemetryEvent):
            raise TypeError("AIC telemetry endpoint accepts only CC TelemetryEvent records")
        observation = self._adapter.from_event(
            record, eligible_resources=self.eligible_resources, can_defer=False
        )
        if self.autonomy_engine is None:
            self.last_autonomy_report = None
            decision = self.planner.decide(observation)
        else:
            # Event-driven only when explicitly configured by the trusted host.
            # The runner is a finite-plan sandbox adapter, never arbitrary code.
            report = self.autonomy_engine.run_cycle(
                observation, runner=self.sandbox_runner
            )
            self.last_autonomy_report = report
            decision = report.decision
            if self.on_report is not None:
                self.on_report(report)
        self.last_decision = decision
        if self.on_decision is not None:
            self.on_decision(decision)


__all__ = [
    "TelemetryFanoutError", "FanoutTelemetrySink", "ComputeTelemetryToAIC",
    "AdaptiveTelemetryEndpoint",
]
