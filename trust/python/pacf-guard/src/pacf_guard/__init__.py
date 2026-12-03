"""PACF defensive research components.

The package deliberately has no mandatory third-party dependencies. Optional
ML and privacy features are bounded and must remain subordinate to the
host's authorization and isolation controls.
"""

from .active_defense import ActiveDefenseDispatcher, LocalDefenseAdapter
from .anomaly import (
    AnomalySignal,
    EWMA,
    CUSUM,
    LayeredAnomalyDetector,
    LayeredAnomalyReport,
    RollingMedianMAD,
)
from .defense import (
    DefenseAction,
    DefenseContext,
    DefenseDecision,
    DefenseEngine,
    PolicyShield,
    SafeAction,
    ShieldContext,
)
from .dqn import DoubleDQNAgent
from .gan import GANMetrics, TelemetryGAN
from .onion import TorProxyPolicy
from .quantum import StateVectorSimulator, bell_pair
from .tarpit import BoundedTarpitManager, TarpitLease
from .traceback import (
    AttributionEngine,
    AttributionEvidence,
    AttributionReport,
    AuditEvent,
    HashChainLedger,
)

__all__ = [
    "ActiveDefenseDispatcher",
    "AnomalySignal",
    "AttributionEngine",
    "AttributionEvidence",
    "AttributionReport",
    "AuditEvent",
    "BoundedTarpitManager",
    "CUSUM",
    "DoubleDQNAgent",
    "DefenseAction",
    "EWMA",
    "GANMetrics",
    "LayeredAnomalyDetector",
    "LayeredAnomalyReport",
    "LocalDefenseAdapter",
    "DefenseContext",
    "DefenseDecision",
    "DefenseEngine",
    "HashChainLedger",
    "PolicyShield",
    "RollingMedianMAD",
    "SafeAction",
    "ShieldContext",
    "StateVectorSimulator",
    "TarpitLease",
    "TelemetryGAN",
    "TorProxyPolicy",
    "bell_pair",
]

__version__ = "0.1.0"
