"""Deterministic baseline execution entry point for the Compute Core."""
from __future__ import annotations
from dataclasses import dataclass
from time import perf_counter
from typing import Callable, Generic, TypeVar
from .contracts import ComputationContract, CorrectnessClass
T = TypeVar("T")

@dataclass(frozen=True, slots=True)
class ExecutionResult(Generic[T]):
    task_id: str
    semantic_version: str
    contract_fingerprint: str
    output: T
    elapsed_seconds: float
    execution_mode: str = "baseline_exact"

class BaselineExecutor:
    """Run the caller-supplied reference operation without compute skipping."""
    def execute(self, contract: ComputationContract, operation: Callable[[], T]) -> ExecutionResult[T]:
        if not isinstance(contract, ComputationContract):
            raise TypeError("contract must be a ComputationContract")
        if not callable(operation):
            raise TypeError("operation must be callable")
        if contract.correctness is not CorrectnessClass.EXACT:
            raise ValueError("the initial baseline executor accepts EXACT contracts only")
        started = perf_counter()
        output = operation()
        return ExecutionResult(contract.task_id, contract.semantic_version, contract.fingerprint,
                               output, perf_counter() - started)
