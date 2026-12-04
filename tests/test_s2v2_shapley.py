import random
import unittest

from stage2v2.agents import ROLES
from stage2v2.shapley import all_coalitions, efficiency_gap, shapley_values


class ShapleyTests(unittest.TestCase):
    def test_additive_game_recovers_weights(self):
        weights = dict(zip(ROLES, (1.0, 2.0, 5.0, 0.5)))
        value = {c: sum(weights[r] for r in c) for c in all_coalitions()}
        for role, phi in shapley_values(value).items():
            self.assertAlmostEqual(phi, weights[role])

    def test_efficiency_symmetry_null_player(self):
        rng = random.Random(1)
        base = {c: rng.random() for c in all_coalitions(("viewer", "socializer", "sharer"))}
        value = {c: base[c - {"debater"}] for c in all_coalitions()}  # debater is a null player
        phi = shapley_values(value)
        self.assertAlmostEqual(phi["debater"], 0.0)
        self.assertAlmostEqual(efficiency_gap(phi, value), 0.0)
        symmetric = {c: len(c) ** 2 for c in all_coalitions()}
        values = set(round(v, 12) for v in shapley_values(symmetric).values())
        self.assertEqual(len(values), 1)

    def test_missing_coalition_rejected(self):
        value = {c: 1.0 for c in all_coalitions()[:-1]}
        with self.assertRaises(ValueError):
            shapley_values(value)


if __name__ == "__main__":
    unittest.main()
