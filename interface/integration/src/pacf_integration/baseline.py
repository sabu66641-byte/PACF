"""Reference in-process host adapter; explicitly does not provide hard cancellation."""
from __future__ import annotations

from typing import Callable, TypeVar

from pacf_core import BaselineExecutor, ComputationContract, ExecutionContext, ExecutionResult
from pacf_security import AdmittedRequest

from .runtime import HostAdapterCapabilities

T = TypeVar("T")


class BaselineHostAdapter:
    """Single-process reference adapter for the logical host:python resource."""

    def __init__(self, executor: BaselineExecutor | None = None) -> None:
        self.executor = executor or BaselineExecutor()
        if not isinstance(self.executor, BaselineExecutor):
            raise TypeError("executor must be a BaselineExecutor")
        self._capabilities = HostAdapterCapabilities(
            adapter_id="pacf-python-baseline",
            api_version="1.0",
            resources=("host:python",),
            isolation_boundary="in_process",
            hard_cancel=False,
            metrics=(),
            max_concurrency=1,
        )

    @property
    def capabilities(self) -> HostAdapterCapabilities:
        return self._capabilities

    def execute(
        self,
        admitted: AdmittedRequest,
        contract: ComputationContract,
        operation: Callable[[], T],
        *,
        context: ExecutionContext | None = None,
        correlation_id: str,
    ) -> ExecutionResult[T]:
        if not isinstance(admitted, AdmittedRequest):
            raise TypeError("admitted must be an AdmittedRequest")
        if admitted.authorized_resource != "host:python":
            raise PermissionError("baseline adapter only executes on host:python")
        return self.executor.execute(
            contract, operation, context=context, correlation_id=correlation_id
        )

    def cancel(self, request_id: str) -> bool:
        if not isinstance(request_id, str) or not request_id:
            raise ValueError("request_id must be a non-empty string")
        # The cooperative ExecutionContext token is the only supported cancellation path.
        return False


__all__ = ["BaselineHostAdapter"]
