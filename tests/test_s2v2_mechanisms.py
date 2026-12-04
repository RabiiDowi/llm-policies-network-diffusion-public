import random
import statistics
import unittest

from stage2v2.agents import ROLES
from stage2v2.mechanisms import run_independent_cascade, run_linear_threshold, run_policy
from stage2v2.networks import _freeze, erdos_renyi, watts_strogatz


def chain(n):
    adjacency = [set() for _ in range(n)]
    for i in range(n - 1):
        adjacency[i].add(i + 1)
    return _freeze("chain", n, adjacency, True)


def relabel(graph, perm):
    adjacency = [set() for _ in range(graph.size)]
    for s, targets in enumerate(graph.out_neighbors):
        for t in targets:
            adjacency[perm[s]].add(perm[t])
    return _freeze(graph.topology, graph.size, adjacency, graph.directed)


class PolicyMechanismTests(unittest.TestCase):
    def test_semantics_and_rounds_on_chain(self):
        g = chain(5)
        ones, zeros = [1.0] * 5, [0.0] * 5
        r = run_policy(g, (0,), ones, zeros, [0.5] * 5, 50)
        self.assertEqual((r.reach, r.cascade_size, r.new_propagation_events, r.rounds, r.max_depth),
                         (5, 5, 4, 4, 4))
        r = run_policy(g, (0,), zeros, zeros, [0.5] * 5, 50)  # IGNORE: exposes one hop only
        self.assertEqual((r.reach, r.cascade_size, r.rounds, r.ignore_count), (2, 1, 1, 1))
        r = run_policy(g, (0,), zeros, ones, [0.5] * 5, 50)  # ENGAGE does not propagate
        self.assertEqual((r.reach, r.engage_count), (2, 1))
        isolated = _freeze("x", 1, [set()], True)
        self.assertEqual(run_policy(isolated, (0,), [1.0], [0.0], [0.5], 50).rounds, 0)

    def test_safety_limit_reports_truncation(self):
        g = chain(10)
        r = run_policy(g, (0,), [1.0] * 10, [0.0] * 10, [0.5] * 10, 3)
        self.assertTrue(r.truncated)
        self.assertEqual(r.rounds, 3)
        self.assertFalse(run_policy(g, (0,), [1.0] * 10, [0.0] * 10, [0.5] * 10, 50).truncated)
        self.assertTrue(run_independent_cascade(g, (0,), 1.0, [0.0] * 9, 3).truncated)
        self.assertTrue(run_linear_threshold(g, (0,), [0.5] * 10, 3).truncated)

    def test_monotone_coupling(self):
        g = erdos_renyi(300, 6, random.Random(1))
        u = [random.Random(2).random() for _ in range(300)]
        rng = random.Random(3)
        low = [rng.random() * 0.3 for _ in range(300)]
        high = [p + 0.1 for p in low]
        zeros = [0.0] * 300
        self.assertLessEqual(run_policy(g, (0, 1, 2), low, zeros, u, 500).reach,
                             run_policy(g, (0, 1, 2), high, zeros, u, 500).reach)

    def test_heterogeneous_equals_mean_matched_under_random_roles(self):
        # Protocol §1: random role placement makes role heterogeneity ~ a homogeneous q-bar.
        g = erdos_renyi(400, 6, random.Random(4))
        p_role = {"viewer": 0.05, "socializer": 0.1, "sharer": 0.75, "debater": 0.02}
        qbar = statistics.mean(p_role.values())
        diffs, base = [], []
        for rep in range(300):
            rng = random.Random(1000 + rep)
            roles = list(ROLES) * 100
            rng.shuffle(roles)
            u = [rng.random() for _ in range(400)]
            het = run_policy(g, (0, 1, 2, 3), [p_role[r] for r in roles], [0.0] * 400, u, 500).reach
            v = [rng.random() for _ in range(400)]
            hom = run_policy(g, (0, 1, 2, 3), [qbar] * 400, [0.0] * 400, v, 500).reach
            diffs.append(het - hom)
            base.append(hom)
        self.assertLess(abs(statistics.mean(diffs)), 0.04 * statistics.mean(base))


class ConventionalMechanismTests(unittest.TestCase):
    def test_ic_failed_attempt_exposes_without_activation(self):
        g = chain(3)
        r = run_independent_cascade(g, (0,), 0.5, [0.9, 0.1], 50)
        self.assertEqual((r.reach, r.cascade_size), (2, 1))
        r = run_independent_cascade(g, (0,), 0.5, [0.1, 0.1], 50)
        self.assertEqual((r.reach, r.cascade_size, r.rounds), (3, 3, 2))

    def test_ic_multiple_attempts_from_multiple_sources(self):
        adjacency = [{2}, {2}, set()]
        g = _freeze("v", 3, adjacency, True)
        r = run_independent_cascade(g, (0, 1), 0.5, [0.9, 0.1], 50)  # second source succeeds
        self.assertEqual(r.cascade_size, 3)

    def test_ic_result_independent_of_source_order(self):
        g = erdos_renyi(300, 6, random.Random(5))
        u = [random.Random(6).random() for _ in range(g.arc_count)]
        self.assertEqual(run_independent_cascade(g, (5, 1, 9), 0.2, u, 500),
                         run_independent_cascade(g, (1, 5, 9), 0.2, u, 500))

    def test_lt_synchronous_threshold_rule(self):
        adjacency = [{2}, {2}, set()]
        g = _freeze("v", 3, adjacency, True)
        self.assertEqual(run_linear_threshold(g, (0,), [0, 0, 0.5], 50).cascade_size, 2)
        self.assertEqual(run_linear_threshold(g, (0,), [0, 0, 0.51], 50).cascade_size, 1)
        r = run_linear_threshold(g, (0,), [0, 0, 0.51], 50)
        self.assertEqual(r.reach, 2)  # exposed by an active in-neighbor though not activated

    def test_lt_no_activation_without_active_neighbor(self):
        g = _freeze("x", 3, [{1}, set(), set()], True)
        self.assertEqual(run_linear_threshold(g, (0,), [0.0, 0.0, 0.0], 50).cascade_size, 2)

    def test_lt_thresholds_fixed_within_simulation(self):
        g = watts_strogatz(200, 6, 0.1, random.Random(7))
        thresholds = [random.Random(8).random() * 0.4 for _ in range(200)]
        before = list(thresholds)
        first = run_linear_threshold(g, (0, 50, 100), thresholds, 500)
        self.assertEqual(thresholds, before)
        self.assertEqual(first, run_linear_threshold(g, (0, 50, 100), tuple(thresholds), 500))

    def test_lt_invariant_to_node_relabeling(self):
        # Audit H4: v1 rounds/depth depended on node labels. Synchronous LT must not.
        for seed in range(10):
            g = watts_strogatz(300, 6, 0.1, random.Random(seed))
            rng = random.Random(seed + 100)
            thresholds = [rng.uniform(0.1, 0.35) for _ in range(300)]
            perm = list(range(300))
            random.Random(seed + 200).shuffle(perm)
            g2 = relabel(g, perm)
            t2 = [0.0] * 300
            for node in range(300):
                t2[perm[node]] = thresholds[node]
            seeds = (0, 100, 200)
            a = run_linear_threshold(g, seeds, thresholds, 1000)
            b = run_linear_threshold(g2, tuple(perm[s] for s in seeds), t2, 1000)
            self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
