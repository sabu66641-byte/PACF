import json
import unittest
from pacf_protocol import (
    CommandRequest, CoreId, ExecutionResult, ExecutionStatus, MessageEnvelope,
    MessageType, PermissionTokenRef, RiskAssessment, TelemetryEvent, canonical_digest,
    MAX_WIRE_BYTES, MAX_JSON_NESTING, ProtocolDecodeError, decode_record, encode_record,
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

    def test_digest_fields_reject_non_string_values_cleanly(self):
        with self.assertRaises(ValueError):
            ExecutionResult("request-1", "a" * 64, ExecutionStatus.COMPLETED, 123, 1.0, "completed")
        with self.assertRaises(ValueError):
            TelemetryEvent("event-1", "correlation-1", 123, 1.0, "cpu", "completed", 1.0, None, None, None, None)


class ProtocolCodecTests(unittest.TestCase):
    def setUp(self):
        token = PermissionTokenRef(
            "token-2", "host-adapter", "process:17", ("compute.run",),
            "gpu:1", 200.0, "signature-ref:2",
        )
        self.records = (
            token,
            CommandRequest("compute.run", "gpu:1", "a" * 64, "b" * 64, token),
            MessageEnvelope(
                "message-1", "correlation-1", CoreId.COMPUTE,
                MessageType.COMMAND_REQUEST, "1.0", 10.0, "c" * 64,
            ),
            ExecutionResult(
                "request-1", "a" * 64, ExecutionStatus.COMPLETED,
                "d" * 64, 12.5, "completed",
            ),
            RiskAssessment("risk-1", "model-v1", 0.2, 0.9, 10.0, 20.0, ("evidence:1",)),
            TelemetryEvent(
                "event-1", "correlation-1", "a" * 64, 10.0, "gpu",
                "completed", 12.5, None, 1024, None, None, None,
            ),
        )

    def test_all_shared_record_types_round_trip(self):
        for record in self.records:
            with self.subTest(record_type=type(record).__name__):
                self.assertEqual(decode_record(encode_record(record)), record)

    def test_encoding_is_deterministic(self):
        record = self.records[1]
        self.assertEqual(encode_record(record), encode_record(record))

    def test_unknown_schema_version_is_rejected(self):
        wire = json.loads(encode_record(self.records[0]))
        wire["schema_version"] = "99.0"
        with self.assertRaises(ProtocolDecodeError):
            decode_record(json.dumps(wire).encode("utf-8"))

    def test_duplicate_json_keys_are_rejected(self):
        wire = (
            b'{"schema_version":"1.0","schema_version":"1.0",'
            b'"record_type":"risk_assessment","payload":{}}'
        )
        with self.assertRaises(ProtocolDecodeError):
            decode_record(wire)

    def test_unknown_payload_fields_are_rejected(self):
        wire = json.loads(encode_record(self.records[0]))
        wire["payload"]["unexpected"] = True
        with self.assertRaises(ProtocolDecodeError):
            decode_record(json.dumps(wire).encode("utf-8"))

    def test_oversized_wire_data_is_rejected_before_parsing(self):
        with self.assertRaises(ProtocolDecodeError):
            decode_record(b"x" * (MAX_WIRE_BYTES + 1))

    def test_excessive_json_nesting_is_rejected_before_parsing(self):
        nested = b"[" * MAX_JSON_NESTING + b"0" + b"]" * MAX_JSON_NESTING
        wire = (
            b'{"schema_version":"1.0","record_type":"permission_token_ref","payload":'
            + nested + b"}"
        )
        with self.assertRaises(ProtocolDecodeError):
            decode_record(wire)

    def test_unsupported_record_type_is_rejected(self):
        wire = json.loads(encode_record(self.records[0]))
        wire["record_type"] = "untrusted_extension"
        with self.assertRaises(ProtocolDecodeError):
            decode_record(json.dumps(wire).encode("utf-8"))


if __name__ == "__main__":
    unittest.main()
