"""Bounded heterogeneous resource descriptors and total-cost plan selection."""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from typing import Mapping

from .contracts import ComputationContract
from .locality import MovementEstimate


@dataclass(frozen=True, slots=True)
class ComputeResource:
    resource_id: str
    resource_kind: str
    supported_operations: frozenset[str]
    memory_bytes: int
    max_concurrency: int = 1
    available: bool = True
    active_tasks: int = 0

    def __post_init__(self) -> None:
        for name in ("resource_id", "resource_kind"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value or len(value) > 120:
                raise ValueError(f"{name} must be a bounded non-empty string")
            if any(ord(char) < 0x20 or ord(char) == 0x7F for char in value):
                raise ValueError(f"{name} cannot contain control characters")
        if not isinstance(self.supported_operations, frozenset) or not self.supported_operations:
            raise ValueError("supported_operations must be a non-empty frozenset")
        if any(not isinstance(op, str) or not op or len(op) > 120 for op in self.supported_operations):
            raise ValueError("supported operation names must be bounded non-empty strings")
        if type(self.memory_bytes) is not int or self.memory_bytes <= 0:
            raise ValueError("memory_bytes must be a positive integer")
        if type(self.max_concurrency) is not int or self.max_concurrency <= 0:
            raise ValueError("max_concurrency must be a positive integer")
        if type(self.active_tasks) is not int or not 0 <= self.active_tasks <= self.max_concurrency:
            raise ValueError("active_tasks must be between zero and max_concurrency")
        if type(self.available) is not bool:
            raise TypeError("available must be bool")

    @property
    def available_concurrency(self) -> int:
        return self.max_concurrency - self.active_tasks


@dataclass(frozen=True, slots=True)
class CostEstimate:
    """Measured/estimated costs; energy is kept separate from elapsed time."""
    compute_seconds: float
    transfer_seconds: float = 0.0
    synchronization_seconds: float = 0.0
    contention_seconds: float = 0.0
    planning_overhead_seconds: float = 0.0
    transfer_bytes: int = 0
    working_memory_bytes: int = 1
    energy_joules: float | None = None
    queue_wait_seconds: float = 0.0
    memory_pressure_seconds: float = 0.0

    def __post_init__(self) -> None:
        for name in (
            "compute_seconds", "transfer_seconds", "synchronization_seconds",
            "contention_seconds", "planning_overhead_seconds", "queue_wait_seconds",
            "memory_pressure_seconds",
        ):
            value = getattr(self, name)
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and non-negative")
        for name in ("transfer_bytes", "working_memory_bytes"):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if self.energy_joules is not None and (
            type(self.energy_joules) not in (int, float)
            or not math.isfinite(self.energy_joules)
            or self.energy_joules < 0
        ):
            raise ValueError("energy_joules must be finite and non-negative")
        try:
            total = math.fsum((
                self.compute_seconds, self.transfer_seconds,
                self.synchronization_seconds, self.contention_seconds,
                self.planning_overhead_seconds, self.queue_wait_seconds,
                self.memory_pressure_seconds,
            ))
        except OverflowError as exc:
            raise ValueError("total elapsed cost must remain finite") from exc
        if not math.isfinite(total):
            raise ValueError("total elapsed cost must remain finite")

    @property
    def total_elapsed_seconds(self) -> float:
        return sum((
            self.compute_seconds,
            self.transfer_seconds,
            self.synchronization_seconds,
            self.contention_seconds,
            self.planning_overhead_seconds,
            self.queue_wait_seconds,
            self.memory_pressure_seconds,
        ))

    @property
    def elapsed_cost_seconds(self) -> float:
        """Backward-compatible alias for total elapsed cost."""
        return self.total_elapsed_seconds


@dataclass(frozen=True, slots=True)
class PlacementPlan:
    resource_id: str
    estimated_cost: CostEstimate
    concurrency_limit: int
    movement: MovementEstimate | None = None


class NoFeasiblePlanError(RuntimeError):
    pass


def select_resource(
    contract: ComputationContract,
    resources: tuple[ComputeResource, ...],
    estimates: Mapping[str, CostEstimate],
    *,
    operation: str = "compute",
    locality: Mapping[str, MovementEstimate] | None = None,
) -> PlacementPlan:
    """Select the lowest total-time feasible resource under all declared hard limits.

    When locality estimates are supplied, each candidate must have an estimate and
    its transfer cost replaces the transfer fields in the general estimate.
    """
    if not isinstance(contract, ComputationContract):
        raise TypeError("contract must be a ComputationContract")
    if not isinstance(resources, tuple) or any(not isinstance(x, ComputeResource) for x in resources):
        raise TypeError("resources must be a tuple of ComputeResource values")
    if len({item.resource_id for item in resources}) != len(resources):
        raise ValueError("resource IDs must be unique")
    if not isinstance(estimates, Mapping):
        raise TypeError("estimates must be a mapping")
    if locality is not None and not isinstance(locality, Mapping):
        raise TypeError("locality must be a mapping when supplied")

    candidates: list[PlacementPlan] = []
    budget = contract.resource_budget
    for resource in resources:
        if not resource.available or operation not in resource.supported_operations:
            continue
        if resource.available_concurrency < 1:
            continue
        estimate = estimates.get(resource.resource_id)
        if not isinstance(estimate, CostEstimate):
            continue

        movement = None
        if locality is not None:
            movement = locality.get(resource.resource_id)
            if not isinstance(movement, MovementEstimate):
                continue
            estimate = replace(
                estimate,
                transfer_seconds=movement.transfer_seconds,
                transfer_bytes=movement.transfer_bytes,
            )

        if estimate.compute_seconds > budget.max_compute_seconds:
            continue
        if budget.max_total_seconds is not None and estimate.total_elapsed_seconds > budget.max_total_seconds:
            continue
        if estimate.working_memory_bytes > min(budget.max_memory_bytes, resource.memory_bytes):
            continue
        if estimate.transfer_bytes > budget.max_transfer_bytes:
            continue
        if budget.max_energy_joules is not None and (
            estimate.energy_joules is None or estimate.energy_joules > budget.max_energy_joules
        ):
            continue
        concurrency_limit = min(budget.max_concurrency, resource.available_concurrency)
        candidates.append(PlacementPlan(resource.resource_id, estimate, concurrency_limit, movement))

    if not candidates:
        raise NoFeasiblePlanError("no resource satisfies the contract and its hard resource limits")
    return min(candidates, key=lambda plan: (plan.estimated_cost.total_elapsed_seconds, plan.resource_id))
