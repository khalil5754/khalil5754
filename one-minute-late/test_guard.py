import json
import unittest
from pathlib import Path

from guard import candidates, guarded, margin
from uncertainty import outcome


class HoldMarginTest(unittest.TestCase):
    def test_cost_and_clock_are_different_limits(self):
        self.assertEqual(margin(10, 600), 20)
        self.assertEqual(margin(10, 480), 19)  # 30 s would break even
        self.assertEqual(margin(20, 600, riders=1), -1)

    def test_margin_matches_every_whole_second(self):
        for gap in (45, 480, 600, 900):
            for riders in (1, 2, 5):
                for wait in (1, 10, 30):
                    for e in range(32):
                        gain = outcome(wait + e, gap, riders)[1]
                        self.assertEqual(margin(wait, gap, riders) >= e, gain > 0)

    def test_forecast_filter_holds_across_walk_errors(self):
        times = json.loads(Path(__file__).with_name("20261222.json").read_text())
        cases = list(candidates(**times))
        self.assertEqual(len(cases), 18)
        for e in range(-15, 16):
            values = list(guarded(cases, 15, e))
            self.assertEqual(len(values), 7)
            self.assertGreaterEqual(min(values), 0)
        self.assertEqual(sum(guarded(cases, 0, 10)), -5080)
