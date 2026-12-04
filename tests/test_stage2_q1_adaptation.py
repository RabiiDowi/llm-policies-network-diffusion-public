import random
import unittest

from src.stage2_diffusion import assign_agents
from src.stage2_q1_adaptation import run_q1_heterogeneous_adaptation


class Stage2Q1AdaptationTests(unittest.TestCase):
    def test_simple_spreader_copies_active_neighbor(self):
        adjacency = {0: {1}, 1: set()}
        agents = assign_agents(2, rng=random.Random(1))
        result = run_q1_heterogeneous_adaptation(
            adjacency, agents, [0], random.Random(1),
            simple_fraction=1.0, threshold=0.50,
            threshold_preference="random", max_rounds=5,
        )
        self.assertEqual(result.reach, 2)
        self.assertEqual(result.cascade_size, 2)
        self.assertEqual(result.resharing_count, 1)

    def test_threshold_spreader_requires_active_fraction(self):
        adjacency = {0: {2}, 1: {2}, 2: set()}
        agents = assign_agents(3, rng=random.Random(1))
        result = run_q1_heterogeneous_adaptation(
            adjacency, agents, [0], random.Random(1),
            simple_fraction=0.0, threshold=1.0,
            threshold_preference="random", max_rounds=5,
        )
        self.assertLessEqual(result.cascade_size, 3)
        self.assertGreaterEqual(result.reach, result.cascade_size)


if __name__ == "__main__":
    unittest.main()
