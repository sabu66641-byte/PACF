"""Policy adapter for an existing local Tor SOCKS5 service.

PACF does not implement its own onion network, relay discovery, circuit
building, or traffic obfuscation. This adapter delegates those functions to
an independently maintained Tor installation and restricts application
requests to an explicit HTTPS destination allow-list.
"""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass(frozen=True, slots=True)
class TorProxyPolicy:
    allowed_hosts: frozenset[str]
    proxy_host: str = "127.0.0.1"
    proxy_port: int = 9050
    require_https: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.proxy_host, str) or self.proxy_host not in {"127.0.0.1", "::1"}:
            raise ValueError("PACF only accepts a loopback Tor proxy endpoint")
        if type(self.proxy_port) is not int or not 1 <= self.proxy_port <= 65535:
            raise ValueError("proxy_port must be a valid TCP port")
        if type(self.require_https) is not bool:
            raise TypeError("require_https must be bool")
        if not self.allowed_hosts:
            raise ValueError("an explicit destination allow-list is required")
        try:
            host_values = tuple(self.allowed_hosts)
        except TypeError as exc:
            raise TypeError("allowed_hosts must be an iterable of hostnames") from exc
        if any(not isinstance(host, str) for host in host_values):
            raise TypeError("every allow-list entry must be a string")
        normalized = frozenset(host.lower().rstrip(".") for host in host_values)
        if any(
            not host
            or len(host) > 253
            or any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F for ch in host)
            or any(mark in host for mark in ("/", "@", ":", "[", "]", "\\"))
            for host in normalized
        ):
            raise ValueError("allow-list entries must be bounded hostnames")
        object.__setattr__(self, "allowed_hosts", normalized)

    @property
    def proxy_url(self) -> str:
        host = f"[{self.proxy_host}]" if ":" in self.proxy_host else self.proxy_host
        return f"socks5h://{host}:{self.proxy_port}"

    def validate_url(self, url: str) -> str:
        if not isinstance(url, str):
            raise TypeError("URL must be a string")
        if not url or len(url) > 4096:
            raise ValueError("URL must be non-empty and at most 4096 characters")
        if any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F for ch in url):
            raise ValueError("URL cannot contain whitespace or control characters")
        parsed = urlsplit(url)
        if self.require_https and parsed.scheme.lower() != "https":
            raise PermissionError("only HTTPS destinations are permitted")
        if parsed.scheme.lower() not in {"https", "http"}:
            raise PermissionError("unsupported URL scheme")
        if parsed.username is not None or parsed.password is not None:
            raise PermissionError("embedded URL credentials are forbidden")
        if not parsed.hostname:
            raise ValueError("URL must include a hostname")
        host = parsed.hostname.lower().rstrip(".")
        if host not in self.allowed_hosts:
            raise PermissionError("destination is not in the configured allow-list")
        if parsed.port not in (None, 443 if parsed.scheme.lower() == "https" else 80):
            raise PermissionError("non-standard destination ports are not permitted")
        return url

    def create_session(self):
        """Create an optional requests session routed through a local Tor proxy.

        Install the optional dependency with pip install 'pacf-guard[privacy]'.
        The Tor daemon itself must be installed and managed separately.
        """
        try:
            import requests
        except ImportError as exc:  # pragma: no cover - depends on optional extra
            raise RuntimeError("install pacf-guard[privacy] to use the Tor adapter") from exc
        session = requests.Session()
        session.trust_env = False
        session.proxies = {"http": self.proxy_url, "https": self.proxy_url}
        session.headers.update({"User-Agent": "PACF-Privacy-Adapter/0.1"})
        return session

    def get(self, url: str, *, timeout: tuple[float, float] = (3.0, 10.0)):
        """Perform an allow-listed GET without following redirects."""
        checked_url = self.validate_url(url)
        if len(timeout) != 2 or not (0 < timeout[0] <= 10 and 0 < timeout[1] <= 30):
            raise ValueError("timeout must be bounded: connect <= 10s, read <= 30s")
        session = self.create_session()
        try:
            return session.get(checked_url, timeout=timeout, allow_redirects=False)
        finally:
            session.close()
