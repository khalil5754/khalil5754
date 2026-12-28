import unittest
from statistics import median

from median_swaps import median_forecasts, middle, paired_effects
from robust import median_line


class MedianSwapTest(unittest.TestCase):
    def test_every_selection_including_ties_and_empty_slopes(self):
        slopes = [-5, -3, -3, 0, 1, 2, 2, 6, 9]
        for mask in range(1 << len(slopes)):
            kept = [s for i, s in enumerate(slopes) if mask & (1 << i)]
            self.assertEqual(middle(slopes, mask), median(kept) if kept else 0)

    def test_every_subset_matches_direct_theil_sen(self):
        base = [(i, i + 1) for i in range(8)]
        additions = [(i, i + 1) for i in range(9, 14)]
        for rates in ([1, 1, 3, 5, 4, 1, 2, -6, 4, 2, 9, 8, -2, 4, 6],
                      [3] * 14 + [7]):
            actual = median_forecasts(rates, 2.5, base, additions)
            self.assertEqual(len(actual), 32)
            for mask, forecast in enumerate(actual):
                selected = [p for i, p in enumerate(additions) if mask & (1 << i)]
                pairs = base[len(selected):] + selected
                expected = median_line([(rates[a], rates[b]) for a, b in pairs])
                self.assertEqual(forecast, expected.predict(2.5))

    def test_compare_interactions_on_matched_dates_and_backgrounds(self):
        def row(month, movement, error):
            return month, ([], [], movement), ([], [], error)

        least = [row("2021-02", [10, 20], [2, 4])]
        robust = [row("2021-02", [1, 3], [4, 2])]
        self.assertEqual(paired_effects(least, robust), [("2021-02", [-9, -17], [2, -2])])
        for mismatch in ([], [row("2021-03", [1, 3], [4, 2])], [row("2021-02", [1], [4, 2])]):
            with self.assertRaises(ValueError):
                paired_effects(least, mismatch)
