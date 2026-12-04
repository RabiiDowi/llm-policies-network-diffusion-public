import copy
import random
import tempfile
import unittest
from pathlib import Path

from src.stage2_diffusion import (
    PolicyError,
    PolicyTable,
    assign_agents,
    expose,
    generate_directed_network,
    run_fixed_probability,
    run_independent_cascade,
    run_linear_threshold,
    run_llm_policy,
    sample_action,
    validate_probabilities,
)


class Stage2DiffusionTests(unittest.TestCase):
    def setUp(self):
        self.adjacency = {0: {1, 2}, 1: {2}, 2: set()}
        self.agents = assign_agents(3, rng=random.Random(7), threshold_range=(0.5, 0.5))

    def test_probability_validation_and_sampling(self):
        validate_probabilities({"IGNORE": 0.2, "ENGAGE": 0.3, "RESHARE": 0.5})
        with self.assertRaises(PolicyError):
            validate_probabilities({"IGNORE": 0.5, "ENGAGE": 0.5})
        probs = {"IGNORE": 0.0, "ENGAGE": 0.0, "RESHARE": 1.0}
        self.assertEqual(sample_action(probs, random.Random(1)), "RESHARE")

    def test_ignore_and_engage_do_not_expose_neighbors(self):
        chain = {0: {1}, 1: {2}, 2: set()}
        agents = assign_agents(3, rng=random.Random(7), threshold_range=(0.5, 0.5))

        probs_ignore = {"IGNORE": 1.0, "ENGAGE": 0.0, "RESHARE": 0.0}
        result = run_fixed_probability(chain, copy.deepcopy(agents), [0], probs_ignore,
                                       random.Random(3), max_rounds=5)
        self.assertEqual(result.reach, 2)
        self.assertEqual(result.resharing_count, 0)

        probs_engage = {"IGNORE": 0.0, "ENGAGE": 1.0, "RESHARE": 0.0}
        result = run_fixed_probability(chain, copy.deepcopy(agents), [0], probs_engage,
                                       random.Random(3), max_rounds=5)
        self.assertEqual(result.reach, 2)
        self.assertEqual(result.resharing_count, 0)

    def test_reshare_propagates_once_and_tracks_depth(self):
        probs = {"IGNORE": 0.0, "ENGAGE": 0.0, "RESHARE": 1.0}
        result = run_fixed_probability(self.adjacency, copy.deepcopy(self.agents), [0], probs,
                                       random.Random(3), max_rounds=5)
        self.assertEqual(result.reach, 3)
        self.assertEqual(result.cascade_size, 3)
        self.assertEqual(result.resharing_count, 2)
        self.assertEqual(result.max_depth, 1)

    def test_reproducible_network_and_policy_sampling(self):
        first_network = generate_directed_network(20, "scale_free_directed", random.Random(101))
        second_network = generate_directed_network(20, "scale_free_directed", random.Random(101))
        self.assertEqual(first_network, second_network)

        policy = PolicyTable("analysis/stage1_main_v1/policies_raw.json", "raw_empirical")
        first_agents = assign_agents(20, model="llama", prompt="concise", relevance="high", rng=random.Random(5))
        second_agents = assign_agents(20, model="llama", prompt="concise", relevance="high", rng=random.Random(5))
        first = run_llm_policy(first_network, first_agents, [0], policy, random.Random(77), max_rounds=20)
        second = run_llm_policy(second_network, second_agents, [0], policy, random.Random(77), max_rounds=20)
        self.assertEqual(first, second)

    def test_independent_cascade_activation_and_linear_threshold(self):
        ic = run_independent_cascade({0: {1}, 1: set()}, copy.deepcopy(assign_agents(2, rng=random.Random(1))),
                                     [0], edge_probability=1.0, rng=random.Random(1), max_rounds=5)
        self.assertEqual(ic.reach, 2)
        self.assertEqual(ic.cascade_size, 2)
        self.assertEqual(ic.resharing_count, 1)
        self.assertEqual(ic.max_depth, 1)

        lt_adjacency = {0: {2}, 1: {2}, 2: set()}
        lt_agents = assign_agents(3, rng=random.Random(1), threshold_range=(0.5, 0.5))
        lt = run_linear_threshold(lt_adjacency, lt_agents, [0, 1], random.Random(1), max_rounds=5)
        self.assertEqual(lt.reach, 3)
        self.assertEqual(lt.cascade_size, 3)
        self.assertEqual(lt.resharing_count, 1)
        self.assertEqual(lt.max_depth, 1)

    def test_stage1_policy_loading_is_primary_and_sums_to_one(self):
        raw = PolicyTable("analysis/stage1_main_v1/policies_raw.json", "raw_empirical")
        smoothed = PolicyTable("analysis/stage1_main_v1/policies_smoothed.json", "smoothed_sensitivity")
        raw_probabilities = raw.get("llama", "viewer", "concise", "baseline")
        smooth_probabilities = smoothed.get("llama", "viewer", "concise", "baseline")
        validate_probabilities(raw_probabilities)
        validate_probabilities(smooth_probabilities)
        self.assertEqual(raw.source_label, "raw_empirical")
        self.assertEqual(smoothed.source_label, "smoothed_sensitivity")


if __name__ == "__main__":
    unittest.main()
