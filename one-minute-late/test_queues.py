import unittest
from math import exp, fsum

from capacity import capacity_scores
from queues import Result, counts, replay


class QueueTest(unittest.TestCase):
    def test_regular_stream_matches_exact_capacity_model(self):
        gaps = [(720, 1200)] * 45
        delays = [27] * 30 + list(range(9, 0, -1)) + [0] * 6
        score = capacity_scores(gaps, delays)
        for cap in (30, 54, 78):
            result = replay(gaps, delays, cap)
            seconds, win = score(cap)
            self.assertAlmostEqual(result.seconds, float(seconds))
            self.assertAlmostEqual(result.win, float(win))
            self.assertAlmostEqual(result.admitted - result.displaced,
                                   float((seconds + 810) / 1200))

    def test_one_late_boarding_replaces_a_downstream_rider(self):
        result = replay([(0, 10), (2, 10), (0, 10)], [1, 0, 0], 2,
                        aboard=2, farr=2, spacing=1)
        self.assertEqual(result, Result(-1, 0, 1, 1))

    def test_empty_stop_cannot_restore_a_missed_boarding(self):
        # Two arrive during the delay. Only one place is free at that
        # stop, though both original passengers are gone by the next.
        result = replay([(0, 10)] * 3, [2, 0, 0], 2, aboard=2, farr=2, spacing=1)
        self.assertEqual(result, Result(8, 1, 1, 0))

    def test_one_place_and_groups_of_two(self):
        # Win iff no pair arrives before departure and at least one
        # pair arrives during the hold. Only one of them can get on.
        result = replay([(2, 10)] * 2, [2, 0], 1, 2, aboard=1, farr=1, spacing=1)
        chance = exp(-1) * (1 - exp(-1))
        self.assertAlmostEqual(result.win, chance)
        self.assertAlmostEqual(result.seconds, 10 * chance - 2)
        self.assertAlmostEqual(result.admitted, chance)
        self.assertAlmostEqual(result.displaced, 0)

    def test_group_sizes_keep_expected_demand_and_pair_identical_trips(self):
        for group in (1, 2, 4):
            options = list(counts(720, 528, group, 100))
            self.assertAlmostEqual(fsum(p for n, p in options), 1)
            self.assertAlmostEqual(fsum(n * p for n, p in options), 720 / 528)
            result = replay([(720, 1200)] * 4, [0] * 4, 4, group, aboard=2, farr=3)
            self.assertEqual(result, Result(0, 0, 0, 0))

    def test_reject_incomplete_recovery_and_invalid_groups(self):
        with self.assertRaises(ValueError):
            replay([(720, 1200)] * 45, [27] * 45, 54, 1)
        for group in (0, -1, 1.5):
            with self.assertRaises(ValueError):
                replay([(720, 1200)] * 45, [0] * 45, 54, group)
