import unittest
from pacf_protocol import (
    CommandRequest, CoreId, MessageEnvelope, MessageType, PermissionTokenRef,
    RiskAssessment, TelemetryEvent, canonical_digest,
)


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.token = PermissionTokenRef("token-1", "host-adapter", "process:12",
                                        ("compute.run",), "gpu:0", 100.0, "sig-ref:1")

    def test_command_requires_matching_operation_and_resource_scope(self):
        command = CommandRequest("compute.run", "gpu:0", "a" * 64, "b" * 64, self.token)
        self.assertEqual(command.resource_ref, "gpu:0")
        with self.assertRaises(ValueError):
            CommandRequest("compute.write", "gpu:0", "a" * 64, "b" * 64, self.token)
        with self.assertRaises(ValueError):
            CommandRequest("compute.run", "gpu:1", "a" * 64, "b" * 64, self.token)

    def test_permission_token_reference_contains_no_bearer_secret_field(self):
        self.assertFalse(hasattr(self.token, "secret"))
        self.assertFalse(hasattr(self.token, "bearer"))

    def test_message_envelope_rejects_unknown_schema_version(self):
        with self.assertRaises(ValueError):
            MessageEnvelope("m1", "c1", CoreId.COMPUTE, MessageType.COMMAND_REQUEST, "99.0", 1.0, "a" * 64)

    def test_telemetry_rejects_negative_metrics(self):
        with self.assertRaises(ValueError):
            TelemetryEvent("e1", "c1", "a" * 64, 1.0, "cpu", "completed", 1.0, 1.0, -1, 0.0, 0)

    def test_risk_score_is_bounded(self):
        with self.assertRaises(ValueError):
            RiskAssessment("r1", "model1", 1.2, 0.8, 1.0, 2.0)

    def test_canonical_digest_is_stable(self):
        self.assertEqual(canonical_digest({"b": 2, "a": 1}), canonical_digest({"a": 1, "b": 2}))


if __name__ == "__main__":
    unittest.main()
