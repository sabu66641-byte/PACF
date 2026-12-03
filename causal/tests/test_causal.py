import unittest

from pacf_causal import CausalDataFabric


class CausalTests(unittest.TestCase):
    def setUp(self):
        self.graph = CausalDataFabric()
        self.graph.add_node("input", version="v1")
        self.graph.add_node("stage-a")
        self.graph.add_node("stage-b")
        self.graph.add_node("stage-c")
        self.graph.add_node("unrelated")
        self.graph.add_dependency("input", "stage-a")
        self.graph.add_dependency("input", "stage-c")
        self.graph.add_dependency("stage-a", "stage-b")

    def test_impact_radius_propagates_transitively(self):
        result = self.graph.impact_radius(("input",))
        self.assertEqual(result.affected_nodes, ("stage-a", "stage-b", "stage-c"))
        self.assertFalse(result.requires_full_recompute)

    def test_unknown_node_forces_full_recompute(self):
        self.assertTrue(CausalDataFabric().impact_radius(("unknown",)).requires_full_recompute)

    def test_cycles_are_rejected(self):
        with self.assertRaises(ValueError):
            self.graph.add_dependency("stage-b", "input")

    def test_recompute_frontier_returns_safe_topological_order(self):
        result = self.graph.recompute_frontier(("input",))
        self.assertEqual(result.first_wave, ("stage-a", "stage-c"))
        self.assertEqual(result.recompute_order, ("stage-a", "stage-b", "stage-c"))
        self.assertFalse(result.requires_full_recompute)

    def test_versioned_change_uses_compare_and_swap_and_increments_sequence(self):
        result = self.graph.record_change("input", expected_previous_version="v1", new_version="v2")
        self.assertEqual(result.change_sequence, 1)
        self.assertEqual(self.graph.current_version("input"), "v2")
        self.assertEqual(result.recompute_order, ("stage-a", "stage-b", "stage-c"))

    def test_stale_change_history_forces_full_recompute_without_mutation(self):
        result = self.graph.record_change("input", expected_previous_version="stale", new_version="v3")
        self.assertTrue(result.requires_full_recompute)
        self.assertEqual(result.reason, "stale_or_unknown_version_history")
        self.assertEqual(self.graph.current_version("input"), "v1")



if __name__ == "__main__":
    unittest.main()
