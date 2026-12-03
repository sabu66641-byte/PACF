"""Security-admission -> host-execution composition for PACF."""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Callable, Generic, Protocol, TypeVar

from pacf_core import ComputationContract, ExecutionContext, ExecutionResult
from pacf_security import (
    AdmittedRequest, AdmissionController, HostIdentityProvider,
    HostPermissionVerifier, RequestEnvelope,
)
from pacf_protocol import PermissionTokenRef

T = TypeVar("T")
_TOKEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,159}$")


@dataclass(frozen=True, slots=True)
class HostAdapterCapabilities:
    adapter_id: str
    api_version: str
    resources: tuple[str, ...]
    isolation_boundary: str
    hard_cancel: bool
    metrics: tuple[str, ...] = ()
    max_concurrency: int = 1

    def __post_init__(self) -> None:
        if not isinstance(self.adapter_id, str) or not _TOKEN.fullmatch(self.adapter_id):
            raise ValueError("adapter_id must be a bounded token")
        if self.api_version != "1.0":
            raise ValueError("unsupported host adapter API version")
        if not isinstance(self.resources, tuple) or not self.resources:
            raise ValueError("resources must be a non-empty tuple")
        if any(not isinstance(x, str) or not _TOKEN.fullmatch(x) for x in self.resources):
            raise ValueError("resources must contain bounded tokens")
        if len(set(self.resources)) != len(self.resources):
            raise ValueError("resources cannot contain duplicates")
        if self.isolation_boundary not in ("in_process", "process", "native"):
            raise ValueError("unsupported isolation boundary")
        if type(self.hard_cancel) is not bool:
            raise TypeError("hard_cancel must be bool")
        if self.hard_cancel and self.isolation_boundary == "in_process":
            raise ValueError("hard cancellation requires a process or native isolation boundary")
        if not isinstance(self.metrics, tuple) or any(not isinstance(x, str) or not x for x in self.metrics):
            raise ValueError("metrics must be a tuple of non-empty names")
        if type(self.max_concurrency) is not int or self.max_concurrency < 1:
            raise ValueError("max_concurrency must be positive")


class HostExecutionAdapter(Protocol):
    """Trusted host boundary; implementations own isolation, device mapping and hard cancel."""
    @property
    def capabilities(self) -> HostAdapterCapabilities: ...

    def execute(
        self,
        admitted: AdmittedRequest,
        contract: ComputationContract,
        operation: Callable[[], T],
        *,
        context: ExecutionContext | None = None,
        correlation_id: str,
    ) -> ExecutionResult[T]: ...

    def cancel(self, request_id: str) -> bool: ...


@dataclass(frozen=True, slots=True)
class ExecutionReceipt(Generic[T]):
    request_id: str
    operation_id: str
    resource_ref: str
    result: ExecutionResult[T]


class PACFRuntime:
    """Compose SC admission before CC execution using an explicitly injected host adapter.

    The operation is trusted application code, not a callable accepted from wire data.
    Security Core performs host-backed admission first. AIC participates only through
    configured advisory RiskScorer/telemetry plugins and cannot grant authority.
    """

    def __init__(
        self,
        admission: AdmissionController,
        identity_provider: HostIdentityProvider,
        execution_adapter: HostExecutionAdapter,
        *,
        permission_verifier: HostPermissionVerifier | None = None,
    ) -> None:
        if not isinstance(admission, AdmissionController):
            raise TypeError("admission must be an AdmissionController")
        if not callable(getattr(identity_provider, "resolve_caller", None)):
            raise TypeError("identity_provider must implement resolve_caller")
        if not callable(getattr(execution_adapter, "execute", None)):
            raise TypeError("execution_adapter must implement execute")
        if not callable(getattr(execution_adapter, "cancel", None)):
            raise TypeError("execution_adapter must implement cancel")
        capabilities = getattr(execution_adapter, "capabilities", None)
        if not isinstance(capabilities, HostAdapterCapabilities):
            raise TypeError("execution_adapter must expose HostAdapterCapabilities")
        if permission_verifier is not None and not callable(
            getattr(permission_verifier, "verify", None)
        ):
            raise TypeError("permission_verifier must implement verify(token, caller, envelope, now=...)")
        self.admission = admission
        self.identity_provider = identity_provider
        self.execution_adapter = execution_adapter
        self.permission_verifier = permission_verifier

    def execute(
        self,
        envelope: RequestEnvelope,
        contract: ComputationContract,
        operation: Callable[[], T],
        *,
        now: float,
        context: ExecutionContext | None = None,
        permission_token: PermissionTokenRef | None = None,
    ) -> ExecutionReceipt[T]:
        if not isinstance(envelope, RequestEnvelope):
            raise TypeError("envelope must be a validated RequestEnvelope")
        if not isinstance(contract, ComputationContract):
            raise TypeError("contract must be a ComputationContract")
        if not callable(operation):
            raise TypeError("operation must be trusted callable application code")

        if permission_token is None:
            admitted = self.admission.admit(
                envelope, self.identity_provider, now=now
            )
        else:
            if self.permission_verifier is None:
                raise PermissionError("no trusted host PermissionTokenVerifier is configured")
            admitted = self.admission.admit_with_token(
                envelope, permission_token, self.identity_provider,
                self.permission_verifier, now=now,
            )
        capabilities = self.execution_adapter.capabilities
        if admitted.authorized_resource not in capabilities.resources:
            raise PermissionError("authorized resource is not supported by the selected host adapter")
        result = self.execution_adapter.execute(
            admitted, contract, operation, context=context,
            correlation_id=envelope.request_id,
        )
        if (
            not isinstance(result, ExecutionResult)
            or result.task_id != contract.task_id
            or result.semantic_version != contract.semantic_version
            or result.contract_fingerprint != contract.fingerprint
        ):
            raise RuntimeError("host adapter returned a result that does not match the computation contract")
        return ExecutionReceipt(
            request_id=envelope.request_id,
            operation_id=admitted.authorized_operation,
            resource_ref=admitted.authorized_resource,
            result=result,
        )
