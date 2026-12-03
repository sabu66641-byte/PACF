import ast
import unittest
from pathlib import Path

from pacf_adaptive import ConstrainedPlanner, PlannerAction, ActionKind
from pacf_core import (
    BaselineExecutor, ComputationContract, ExecutionContext, ResourceBudget,
)
from pacf_protocol import CoreId, MessageEnvelope, MessageType, TelemetryEvent, InMemoryTelemetrySink
from pacf_security import (
    AdmissionController, CapabilityGrant, HostCallerContext, RequestEnvelope,
    RiskReviewRequired, HostPermissionVerifier,
)
from pacf_integration import (
    AdaptiveTelemetryEndpoint, BaselineHostAdapter, ComputeTelemetryToAIC,
    FanoutTelemetrySink, HostAdapterCapabilities, InProcessCoreBus, PACFRuntime,
)


class IdentityProvider:
    def __init__(self, *, resource="host:python", expiry=100.0):
        self.resource = resource
        self.expiry = expiry

    def resolve_caller(self, request_id):
        return HostCallerContext(
            "principal:test", "session:test",
            (CapabilityGrant("compute.run", self.resource, self.expiry),),
        )


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.request = RequestEnvelope(
            "request-1", "compute.run", "host:python", 0, "compute.payload.v1"
        )
        self.contract = ComputationContract.create(
            task_id="sum", semantic_version="1", inputs=[], output_schema="integer",
            resource_budget=ResourceBudget(max_compute_seconds=2.0),
        )
        self.identity = IdentityProvider()
        self.runtime = PACFRuntime(
            AdmissionController(), self.identity, BaselineHostAdapter()
        )

    def test_security_admission_precedes_compute_execution(self):
        calls = []
        receipt = self.runtime.execute(
            self.request, self.contract, lambda: calls.append("run") or 42, now=10.0
        )
        self.assertEqual(receipt.result.output, 42)
        self.assertEqual(calls, ["run"])
        self.assertEqual(receipt.resource_ref, "host:python")
        self.assertEqual(receipt.request_id, "request-1")

    def test_denied_request_never_calls_computation(self):
        calls = []
        identity = IdentityProvider(resource="other:resource")
        runtime = PACFRuntime(AdmissionController(), identity, BaselineHostAdapter())
        with self.assertRaises(PermissionError):
            runtime.execute(
                self.request, self.contract, lambda: calls.append("run"), now=10.0
            )
        self.assertEqual(calls, [])

    def test_risk_hold_prevents_execution(self):
        class HighRiskScorer:
            def assess(self, envelope, *, now):
                from pacf_protocol import RiskAssessment
                return RiskAssessment("risk-1", "test-model", 0.99, 0.99, now, now + 10.0)

        calls = []
        runtime = PACFRuntime(
            AdmissionController(risk_scorer=HighRiskScorer()),
            self.identity,
            BaselineHostAdapter(),
        )
        with self.assertRaises(RiskReviewRequired):
            runtime.execute(
                self.request, self.contract, lambda: calls.append("run"), now=10.0
            )
        self.assertEqual(calls, [])

    def test_host_verified_permission_token_runs_only_after_verification(self):
        from pacf_protocol import PermissionTokenRef

        class Verifier:
            def __init__(self, allowed=True):
                self.allowed = allowed
                self.calls = 0
            def verify(self, token, caller, envelope, *, now):
                self.calls += 1
                return self.allowed

        verifier = Verifier()
        runtime = PACFRuntime(
            AdmissionController(), self.identity, BaselineHostAdapter(),
            permission_verifier=verifier,
        )
        token = PermissionTokenRef(
            "token-1", "host-issuer", "principal:test", ("compute.run",),
            "host:python", 90.0, "signature-ref-1",
        )
        calls = []
        receipt = runtime.execute(
            self.request, self.contract, lambda: calls.append("executed") or 42,
            now=10.0, permission_token=token,
        )
        self.assertEqual(receipt.result.output, 42)
        self.assertEqual(calls, ["executed"])
        self.assertEqual(verifier.calls, 1)

    def test_permission_token_without_host_verifier_fails_closed(self):
        from pacf_protocol import PermissionTokenRef

        token = PermissionTokenRef(
            "token-1", "host-issuer", "principal:test", ("compute.run",),
            "host:python", 90.0, "signature-ref-1",
        )
        calls = []
        with self.assertRaises(PermissionError):
            self.runtime.execute(
                self.request, self.contract, lambda: calls.append("executed"),
                now=10.0, permission_token=token,
            )
        self.assertEqual(calls, [])

    def test_rejected_host_permission_token_never_runs_operation(self):
        from pacf_protocol import PermissionTokenRef

        class Verifier:
            def verify(self, token, caller, envelope, *, now):
                return False

        runtime = PACFRuntime(
            AdmissionController(), self.identity, BaselineHostAdapter(),
            permission_verifier=Verifier(),
        )
        token = PermissionTokenRef(
            "token-1", "host-issuer", "principal:test", ("compute.run",),
            "host:python", 90.0, "signature-ref-1",
        )
        calls = []
        with self.assertRaises(PermissionError):
            runtime.execute(
                self.request, self.contract, lambda: calls.append("executed"),
                now=10.0, permission_token=token,
            )
        self.assertEqual(calls, [])

    def test_host_adapter_resource_mismatch_is_rejected(self):
        class OtherAdapter(BaselineHostAdapter):
            @property
            def capabilities(self):
                return HostAdapterCapabilities(
                    "other-adapter", "1.0", ("gpu:0",), "in_process", False
                )

        runtime = PACFRuntime(AdmissionController(), self.identity, OtherAdapter())
        with self.assertRaises(PermissionError):
            runtime.execute(self.request, self.contract, lambda: 1, now=10.0)


class CoreBusTests(unittest.TestCase):
    def test_bus_round_trips_record_before_dispatch(self):
        received = []
        bus = InProcessCoreBus()
        bus.register(CoreId.ADAPTIVE, lambda source, record: received.append((source, record)))
        event = TelemetryEvent(
            "event-1", "request-1", "a" * 64, 1.0, "cpu", "completed",
            2.0, None, None, None, None,
        )
        bus.send(CoreId.COMPUTE, CoreId.ADAPTIVE, event)
        self.assertEqual(received, [(CoreId.COMPUTE, event)])

    def test_message_envelope_source_label_must_match(self):
        bus = InProcessCoreBus()
        bus.register(CoreId.ADAPTIVE, lambda source, record: None)
        envelope = MessageEnvelope(
            "message-1", "request-1", CoreId.SECURITY,
            MessageType.COMMAND_REQUEST, "1.0", 1.0, "b" * 64,
        )
        with self.assertRaises(ValueError):
            bus.send(CoreId.COMPUTE, CoreId.ADAPTIVE, envelope)

    def test_bus_rejects_oversized_records(self):
        bus = InProcessCoreBus(max_wire_bytes=256)
        bus.register(CoreId.ADAPTIVE, lambda source, record: None)
        event = TelemetryEvent(
            "event-1", "request-1", "a" * 64, 1.0, "cpu", "completed",
            2.0, None, None, None, None,
        )
        with self.assertRaises(ValueError):
            bus.send(CoreId.COMPUTE, CoreId.ADAPTIVE, event)

    def test_duplicate_registration_and_missing_destination_are_explicit(self):
        bus = InProcessCoreBus()
        handler = lambda source, record: None
        bus.register(CoreId.ADAPTIVE, handler)
        with self.assertRaises(KeyError):
            bus.register(CoreId.ADAPTIVE, handler)
        self.assertTrue(bus.unregister(CoreId.ADAPTIVE, handler))
        with self.assertRaises(LookupError):
            bus.send(
                CoreId.COMPUTE, CoreId.ADAPTIVE,
                TelemetryEvent("e", "c", "a" * 64, 1.0, "cpu", "completed", 1.0, None, None, None, None),
            )


class AutonomousTelemetryBridgeTests(unittest.TestCase):
    def test_configured_autonomy_engine_inspects_each_compute_event(self):
        from pacf_adaptive import (
            AutonomousImprovementEngine, CapabilityAuthority, VerifiedEpisodicMemory,
        )

        class EvidenceVerifier:
            def verify(self, evidence):
                return True

        reports = []
        engine = AutonomousImprovementEngine(
            VerifiedEpisodicMemory(),
            authority=CapabilityAuthority(),
            verifier=EvidenceVerifier(),
        )
        endpoint = AdaptiveTelemetryEndpoint(
            ConstrainedPlanner(),
            eligible_resources=("cpu-0", "gpu-0"),
            autonomy_engine=engine,
            on_report=reports.append,
        )
        event = TelemetryEvent(
            "auto-event", "auto-request", "a" * 64, 1.0, "cpu", "completed",
            2.0, None, None, None, None,
        )
        endpoint(CoreId.COMPUTE, event)
        self.assertIsNotNone(endpoint.last_autonomy_report)
        self.assertEqual(len(reports), 1)
        self.assertEqual(endpoint.last_decision.action.kind, ActionKind.KEEP_BASELINE)

    def test_sandbox_runner_cannot_be_attached_without_autonomy_engine(self):
        class Runner:
            def evaluate(self, observation, action, *, budget):
                raise AssertionError("must never run")

        with self.assertRaises(ValueError):
            AdaptiveTelemetryEndpoint(ConstrainedPlanner(), sandbox_runner=Runner())


class FourFoundationTelemetryTests(unittest.TestCase):
    def test_fanout_persists_and_delivers_cc_event_to_aic(self):
        bus = InProcessCoreBus()
        decisions = []
        endpoint = AdaptiveTelemetryEndpoint(
            ConstrainedPlanner(), on_decision=decisions.append
        )
        bus.register(CoreId.ADAPTIVE, endpoint)
        memory = InMemoryTelemetrySink()
        fanout = FanoutTelemetrySink((memory, ComputeTelemetryToAIC(bus)))
        executor = BaselineExecutor(fanout)
        contract = ComputationContract.create(
            task_id="telemetry", semantic_version="1", inputs=[], output_schema="int"
        )
        result = executor.execute(contract, lambda: 9, correlation_id="request-telemetry")
        self.assertEqual(result.output, 9)
        self.assertEqual(len(memory), 1)
        self.assertEqual(len(decisions), 1)
        self.assertTrue(decisions[0].accepted)
        self.assertEqual(decisions[0].action.kind, ActionKind.KEEP_BASELINE)

    def test_fanout_attempts_every_destination_when_one_fails(self):
        calls = []

        class Broken:
            def emit(self, event):
                calls.append("broken")
                raise RuntimeError("offline")

        class Healthy:
            def emit(self, event):
                calls.append("healthy")

        sink = FanoutTelemetrySink((Broken(), Healthy()))
        event = TelemetryEvent(
            "e", "c", "a" * 64, 1.0, "cpu", "completed", 1.0, None, None, None, None
        )
        with self.assertRaises(Exception):
            sink.emit(event)
        self.assertEqual(calls, ["broken", "healthy"])



class DependencyArchitectureTests(unittest.TestCase):
    def test_shared_protocol_and_core_dependency_direction_is_acyclic(self):
        repository = Path(__file__).resolve().parents[3]
        rules = {
            "protocol": (
                repository / "interface" / "protocol" / "src" / "pacf_protocol",
                {"pacf_core", "pacf_security", "pacf_adaptive", "pacf_causal", "pacf_integration"},
            ),
            "compute": (
                repository / "compute" / "src" / "pacf_core",
                {"pacf_security", "pacf_adaptive", "pacf_causal", "pacf_integration"},
            ),
            "trust": (
                repository / "trust" / "src" / "pacf_security",
                {"pacf_core", "pacf_adaptive", "pacf_causal", "pacf_integration"},
            ),
            "intelligence": (
                repository / "intelligence" / "src" / "pacf_adaptive",
                {"pacf_core", "pacf_security", "pacf_causal", "pacf_integration"},
            ),
            "causal": (
                repository / "causal" / "src" / "pacf_causal",
                {"pacf_core", "pacf_security", "pacf_adaptive", "pacf_integration"},
            ),
        }
        for package, (source_root, forbidden) in rules.items():
            for source in source_root.rglob("*.py"):
                tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
                imported = set()
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        imported.update(alias.name.split(".", 1)[0] for alias in node.names)
                    elif isinstance(node, ast.ImportFrom) and node.module:
                        imported.add(node.module.split(".", 1)[0])
                with self.subTest(package=package, source=str(source.relative_to(repository))):
                    self.assertFalse(
                        imported & forbidden,
                        msg=f"{package} violates the one-way Core dependency rule: {sorted(imported & forbidden)}",
                    )


if __name__ == "__main__":
    unittest.main()
