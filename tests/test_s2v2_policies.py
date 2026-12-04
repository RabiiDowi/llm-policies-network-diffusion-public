import statistics
import unittest

from stage2v2.policies import (DECISIONS, RAW_POLICIES, bootstrap_draw, bootstrap_posts,
                               file_sha256, load_post_counts, plugin_draw, smoothed_draw)


class PolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = (file_sha256(DECISIONS), file_sha256(RAW_POLICIES))
        cls.counts = load_post_counts()

    def test_plugin_equals_exported_policies_and_pooled(self):
        draw = plugin_draw(self.counts)
        self.assertEqual(len(draw.table), 72)
        pooled = draw.pooled()
        self.assertAlmostEqual(pooled["RESHARE"], 3142 / 14400, places=15)
        self.assertEqual(draw.get("mistral", "viewer", "concise", "baseline")["RESHARE"], 0.0)

    def test_bootstrap_shared_post_vector_and_cell_totals(self):
        first = bootstrap_draw(self.counts, 1)
        self.assertTrue(all(sum(c.values()) == 200 for c in first.counts.values()))
        self.assertEqual(bootstrap_posts(1, list(range(1, 11))), bootstrap_posts(1, list(range(1, 11))))
        self.assertNotEqual(first.digest(), bootstrap_draw(self.counts, 2).digest())

    def test_bootstrap_centered_on_plugin(self):
        plugin = plugin_draw(self.counts).get("llama", "sharer", "concise", "high")["RESHARE"]
        values = [bootstrap_draw(self.counts, b).get("llama", "sharer", "concise", "high")["RESHARE"]
                  for b in range(1, 401)]
        self.assertAlmostEqual(statistics.mean(values), plugin, delta=0.02)
        self.assertGreater(statistics.stdev(values), 0.0)

    def test_pooled_mean_of_cells_equals_count_pooling_for_raw(self):
        draw = plugin_draw(self.counts)
        for action, count in (("IGNORE", 4591), ("ENGAGE", 6667), ("RESHARE", 3142)):
            self.assertAlmostEqual(draw.pooled()[action], count / 14400, places=14)

    def test_shared_post_vector_reconstructs_every_cell(self):
        for b in (1, 2, 500):
            draw = bootstrap_draw(self.counts, b)
            for key, counter in draw.counts.items():
                for action in ("IGNORE", "ENGAGE", "RESHARE"):
                    self.assertEqual(counter[action], sum(self.counts[p][key][action] for p in draw.sampled_posts))

    def test_topic_cluster_bootstrap_moves_shared_topics_together(self):
        from stage2v2.agents import load_topics
        _, post_topic = load_topics()
        for b in range(1, 50):
            sampled = bootstrap_draw(self.counts, b, cluster="topic", post_topic=post_topic).sampled_posts
            self.assertEqual(sampled.count(1), sampled.count(7))
            self.assertEqual(sampled.count(2), sampled.count(10))

    def test_smoothed_sensitivity_has_no_zeros(self):
        smoothed = smoothed_draw()
        self.assertGreater(smoothed.get("mistral", "viewer", "concise", "baseline")["RESHARE"], 0.0)

    def test_stage1_files_unchanged(self):
        plugin_draw(self.counts)
        self.assertEqual(self.before, (file_sha256(DECISIONS), file_sha256(RAW_POLICIES)))


if __name__ == "__main__":
    unittest.main()
