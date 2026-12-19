import json
import unittest
from pathlib import Path

from uncertainty import outcome, replay


class WalkErrorTest(unittest.TestCase):
    def test_board_at_departure_or_at_cap(self):
        self.assertEqual(outcome(0, 600, 2), ("already aboard", 0))
        self.assertEqual(outcome(30, 600, 2), ("caught", 240))

    def test_one_second_late_costs_everyone_on_board(self):
        self.assertEqual(outcome(31, 600, 2), ("timeout", -900))

    def test_forecast_selects_the_bus_before_the_walk_is_known(self):
        # Predicted misses of 25 and 35 seconds. Only the first triggers a hold.
        times = dict(arrivals=[385, 395], departures=[600, 1200])
        self.assertEqual(list(replay(**times, error=-10, riders=2)), [("caught", 720)])
        self.assertEqual(list(replay(**times, error=10, riders=2)), [("timeout", -900)])

    def test_schedule_totals_keep_the_same_denominator(self):
        times = json.loads(Path(__file__).with_name("20261222.json").read_text())
        for error, total in [(0, 10352), (5, 1016), (10, -5080)]:
            rows = list(replay(**times, error=error, riders=2))
            self.assertEqual(len(rows), 18)
            self.assertEqual(sum(value for _, value in rows), total)
