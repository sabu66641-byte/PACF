"""Host-mediated request admission reference; never authenticates callers itself."""
from __future__ import annotations
from dataclasses import dataclass
import math
from typing import Protocol

from pacf_protocol import RiskAssessment
from .risk import RiskScorer, RiskSignalGate, RiskReviewRequired, RiskDisposition, StaticSafeRiskScorer

@dataclass(frozen=True, slots=True)
class RequestEnvelope:
    request_id: str
    operation_id: str
    target_resource_ref: str
    payload_size: int
    payload_schema: str

    def __post_init__(self) -> None:
        for name, limit in (("request_id",160),("operation_id",120),("target_resource_ref",200),("payload_schema",120)):
            value=getattr(self,name)
            if not isinstance(value,str) or not value or len(value)>limit:
                raise ValueError(f"{name} must be a bounded non-empty string")
            if any(ord(ch)<0x20 or ord(ch)==0x7f for ch in value):
                raise ValueError(f"{name} cannot contain control characters")
        if type(self.payload_size) is not int or self.payload_size<0:
            raise ValueError("payload_size must be a non-negative integer")

    @classmethod
    def from_mapping(cls,data:dict[str,object],*,max_payload_size:int=1_048_576)->"RequestEnvelope":
        if not isinstance(data,dict):
            raise TypeError("request envelope must be a dictionary")
        allowed={"request_id","operation_id","target_resource_ref","payload_size","payload_schema"}
        forbidden={"authenticated","authorized","is_admin","root","trusted","capabilities","principal"}
        keys=set(data)
        if keys & forbidden:
            raise PermissionError("caller-supplied identity or authority fields are forbidden")
        if keys!=allowed:
            raise ValueError("request envelope has missing or unsupported fields")
        if type(max_payload_size) is not int or max_payload_size<=0:
            raise ValueError("max_payload_size must be a positive integer")
        envelope=cls(**data)  # type: ignore[arg-type]
        if envelope.payload_size>max_payload_size:
            raise ValueError("payload exceeds configured maximum")
        return envelope

@dataclass(frozen=True, slots=True)
class CapabilityGrant:
    operation_id: str
    target_resource_ref: str
    expires_at: float
    def __post_init__(self)->None:
        for name,limit in (("operation_id",120),("target_resource_ref",200)):
            value=getattr(self,name)
            if not isinstance(value,str) or not value or len(value)>limit:
                raise ValueError(f"{name} must be a bounded non-empty string")
            if any(ord(ch)<0x20 or ord(ch)==0x7f for ch in value):
                raise ValueError(f"{name} cannot contain control characters")
        if type(self.expires_at) not in (int,float) or not math.isfinite(self.expires_at):
            raise ValueError("expires_at must be a finite numeric timestamp")

@dataclass(frozen=True, slots=True)
class HostCallerContext:
    principal_id: str
    session_id: str
    grants: tuple[CapabilityGrant,...]

class HostIdentityProvider(Protocol):
    """Trusted platform adapter; implementation must bind evidence to real caller."""
    def resolve_caller(self,request_id:str)->HostCallerContext: ...

@dataclass(frozen=True, slots=True)
class AdmittedRequest:
    envelope: RequestEnvelope
    principal_id: str
    session_id: str
    authorized_operation: str
    authorized_resource: str
    risk_assessment: RiskAssessment | None = None

class AdmissionController:
    """Validate host authority first, then apply an advisory AIC risk gate."""
    def __init__(self, *, risk_scorer: RiskScorer | None = None,
                 risk_gate: RiskSignalGate | None = None) -> None:
        self.risk_scorer = risk_scorer or StaticSafeRiskScorer()
        self.risk_gate = risk_gate or RiskSignalGate()

    def admit(self,envelope:RequestEnvelope,identity_provider:HostIdentityProvider,*,now:float)->AdmittedRequest:
        if not isinstance(envelope,RequestEnvelope):
            raise TypeError("envelope must be a validated RequestEnvelope")
        if not callable(getattr(identity_provider,"resolve_caller",None)):
            raise TypeError("identity_provider must implement resolve_caller")
        if type(now) not in (int,float) or not math.isfinite(now):
            raise ValueError("now must be finite")
        context=identity_provider.resolve_caller(envelope.request_id)
        if not isinstance(context,HostCallerContext):
            raise PermissionError("host identity provider returned invalid authority evidence")
        if (not isinstance(context.principal_id,str) or not context.principal_id
            or not isinstance(context.session_id,str) or not context.session_id):
            raise PermissionError("host identity evidence is incomplete")
        if not isinstance(context.grants,tuple):
            raise PermissionError("host capability evidence is malformed")
        permitted=any(
            isinstance(grant,CapabilityGrant)
            and grant.operation_id==envelope.operation_id
            and grant.target_resource_ref==envelope.target_resource_ref
            and type(grant.expires_at) in (int,float)
            and math.isfinite(grant.expires_at)
            and now<=grant.expires_at
            for grant in context.grants
        )
        if not permitted:
            raise PermissionError("host-issued capability does not cover this operation and resource")

        # AIC cannot grant or expand permission: it is consulted only after hard auth passes.
        try:
            assessment = self.risk_scorer.assess(envelope, now=now)
        except Exception as exc:
            raise RiskReviewRequired("risk service unavailable; request held for review") from exc
        if self.risk_gate.evaluate(assessment, now=now) is RiskDisposition.REVIEW:
            raise RiskReviewRequired("AIC risk signal requires review; no execution is authorized")
        return AdmittedRequest(envelope,context.principal_id,context.session_id,
                               envelope.operation_id,envelope.target_resource_ref,assessment)
