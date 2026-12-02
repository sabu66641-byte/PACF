"""Conservative Computation Necessity Field (CNF) reference implementation."""
from __future__ import annotations
from dataclasses import dataclass
from enum import StrEnum
import hashlib
import json
import math
from .contracts import ComputationContract, InputVersion

class CNFDecision(StrEnum):
    EXECUTE_EXACT = "execute_exact"
    REUSE_VALID_RESULT = "reuse_valid_result"
    REJECT_OR_FALLBACK = "reject_or_fallback"

@dataclass(frozen=True, slots=True)
class ResultRecord:
    result_id: str
    task_id: str
    semantic_version: str
    contract_fingerprint: str
    inputs: tuple[InputVersion, ...]
    produced_at: float
    valid_until: float | None = None
    def __post_init__(self) -> None:
        for name in ("result_id", "task_id", "semantic_version", "contract_fingerprint"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value or len(value) > 160:
                raise ValueError(f"{name} must be a bounded non-empty string")
        if type(self.produced_at) not in (int, float) or not math.isfinite(self.produced_at):
            raise ValueError("produced_at must be finite")
        if self.valid_until is not None and (type(self.valid_until) not in (int, float) or not math.isfinite(self.valid_until)):
            raise ValueError("valid_until must be finite or None")
        if self.valid_until is not None and self.valid_until < self.produced_at:
            raise ValueError("valid_until cannot precede produced_at")
        if not isinstance(self.inputs, tuple) or any(not isinstance(x, InputVersion) for x in self.inputs):
            raise TypeError("result inputs must be a tuple of InputVersion values")
        if tuple(sorted(self.inputs)) != self.inputs:
            raise ValueError("result inputs must be sorted")

@dataclass(frozen=True, slots=True)
class ComputationEliminationProof:
    """Metadata record, not a cryptographic signature or formal theorem."""
    result_id: str
    task_id: str
    semantic_version: str
    contract_fingerprint: str
    inputs: tuple[InputVersion, ...]
    valid_until: float | None
    checker_version: str
    proof_digest: str

@dataclass(frozen=True, slots=True)
class CNFOutcome:
    decision: CNFDecision
    reason: str
    result: ResultRecord | None = None
    proof: ComputationEliminationProof | None = None

class ProofChecker:
    VERSION = "pacf-cnf-checker/0.1"
    def issue(self, contract: ComputationContract, result: ResultRecord, *, now: float) -> ComputationEliminationProof | None:
        if type(now) not in (int, float) or not math.isfinite(now):
            raise ValueError("now must be finite")
        if not self._matches(contract, result) or result.produced_at > now:
            return None
        if result.valid_until is not None and contract.valid_until is not None and result.valid_until > contract.valid_until:
            return None
        if contract.valid_until is not None and now > contract.valid_until:
            return None
        if result.valid_until is not None and now > result.valid_until:
            return None
        body = self._body(result.result_id, contract.task_id, contract.semantic_version,
                          contract.fingerprint, contract.inputs, result.valid_until, self.VERSION)
        return ComputationEliminationProof(result.result_id, contract.task_id, contract.semantic_version,
            contract.fingerprint, contract.inputs, result.valid_until, self.VERSION, hashlib.sha256(body).hexdigest())

    def verify(self, contract: ComputationContract, result: ResultRecord,
               proof: ComputationEliminationProof, *, now: float) -> bool:
        if type(now) not in (int, float) or not math.isfinite(now) or result.produced_at > now or not self._matches(contract, result):
            return False
        if result.valid_until is not None and contract.valid_until is not None and result.valid_until > contract.valid_until:
            return False
        if proof.checker_version != self.VERSION or proof.result_id != result.result_id:
            return False
        if proof.task_id != contract.task_id or proof.semantic_version != contract.semantic_version:
            return False
        if proof.contract_fingerprint != contract.fingerprint or proof.inputs != contract.inputs:
            return False
        if proof.valid_until != result.valid_until:
            return False
        if contract.valid_until is not None and now > contract.valid_until:
            return False
        if result.valid_until is not None and now > result.valid_until:
            return False
        expected = hashlib.sha256(self._body(proof.result_id, proof.task_id, proof.semantic_version,
            proof.contract_fingerprint, proof.inputs, proof.valid_until, proof.checker_version)).hexdigest()
        return expected == proof.proof_digest

    @staticmethod
    def _matches(contract: ComputationContract, result: ResultRecord) -> bool:
        return (result.task_id == contract.task_id and result.semantic_version == contract.semantic_version
                and result.contract_fingerprint == contract.fingerprint and result.inputs == contract.inputs)

    @staticmethod
    def _body(result_id: str, task_id: str, semantic_version: str, fingerprint: str,
              inputs: tuple[InputVersion, ...], valid_until: float | None, checker: str) -> bytes:
        data = {"result_id": result_id, "task_id": task_id, "semantic_version": semantic_version,
                "contract_fingerprint": fingerprint, "inputs": [(x.input_id, x.version) for x in inputs],
                "valid_until": valid_until, "checker_version": checker}
        return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()

class ComputationalNecessityField:
    def __init__(self, checker: ProofChecker | None = None) -> None:
        self.checker = checker or ProofChecker()
    def decide(self, contract: ComputationContract, *, current_inputs: tuple[InputVersion, ...] | None,
               prior_result: ResultRecord | None = None, proof: ComputationEliminationProof | None = None,
               now: float) -> CNFOutcome:
        if type(now) not in (int, float) or not math.isfinite(now):
            raise ValueError("now must be finite")
        if current_inputs is None:
            return CNFOutcome(CNFDecision.EXECUTE_EXACT, "dependency_state_unknown")
        if tuple(sorted(current_inputs)) != contract.inputs:
            return CNFOutcome(CNFDecision.EXECUTE_EXACT, "input_versions_changed_or_incomplete")
        if prior_result is None or proof is None:
            return CNFOutcome(CNFDecision.EXECUTE_EXACT, "no_proven_reusable_result")
        if not self.checker.verify(contract, prior_result, proof, now=now):
            return CNFOutcome(CNFDecision.EXECUTE_EXACT, "reuse_proof_invalid_or_expired")
        return CNFOutcome(CNFDecision.REUSE_VALID_RESULT, "contract_inputs_and_result_proof_verified", prior_result, proof)
