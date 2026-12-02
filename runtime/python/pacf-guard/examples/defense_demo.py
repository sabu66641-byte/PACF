"""Small local-only demonstration of PACF Guard policy evaluation."""

from pacf_guard.active_defense import ActiveDefenseDispatcher
from pacf_guard.defense import DefenseContext, DefenseEngine


class DemoLocalAdapter:
    def record_monitoring_event(self, decision):
        print("LOCAL MONITOR:", decision.reason_codes)

    def rate_limit_request(self, request_id):
        print("LOCAL RATE LIMIT:", request_id)

    def fence_local_component(self, component_id):
        print("LOCAL FENCE:", component_id)

    def deny_request(self, request_id):
        print("LOCAL DENY:", request_id)

    def notify_operator(self, decision):
        print("OPERATOR REVIEW:", decision.request_id, decision.reason_codes)


def main() -> None:
    engine = DefenseEngine()
    decision = engine.evaluate(DefenseContext(
        request_id="demo-request",
        payload_size=120,
        max_payload_size=4096,
        schema_valid=True,
        authenticated=True,
        authorized=True,
        integrity_valid=True,
        rate_within_limit=True,
        anomaly_score=0.75,
    ))
    print("Decision:", decision.action.value)
    result = ActiveDefenseDispatcher().dispatch(decision, DemoLocalAdapter())
    print("Dispatch:", result)


if __name__ == "__main__":
    main()
