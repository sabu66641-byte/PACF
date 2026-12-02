"""Single-machine heterogeneous resource descriptors and bounded plan selection."""
from __future__ import annotations
from dataclasses import dataclass
import math
from .contracts import ComputationContract

@dataclass(frozen=True, slots=True)
class ComputeResource:
    resource_id: str
    resource_kind: str
    supported_operations: frozenset[str]
    memory_bytes: int
    max_concurrency: int = 1
    available: bool = True
    def __post_init__(self) -> None:
        for name in ("resource_id", "resource_kind"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value or len(value) > 120:
                raise ValueError(f"{name} must be a bounded non-empty string")
        if not isinstance(self.supported_operations, frozenset) or not self.supported_operations:
            raise ValueError("supported_operations must be a non-empty frozenset")
        if type(self.memory_bytes) is not int or self.memory_bytes <= 0:
            raise ValueError("memory_bytes must be a positive integer")
        if type(self.max_concurrency) is not int or self.max_concurrency <= 0:
            raise ValueError("max_concurrency must be a positive integer")
        if type(self.available) is not bool:
            raise TypeError("available must be bool")

@dataclass(frozen=True, slots=True)
class CostEstimate:
    compute_seconds: float
    transfer_seconds: float = 0.0
    synchronization_seconds: float = 0.0
    contention_seconds: float = 0.0
    planning_overhead_seconds: float = 0.0
    transfer_bytes: int = 0
    working_memory_bytes: int = 1
    energy_joules: float | None = None
    def __post_init__(self) -> None:
        for name in ("compute_seconds", "transfer_seconds", "synchronization_seconds",
                     "contention_seconds", "planning_overhead_seconds"):
            value = getattr(self, name)
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and non-negative")
        for name in ("transfer_bytes", "working_memory_bytes"):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if self.energy_joules is not None and (
            type(self.energy_joules) not in (int, float) or not math.isfinite(self.energy_joules) or self.energy_joules < 0
        ):
            raise ValueError("energy_joules must be finite and non-negative")
    @property
    def elapsed_cost_seconds(self) -> float:
        return self.compute_seconds + self.transfer_seconds + self.synchronization_seconds + self.contention_seconds + self.planning_overhead_seconds

@dataclass(frozen=True, slots=True)
class PlacementPlan:
    resource_id: str
    estimated_cost: CostEstimate

class NoFeasiblePlanError(RuntimeError):
    pass

def select_resource(contract: ComputationContract, resources: tuple[ComputeResource, ...],
                    estimates: dict[str, CostEstimate], *, operation: str = "compute") -> PlacementPlan:
    """Choose the lowest measured time-cost candidate that satisfies hard limits."""
    if not isinstance(resources, tuple):
        raise TypeError("resources must be a tuple")
    if len({item.resource_id for item in resources}) != len(resources):
        raise ValueError("resource IDs must be unique")
    candidates = []
    budget = contract.resource_budget
    for resource in resources:
        if not resource.available or operation not in resource.supported_operations:
            continue
        estimate = estimates.get(resource.resource_id)
        if estimate is None:
            continue
        if estimate.compute_seconds > budget.max_compute_seconds:
            continue
        if estimate.working_memory_bytes > min(budget.max_memory_bytes, resource.memory_bytes):
            continue
        if estimate.transfer_bytes > budget.max_transfer_bytes:
            continue
        candidates.append(PlacementPlan(resource.resource_id, estimate))
    if not candidates:
        raise NoFeasiblePlanError("no resource satisfies the contract and its hard resource limits")
    return min(candidates, key=lambda p: (p.estimated_cost.elapsed_cost_seconds, p.resource_id))
