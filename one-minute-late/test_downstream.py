import json
import unittest
from pathlib import Path

from downstream import connections, extra_wait, replay, score, select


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

    def test_buffer_rejects_ties_and_excessive_waits(self):
        # At 25 seconds the first bus saves 400 passenger-seconds at
        # Kipling and costs exactly 400 at later stops.
        cases = [(1, 10, 767, 600), (2, 10, 766, 600), (3, 16, 300, 600)]
        self.assertEqual(list(select(cases, 15, 5)), [cases[1]])

    def test_wait_stops_at_the_cap_even_when_no_one_boards(self):
        cases = [(1, 10, 600, 600)]
        self.assertEqual(list(score(cases, -10, 5)), [(1, 0)])
        self.assertEqual(list(score(cases, 20, 5)), [(1, 165)])
        self.assertEqual(list(score(cases, 21, 5)), [(1, -975)])

    def test_buffer_with_and_without_later_stops(self):
        times = json.loads(Path(__file__).with_name("20261222.json").read_text())
        cases = list(connections(**times))
        original = list(select(cases, 15, 0))
        revised = list(select(cases, 15, 5))
        self.assertEqual((len(original), len(revised)), (7, 5))
        losses = [bus for bus, value in score(original, 15, 5) if value < 0]
        self.assertEqual(losses, [14 * 3600 + 13 * 60, 14 * 3600 + 33 * 60])
        for policy, minutes in ((original, [91.3, 21.4]), (revised, [70.4, 24.2])):
            totals = [sum(v for _, v in score(policy, e, 5)) for e in (0, 15)]
            self.assertEqual([round(t / 60, 1) for t in totals], minutes)

        for case in cases:
            # Brute force each walk error independently of the selection rule.
            values = [next(score([case], e, 5))[1] for e in range(16)]
            self.assertEqual(case in revised, min(values) > 0)
