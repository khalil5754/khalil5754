import unittest
from itertools import permutations
from statistics import mean

from replay import fit_pairs
from restore import contrasts, shapley, subset_forecasts


class RestoreTest(unittest.TestCase):
    def test_every_subset_matches_a_direct_refit_with_oldest_rows_removed(self):
        rates = [3, -2, 1, 5, 2, -7, 8, 1, -3, 4]
        base = [(i, i+1) for i in range(5)]
        additions = [(6, 7), (7, 8), (8, 9)]
        forecasts = subset_forecasts(rates, 1.5, base, additions)
        self.assertEqual(len(forecasts), 8)
        for mask, result in enumerate(forecasts):
            chosen = [pair for i, pair in enumerate(additions) if mask & (1 << i)]
            rows = base[len(chosen):] + chosen
            line = fit_pairs([(rates[a], rates[b]) for a, b in rows])
            self.assertAlmostEqual(result, line.predict(1.5))

    def test_subset_weights_match_all_six_orders_with_interactions(self):
        values = [5, 2, 4, 9, 6, 8, 3, 1]
        changes = [[], [], []]
        for order in permutations(range(3)):
            mask = 0
            for i in order:
                new = mask | (1 << i)
                changes[i].append(values[new] - values[mask])
                mask = new
        effects = list(shapley(values))
        for actual, expected in zip(effects, changes, strict=True):
            self.assertAlmostEqual(actual, mean(expected))
        self.assertAlmostEqual(sum(effects), values[-1] - values[0])
        with self.assertRaises(ValueError):
            list(shapley(values[:-1]))

    def test_count_subsets_after_averaging_over_the_same_targets(self):
        results = [(1, ["A", "B"], [2, 1, 4, 3]),
                   (2, ["A", "B"], [0, 3, 4, 1])]
        a, b = contrasts(results)
        self.assertEqual(a, ("A", [-1, 0], [1, -2]))
        self.assertEqual(b, ("B", [2, 1], [3, 0]))
        with self.assertRaises(ValueError):
            list(contrasts(results + [(3, ["B", "A"], [2, 1, 4, 3])]))
