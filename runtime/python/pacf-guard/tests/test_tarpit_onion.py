import unittest

from pacf_guard.onion import TorProxyPolicy
from pacf_guard.tarpit import BoundedTarpitManager


class TarpitTests(unittest.TestCase):
    def setUp(self):
        self.manager = BoundedTarpitManager(
            pseudonym_key=b"k" * 32,
            max_active_leases=2,
            max_lease_seconds=5,
            per_subject_limit=1,
        )

    def test_requires_trusted_signal(self):
        self.assertIsNone(self.manager.acquire("subject-a", trusted_suspicion_signal=False, now=0))

    def test_trust_signal_must_be_a_boolean(self):
        with self.assertRaises(TypeError):
            self.manager.acquire("subject-a", trusted_suspicion_signal="false", now=0)

    def test_non_finite_clock_is_rejected(self):
        with self.assertRaises(ValueError):
            self.manager.acquire("subject-a", trusted_suspicion_signal=True, now=float("inf"))

    def test_session_count_and_per_subject_are_bounded(self):
        first = self.manager.acquire("subject-a", trusted_suspicion_signal=True, now=0)
        self.assertIsNotNone(first)
        self.assertIsNone(self.manager.acquire("subject-a", trusted_suspicion_signal=True, now=1))
        second = self.manager.acquire("subject-b", trusted_suspicion_signal=True, now=1)
        self.assertIsNotNone(second)
        self.assertIsNone(self.manager.acquire("subject-c", trusted_suspicion_signal=True, now=1))
        self.assertEqual(self.manager.active_count(now=1), 2)

    def test_expiry_releases_capacity(self):
        lease = self.manager.acquire("subject-a", trusted_suspicion_signal=True, requested_seconds=1, now=0)
        self.assertIsNotNone(lease)
        self.assertEqual(self.manager.active_count(now=2), 0)


class OnionPolicyTests(unittest.TestCase):
    def setUp(self):
        self.policy = TorProxyPolicy(allowed_hosts=frozenset({"updates.example.org", "example.onion"}))

    def test_allowlisted_https_url(self):
        self.assertEqual(
            self.policy.validate_url("https://updates.example.org/status"),
            "https://updates.example.org/status",
        )
        self.assertTrue(self.policy.proxy_url.startswith("socks5h://127.0.0.1:"))

    def test_unknown_host_and_plain_http_rejected(self):
        with self.assertRaises(PermissionError):
            self.policy.validate_url("https://not-allowed.example/status")
        with self.assertRaises(PermissionError):
            self.policy.validate_url("http://updates.example.org/status")

    def test_credentials_and_nonstandard_port_rejected(self):
        with self.assertRaises(PermissionError):
            self.policy.validate_url("https://user:password@updates.example.org/")
        with self.assertRaises(PermissionError):
            self.policy.validate_url("https://updates.example.org:8443/")

    def test_remote_proxy_rejected(self):
        with self.assertRaises(ValueError):
            TorProxyPolicy(allowed_hosts=frozenset({"example.org"}), proxy_host="203.0.113.9")


if __name__ == "__main__":
    unittest.main()
