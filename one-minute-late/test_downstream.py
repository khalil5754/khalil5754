import json
import unittest
from pathlib import Path

from downstream import extra_wait, replay


class LaterStopsTest(unittest.TestCase):
    def test_delay_can_even_out_unequal_intervals(self):
        self.assertEqual(extra_wait(480, 600, 60, 1), -60)
        self.assertEqual(extra_wait(480, 600, 120, 1), 0)

    def test_integrate_each_riders_wait_independently(self):
        # One arrival per second at the midpoint of each second.
        def total(bus):
            return sum((bus if t < bus else 1080) - (t + 0.5)
                       for t in range(1080))

        for delay in (0, 10, 30):
            self.assertEqual(extra_wait(600, 480, delay, 60),
                             total(600 + delay) - total(600))

    def test_cannot_pass_next_bus(self):
        with self.assertRaises(ValueError):
            extra_wait(600, 480, 480, 1)

    def test_snapshot_matches_original_before_waiting_cost(self):
        times = json.loads(Path(__file__).with_name("20261222.json").read_text())
        cases = list(replay(**times, per_minute=5))
        self.assertEqual(len(cases), 18)
        self.assertEqual(sum(s for _, s, _ in cases), 10352)
        self.assertEqual(sum(cost > 0 for _, _, cost in cases), 18)
