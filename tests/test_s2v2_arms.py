import copy
import itertools
import random
import unittest

from stage2v2.agents import ROLES, load_topics
from stage2v2.arms import (compute_plan, enumerate_arms, graph_layer_cells, load_config,
                           matched_probabilities, node_probabilities, policy_layer_cells,
                           shapley_coalitions, shapley_cells, verify_plan)
from stage2v2.calibration import calibrate_ic
from stage2v2.policies import load_post_counts, plugin_draw


class ArmTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = load_config()
        cls.topics, _ = load_topics()
        cls.policy = plugin_draw(load_post_counts())

    def test_matrix_and_counts_verified_programmatically(self):
        plan = verify_plan(self.config, self.topics)
        self.assertEqual(plan["primary_arms"], 39)
        families = {}
        for arm in enumerate_arms(self.config):
            families[arm["family"]] = families.get(arm["family"], 0) + 1
        self.assertEqual(families, {"homogeneous_pooled": 1, "role_only": 6, "uniform_relevance": 12,
                                    "per_agent": 6, "matched_role_only": 6, "matched_per_agent": 6,
                                    "ic": 1, "lt": 1})
        # 15 placement-invariant + (6 + 12) x 3 placements + 6 x 8 topics x 3 placements
        self.assertEqual(plan["runs_per_graph_layer_unit"], 15 + 18 * 3 + 6 * 8 * 3)
        self.assertEqual(plan["graph_layer_runs"], 213 * 120 * 10)
        self.assertEqual(plan["runs_per_policy_layer_unit"], 13 + 18 * 3 + 6 * 3)
        self.assertEqual(plan["shapley_runs_per_graph_layer_unit"], 12 * 15 * 3)

    def test_cells_unique(self):
        cells = graph_layer_cells(self.config, self.topics)
        keys = [(arm["id"], placement, topic) for arm, placement, topic in cells]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertTrue(all(arm["family"] not in ("ic", "lt")
                            for arm, _, _ in policy_layer_cells(self.config, self.topics[0])))
        self.assertEqual(len(shapley_coalitions()), 15)
        shapley = shapley_cells(self.config, self.topics[0])
        self.assertEqual(len({(a["id"], tuple(sorted(c)), p) for a, c, p, _ in shapley}), len(shapley))

    def test_policy_replicates_must_have_graph_layer_references(self):
        from stage2v2.scenarios import verify_all
        bad = copy.deepcopy(self.config)
        bad["uncertainty"]["policy_layer"]["replicates"] = [0, 1, 2, 10]
        with self.assertRaises(ValueError):
            verify_all(bad, self.topics)

    def test_mismatched_expected_counts_rejected(self):
        bad = copy.deepcopy(self.config)
        bad["expected_counts"]["graph_layer_runs"] = 252000
        with self.assertRaises(ValueError):
            verify_plan(bad, self.topics)

    def test_node_probabilities(self):
        arms = {arm["id"]: arm for arm in enumerate_arms(self.config)}
        roles = list(ROLES) * 25
        relevance = ["high" if i % 8 == 0 else "low" for i in range(100)]
        reshare, _ = node_probabilities(arms["per_agent:qwen:concise"], self.policy, roles, relevance)
        self.assertEqual(reshare[0], self.policy.get("qwen", "viewer", "concise", "high")["RESHARE"])
        self.assertEqual(reshare[4], self.policy.get("qwen", "viewer", "concise", "low")["RESHARE"])
        reshare, _ = node_probabilities(arms["uniform_relevance:llama:detailed:low"], self.policy, roles, None)
        self.assertEqual(reshare[2], self.policy.get("llama", "sharer", "detailed", "low")["RESHARE"])
        matched = matched_probabilities(arms["matched_per_agent:qwen:concise"], self.policy, 1, 8)
        expected = sum(self.policy.get("qwen", r, "concise", "high")["RESHARE"] / 8
                       + self.policy.get("qwen", r, "concise", "low")["RESHARE"] * 7 / 8 for r in ROLES) / 4
        self.assertAlmostEqual(matched["RESHARE"], expected, places=15)
        self.assertAlmostEqual(sum(matched.values()), 1.0, places=12)

    def test_shapley_reference_policies(self):
        arm = {"id": "role_only:llama:concise", "family": "role_only", "model": "llama", "prompt": "concise"}
        roles = list(ROLES)
        reshare, engage = node_probabilities(arm, self.policy, roles, None, coalition=frozenset({"sharer"}))
        self.assertEqual(reshare[0], 0.0)
        self.assertEqual(reshare[2], self.policy.get("llama", "sharer", "concise", "baseline")["RESHARE"])
        reshare, _ = node_probabilities(arm, self.policy, roles, None, coalition=frozenset(),
                                        reference="mean_matched")
        self.assertEqual(len(set(reshare)), 1)

    def test_ic_calibration_on_small_heldout_graphs(self):
        config = copy.deepcopy(self.config)
        config["comparators"]["independent_cascade"]["reach_matched"].update(
            {"calibration_realizations": [1000, 1001], "calibration_replicates": 2, "bisection_iterations": 20})
        result = calibrate_ic(config, "er", 200, self.topics, self.policy)
        self.assertLess(abs(result["achieved_mean_reach"] - result["target_mean_reach"]),
                        0.05 * result["target_mean_reach"])
        self.assertGreater(result["reach_matched_probability"], 0.0)
        config["comparators"]["independent_cascade"]["reach_matched"]["calibration_realizations"] = [3]
        with self.assertRaises(ValueError):
            calibrate_ic(config, "er", 200, self.topics, self.policy)


if __name__ == "__main__":
    unittest.main()
