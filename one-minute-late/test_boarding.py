import json
import unittest
from pathlib import Path

from boarding import compare, departure, savings
from downstream import connections, select
from walk_mix import totals


class BoardingTest(unittest.TestCase):
    def test_cutoff_includes_the_last_feasible_start(self):
        self.assertEqual(departure(27, 3, "finish"), (30, True))
        self.assertEqual(departure(28, 3, "finish"), (27, False))
        self.assertEqual(departure(30, 3, "start"), (33, True))
        self.assertEqual(departure(31, 3, "start"), (30, False))

    def test_refuse_invalid_inputs(self):
        for args in [(0, 3, "start"), (5, -1, "finish"), (5, 31, "finish"),
                     (5, 3, "unknown")]:
            with self.assertRaises(ValueError):
                departure(*args)

    def test_everyone_pays_for_the_actual_delay(self):
        holds = [(600, 10, 600, 600)]
        # Equal ten-minute gaps make downstream cost delay squared / 12.
        self.assertEqual(savings(holds, 20, 3, "start"), 2 * 567 - 30 * 33 - 33**2 / 12)
        self.assertEqual(savings(holds, 20, 3, "finish"), -30 * 27 - 27**2 / 12)

    def test_instant_boarding_matches_previous_walk_analysis(self):
        times = json.loads(Path(__file__).with_name("20261222.json").read_text())
        for rate in (0, 5):
            holds = list(select(connections(**times), 15, rate))
            for error in range(32):
                for rule in ("start", "finish"):
                    self.assertAlmostEqual(savings(holds, error, 0, rule), totals(holds, error))

    def test_snapshot_with_three_seconds_to_board(self):
        times = json.loads(Path(__file__).with_name("20261222.json").read_text())
        for rule, error, expected in [("finish", 20, [-0.33, 6.03]),
                                      ("finish", 21, [-0.33, 6.03]),
                                      ("start", 20, [32.93, 29.57]),
                                      ("start", 21, [-5.90, 2.35])]:
            result = compare(**times, boarding=3, deadline=rule, error=error)
            self.assertEqual([round(v, 2) for v in result], expected)
