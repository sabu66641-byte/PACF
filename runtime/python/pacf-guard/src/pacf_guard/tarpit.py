"""Resource-bounded local decoy-session leases.

This is an in-memory manager for an isolated test/decoy adapter. It does not
accept sockets, hold remote connections, delay third-party clients, or send
traffic to any remote system.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
import math
import secrets
import threading
import time


@dataclass(frozen=True, slots=True)
class TarpitLease:
    lease_id: str
    subject_tag: str
    expires_at: float


class BoundedTarpitManager:
    def __init__(
        self,
        *,
        pseudonym_key: bytes,
        max_active_leases: int = 64,
        max_lease_seconds: float = 8.0,
        per_subject_limit: int = 1,
    ) -> None:
        if len(pseudonym_key) < 32:
            raise ValueError("pseudonym_key must contain at least 32 random bytes")
        if not 1 <= max_active_leases <= 10_000 or not 1 <= per_subject_limit <= 100:
            raise ValueError("lease limits exceed bounded configuration")
        if not 0.1 <= max_lease_seconds <= 30.0:
            raise ValueError("max_lease_seconds must be in [0.1, 30]")
        self._key = bytes(pseudonym_key)
        self._max_active = max_active_leases
        self._max_seconds = max_lease_seconds
        self._per_subject = per_subject_limit
        self._leases: dict[str, TarpitLease] = {}
        self._lock = threading.RLock()

    def _tag(self, subject_token: str) -> str:
        if not subject_token or len(subject_token) > 256:
            raise ValueError("subject_token must be non-empty and bounded")
        return hmac.new(self._key, subject_token.encode("utf-8"), hashlib.sha256).hexdigest()[:24]

    def _expire(self, now: float) -> None:
        expired = [lease_id for lease_id, lease in self._leases.items() if lease.expires_at <= now]
        for lease_id in expired:
            self._leases.pop(lease_id, None)

    def acquire(
        self,
        subject_token: str,
        *,
        trusted_suspicion_signal: bool,
        requested_seconds: float = 2.0,
        now: float | None = None,
    ) -> TarpitLease | None:
        """Allocate a bounded decoy lease only for an upstream-approved signal."""
        if type(trusted_suspicion_signal) is not bool:
            raise TypeError("trusted_suspicion_signal must be bool")
        if not trusted_suspicion_signal:
            return None
        if not 0.1 <= requested_seconds <= self._max_seconds:
            raise ValueError("requested_seconds is outside the configured bound")
        current = time.monotonic() if now is None else now
        if not isinstance(current, (int, float)) or not math.isfinite(current):
            raise ValueError("now must be a finite numeric timestamp")
        tag = self._tag(subject_token)
        with self._lock:
            self._expire(current)
            if len(self._leases) >= self._max_active:
                return None
            subject_count = sum(1 for lease in self._leases.values() if lease.subject_tag == tag)
            if subject_count >= self._per_subject:
                return None
            lease = TarpitLease(
                lease_id=secrets.token_urlsafe(18),
                subject_tag=tag,
                expires_at=current + min(requested_seconds, self._max_seconds),
            )
            self._leases[lease.lease_id] = lease
            return lease

    def release(self, lease_id: str) -> bool:
        with self._lock:
            return self._leases.pop(lease_id, None) is not None

    def active_count(self, *, now: float | None = None) -> int:
        current = time.monotonic() if now is None else now
        with self._lock:
            self._expire(current)
            return len(self._leases)
