import unittest
from itertools import product

from stale import best_alert, compare, losses


class StaleTest(unittest.TestCase):
    def test_against_every_policy_on_a_small_bus(self):
        table = {0: (8, 4), 1: (3, -1), 2: (1, -3), 3: (-2, -7)}
        bands = {"low": (0, 1), "high": (1, 2, 3)}
        counts = {n: (n,) for n in table}

        for down, up in product(range(4), repeat=2):
            def cost(signals, policy):
                return max(max(0, -gain if hold else gain)
                           for readings, hold in zip(signals.values(), policy)
                           for reading in readings for actual in table
                           if -down <= actual - reading <= up
                           for gain in table[actual])

            def optimum(signals):
                return min(cost(signals, p) for p in product((False, True), repeat=len(signals)))

            result = compare(table, down, up, bands)
            self.assertEqual(result.icons, optimum(bands))
            self.assertEqual(result.count, optimum(counts))
            choices = [(cost(counts, [n <= k for n in table]), k) for k in range(-1, 4)]
            self.assertEqual((result.alert, result.cutoff), min(choices))

    def test_threshold_need_not_match_an_unrestricted_count_policy(self):
        table = {0: (2,), 1: (-5,), 2: (3,)}
        result = compare(table, 0, 0, {"all": range(3)})
        self.assertEqual(result.count, 0)
        self.assertEqual(result.alert, 3)
        self.assertEqual(best_alert([(0, 3), (0, 2)]), (0, 1))
        self.assertEqual(best_alert([(0, 0), (3, 0)]), (0, -1))

    def test_invalid_coverage_or_error_bounds(self):
        with self.assertRaises(ValueError):
            losses({0: (1,), 2: (-1,)}, 0, 0)
        with self.assertRaises(ValueError):
            losses({0: (1,)}, 0, -1)
        with self.assertRaises(ValueError):
            compare({0: (1,), 1: (-1,)}, 0, 1, {"low": [0]})
