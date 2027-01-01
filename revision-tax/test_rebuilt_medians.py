import unittest
from fractions import Fraction
from itertools import product

from precision import bounds
from rebuilt_medians import median_paths, rebuild
from selector import choose


class RebuiltMedianTest(unittest.TestCase):
    def test_revision_keeps_the_original_reference_months(self):
        def vintage(values):
            return {f"2020-{j:02}": n for j, n in enumerate(values, 1)}

        # Original rates 0, 1, 2 become 0, 2, 1. Newest growth is 100%.
        first = vintage([10000, 10000, 10100, 10302])
        second = vintage([10000, 10000, 10200, 10302, 20604])
        self.assertEqual(median_paths([first, second], 2), [[1, 1], [2]])
        second["2020-04"] = 10300
        self.assertEqual(median_paths([first, second], 2)[0][1], Fraction(50, 51))
        del second["2020-02"]
        with self.assertRaises(ValueError):
            median_paths([first, second], 2)

    def test_use_latest_public_median_and_exclude_the_test_outcome(self):
        for future in (-100, 100):
            flags, lead = rebuild([0, 10, 0, future], [[0, 0, 0, future]], 1, 1)
            self.assertEqual(flags, [False])
            self.assertEqual(lead, bounds([0, 10, 0], [False]))
            flags, lead = rebuild([0, 10, 0, future], [[0, 0, 10, future]], 1, 1)
            self.assertEqual(flags, [True])
            self.assertEqual(lead.printed, 0)
            self.assertTrue(lead.uncertain)
        with self.assertRaises(ValueError):
            rebuild([0, 10, 0], [[0, 10]], 1, 1)

    def test_mixed_vintages_cover_temporary_switches_and_rounding(self):
        rates = [0, 10, 20, 5]
        # The first choice switches and returns. The second is tied at
        # printed precision and can switch within the rounding intervals.
        paths = [[0, 10, 0, 0], [15, 15, 15]]
        decisions, lead = rebuild(rates, paths, 2, 2)
        self.assertEqual(decisions, [False, False])
        for m, n in product(*paths):
            flags = [choose(0, 10, m), choose(10, 20, n)]
            case = bounds(rates, flags)
            self.assertLessEqual(lead.low, case.low)
            self.assertGreaterEqual(lead.high, case.high)
        self.assertEqual(lead, bounds(rates, decisions, unknown={0, 1}))
