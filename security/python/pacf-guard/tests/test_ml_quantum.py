import math
import unittest

from pacf_guard.defense import PolicyShield, SafeAction, ShieldContext
from pacf_guard.dqn import DoubleDQNAgent
from pacf_guard.gan import TelemetryGAN
from pacf_guard.quantum import StateVectorSimulator, bell_pair


class DQNTests(unittest.TestCase):
    def test_action_is_always_selected_from_shield_allow_list(self):
        shield = PolicyShield()
        context = ShieldContext(background_work_present=True)
        allowed = shield.allowed_actions(context)
        agent = DoubleDQNAgent(state_size=4, seed=7)
        for _ in range(20):
            action = agent.choose_action([0.1, 0.0, -0.2, 0.4], shield_context=context, shield=shield)
            self.assertIn(action, allowed)

    def test_unsafe_transition_is_not_stored(self):
        agent = DoubleDQNAgent(state_size=3, seed=2)
        stored = agent.remember(
            state=[0.0, 0.1, 0.2], action=SafeAction.INCREASE_OBSERVATION,
            reward=1.0, next_state=[0.1, 0.1, 0.2], done=False,
            shield_context=ShieldContext(background_work_present=True),
            next_shield_context=ShieldContext(background_work_present=True),
            safety_violation=True,
        )
        self.assertFalse(stored)
        self.assertEqual(len(agent.replay), 0)

    def test_dqn_scales_replay_capacity_to_feature_size(self):
        agent = DoubleDQNAgent(state_size=128, replay_capacity=50_000, seed=8)
        self.assertLessEqual(agent.replay.maxlen, 1024)
        self.assertLessEqual(agent.replay.maxlen * agent.state_size * 2, 262_144)

    def test_dqn_bounds_infinite_state_iterables(self):
        agent = DoubleDQNAgent(state_size=3, seed=4)
        with self.assertRaises(ValueError):
            agent.choose_action((0.0 for _ in iter(int, 1)), shield_context=ShieldContext())

    def test_dqn_training_runs_with_finite_loss(self):
        agent = DoubleDQNAgent(state_size=3, seed=3, epsilon=0.1)
        for index in range(64):
            s = [index / 100.0, 0.1, -0.1]
            ns = [min(1.0, index / 100.0 + 0.01), 0.1, -0.1]
            agent.remember(
                state=s, action=SafeAction.BASELINE, reward=0.2,
                next_state=ns, done=(index == 63),
                shield_context=ShieldContext(background_work_present=True),
                next_shield_context=ShieldContext(background_work_present=True),
            )
        loss = agent.train_step(batch_size=16)
        self.assertIsNotNone(loss)
        self.assertTrue(math.isfinite(loss))


class GANTests(unittest.TestCase):
    def test_gan_generates_bounded_numeric_telemetry(self):
        samples = [
            (0.1 * (i % 5), -0.2, 0.05 * (i % 7), 0.3, -0.1, 0.0)
            for i in range(16)
        ]
        gan = TelemetryGAN(seed=5)
        metrics = gan.fit(samples, epochs=2, steps_per_epoch=8, seed=5)
        output = gan.generate(5, seed=9)
        self.assertTrue(math.isfinite(metrics.generator_loss))
        self.assertEqual(len(output), 5)
        self.assertTrue(all(len(row) == 6 for row in output))
        self.assertTrue(all(-1.0 <= x <= 1.0 for row in output for x in row))

    def test_gan_bounds_training_dataset_size(self):
        gan = TelemetryGAN(feature_count=2)
        samples = ((0.0, 0.0) for _ in range(4097))
        with self.assertRaises(ValueError):
            gan.fit(samples, epochs=1, steps_per_epoch=1)

    def test_gan_rejects_unbounded_or_bad_dimensions(self):
        gan = TelemetryGAN(feature_count=3)
        with self.assertRaises(ValueError):
            gan.fit([(0.0, 0.0)] * 8, epochs=1)
        with self.assertRaises(ValueError):
            gan.fit([(2.0, 0.0, 0.0)] * 8, epochs=1)


class QuantumSimulatorTests(unittest.TestCase):
    def test_bell_pair_is_entangled_and_correlated(self):
        circuit, counts = bell_pair(seed=10)
        self.assertAlmostEqual(circuit.two_qubit_concurrence(), 1.0, places=7)
        self.assertEqual(set(counts), {"00", "11"})
        self.assertEqual(sum(counts.values()), 1024)

    def test_product_state_is_not_entangled(self):
        circuit = StateVectorSimulator(2)
        self.assertAlmostEqual(circuit.two_qubit_concurrence(), 0.0, places=7)

    def test_qubit_limit_is_enforced(self):
        with self.assertRaises(ValueError):
            StateVectorSimulator(13, max_qubits=12)


if __name__ == "__main__":
    unittest.main()
