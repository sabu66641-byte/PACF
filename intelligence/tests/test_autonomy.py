import unittest

from pacf_adaptive.authority import (
    AIC_AUTONOMOUS_GRANT, AuthorityBudget, Capability, CapabilityAuthority,
)
from pacf_adaptive.autonomy import (
    AutonomousImprovementEngine, ExperimentBudget, ExperimentEvidence,
    ImprovementFinding, VerifiedEpisodicMemory, VerifiedEpisodicPolicy,
)
from pacf_adaptive.dataset import OfflineSample
from pacf_adaptive.evaluation import PlanRunMetrics
from pacf_adaptive.planning import ActionKind, PlannerAction, PlannerObservation


def digest(char):
    return char * 64


def sample(action, family, *, elapsed_saved=20.0, cpu_saved=15.0,
           transfer_saved=10, memory_saved=128, energy_saved=None,
           candidate_digest=None):
    baseline = PlanRunMetrics(
        digest("a"), digest("b"), "baseline", digest("c"), 100.0,
        process_cpu_ms=80.0, transfer_bytes=1000, peak_memory_bytes=4096,
        energy_joules=10.0 if energy_saved is not None else None,
    )
    candidate = PlanRunMetrics(
        digest("a"), digest("b"), "candidate", candidate_digest or digest("c"),
        100.0 - elapsed_saved,
        process_cpu_ms=80.0 - cpu_saved,
        transfer_bytes=1000 - transfer_saved,
        peak_memory_bytes=4096 - memory_saved,
        energy_joules=(10.0 - energy_saved) if energy_saved is not None else None,
    )
    return OfflineSample(
        workload_group_fingerprint=digest(family),
        action=action,
        compute_core_gate_passed=True,
        baseline=baseline,
        candidate=candidate,
    )


class AcceptEvidence:
    def verify(self, evidence):
        return True


class RejectEvidence:
    def verify(self, evidence):
        return False


class FakeRunner:
    def __init__(self, *, verifier_friendly=True, candidate_digest=None):
        self.calls = []
        self.verifier_friendly = verifier_friendly
        self.candidate_digest = candidate_digest

    def evaluate(self, observation, action, *, budget):
        self.calls.append((action, budget))
        family = "d" if action.resource_id == "gpu-0" else "e"
        evidence = sample(
            action, family, candidate_digest=self.candidate_digest,
        )
        return ExperimentEvidence(observation.features, evidence)


class AuthorityTests(unittest.TestCase):
    def test_aic_receives_only_bounded_non_privileged_capabilities(self):
        authority = CapabilityAuthority()
        granted = authority.granted_capabilities("aic.autonomous")
        self.assertIn(Capability.RUN_SANDBOX_EXPERIMENT, granted)
        self.assertIn(Capability.TRAIN_OFFLINE_POLICY, granted)
        self.assertIn(Capability.STAGE_MODEL, granted)
        self.assertNotIn(Capability.PROMOTE_MODEL, granted)
        self.assertNotIn(Capability.EXECUTE_PRODUCTION, granted)
        self.assertNotIn(Capability.GRANT_PERMISSION, granted)
        self.assertNotIn(Capability.MODIFY_TRUST_POLICY, granted)
        self.assertNotIn(Capability.EXECUTE_ARBITRARY_CODE, granted)

    def test_ungranted_capability_and_wrong_resource_are_denied(self):
        authority = CapabilityAuthority()
        denied = authority.authorize_and_consume(
            "aic.autonomous", Capability.PROMOTE_MODEL, "model.aic-staging"
        )
        self.assertFalse(denied.allowed)
        wrong_resource = authority.authorize_and_consume(
            "aic.autonomous", Capability.RUN_SANDBOX_EXPERIMENT, "host.production"
        )
        self.assertFalse(wrong_resource.allowed)

    def test_ai_cannot_reset_its_own_quota(self):
        authority = CapabilityAuthority()
        host_token = object()
        guarded = CapabilityAuthority(
            (AuthorityGrantForTests.small_budget(),),
            host_controller_token=host_token,
        )
        with self.assertRaises(PermissionError):
            guarded.reset_cycle(controller_token=object())
        with self.assertRaises(PermissionError):
            guarded.reset_cycle(controller_token="trust.host")
        guarded.reset_cycle(controller_token=host_token)

    def test_experiment_and_cpu_quotas_are_enforced(self):
        grant = AuthorityGrantForTests.small_budget()
        authority = CapabilityAuthority((grant,))
        for _ in range(2):
            allowed = authority.authorize_and_consume(
                "aic.autonomous", Capability.RUN_SANDBOX_EXPERIMENT,
                "sandbox.aic-benchmarks", cpu_ms=10, experiments=1,
            )
            self.assertTrue(allowed.allowed)
        denied = authority.authorize_and_consume(
            "aic.autonomous", Capability.RUN_SANDBOX_EXPERIMENT,
            "sandbox.aic-benchmarks", cpu_ms=1, experiments=1,
        )
        self.assertFalse(denied.allowed)


class AuthorityGrantForTests:
    @staticmethod
    def small_budget(max_cpu_ms=20):
        from pacf_adaptive.authority import AuthorityGrant
        return AuthorityGrant(
            "aic.autonomous",
            AIC_AUTONOMOUS_GRANT.capabilities,
            AIC_AUTONOMOUS_GRANT.resource_scopes,
            AuthorityBudget(
                max_calls_per_cycle=64,
                max_cpu_ms_per_cycle=max_cpu_ms,
                max_memory_bytes_per_call=8 * 1024 * 1024,
                max_experiments_per_cycle=2,
                max_records_per_cycle=16,
            ),
        )


class EpisodicPolicyTests(unittest.TestCase):
    def setUp(self):
        self.memory = VerifiedEpisodicMemory(max_records=32)
        self.authority = CapabilityAuthority()
        self.verifier = AcceptEvidence()
        self.action = PlannerAction(ActionKind.SELECT_RESOURCE, "gpu-0")

    def add(self, features, family, *, action=None, metrics=None):
        selected = action or self.action
        measured = metrics or sample(selected, family)
        evidence = ExperimentEvidence(features, measured)
        self.memory.append_verified(
            evidence, verifier=self.verifier, authority=self.authority
        )

    def test_two_exact_verified_episodes_are_reused(self):
        observation = PlannerObservation(digest("a"), (4.0, 0.0), ("cpu-0", "gpu-0"))
        self.add(observation.features, "d")
        self.add(observation.features, "e")
        decision = VerifiedEpisodicPolicy(self.memory).propose(observation)
        self.assertEqual(decision, self.action)

    def test_cross_family_evidence_generalizes_to_nearby_context(self):
        for family in ("d", "e", "f", "0"):
            self.add((4.0, 0.0), family)
        unseen = PlannerObservation(digest("a"), (4.1, 0.0), ("cpu-0", "gpu-0"))
        decision = VerifiedEpisodicPolicy(self.memory).propose(unseen)
        self.assertEqual(decision, self.action)

    def test_out_of_distribution_or_ineligible_action_falls_back(self):
        for family in ("d", "e", "f", "0"):
            self.add((4.0, 0.0), family)
        ood = PlannerObservation(digest("a"), (10000.0, 0.0), ("cpu-0", "gpu-0"))
        self.assertEqual(
            VerifiedEpisodicPolicy(self.memory).propose(ood).kind,
            ActionKind.KEEP_BASELINE,
        )
        ineligible = PlannerObservation(digest("a"), (4.0, 0.0), ("cpu-0",))
        self.assertEqual(
            VerifiedEpisodicPolicy(self.memory).propose(ineligible).kind,
            ActionKind.KEEP_BASELINE,
        )

    def test_regressing_cost_dimension_prevents_policy_selection(self):
        for family in ("d", "e", "f", "0"):
            regression = sample(
                self.action, family, elapsed_saved=30.0, cpu_saved=20.0,
                transfer_saved=10, memory_saved=-128,
            )
            self.add((4.0, 0.0), family, metrics=regression)
        observation = PlannerObservation(digest("a"), (4.0, 0.0), ("gpu-0",))
        self.assertEqual(
            VerifiedEpisodicPolicy(self.memory).propose(observation).kind,
            ActionKind.KEEP_BASELINE,
        )

    def test_ambiguous_energy_metric_is_not_fabricated_or_ignored_when_known(self):
        for family in ("d", "e", "f", "0"):
            evidence = sample(
                self.action, family, energy_saved=-1.0,
            )
            self.add((4.0, 0.0), family, metrics=evidence)
        observation = PlannerObservation(digest("a"), (4.0, 0.0), ("gpu-0",))
        self.assertEqual(
            VerifiedEpisodicPolicy(self.memory).propose(observation).kind,
            ActionKind.KEEP_BASELINE,
        )

    def test_memory_replay_balances_workload_families(self):
        for family in ("d", "e", "f", "0"):
            for _ in range(4):
                self.add((4.0, 0.0), family)
        batch = self.memory.sample_balanced(4, seed=7)
        self.assertEqual(len({item.workload_group_fingerprint for item in batch}), 4)

    def test_rejected_or_tampered_evidence_never_enters_memory(self):
        observation = PlannerObservation(digest("a"), (4.0, 0.0), ("gpu-0",))
        evidence = ExperimentEvidence(
            observation.features, sample(self.action, "d")
        )
        with self.assertRaises(PermissionError):
            self.memory.append_verified(
                evidence, verifier=RejectEvidence(), authority=self.authority
            )
        with self.assertRaises(ValueError):
            tampered = sample(
                self.action, "d", candidate_digest=digest("z")
            )
            self.memory.append_verified(
                ExperimentEvidence(observation.features, tampered),
                verifier=self.verifier, authority=self.authority,
            )
        self.assertEqual(len(self.memory), 0)


class AutonomousCycleTests(unittest.TestCase):
    def test_engine_collects_evidence_and_learns_inside_fixed_quota(self):
        authority = CapabilityAuthority()
        memory = VerifiedEpisodicMemory()
        runner = FakeRunner()
        engine = AutonomousImprovementEngine(
            memory, authority=authority, verifier=AcceptEvidence()
        )
        observation = PlannerObservation(
            digest("a"), (4.0, 0.0), ("cpu-0", "gpu-0")
        )
        report = engine.run_cycle(observation, runner=runner)
        self.assertEqual(len(runner.calls), 2)
        self.assertEqual(report.experiences_added, 2)
        self.assertLessEqual(authority.usage("aic.autonomous")[1], 80)
        self.assertTrue(all(budget.network_access is False for _, budget in runner.calls))
        self.assertTrue(all(budget.arbitrary_code is False for _, budget in runner.calls))

    def test_engine_rejects_runner_evidence_without_host_verification(self):
        authority = CapabilityAuthority()
        engine = AutonomousImprovementEngine(
            VerifiedEpisodicMemory(), authority=authority, verifier=RejectEvidence()
        )
        observation = PlannerObservation(digest("a"), (4.0, 0.0), ("gpu-0",))
        report = engine.run_cycle(observation, runner=FakeRunner())
        self.assertEqual(report.experiences_added, 0)
        self.assertEqual(report.finding, ImprovementFinding.EVIDENCE_REJECTED)

    def test_budget_exhaustion_never_switches_to_production(self):
        authority = CapabilityAuthority((AuthorityGrantForTests.small_budget(max_cpu_ms=20),))
        observation = PlannerObservation(digest("a"), (4.0, 0.0), ("cpu-0", "gpu-0"))
        engine = AutonomousImprovementEngine(
            VerifiedEpisodicMemory(), authority=authority, verifier=AcceptEvidence()
        )
        report = engine.run_cycle(
            observation, runner=FakeRunner(), estimated_cpu_ms_per_experiment=20
        )
        self.assertEqual(report.experiences_added, 1)
        self.assertEqual(report.finding, ImprovementFinding.SANDBOX_BUDGET_EXHAUSTED)
        self.assertEqual(report.decision.action.kind, ActionKind.KEEP_BASELINE)


if __name__ == "__main__":
    unittest.main()
