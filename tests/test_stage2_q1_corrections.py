"""Regression tests for the audit H7 corrections to the Q1 adaptation."""

import random
import unittest

from src.stage2_diffusion import assign_agents
from src.stage2_q1_adaptation import run_q1_heterogeneous_adaptation as q1


class Q1CorrectionTests(unittest.TestCase):
    def test_theta_zero_needs_an_active_neighbor(self):
        adjacency = {0: set(), 1: set(), 2: {3}, 3: set()}
        result = q1(adjacency, assign_agents(4, rng=random.Random(1)), [0], random.Random(1),
                    simple_fraction=0.0, threshold=0.0)
        self.assertEqual(result.cascade_size, 1)

    def test_strictly_above_threshold(self):
        adjacency = {0: {2}, 1: {2}, 2: set()}
        at = q1(adjacency, assign_agents(3, rng=random.Random(1)), [0], random.Random(1),
                simple_fraction=0.0, threshold=0.5)
        self.assertEqual(at.cascade_size, 1)   # fraction 0.5 is not above 0.5
        above = q1(adjacency, assign_agents(3, rng=random.Random(1)), [0], random.Random(1),
                   simple_fraction=0.0, threshold=0.49)
        self.assertEqual(above.cascade_size, 2)

    def test_simple_spreaders_run_to_absorption(self):
        adjacency = {i: {10} for i in range(10)}
        adjacency[10] = set()
        activated = 0
        for trial in range(300):
            result, truncated = q1(adjacency, assign_agents(11, rng=random.Random(trial)), [0],
                                   random.Random(trial), simple_fraction=1.0, threshold=0.5,
                                   report_truncation=True)
            self.assertFalse(truncated)
            activated += result.cascade_size == 2
        self.assertEqual(activated, 300)  # v1 stopped early and activated node 10 in ~10% of runs

    def test_no_out_neighbor_fallback(self):
        adjacency = {0: set(), 1: {0}}   # node 1 has no in-neighbours; seed 0 must not influence it
        result = q1(adjacency, assign_agents(2, rng=random.Random(1)), [0], random.Random(1),
                    simple_fraction=1.0, threshold=0.5)
        self.assertEqual(result.cascade_size, 1)

    def test_reach_counts_exposed_inactive_nodes(self):
        adjacency = {0: {1, 2}, 1: set(), 2: set(), 3: {1, 2}, 4: {1, 2}}
        result = q1(adjacency, assign_agents(5, rng=random.Random(1)), [0], random.Random(1),
                    simple_fraction=0.0, threshold=0.5)
        self.assertEqual((result.cascade_size, result.reach), (1, 3))

    def test_safety_limit_reports_truncation(self):
        adjacency = {i: {10} for i in range(10)}
        adjacency[10] = set()
        _, truncated = q1(adjacency, assign_agents(11, rng=random.Random(5)), [0], random.Random(5),
                          simple_fraction=1.0, threshold=0.5, max_rounds=0, report_truncation=True)
        self.assertTrue(truncated)

    def test_degree_proportional_placement(self):
        adjacency = {0: set(range(1, 30))}
        adjacency.update({i: {0} for i in range(1, 30)})
        hub_threshold = 0
        for trial in range(200):
            agents = assign_agents(30, rng=random.Random(trial))
            result = q1(adjacency, agents, [5], random.Random(trial), simple_fraction=0.9,
                        threshold=0.99, threshold_preference="threshold_proportional_to_degree")
            hub_threshold += result.cascade_size == 1 or not agents[0].reshared
        self.assertGreater(hub_threshold, 200 * 0.3)  # hub (half of all degree) is often a TBS


if __name__ == "__main__":
    unittest.main()
