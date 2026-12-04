import itertools
import unittest

from stage2v2.streams import edge_uniforms, graph_key, node_uniforms, stream_seed, thresholds


class StreamTests(unittest.TestCase):
    def test_no_collisions_over_full_primary_grid(self):
        seeds = set()
        count = 0
        for topology, size, realization, draw in itertools.product(
                ("er", "ws", "ba", "er_directed"), (200, 1000), range(20), range(41)):
            for purpose in ("node_uniforms", "edge_uniforms", "thresholds"):
                seeds.add(stream_seed(purpose, replicate=draw, **graph_key(topology, size, realization)))
                count += 1
            if draw == 0:
                for purpose in ("graph", "seeds", "roles", "interests"):
                    seeds.add(stream_seed(purpose, **graph_key(topology, size, realization)))
                    count += 1
        self.assertEqual(len(seeds), count)

    def test_key_order_irrelevant_and_values_reproducible(self):
        self.assertEqual(stream_seed("graph", topology="er", size=200, realization=3),
                         stream_seed("graph", realization=3, size=200, topology="er"))
        g = graph_key("er", 200, 3)
        self.assertEqual(node_uniforms(g, 1, 50), node_uniforms(g, 1, 50))
        self.assertNotEqual(node_uniforms(g, 1, 50), node_uniforms(g, 2, 50))

    def test_uniforms_do_not_depend_on_arm(self):
        # The API has no arm argument at all: arms cannot perturb the CRN streams.
        g = graph_key("ba", 1000, 0)
        self.assertEqual(len(node_uniforms(g, 0, 1000)), 1000)
        self.assertEqual(len(edge_uniforms(g, 0, 10)), 10)
        self.assertTrue(all(0 <= t <= 1 for t in thresholds(g, 0, 100)))

    def test_unknown_purpose_rejected(self):
        with self.assertRaises(ValueError):
            stream_seed("arm_specific", x=1)


if __name__ == "__main__":
    unittest.main()
