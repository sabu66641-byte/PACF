"""PACF's thin integration layer; it is not a fourth Core."""
from .bus import CoreMessageHandler, CoreTransport, InProcessCoreBus
from .runtime import (
    ExecutionReceipt, HostAdapterCapabilities, HostExecutionAdapter, PACFRuntime,
)
from .baseline import BaselineHostAdapter
from .telemetry import (
    AdaptiveTelemetryEndpoint, ComputeTelemetryToAIC, FanoutTelemetrySink,
    TelemetryFanoutError,
)

__all__ = [
    "CoreMessageHandler", "CoreTransport", "InProcessCoreBus",
    "ExecutionReceipt", "HostAdapterCapabilities", "HostExecutionAdapter",
    "PACFRuntime", "BaselineHostAdapter", "AdaptiveTelemetryEndpoint",
    "ComputeTelemetryToAIC", "FanoutTelemetrySink", "TelemetryFanoutError",
]
__version__ = "0.1.0"
