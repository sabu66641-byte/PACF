"""Tiny dependency-free MLP used only by optional research controllers."""

from __future__ import annotations

import math
import random
from typing import Sequence


class MLP:
    def __init__(
        self,
        sizes: Sequence[int],
        *,
        output_activation: str = "linear",
        seed: int = 0,
    ) -> None:
        if len(sizes) < 2 or any(not isinstance(n, int) or n < 1 for n in sizes):
            raise ValueError("sizes must contain at least two positive integers")
        if output_activation not in {"linear", "tanh", "sigmoid"}:
            raise ValueError("unsupported output activation")
        self.sizes = tuple(sizes)
        self.output_activation = output_activation
        rng = random.Random(seed)
        self.weights: list[list[list[float]]] = []
        self.biases: list[list[float]] = []
        for fan_in, fan_out in zip(self.sizes[:-1], self.sizes[1:]):
            limit = math.sqrt(6.0 / (fan_in + fan_out))
            self.weights.append(
                [[rng.uniform(-limit, limit) for _ in range(fan_in)] for _ in range(fan_out)]
            )
            self.biases.append([0.0 for _ in range(fan_out)])

    @property
    def input_size(self) -> int:
        return self.sizes[0]

    @property
    def output_size(self) -> int:
        return self.sizes[-1]

    def _activate(self, value: float, layer_index: int) -> float:
        if layer_index < len(self.weights) - 1:
            return math.tanh(value)
        if self.output_activation == "tanh":
            return math.tanh(value)
        if self.output_activation == "sigmoid":
            if value >= 0:
                z = math.exp(-min(value, 700.0))
                return 1.0 / (1.0 + z)
            z = math.exp(max(value, -700.0))
            return z / (1.0 + z)
        return value

    def _derivative(self, activation: float, layer_index: int) -> float:
        if layer_index < len(self.weights) - 1 or self.output_activation == "tanh":
            return 1.0 - activation * activation
        if self.output_activation == "sigmoid":
            return activation * (1.0 - activation)
        return 1.0

    def forward_with_cache(self, values: Sequence[float]):
        if len(values) != self.input_size:
            raise ValueError(f"expected {self.input_size} inputs, got {len(values)}")
        current = [float(x) for x in values]
        if not all(math.isfinite(x) for x in current):
            raise ValueError("inputs must be finite")
        activations = [current]
        for layer_index, (weights, biases) in enumerate(zip(self.weights, self.biases)):
            next_values = []
            for row, bias in zip(weights, biases):
                z = sum(w * x for w, x in zip(row, current)) + bias
                next_values.append(self._activate(z, layer_index))
            current = next_values
            activations.append(current)
        return current[:], activations

    def predict(self, values: Sequence[float]) -> list[float]:
        return self.forward_with_cache(values)[0]

    def backward(
        self,
        activations: list[list[float]],
        grad_output: Sequence[float],
        *,
        learning_rate: float,
        update: bool = True,
        gradient_clip: float = 5.0,
    ) -> list[float]:
        """Backpropagate dL/d(output); return dL/d(input)."""
        if len(activations) != len(self.weights) + 1:
            raise ValueError("invalid forward cache")
        if len(grad_output) != self.output_size:
            raise ValueError("gradient dimension mismatch")
        if learning_rate < 0 or not math.isfinite(learning_rate):
            raise ValueError("learning_rate must be finite and non-negative")
        grad = [float(x) for x in grad_output]
        if not all(math.isfinite(x) for x in grad):
            raise ValueError("gradients must be finite")

        for layer_index in reversed(range(len(self.weights))):
            output = activations[layer_index + 1]
            previous = activations[layer_index]
            dz = [
                max(-gradient_clip, min(gradient_clip, g * self._derivative(a, layer_index)))
                for g, a in zip(grad, output)
            ]
            old_weights = self.weights[layer_index]
            grad_previous = [
                sum(old_weights[j][i] * dz[j] for j in range(len(dz)))
                for i in range(len(previous))
            ]
            if update and learning_rate > 0:
                for j, row in enumerate(old_weights):
                    for i in range(len(row)):
                        row[i] -= learning_rate * dz[j] * previous[i]
                    self.biases[layer_index][j] -= learning_rate * dz[j]
            grad = grad_previous
        return grad

    def soft_update_from(self, source: "MLP", tau: float) -> None:
        if self.sizes != source.sizes or self.output_activation != source.output_activation:
            raise ValueError("network architectures must match")
        if not 0.0 < tau <= 1.0:
            raise ValueError("tau must be in (0, 1]")
        for layer_index in range(len(self.weights)):
            for j in range(len(self.weights[layer_index])):
                for i in range(len(self.weights[layer_index][j])):
                    self.weights[layer_index][j][i] = (
                        (1.0 - tau) * self.weights[layer_index][j][i]
                        + tau * source.weights[layer_index][j][i]
                    )
                self.biases[layer_index][j] = (
                    (1.0 - tau) * self.biases[layer_index][j]
                    + tau * source.biases[layer_index][j]
                )
