import json
import unittest
from pathlib import Path

from offset import compare


class TimetableShiftTest(unittest.TestCase):
    def test_can_board_at_shifted_departure(self):
        counts, saved = compare([30, 31], [0, 600], 30, walk=0)
        self.assertEqual(dict(counts), {"earlier": 1, "later": 1})
        self.assertEqual(saved, 570 - 30)

    def test_no_fictitious_wait_for_last_service(self):
        arrivals = [99, 150]
        self.assertEqual(compare(arrivals, [100], -5, walk=0),
                         ({"lost": 1, "neither": 1}, 0))
        self.assertEqual(compare(arrivals, [95], 5, walk=0),
                         ({"gained": 1, "neither": 1}, 0))

    def test_compare_with_direct_schedule_search(self):
        times = json.loads(Path(__file__).with_name("20261222.json").read_text())
        for delay in (0, 60):
            for shift in (-60, -30, 0, 30, 60):
                counts, saved = compare(**times, shift=shift, delay=delay)
                self.assertEqual(sum(counts.values()), 376)
                total = 0
                for train in times["arrivals"]:
                    ready = train + 180 + delay
                    old, new = (next((t + s for t in times["departures"]
                                     if t + s >= ready), None) for s in (0, shift))
                    if old is not None and new is not None:
                        total += old - new
                self.assertEqual(saved, total)

    def test_one_minute_shift_when_all_trains_are_late(self):
        times = json.loads(Path(__file__).with_name("20261222.json").read_text())
        counts, saved = compare(**times, shift=60, delay=60)
        self.assertEqual(dict(counts), {"earlier": 36, "later": 339, "gained": 1})
        self.assertEqual(saved, -17 * 60)
