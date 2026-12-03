"""Least-privilege authority profile for autonomous AIC improvement.

This is an application-level policy gate. Production deployments must enforce
the same scopes and isolation at the Trust Foundation / host boundary.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Iterable


class Capability(StrEnum):
    READ_AGGREGATE_TELEMETRY = "telemetry.read_aggregate"
    READ_VERIFIED_EXPERIENCE = "experience.read_verified"
    APPEND_VERIFIED_EXPERIENCE = "experience.append_verified"
    RUN_SANDBOX_EXPERIMENT = "experiment.run_sandbox"
    TRAIN_OFFLINE_POLICY = "policy.train_offline"
    PROPOSE_CANDIDATE = "policy.propose_candidate"
    STAGE_MODEL = "model.stage"

    # These capabilities intentionally have no AIC grant.
    PROMOTE_MODEL = "model.promote"
    EXECUTE_PRODUCTION = "production.execute"
    MODIFY_COMPUTE_CONTRACT = "compute.contract.modify"
    MODIFY_TRUST_POLICY = "trust.policy.modify"
    MODIFY_PROOF_RULES = "proof.rules.modify"
    GRANT_PERMISSION = "authority.grant"
    EXECUTE_ARBITRARY_CODE = "host.execute_arbitrary_code"
    ACCESS_ARBITRARY_NETWORK = "host.network_arbitrary"
    READ_RAW_PAYLOAD = "telemetry.read_raw_payload"
    DELETE_AUDIT_HISTORY = "audit.delete_history"


@dataclass(frozen=True, slots=True)
class AuthorityBudget:
    max_calls_per_cycle: int = 64
    max_cpu_ms_per_cycle: int = 80
    max_memory_bytes_per_call: int = 8 * 1024 * 1024
    max_experiments_per_cycle: int = 2
    max_records_per_cycle: int = 16

    def __post_init__(self) -> None:
        values = (
            self.max_calls_per_cycle,
            self.max_cpu_ms_per_cycle,
            self.max_memory_bytes_per_call,
            self.max_experiments_per_cycle,
            self.max_records_per_cycle,
        )
        if any(type(value) is not int or value < 0 for value in values):
            raise ValueError("authority budgets must be non-negative integers")


@dataclass(frozen=True, slots=True)
class AuthorityGrant:
    principal_id: str
    capabilities: frozenset[Capability]
    resource_scopes: tuple[tuple[Capability, tuple[str, ...]], ...]
    budget: AuthorityBudget = AuthorityBudget()

    def __post_init__(self) -> None:
        if not isinstance(self.principal_id, str) or not self.principal_id:
            raise ValueError("principal_id must be a non-empty string")
        if not isinstance(self.capabilities, frozenset):
            raise TypeError("capabilities must be immutable")
        scoped = {capability for capability, _ in self.resource_scopes}
        if scoped != set(self.capabilities):
            raise ValueError("every granted capability must have explicit resource scopes")
        if any(not scopes or any(not item or item == "*" for item in scopes)
               for _, scopes in self.resource_scopes):
            raise ValueError("resource scopes must be non-empty and must not be global wildcards")

    def permits_resource(self, capability: Capability, resource_id: str) -> bool:
        for scoped_capability, resources in self.resource_scopes:
            if scoped_capability is capability:
                return resource_id in resources
        return False


AIC_AUTONOMOUS_GRANT = AuthorityGrant(
    principal_id="aic.autonomous",
    capabilities=frozenset({
        Capability.READ_AGGREGATE_TELEMETRY,
        Capability.READ_VERIFIED_EXPERIENCE,
        Capability.APPEND_VERIFIED_EXPERIENCE,
        Capability.RUN_SANDBOX_EXPERIMENT,
        Capability.TRAIN_OFFLINE_POLICY,
        Capability.PROPOSE_CANDIDATE,
        Capability.STAGE_MODEL,
    }),
    resource_scopes=(
        (Capability.READ_AGGREGATE_TELEMETRY, ("telemetry.aggregate",)),
        (Capability.READ_VERIFIED_EXPERIENCE, ("experience.verified",)),
        (Capability.APPEND_VERIFIED_EXPERIENCE, ("experience.verified",)),
        (Capability.RUN_SANDBOX_EXPERIMENT, ("sandbox.aic-benchmarks",)),
        (Capability.TRAIN_OFFLINE_POLICY, ("policy.aic",)),
        (Capability.PROPOSE_CANDIDATE, ("policy.aic",)),
        (Capability.STAGE_MODEL, ("model.aic-staging",)),
    ),
    budget=AuthorityBudget(),
)


@dataclass(slots=True)
class _Usage:
    calls: int = 0
    cpu_ms: int = 0
    experiments: int = 0
    records: int = 0


@dataclass(frozen=True, slots=True)
class AuthorityDecision:
    allowed: bool
    reason: str


class CapabilityAuthority:
    """Default-deny, immutable grant set with host-reset resource quotas."""

    def __init__(
        self,
        grants: Iterable[AuthorityGrant] = (AIC_AUTONOMOUS_GRANT,),
        *,
        host_controller_token: object | None = None,
    ) -> None:
        grant_map: dict[str, AuthorityGrant] = {}
        for grant in grants:
            if not isinstance(grant, AuthorityGrant):
                raise TypeError("grants must contain AuthorityGrant values")
            if grant.principal_id in grant_map:
                raise ValueError("duplicate principal grant")
            grant_map[grant.principal_id] = grant
        self._grants = dict(grant_map)
        self._usage = {principal: _Usage() for principal in grant_map}
        # The host retains this object. AIC receives only the authority instance,
        # never the controller token, so a caller-supplied role string cannot reset quotas.
        self.__host_controller_token = host_controller_token

    def authorize_and_consume(
        self,
        principal_id: str,
        capability: Capability,
        resource_id: str,
        *,
        cpu_ms: int = 0,
        memory_bytes: int = 0,
        experiments: int = 0,
        records: int = 0,
    ) -> AuthorityDecision:
        values = (cpu_ms, memory_bytes, experiments, records)
        if any(type(value) is not int or value < 0 for value in values):
            return AuthorityDecision(False, "invalid_resource_request")
        grant = self._grants.get(principal_id)
        if grant is None or capability not in grant.capabilities:
            return AuthorityDecision(False, "capability_not_granted")
        if not grant.permits_resource(capability, resource_id):
            return AuthorityDecision(False, "resource_outside_grant")
        if memory_bytes > grant.budget.max_memory_bytes_per_call:
            return AuthorityDecision(False, "per_call_memory_budget_exceeded")

        usage = self._usage[principal_id]
        budget = grant.budget
        if usage.calls + 1 > budget.max_calls_per_cycle:
            return AuthorityDecision(False, "call_budget_exceeded")
        if usage.cpu_ms + cpu_ms > budget.max_cpu_ms_per_cycle:
            return AuthorityDecision(False, "cpu_budget_exceeded")
        if usage.experiments + experiments > budget.max_experiments_per_cycle:
            return AuthorityDecision(False, "experiment_budget_exceeded")
        if usage.records + records > budget.max_records_per_cycle:
            return AuthorityDecision(False, "record_budget_exceeded")

        usage.calls += 1
        usage.cpu_ms += cpu_ms
        usage.experiments += experiments
        usage.records += records
        return AuthorityDecision(True, "allowed_within_fixed_grant")

    def reset_cycle(self, *, controller_token: object) -> None:
        """Only the host-held, unforgeable-by-reference token may reset quotas."""
        if (
            self.__host_controller_token is None
            or controller_token is not self.__host_controller_token
        ):
            raise PermissionError("only the Trust Foundation host controller may reset AIC quotas")
        for usage in self._usage.values():
            usage.calls = 0
            usage.cpu_ms = 0
            usage.experiments = 0
            usage.records = 0

    def granted_capabilities(self, principal_id: str) -> frozenset[Capability]:
        grant = self._grants.get(principal_id)
        return frozenset() if grant is None else grant.capabilities

    def usage(self, principal_id: str) -> tuple[int, int, int, int]:
        usage = self._usage.get(principal_id)
        if usage is None:
            return (0, 0, 0, 0)
        return (usage.calls, usage.cpu_ms, usage.experiments, usage.records)
