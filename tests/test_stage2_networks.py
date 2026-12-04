import random
import unittest

from src.stage2_networks import (
    generate_directed_ba,
    generate_directed_er,
    generate_directed_ws,
    validate_directed_network,
)


class Stage2NetworkTests(unittest.TestCase):
    def test_er_reproducible_and_directed(self):
        first = generate_directed_er(40, 6, random.Random(101))
        second = generate_directed_er(40, 6, random.Random(101))
        self.assertEqual(first, second)
        self.assertEqual(validate_directed_network(first, 40), sum(len(v) for v in first.values()))

    def test_ws_reproducible_and_directed(self):
        first = generate_directed_ws(40, 6, 0.10, random.Random(102))
        second = generate_directed_ws(40, 6, 0.10, random.Random(102))
        self.assertEqual(first, second)
        validate_directed_network(first, 40)

    def test_ba_reproducible_and_directed(self):
        first = generate_directed_ba(40, 3, random.Random(103))
        second = generate_directed_ba(40, 3, random.Random(103))
        self.assertEqual(first, second)
        validate_directed_network(first, 40)
        self.assertLess(validate_directed_network(first, 40), 200)

    def test_network_size_200_smoke(self):
        for generator in (
            lambda rng: generate_directed_er(200, 6, rng),
            lambda rng: generate_directed_ws(200, 6, 0.10, rng),
            lambda rng: generate_directed_ba(200, 3, rng),
        ):
            adjacency = generator(random.Random(20261127))
            validate_directed_network(adjacency, 200)


if __name__ == "__main__":
    unittest.main()
