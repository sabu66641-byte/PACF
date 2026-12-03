import unittest
from pacf_security import (
    AdmissionController, CapabilityGrant, HostCallerContext, HostPermissionVerifier,
    RequestEnvelope, RiskReviewRequired, StaticSafeRiskScorer,
)
from pacf_protocol import RiskAssessment


class FakeHostIdentityProvider:
    def __init__(self,context): self.context=context
    def resolve_caller(self,request_id): return self.context


class FixedRiskScorer:
    def __init__(self,assessment=None,error=False): self.assessment=assessment; self.error=error
    def assess(self,envelope,*,now):
        if self.error: raise RuntimeError("unavailable")
        return self.assessment


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.envelope=RequestEnvelope.from_mapping({
            "request_id":"r-1","operation_id":"compute.read",
            "target_resource_ref":"buffer:7","payload_size":128,"payload_schema":"v1",
        })
        self.provider=FakeHostIdentityProvider(HostCallerContext("process:3","session:4",(
            CapabilityGrant("compute.read","buffer:7",100.0),)))

    def test_exact_host_grant_admits_request(self):
        result=AdmissionController().admit(self.envelope,self.provider,now=50.0)
        self.assertEqual(result.principal_id,"process:3")

    def test_wrong_resource_is_denied(self):
        provider=FakeHostIdentityProvider(HostCallerContext("p","s",(CapabilityGrant("compute.read","buffer:8",100.0),)))
        with self.assertRaises(PermissionError): AdmissionController().admit(self.envelope,provider,now=50.0)

    def test_expired_grant_is_denied(self):
        provider=FakeHostIdentityProvider(HostCallerContext("p","s",(CapabilityGrant("compute.read","buffer:7",10.0),)))
        with self.assertRaises(PermissionError): AdmissionController().admit(self.envelope,provider,now=50.0)

    def test_caller_cannot_self_assert_authority(self):
        payload={"request_id":"r","operation_id":"x","target_resource_ref":"y","payload_size":1,"payload_schema":"v1","is_admin":True}
        with self.assertRaises(PermissionError): RequestEnvelope.from_mapping(payload)

    def test_unknown_envelope_fields_are_denied(self):
        payload={"request_id":"r","operation_id":"x","target_resource_ref":"y","payload_size":1,"payload_schema":"v1","adapter":"unsafe"}
        with self.assertRaises(ValueError): RequestEnvelope.from_mapping(payload)

    def test_payload_over_limit_is_rejected(self):
        payload={"request_id":"r","operation_id":"x","target_resource_ref":"y","payload_size":11,"payload_schema":"v1"}
        with self.assertRaises(ValueError): RequestEnvelope.from_mapping(payload,max_payload_size=10)

    def test_permission_token_uses_host_verifier_and_exact_scope(self):
        from pacf_protocol import PermissionTokenRef

        token = PermissionTokenRef(
            "token-1", "host-issuer", "process:3", ("compute.read",),
            "buffer:7", 100.0, "sig-ref:1",
        )
        calls = []

        class Verifier:
            def verify(self, received, caller, envelope, *, now):
                calls.append((received, caller, envelope, now))
                return True

        result = AdmissionController().admit_with_token(
            self.envelope, token, self.provider, Verifier(), now=50.0
        )
        self.assertEqual(result.principal_id, "process:3")
        self.assertEqual(calls[0][0], token)

    def test_permission_token_scope_expiry_subject_and_signature_fail_closed(self):
        from pacf_protocol import PermissionTokenRef

        class Verifier:
            def __init__(self, result=True):
                self.result = result
            def verify(self, token, caller, envelope, *, now):
                return self.result

        def token(**changes):
            values = dict(
                token_id="token-1", issuer="host-issuer", subject_ref="process:3",
                scopes=("compute.read",), resource_ref="buffer:7",
                expires_at=100.0, signature_ref="sig-ref:1",
            )
            values.update(changes)
            return PermissionTokenRef(**values)

        controller = AdmissionController()
        with self.assertRaises(PermissionError):
            controller.admit_with_token(
                self.envelope, token(scopes=("compute.write",)),
                self.provider, Verifier(), now=50.0
            )
        with self.assertRaises(PermissionError):
            controller.admit_with_token(
                self.envelope, token(expires_at=40.0),
                self.provider, Verifier(), now=50.0
            )
        with self.assertRaises(PermissionError):
            controller.admit_with_token(
                self.envelope, token(subject_ref="other-principal"),
                self.provider, Verifier(), now=50.0
            )
        with self.assertRaises(PermissionError):
            controller.admit_with_token(
                self.envelope, token(), self.provider, Verifier(False), now=50.0
            )

    def test_permission_verifier_exception_fails_closed(self):
        from pacf_protocol import PermissionTokenRef

        class BrokenVerifier:
            def verify(self, token, caller, envelope, *, now):
                raise RuntimeError("host key service unavailable")

        token = PermissionTokenRef(
            "token-1", "host-issuer", "process:3", ("compute.read",),
            "buffer:7", 100.0, "sig-ref:1",
        )
        with self.assertRaises(PermissionError):
            AdmissionController().admit_with_token(
                self.envelope, token, self.provider, BrokenVerifier(), now=50.0
            )

    def test_static_safe_placeholder_preserves_compatibility(self):
        result=AdmissionController(risk_scorer=StaticSafeRiskScorer()).admit(self.envelope,self.provider,now=50.0)
        self.assertEqual(result.risk_assessment.score,0.0)

    def test_high_risk_score_holds_after_authority_check(self):
        score=RiskAssessment("a1","aic-v1",0.99,0.99,50.0,60.0)
        with self.assertRaises(RiskReviewRequired):
            AdmissionController(risk_scorer=FixedRiskScorer(score)).admit(self.envelope,self.provider,now=50.0)

    def test_expired_or_low_confidence_score_holds(self):
        stale=RiskAssessment("a1","aic-v1",0.1,0.99,1.0,2.0)
        with self.assertRaises(RiskReviewRequired):
            AdmissionController(risk_scorer=FixedRiskScorer(stale)).admit(self.envelope,self.provider,now=50.0)

    def test_risk_service_failure_holds_instead_of_silently_allowing(self):
        with self.assertRaises(RiskReviewRequired):
            AdmissionController(risk_scorer=FixedRiskScorer(error=True)).admit(self.envelope,self.provider,now=50.0)


if __name__=="__main__": unittest.main()
