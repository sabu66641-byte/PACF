"""A small GAN for synthetic, normalized operational telemetry only.

It generates numeric test features, never executable code, network packets,
exploit payloads, credentials, or instructions. Train it offline using
aggregated, non-sensitive telemetry. GAN samples are not trusted baselines and
must never be used as ground truth for anomaly labels.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import random
from typing import Iterable, Sequence

from ._mlp import MLP


@dataclass(frozen=True, slots=True)
class GANMetrics:
    epochs: int
    discriminator_loss: float
    generator_loss: float
    samples_seen: int


class TelemetryGAN:
    def __init__(
        self,
        *,
        feature_count: int = 6,
        latent_size: int = 5,
        hidden_size: int = 16,
        seed: int = 0,
    ) -> None:
        if not 2 <= feature_count <= 64 or not 2 <= latent_size <= 32 or not 4 <= hidden_size <= 128:
            raise ValueError("GAN dimensions exceed bounded research configuration")
        self.feature_count = feature_count
        self.latent_size = latent_size
        self.rng = random.Random(seed)
        self.generator = MLP(
            [latent_size, hidden_size, hidden_size, feature_count],
            output_activation="tanh",
            seed=seed,
        )
        self.discriminator = MLP(
            [feature_count, hidden_size, hidden_size, 1],
            output_activation="sigmoid",
            seed=seed + 1,
        )
        self.trained_epochs = 0

    @staticmethod
    def _validate_sample(sample: Sequence[float], dimension: int) -> tuple[float, ...]:
        values = tuple(float(x) for x in sample)
        if len(values) != dimension:
            raise ValueError("telemetry sample dimension mismatch")
        if not all(math.isfinite(x) and -1.0 <= x <= 1.0 for x in values):
            raise ValueError("telemetry features must be finite and normalized to [-1, 1]")
        return values

    def _noise(self) -> tuple[float, ...]:
        return tuple(self.rng.uniform(-1.0, 1.0) for _ in range(self.latent_size))

    @staticmethod
    def _bce_gradient(probability: float, target: float) -> float:
        p = min(1.0 - 1e-6, max(1e-6, probability))
        return (p - target) / (p * (1.0 - p))

    def fit(
        self,
        samples: Iterable[Sequence[float]],
        *,
        epochs: int = 100,
        steps_per_epoch: int | None = None,
        learning_rate: float = 0.001,
        seed: int | None = None,
    ) -> GANMetrics:
        data = []
        for row in samples:
            if len(data) >= 4096:
                raise ValueError("training dataset exceeds the 4096-sample memory bound")
            data.append(self._validate_sample(row, self.feature_count))
        if len(data) < 8:
            raise ValueError("at least 8 synthetic/aggregated telemetry samples are required")
        if not 1 <= epochs <= 5000:
            raise ValueError("epochs must be in [1, 5000]")
        if not 0.00001 <= learning_rate <= 0.02:
            raise ValueError("learning_rate outside safe training bounds")
        steps = steps_per_epoch if steps_per_epoch is not None else max(8, len(data))
        if not 1 <= steps <= 4096:
            raise ValueError("steps_per_epoch must be in [1, 4096]")
        if epochs * steps > 50_000:
            raise ValueError("total GAN training steps exceed the configured 50000-step budget")
        if seed is not None:
            self.rng.seed(seed)

        d_loss_total = 0.0
        g_loss_total = 0.0
        updates = 0
        for _ in range(epochs):
            for _ in range(steps):
                real = data[self.rng.randrange(len(data))]
                noise = self._noise()

                real_probability, real_cache = self.discriminator.forward_with_cache(real)
                pr = real_probability[0]
                d_loss_total += -0.9 * math.log(max(pr, 1e-6)) - 0.1 * math.log(max(1.0 - pr, 1e-6))
                self.discriminator.backward(
                    real_cache,
                    [self._bce_gradient(pr, 0.9)],
                    learning_rate=learning_rate,
                )

                fake = self.generator.predict(noise)
                fake_probability, fake_cache = self.discriminator.forward_with_cache(fake)
                pf = fake_probability[0]
                d_loss_total += -math.log(max(1.0 - pf, 1e-6))
                self.discriminator.backward(
                    fake_cache,
                    [self._bce_gradient(pf, 0.0)],
                    learning_rate=learning_rate,
                )

                # Non-saturating generator objective; discriminator is frozen.
                noise = self._noise()
                generated, generator_cache = self.generator.forward_with_cache(noise)
                p_generated, discriminator_cache = self.discriminator.forward_with_cache(generated)
                pg = p_generated[0]
                g_loss_total += -math.log(max(pg, 1e-6))
                grad_fake = self.discriminator.backward(
                    discriminator_cache,
                    [self._bce_gradient(pg, 1.0)],
                    learning_rate=0.0,
                    update=False,
                )
                self.generator.backward(generator_cache, grad_fake, learning_rate=learning_rate)
                updates += 1

        self.trained_epochs += epochs
        return GANMetrics(
            epochs=epochs,
            discriminator_loss=d_loss_total / (2 * updates),
            generator_loss=g_loss_total / updates,
            samples_seen=updates,
        )

    def generate(self, count: int, *, seed: int | None = None) -> tuple[tuple[float, ...], ...]:
        if not 1 <= count <= 10000:
            raise ValueError("count must be in [1, 10000]")
        rng = random.Random(seed) if seed is not None else self.rng
        outputs = []
        for _ in range(count):
            noise = tuple(rng.uniform(-1.0, 1.0) for _ in range(self.latent_size))
            sample = self.generator.predict(noise)
            outputs.append(tuple(max(-1.0, min(1.0, x)) for x in sample))
        return tuple(outputs)
