"""Small classical state-vector simulator for qubit/circuit experiments.

This is a classical numerical simulation of quantum state vectors. It does
not create physical qubits, quantum entanglement in hardware, quantum speedup,
or quantum-resistant security.
"""

from __future__ import annotations

import math
import random
from typing import Mapping


class StateVectorSimulator:
    def __init__(self, qubit_count: int, *, max_qubits: int = 8) -> None:
        if not 1 <= qubit_count <= max_qubits <= 12:
            raise ValueError("qubit_count must be within 1..max_qubits; max_qubits <= 12")
        self.qubit_count = qubit_count
        self._state = [0j] * (1 << qubit_count)
        self._state[0] = 1.0 + 0.0j

    @property
    def statevector(self) -> tuple[complex, ...]:
        return tuple(self._state)

    def reset(self) -> None:
        self._state = [0j] * len(self._state)
        self._state[0] = 1.0 + 0.0j

    def _check_qubit(self, qubit: int) -> None:
        if not isinstance(qubit, int) or not 0 <= qubit < self.qubit_count:
            raise ValueError("qubit index out of range")

    def x(self, target: int) -> None:
        self._check_qubit(target)
        mask = 1 << target
        for index in range(len(self._state)):
            if not index & mask:
                partner = index | mask
                self._state[index], self._state[partner] = self._state[partner], self._state[index]

    def hadamard(self, target: int) -> None:
        self._check_qubit(target)
        mask = 1 << target
        scale = 1.0 / math.sqrt(2.0)
        for index in range(len(self._state)):
            if not index & mask:
                partner = index | mask
                a0, a1 = self._state[index], self._state[partner]
                self._state[index] = (a0 + a1) * scale
                self._state[partner] = (a0 - a1) * scale

    def cnot(self, control: int, target: int) -> None:
        self._check_qubit(control)
        self._check_qubit(target)
        if control == target:
            raise ValueError("control and target must be different qubits")
        control_mask = 1 << control
        target_mask = 1 << target
        for index in range(len(self._state)):
            if index & control_mask and not index & target_mask:
                partner = index | target_mask
                self._state[index], self._state[partner] = self._state[partner], self._state[index]

    def probabilities(self) -> tuple[float, ...]:
        values = tuple(float(abs(amplitude) ** 2) for amplitude in self._state)
        total = sum(values)
        if not math.isfinite(total) or abs(total - 1.0) > 1e-9:
            raise ArithmeticError("statevector normalization invariant failed")
        return values

    def measure(self, shots: int = 1024, *, seed: int = 0) -> Mapping[str, int]:
        if not 1 <= shots <= 1_000_000:
            raise ValueError("shots must be in [1, 1_000_000]")
        probabilities = self.probabilities()
        rng = random.Random(seed)
        outcomes = rng.choices(range(len(probabilities)), weights=probabilities, k=shots)
        counts: dict[str, int] = {}
        for outcome in outcomes:
            bitstring = format(outcome, f"0{self.qubit_count}b")
            counts[bitstring] = counts.get(bitstring, 0) + 1
        return counts

    def two_qubit_concurrence(self) -> float:
        """Return pure-state concurrence for exactly two qubits (0..1)."""
        if self.qubit_count != 2:
            raise ValueError("concurrence helper is defined only for two qubits")
        a00, a01, a10, a11 = self._state
        value = 2.0 * abs(a00 * a11 - a01 * a10)
        return min(1.0, max(0.0, float(value)))


def bell_pair(*, seed: int = 0) -> tuple[StateVectorSimulator, Mapping[str, int]]:
    """Prepare |Phi+> = (|00> + |11>)/sqrt(2) and return sample counts."""
    circuit = StateVectorSimulator(2)
    circuit.hadamard(0)
    circuit.cnot(0, 1)
    return circuit, circuit.measure(1024, seed=seed)
