import random
import unittest

from src.stage2_diffusion import (
    assign_agents,
    run_fixed_probability,
    run_independent_cascade,
    run_linear_threshold,
)


class Stage2FairnessTests(unittest.TestCase):
    def test_metric_definitions_are_consistent_across_models(self):
        adjacency = {0: {1}, 1: set(), 2: set()}
        homogeneous = run_fixed_probability(
            adjacency,
            assign_agents(3, rng=random.Random(1)),
            [0],
            {"IGNORE": 1.0, "ENGAGE": 0.0, "RESHARE": 0.0},
            random.Random(1),
            max_rounds=5,
        )
        ic = run_independent_cascade(
            adjacency,
            assign_agents(3, rng=random.Random(1)),
            [0],
            edge_probability=0.0,
            rng=random.Random(1),
            max_rounds=5,
        )
        lt = run_linear_threshold(
            adjacency,
            assign_agents(3, rng=random.Random(1), threshold_range=(0.5, 0.5)),
            [0],
            random.Random(1),
            max_rounds=5,
        )

        for result in (homogeneous, ic, lt):
            self.assertGreaterEqual(result.reach, result.cascade_size)
            self.assertEqual(result.exposed_count, result.reach)
            self.assertEqual(result.propagating_count, result.cascade_size)

        self.assertEqual(homogeneous.reach, 2)
        self.assertEqual(homogeneous.cascade_size, 1)
        self.assertEqual(homogeneous.resharing_count, 0)
        self.assertEqual(ic.reach, 2)
        self.assertEqual(ic.cascade_size, 1)
        self.assertEqual(ic.resharing_count, 0)
        self.assertEqual(lt.reach, 2)
        self.assertEqual(lt.cascade_size, 2)
        self.assertEqual(lt.resharing_count, 1)

    def test_fixed_network_seed_and_agent_assignment_are_reusable(self):
        adjacency = {0: {1, 2}, 1: {2}, 2: set()}
        seeds = [0]
        first = assign_agents(3, rng=random.Random(99), threshold_range=(0.20, 0.50))
        second = assign_agents(3, rng=random.Random(99), threshold_range=(0.20, 0.50))
        self.assertEqual(first, second)

        ic1 = run_independent_cascade(adjacency, first, seeds, 0.5, random.Random(123), 5)
        ic2 = run_independent_cascade(adjacency, second, seeds, 0.5, random.Random(123), 5)
        self.assertEqual(ic1, ic2)

    def test_ic_failed_edges_expose_but_do_not_activate(self):
        result = run_independent_cascade(
            {0: {1}, 1: set()},
            assign_agents(2, rng=random.Random(1)),
            [0],
            edge_probability=0.0,
            rng=random.Random(1),
            max_rounds=5,
        )
        self.assertEqual(result.reach, 2)
        self.assertEqual(result.cascade_size, 1)
        self.assertEqual(result.resharing_count, 0)


if __name__ == "__main__":
    unittest.main()
