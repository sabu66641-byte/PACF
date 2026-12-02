"""Compact deterministic/statistical anomaly detectors.

These detectors produce bounded evidence scores, not proof of compromise.
Hard authorization and integrity decisions must remain deterministic and
separate from these statistical outputs.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import math
import statistics


@dataclass(frozen=True, slots=True)
class AnomalySignal:
    metric: str
    value: float
    baseline: float
    score: float
    anomalous: bool
    detector: str


class EWMA:
    def __init__(self, *, alpha: float = 0.2, threshold: float = 3.0) -> None:
        if not 0.0 < alpha <= 1.0 or threshold <= 0 or not math.isfinite(threshold):
            raise ValueError("invalid EWMA parameters")
        self.alpha = alpha
        self.threshold = threshold
        self.mean: float | None = None
        self.variance = 0.0
        self.count = 0

    def update(self, value: float, *, metric: str = "value") -> AnomalySignal:
        x = float(value)
        if not math.isfinite(x):
            raise ValueError("value must be finite")
        if self.mean is None:
            self.mean = x
            self.count = 1
            return AnomalySignal(metric, x, x, 0.0, False, "ewma")
        previous = self.mean
        deviation = x - previous
        self.variance = (1.0 - self.alpha) * (
            self.variance + self.alpha * deviation * deviation
        )
        self.mean = self.alpha * x + (1.0 - self.alpha) * previous
        self.count += 1
        scale = math.sqrt(max(self.variance, 1e-12))
        score = abs(x - previous) / scale
        return AnomalySignal(metric, x, previous, score, score >= self.threshold, "ewma")


class CUSUM:
    """Two-sided cumulative-sum detector with explicit reference mean."""

    def __init__(
        self,
        *,
        target_mean: float,
        allowance: float = 0.5,
        threshold: float = 5.0,
    ) -> None:
        if not all(math.isfinite(x) for x in (target_mean, allowance, threshold)):
            raise ValueError("CUSUM parameters must be finite")
        if allowance < 0 or threshold <= 0:
            raise ValueError("allowance must be >= 0 and threshold > 0")
        self.target_mean = target_mean
        self.allowance = allowance
        self.threshold = threshold
        self.positive_sum = 0.0
        self.negative_sum = 0.0

    def update(self, value: float, *, metric: str = "value") -> AnomalySignal:
        x = float(value)
        if not math.isfinite(x):
            raise ValueError("value must be finite")
        delta = x - self.target_mean
        self.positive_sum = max(0.0, self.positive_sum + delta - self.allowance)
        self.negative_sum = max(0.0, self.negative_sum - delta - self.allowance)
        score = max(self.positive_sum, self.negative_sum)
        return AnomalySignal(
            metric=metric,
            value=x,
            baseline=self.target_mean,
            score=score,
            anomalous=score >= self.threshold,
            detector="cusum",
        )

    def reset(self) -> None:
        self.positive_sum = 0.0
        self.negative_sum = 0.0


class RollingMedianMAD:
    """Robust rolling outlier score using median absolute deviation."""

    def __init__(self, *, window: int = 64, threshold: float = 3.5) -> None:
        if window < 5 or window > 4096 or threshold <= 0 or not math.isfinite(threshold):
            raise ValueError("invalid rolling detector parameters")
        self.values: deque[float] = deque(maxlen=window)
        self.threshold = threshold

    def update(self, value: float, *, metric: str = "value") -> AnomalySignal:
        x = float(value)
        if not math.isfinite(x):
            raise ValueError("value must be finite")
        if len(self.values) < 4:
            self.values.append(x)
            return AnomalySignal(metric, x, x, 0.0, False, "rolling_median_mad")
        baseline = statistics.median(self.values)
        deviations = [abs(item - baseline) for item in self.values]
        mad = statistics.median(deviations)
        scale = max(1.4826 * mad, 1e-9)
        score = 0.6745 * abs(x - baseline) / scale
        self.values.append(x)
        return AnomalySignal(
            metric=metric,
            value=x,
            baseline=baseline,
            score=score,
            anomalous=score >= self.threshold,
            detector="rolling_median_mad",
        )


@dataclass(frozen=True, slots=True)
class LayeredAnomalyReport:
    score: float
    anomalous: bool
    signals: tuple[AnomalySignal, ...]


class LayeredAnomalyDetector:
    """Combine independent statistical signals; never replace hard checks."""

    def __init__(self, *, threshold: float = 0.7, max_metrics: int = 64) -> None:
        if not 0.0 < threshold <= 1.0:
            raise ValueError("threshold must be in (0, 1]")
        if not 1 <= max_metrics <= 1024:
            raise ValueError("max_metrics must be within 1..1024")
        self.threshold = threshold
        self.max_metrics = max_metrics
        self._ewma: dict[str, EWMA] = {}
        self._cusum: dict[str, CUSUM] = {}
        self._mad: dict[str, RollingMedianMAD] = {}

    def observe(
        self,
        metric: str,
        value: float,
        *,
        target_mean: float | None = None,
    ) -> LayeredAnomalyReport:
        if not metric or len(metric) > 80:
            raise ValueError("metric name must be non-empty and bounded")
        if metric not in self._ewma:
            if len(self._ewma) >= self.max_metrics:
                raise OverflowError("metric capacity reached")
            self._ewma[metric] = EWMA()
            self._mad[metric] = RollingMedianMAD()
        if target_mean is not None and metric not in self._cusum:
            self._cusum[metric] = CUSUM(target_mean=target_mean)
        signals = [
            self._ewma[metric].update(value, metric=metric),
            self._mad[metric].update(value, metric=metric),
        ]
        if metric in self._cusum:
            signals.append(self._cusum[metric].update(value, metric=metric))
        active = [signal for signal in signals if signal.anomalous]
        score = min(1.0, len(active) / max(1, len(signals)))
        return LayeredAnomalyReport(
            score=score,
            anomalous=score >= self.threshold,
            signals=tuple(signals),
        )
