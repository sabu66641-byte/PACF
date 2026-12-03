import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from pacf_protocol import (
    CommandRequest, CoreId, ExecutionResult, ExecutionStatus, MessageEnvelope,
    MessageType, PermissionTokenRef, RiskAssessment, TelemetryEvent, canonical_digest,
    MAX_WIRE_BYTES, MAX_JSON_NESTING, ProtocolDecodeError, decode_record, encode_record,
    ProtocolOffer, ProtocolNegotiationError, negotiate, SQLiteTelemetrySink,
    InMemoryTelemetrySink,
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


class ProtocolNegotiationTests(unittest.TestCase):
    def test_negotiation_selects_highest_exact_common_version_and_intersections(self):
        local = ProtocolOffer(
            "native-host",
            ("1.0", "1.1"),
            ("command_request", "telemetry_event"),
            ("telemetry.cursor.v1", "host.cancel.v1"),
            800_000,
        )
        remote = ProtocolOffer(
            "python-runtime",
            ("1.0", "1.1", "2.0"),
            ("command_request", "risk_assessment"),
            ("telemetry.cursor.v1", "model.observe.v1"),
            500_000,
        )
        result = negotiate(local, remote)
        self.assertEqual(result.schema_version, "1.1")
        self.assertEqual(result.record_types, ("command_request",))
        self.assertEqual(result.capabilities, ("telemetry.cursor.v1",))
        self.assertEqual(result.max_wire_bytes, 500_000)

    def test_negotiation_rejects_no_exact_common_version(self):
        local = ProtocolOffer("host", ("1.0",))
        remote = ProtocolOffer("peer", ("2.0",))
        with self.assertRaises(ProtocolNegotiationError):
            negotiate(local, remote)

    def test_negotiation_rejects_empty_record_intersection(self):
        local = ProtocolOffer("host", ("1.0",), ("command_request",))
        remote = ProtocolOffer("peer", ("1.0",), ("risk_assessment",))
        with self.assertRaises(ProtocolNegotiationError):
            negotiate(local, remote)

    def test_offer_rejects_unsorted_or_duplicate_versions(self):
        with self.assertRaises(ValueError):
            ProtocolOffer("host", ("1.1", "1.0"))
        with self.assertRaises(ValueError):
            ProtocolOffer("host", ("1.0", "1.0"))


class TelemetryPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.event = TelemetryEvent(
            "persist-event-1", "request-1", "a" * 64, 10.0, "cpu",
            "completed", 5.0, 4.0, 0, 0.1, 128, None,
        )

    def test_memory_sink_rejects_overflow_without_silent_eviction(self):
        sink = InMemoryTelemetrySink(capacity=1)
        sink.emit(self.event)
        with self.assertRaises(OverflowError):
            sink.emit(TelemetryEvent(
                "persist-event-2", "request-2", "b" * 64, 11.0, "cpu",
                "completed", 6.0, None, None, None, None, None,
            ))
        self.assertEqual(sink.snapshot(), (self.event,))

    def test_sqlite_sink_persists_and_pages_by_sequence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "telemetry.sqlite3"
            with SQLiteTelemetrySink(path, capacity=3) as sink:
                sink.emit(self.event)
                sink.emit(TelemetryEvent(
                    "persist-event-2", "request-2", "b" * 64, 11.0, "gpu",
                    "failed", 7.0, None, None, None, None, None,
                ))
                first = sink.read_after(limit=1)
                self.assertEqual(first[0].sequence, 1)
                self.assertEqual(first[0].event, self.event)
                self.assertGreater(sink.bytes_used, 0)
            with SQLiteTelemetrySink(path, capacity=3) as reopened:
                later = reopened.read_after(sequence=1)
                self.assertEqual(len(later), 1)
                self.assertEqual(later[0].sequence, 2)
                self.assertEqual(len(reopened), 2)

    def test_sqlite_sink_rejects_duplicate_ids_and_capacity_overflow(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "telemetry.sqlite3"
            with SQLiteTelemetrySink(path, capacity=1) as sink:
                sink.emit(self.event)
                with self.assertRaises(KeyError):
                    sink.emit(self.event)
                other = TelemetryEvent(
                    "persist-event-2", "request-2", "b" * 64, 11.0, "gpu",
                    "failed", 7.0, None, None, None, None, None,
                )
                with self.assertRaises(OverflowError):
                    sink.emit(other)
                self.assertEqual(len(sink), 1)

    def test_sqlite_sink_rejects_existing_data_above_reopened_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "telemetry.sqlite3"
            with SQLiteTelemetrySink(path, capacity=2) as sink:
                sink.emit(self.event)
                sink.emit(TelemetryEvent(
                    "persist-event-2", "request-2", "b" * 64, 11.0, "gpu",
                    "failed", 7.0, None, None, None, None, None,
                ))
            with self.assertRaises(ValueError):
                SQLiteTelemetrySink(path, capacity=1)


class CrossLanguageConformanceTests(unittest.TestCase):
    def test_json_schema_matches_python_record_field_sets(self):
        schema_path = Path(__file__).parent.parent / "schema" / "pacf-protocol-1.0.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        definitions = schema["$defs"]
        mapping = {
            "permission_token_ref": "PermissionTokenRef",
            "command_request": "CommandRequest",
            "message_envelope": "MessageEnvelope",
            "execution_result": "ExecutionResult",
            "risk_assessment": "RiskAssessment",
            "telemetry_event": "TelemetryEvent",
        }
        expected = {
            "PermissionTokenRef": {"token_id", "issuer", "subject_ref", "scopes", "resource_ref", "expires_at", "signature_ref"},
            "CommandRequest": {"operation_id", "resource_ref", "contract_fingerprint", "input_digest", "authorization"},
            "MessageEnvelope": {"message_id", "correlation_id", "source_core", "message_type", "schema_version", "created_at", "payload_digest"},
            "ExecutionResult": {"request_id", "contract_fingerprint", "status", "output_digest", "elapsed_ms", "reason_code"},
            "RiskAssessment": {"assessment_id", "source_model", "score", "confidence", "assessed_at", "expires_at", "evidence_refs"},
            "TelemetryEvent": {"event_id", "correlation_id", "contract_fingerprint", "occurred_at", "resource_class", "outcome", "elapsed_ms", "compute_ms", "transfer_bytes", "queue_wait_ms", "peak_memory_bytes", "energy_joules", "schema_version"},
        }
        for name, fields in expected.items():
            self.assertEqual(set(definitions[name]["properties"]), fields)
            self.assertTrue(definitions[name]["additionalProperties"] is False)
        self.assertEqual(set(mapping), {entry["properties"]["record_type"]["const"] for entry in schema["oneOf"]})

    def test_language_neutral_conformance_vectors_decode_and_reencode(self):
        vector_path = Path(__file__).parent.parent / "conformance" / "v1.0" / "records.jsonl"
        lines = [line for line in vector_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(len(lines), 6)
        for line in lines:
            wire = json.loads(line)
            encoded = json.dumps(wire, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            decoded = decode_record(encoded)
            self.assertEqual(encode_record(decoded), encoded)


if __name__ == "__main__":
    unittest.main()
