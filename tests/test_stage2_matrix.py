import unittest

from src.stage2_runner import enumerate_primary_variants


class Stage2MatrixTestsV2(unittest.TestCase):
    def test_exactly_twenty_one_unique_primary_variants(self):
        variants = enumerate_primary_variants()
        ids = [variant["id"] for variant in variants]
        self.assertEqual(len(variants), 21)
        self.assertEqual(len(set(ids)), 21)

    def test_variant_families_and_model_prompt_context_coverage(self):
        variants = enumerate_primary_variants()
        families = {}
        for variant in variants:
            families[variant["family"]] = families.get(variant["family"], 0) + 1
        self.assertEqual(families, {
            "homogeneous": 1,
            "role_only_llm": 6,
            "context_aware_llm": 12,
            "independent_cascade": 1,
            "linear_threshold": 1,
        })
        role = [v for v in variants if v["family"] == "role_only_llm"]
        context = [v for v in variants if v["family"] == "context_aware_llm"]
        self.assertEqual({v["model"] for v in role}, {"llama", "mistral", "qwen"})
        self.assertEqual({v["prompt"] for v in role}, {"concise", "detailed"})
        self.assertEqual({v["model"] for v in context}, {"llama", "mistral", "qwen"})
        self.assertEqual({v["prompt"] for v in context}, {"concise", "detailed"})
        self.assertEqual({v["relevance"] for v in context}, {"high", "low"})


if __name__ == "__main__":
    unittest.main()
