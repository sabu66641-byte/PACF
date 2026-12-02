"""PACF Security Core reference boundary primitives.

These primitives require a separately trusted host identity provider; they do
not create OS authentication, isolation, or device permissions.
"""
from .admission import (
    AdmittedRequest, AdmissionController, CapabilityGrant, HostCallerContext,
    HostIdentityProvider, RequestEnvelope,
)
__all__ = [
    "AdmittedRequest", "AdmissionController", "CapabilityGrant",
    "HostCallerContext", "HostIdentityProvider", "RequestEnvelope",
]
__version__ = "0.1.0"
