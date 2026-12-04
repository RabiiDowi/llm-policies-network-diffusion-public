import random
import statistics
import unittest
from collections import Counter

from stage2v2.agents import (PLACEMENTS, ROLES, assign_interests, assign_roles, load_topics,
                             relevance_map, seed_count, select_seeds)
from stage2v2.networks import barabasi_albert, erdos_renyi
from stage2v2.streams import graph_key


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.graph = barabasi_albert(1000, 3, random.Random(1))
        self.key = graph_key("ba", 1000, 0)

    def test_topics(self):
        topics, post_topic = load_topics()
        self.assertEqual(len(topics), 8)
        self.assertEqual(post_topic[1], post_topic[7])
        self.assertEqual(post_topic[2], post_topic[10])

    def test_seed_protocol(self):
        self.assertEqual(seed_count(200, 0.02, 3), 4)
        self.assertEqual(seed_count(1000, 0.02, 3), 20)
        self.assertEqual(seed_count(200, 0.01, 3), 3)
        seeds = select_seeds(self.graph, self.key)
        self.assertEqual(len(seeds), 20)
        top10 = sorted(range(1000), key=lambda n: -self.graph.degree(n))[:10]
        threshold = self.graph.degree(top10[-1])
        self.assertGreaterEqual(sum(self.graph.degree(s) >= threshold for s in seeds), 10)
        self.assertEqual(seeds, select_seeds(self.graph, self.key))

    def test_balanced_roles_every_placement(self):
        for placement in PLACEMENTS:
            roles = assign_roles(self.graph, self.key, placement)
            self.assertEqual(Counter(roles), {role: 250 for role in ROLES})

    def test_placement_degree_ordering(self):
        def mean_degree(roles, role):
            return statistics.mean(self.graph.degree(n) for n in range(1000) if roles[n] == role)
        random_roles = assign_roles(self.graph, self.key, "random")
        hub = assign_roles(self.graph, self.key, "sharer_hub")
        periphery = assign_roles(self.graph, self.key, "sharer_periphery")
        self.assertGreater(mean_degree(hub, "sharer"), 2 * mean_degree(random_roles, "sharer"))
        self.assertLessEqual(mean_degree(periphery, "sharer"), mean_degree(random_roles, "sharer"))
        cutoff = sorted((self.graph.degree(n) for n in range(1000)), reverse=True)[249]
        self.assertTrue(all(self.graph.degree(n) >= cutoff for n in range(1000) if hub[n] == "sharer"))

    def test_random_roles_differ_between_graphs(self):
        other = erdos_renyi(1000, 6, random.Random(2))
        self.assertNotEqual(assign_roles(self.graph, self.key, "random"),
                            assign_roles(other, graph_key("ba", 1000, 1), "random"))

    def test_relevance_prevalence(self):
        topics, _ = load_topics()
        interests = assign_interests(self.key, 1000, topics, 1)
        shares = [relevance_map(interests, t).count("high") / 1000 for t in topics]
        self.assertAlmostEqual(sum(shares), 1.0, places=12)  # each agent high for exactly one topic
        for share in shares:
            self.assertAlmostEqual(share, 1 / 8, delta=0.04)
        two = assign_interests(self.key, 1000, topics, 2)
        self.assertAlmostEqual(sum(relevance_map(two, t).count("high") for t in topics) / 1000, 2.0)


if __name__ == "__main__":
    unittest.main()
