"""Conservative Computation Necessity Field (CNF) reference implementation."""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import hashlib
import json
import math
import re

from .contracts import ComputationContract, InputVersion


_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")


def sha256_output_digest(payload: bytes) -> str:
    """Return the SHA-256 digest of the exact serialized output bytes."""
    if not isinstance(payload, bytes):
        raise TypeError("payload must be bytes; serialize outputs canonically before hashing")
    return hashlib.sha256(payload).hexdigest()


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
    output_digest: str | None = None

    def __post_init__(self) -> None:
        for name in ("result_id", "task_id", "semantic_version", "contract_fingerprint"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value or len(value) > 160:
                raise ValueError(f"{name} must be a bounded non-empty string")
            if any(ord(char) < 0x20 or ord(char) == 0x7F for char in value):
                raise ValueError(f"{name} cannot contain control characters")
        if type(self.produced_at) not in (int, float) or not math.isfinite(self.produced_at):
            raise ValueError("produced_at must be finite")
        if self.valid_until is not None and (
            type(self.valid_until) not in (int, float) or not math.isfinite(self.valid_until)
        ):
            raise ValueError("valid_until must be finite or None")
        if self.valid_until is not None and self.valid_until < self.produced_at:
            raise ValueError("valid_until cannot precede produced_at")
        if not isinstance(self.inputs, tuple) or any(not isinstance(x, InputVersion) for x in self.inputs):
            raise TypeError("result inputs must be a tuple of InputVersion values")
        if tuple(sorted(self.inputs)) != self.inputs:
            raise ValueError("result inputs must be sorted")
        if len({item.input_id for item in self.inputs}) != len(self.inputs):
            raise ValueError("result inputs cannot contain duplicate identities")
        if self.output_digest is not None and not _DIGEST_RE.fullmatch(self.output_digest):
            raise ValueError("output_digest must be a lowercase SHA-256 hex digest")


@dataclass(frozen=True, slots=True)
class ComputationEliminationProof:
    """Local consistency record, not an authenticated signature or formal theorem."""
    result_id: str
    task_id: str
    semantic_version: str
    contract_fingerprint: str
    inputs: tuple[InputVersion, ...]
    valid_until: float | None
    output_digest: str
    checker_version: str
    proof_digest: str


@dataclass(frozen=True, slots=True)
class CNFOutcome:
    decision: CNFDecision
    reason: str
    result: ResultRecord | None = None
    proof: ComputationEliminationProof | None = None


class ProofChecker:
    VERSION = "pacf-cnf-checker/0.2"

    def issue(
        self,
        contract: ComputationContract,
        result: ResultRecord,
        *,
        now: float,
    ) -> ComputationEliminationProof | None:
        if not isinstance(contract, ComputationContract) or not isinstance(result, ResultRecord):
            raise TypeError("contract and result must be validated reference records")
        if type(now) not in (int, float) or not math.isfinite(now):
            raise ValueError("now must be finite")
        if result.output_digest is None:
            return None
        if not self._matches(contract, result) or result.produced_at > now:
            return None
        if result.valid_until is not None and contract.valid_until is not None and result.valid_until > contract.valid_until:
            return None
        if contract.valid_until is not None and now > contract.valid_until:
            return None
        if result.valid_until is not None and now > result.valid_until:
            return None
        body = self._body(
            result.result_id, contract.task_id, contract.semantic_version,
            contract.fingerprint, contract.inputs, result.valid_until,
            result.output_digest, self.VERSION,
        )
        return ComputationEliminationProof(
            result.result_id, contract.task_id, contract.semantic_version,
            contract.fingerprint, contract.inputs, result.valid_until,
            result.output_digest, self.VERSION, hashlib.sha256(body).hexdigest(),
        )

    def verify(
        self,
        contract: ComputationContract,
        result: ResultRecord,
        proof: ComputationEliminationProof,
        *,
        now: float,
    ) -> bool:
        if not isinstance(contract, ComputationContract):
            return False
        if not isinstance(result, ResultRecord) or not isinstance(proof, ComputationEliminationProof):
            return False
        if type(now) not in (int, float) or not math.isfinite(now):
            return False
        if result.output_digest is None or not _DIGEST_RE.fullmatch(result.output_digest):
            return False
        if result.produced_at > now or not self._matches(contract, result):
            return False
        if result.valid_until is not None and contract.valid_until is not None and result.valid_until > contract.valid_until:
            return False
        if proof.checker_version != self.VERSION or proof.result_id != result.result_id:
            return False
        if proof.task_id != contract.task_id or proof.semantic_version != contract.semantic_version:
            return False
        if proof.contract_fingerprint != contract.fingerprint or proof.inputs != contract.inputs:
            return False
        if proof.valid_until != result.valid_until or proof.output_digest != result.output_digest:
            return False
        if not _DIGEST_RE.fullmatch(proof.proof_digest):
            return False
        if contract.valid_until is not None and now > contract.valid_until:
            return False
        if result.valid_until is not None and now > result.valid_until:
            return False
        expected = hashlib.sha256(self._body(
            proof.result_id, proof.task_id, proof.semantic_version,
            proof.contract_fingerprint, proof.inputs, proof.valid_until,
            proof.output_digest, proof.checker_version,
        )).hexdigest()
        return expected == proof.proof_digest

    @staticmethod
    def _matches(contract: ComputationContract, result: ResultRecord) -> bool:
        return (
            result.task_id == contract.task_id
            and result.semantic_version == contract.semantic_version
            and result.contract_fingerprint == contract.fingerprint
            and result.inputs == contract.inputs
        )

    @staticmethod
    def _body(
        result_id: str,
        task_id: str,
        semantic_version: str,
        fingerprint: str,
        inputs: tuple[InputVersion, ...],
        valid_until: float | None,
        output_digest: str,
        checker: str,
    ) -> bytes:
        data = {
            "result_id": result_id,
            "task_id": task_id,
            "semantic_version": semantic_version,
            "contract_fingerprint": fingerprint,
            "inputs": [(item.input_id, item.version) for item in inputs],
            "valid_until": valid_until,
            "output_digest": output_digest,
            "checker_version": checker,
        }
        return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


class ComputationalNecessityField:
    def __init__(self, checker: ProofChecker | None = None) -> None:
        self.checker = checker or ProofChecker()

    def decide(
        self,
        contract: ComputationContract,
        *,
        current_inputs: tuple[InputVersion, ...] | None,
        prior_result: ResultRecord | None = None,
        proof: ComputationEliminationProof | None = None,
        now: float,
    ) -> CNFOutcome:
        if not isinstance(contract, ComputationContract):
            raise TypeError("contract must be a ComputationContract")
        if type(now) not in (int, float) or not math.isfinite(now):
            raise ValueError("now must be finite")
        if current_inputs is None:
            return CNFOutcome(CNFDecision.EXECUTE_EXACT, "dependency_state_unknown")
        if not isinstance(current_inputs, tuple) or any(not isinstance(x, InputVersion) for x in current_inputs):
            return CNFOutcome(CNFDecision.EXECUTE_EXACT, "dependency_state_malformed")
        if tuple(sorted(current_inputs)) != contract.inputs:
            return CNFOutcome(CNFDecision.EXECUTE_EXACT, "input_versions_changed_or_incomplete")
        if prior_result is None or proof is None:
            return CNFOutcome(CNFDecision.EXECUTE_EXACT, "no_proven_reusable_result")
        if not self.checker.verify(contract, prior_result, proof, now=now):
            return CNFOutcome(CNFDecision.EXECUTE_EXACT, "reuse_proof_invalid_or_expired")
        return CNFOutcome(
            CNFDecision.REUSE_VALID_RESULT,
            "contract_inputs_output_digest_and_result_proof_verified",
            prior_result,
            proof,
        )
