import random
import unittest

from stage2v2.networks import barabasi_albert, erdos_renyi, generate, validate_graph, watts_strogatz


class NetworkTests(unittest.TestCase):
    def check_undirected(self, graph, expected_mean, tolerance):
        validate_graph(graph)
        self.assertFalse(graph.directed)
        mean = graph.arc_count / graph.size
        self.assertAlmostEqual(mean, expected_mean, delta=tolerance)
        self.assertEqual(graph.out_neighbors, graph.in_neighbors)

    def test_er_undirected_density(self):
        means = [erdos_renyi(1000, 6, random.Random(s)).arc_count / 1000 for s in range(5)]
        self.assertAlmostEqual(sum(means) / 5, 6.0, delta=0.15)
        self.check_undirected(erdos_renyi(200, 6, random.Random(1)), 6.0, 0.6)

    def test_ws_exact_degree_sum_and_rewiring(self):
        lattice = watts_strogatz(200, 6, 0.0, random.Random(1))
        self.assertTrue(all(len(n) == 6 for n in lattice.out_neighbors))
        graph = watts_strogatz(1000, 6, 0.10, random.Random(2))
        self.check_undirected(graph, 6.0, 1e-9)  # rewiring preserves edge count exactly
        lattice_edges = {(i, (i + j) % 1000) for i in range(1000) for j in (1, 2, 3)}
        kept = sum(1 for i, j in lattice_edges if j in graph.out_neighbors[i])
        self.assertAlmostEqual(1 - kept / 3000, 0.10, delta=0.03)

    def test_ba_density_not_dag_heavy_tail(self):
        graph = barabasi_albert(1000, 3, random.Random(3))
        self.check_undirected(graph, 6.0, 0.05)
        self.assertEqual(graph.arc_count, 2 * (6 + 3 * (1000 - 4)))
        self.assertGreater(max(graph.degree(n) for n in range(1000)), 30)
        self.assertGreaterEqual(min(graph.degree(n) for n in range(1000)), 3)
        self.assertEqual(graph.largest_component_size(), 1000)

    def test_directed_er_sensitivity(self):
        graph = generate("er_directed", 1000, random.Random(4), {"mean_out_degree": 6})
        self.assertTrue(graph.directed)
        reciprocity = sum(1 for s in range(1000) for t in graph.out_neighbors[s]
                          if s in graph.out_neighbors[t]) / graph.arc_count
        self.assertLess(reciprocity, 0.05)

    def test_reproducible(self):
        for topology, params in (("er", {"mean_degree": 6}),
                                 ("ws", {"degree": 6, "rewiring_probability": 0.1}),
                                 ("ba", {"attachments": 3})):
            self.assertEqual(generate(topology, 200, random.Random(9), params),
                             generate(topology, 200, random.Random(9), params))

    def test_csr_offsets(self):
        graph = erdos_renyi(100, 6, random.Random(5))
        self.assertEqual(graph.arc_offsets[-1], sum(len(t) for t in graph.out_neighbors))


if __name__ == "__main__":
    unittest.main()
