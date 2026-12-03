"""Small dependency-free correctness and performance comparison harness."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import math
import platform
import statistics
import sys
import time
import tracemalloc
from typing import Callable, Generic, TypeVar

T = TypeVar("T")


class BenchmarkCorrectnessError(AssertionError):
    """Raised when repeated or candidate outputs differ from the reference bytes."""


@dataclass(frozen=True, slots=True)
class BenchmarkStats:
    iterations: int
    cold_start_ms: float
    median_ms: float
    p95_ms: float
    minimum_ms: float
    maximum_ms: float
    median_process_cpu_ms: float
    peak_python_bytes: int | None
    output_digest: str


@dataclass(frozen=True, slots=True)
class BenchmarkComparison:
    reference: BenchmarkStats
    candidate: BenchmarkStats
    speedup_ratio: float
    python_version: str
    platform_id: str


def _percentile(values: list[float], quantile: float) -> float:
    ordered = sorted(values)
    index = max(0, math.ceil(quantile * len(ordered)) - 1)
    return ordered[index]


class BenchmarkHarness:
    """Measure two implementations on the same supplied workload.

    It verifies serialized output equality during warm-up and every measured run.
    Python allocation data is optional and is not a substitute for process/GPU RAM.
    """

    def __init__(self, *, track_python_memory: bool = False) -> None:
        if type(track_python_memory) is not bool:
            raise TypeError("track_python_memory must be bool")
        self.track_python_memory = track_python_memory

    def _measure(
        self,
        operation: Callable[[], T],
        serializer: Callable[[T], bytes],
        *,
        warmup_iterations: int,
        iterations: int,
        expected_digest: str | None = None,
    ) -> BenchmarkStats:
        if not callable(operation) or not callable(serializer):
            raise TypeError("operation and serializer must be callable")
        first_started = time.perf_counter_ns()
        first_value = operation()
        first_ms = (time.perf_counter_ns() - first_started) / 1_000_000
        first_bytes = serializer(first_value)
        if not isinstance(first_bytes, bytes):
            raise TypeError("serializer must return bytes")
        digest = hashlib.sha256(first_bytes).hexdigest()
        if expected_digest is not None and digest != expected_digest:
            raise BenchmarkCorrectnessError("serialized output differs from the reference implementation")

        tracing_owned = self.track_python_memory and not tracemalloc.is_tracing()
        if tracing_owned:
            tracemalloc.start()
        peak_python_bytes: int | None = None
        try:
            for _ in range(warmup_iterations):
                output = serializer(operation())
                if not isinstance(output, bytes) or hashlib.sha256(output).hexdigest() != digest:
                    raise BenchmarkCorrectnessError("operation output changed during warm-up")

            elapsed_samples: list[float] = []
            cpu_samples: list[float] = []
            measured_peak = 0
            memory_available = self.track_python_memory and tracing_owned
            for _ in range(iterations):
                if memory_available:
                    tracemalloc.reset_peak()
                    before_current, _ = tracemalloc.get_traced_memory()
                wall_started = time.perf_counter_ns()
                cpu_started = time.process_time_ns()
                value = operation()
                cpu_ms = (time.process_time_ns() - cpu_started) / 1_000_000
                elapsed_ms = (time.perf_counter_ns() - wall_started) / 1_000_000
                output = serializer(value)
                if not isinstance(output, bytes) or hashlib.sha256(output).hexdigest() != digest:
                    raise BenchmarkCorrectnessError("operation output changed during measurement")
                elapsed_samples.append(elapsed_ms)
                cpu_samples.append(cpu_ms)
                if memory_available:
                    _, peak = tracemalloc.get_traced_memory()
                    measured_peak = max(measured_peak, max(0, peak - before_current))
            if memory_available:
                peak_python_bytes = measured_peak
        finally:
            if tracing_owned and tracemalloc.is_tracing():
                tracemalloc.stop()

        return BenchmarkStats(
            iterations=iterations,
            cold_start_ms=first_ms,
            median_ms=statistics.median(elapsed_samples),
            p95_ms=_percentile(elapsed_samples, 0.95),
            minimum_ms=min(elapsed_samples),
            maximum_ms=max(elapsed_samples),
            median_process_cpu_ms=statistics.median(cpu_samples),
            peak_python_bytes=peak_python_bytes,
            output_digest=digest,
        )

    def compare(
        self,
        reference: Callable[[], T],
        candidate: Callable[[], T],
        *,
        serializer: Callable[[T], bytes],
        warmup_iterations: int = 3,
        iterations: int = 30,
    ) -> BenchmarkComparison:
        for name, value, maximum in (
            ("warmup_iterations", warmup_iterations, 10_000),
            ("iterations", iterations, 10_000),
        ):
            if type(value) is not int or not 0 <= value <= maximum:
                raise ValueError(f"{name} must be an integer from 0 to {maximum}")
        if iterations < 1:
            raise ValueError("iterations must be at least 1")

        reference_stats = self._measure(
            reference, serializer, warmup_iterations=warmup_iterations,
            iterations=iterations,
        )
        candidate_stats = self._measure(
            candidate, serializer, warmup_iterations=warmup_iterations,
            iterations=iterations, expected_digest=reference_stats.output_digest,
        )
        speedup = (
            reference_stats.median_ms / candidate_stats.median_ms
            if candidate_stats.median_ms > 0 else float("inf")
        )
        return BenchmarkComparison(
            reference=reference_stats,
            candidate=candidate_stats,
            speedup_ratio=speedup,
            python_version=platform.python_version(),
            platform_id=sys.platform,
        )

    def measure_idle_floor(self, *, iterations: int = 1000) -> BenchmarkStats:
        """Measure an empty-call floor; this is not the host process's idle footprint."""
        if type(iterations) is not int or not 1 <= iterations <= 100_000:
            raise ValueError("iterations must be between 1 and 100,000")
        return self._measure(
            lambda: None, lambda _: b"", warmup_iterations=0, iterations=iterations
        )


__all__ = [
    "BenchmarkCorrectnessError", "BenchmarkStats", "BenchmarkComparison", "BenchmarkHarness",
]
