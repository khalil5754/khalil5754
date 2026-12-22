import json
import unittest
from pathlib import Path

from downstream import connections, select
from walk_mix import break_even, comparisons, totals


class WalkMixTest(unittest.TestCase):
    def setUp(self):
        self.times = json.loads(Path(__file__).with_name("20261222.json").read_text())

    def test_tie_at_endpoint_and_no_crossing(self):
        self.assertEqual(break_even(9, -3), 0.75)
        self.assertEqual(break_even(9, 0), 1)
        self.assertIsNone(break_even(9, 3))
        with self.assertRaises(ValueError):
            break_even(0, -3)

    def test_snapshot_thresholds(self):
        rows = comparisons(**self.times, errors=(10, 15, 20, 21))
        observed = [[None if p is None else round(100 * p, 1) for p in shares]
                    for _, *shares in rows]
        self.assertEqual(observed, [[None, None, None], [88.1, None, None],
                                    [65.5, 81.1, 87.3], [31.7, 41.0, 44.9]])

    def test_fixed_rules_over_one_hundred_repetitions(self):
        cases = list(connections(**self.times))
        rules = [list(select(cases, 15, rate)) for rate in (0, 5)] + [[]]
        # With 40 longer walks, one more second changes which rule wins.
        # With 45 timeouts per connection, both lose to on-time departure.
        for count, error, winner in ((40, 20, 7), (40, 21, 5), (45, 21, 0)):
            savings = {
                len(rule): (100 - count) * totals(rule, 0) + count * totals(rule, error)
                for rule in rules
            }
            self.assertEqual(max(savings, key=savings.get), winner)
