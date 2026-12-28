import unittest
from fractions import Fraction
from itertools import combinations_with_replacement

from recovery import gradual, prefix_totals, savings
from stop_gaps import walk_impacts


class RecoveryTest(unittest.TestCase):
    def test_worst_step_matches_every_monotone_whole_second_profile(self):
        gaps = [(300, 540), (420, 300), (300, 780), (360, 480)]
        arrivals = [1, 2, 1, 1]
        exits = [3, 2, 1, 2]
        totals = prefix_totals(gaps, arrivals, exits, 7)
        self.assertEqual(totals.index(min(totals)), 2)
        all_scores = [sum(savings(gaps, arrivals, exits, reversed(profile)))
                      for profile in combinations_with_replacement(range(8), 4)]
        self.assertEqual(min(totals), min(all_scores))
        for k, value in enumerate(totals):
            delays = [7] * k + [0] * (4 - k)
            self.assertEqual(value, sum(savings(gaps, arrivals, exits, delays)))

    def test_no_recovery_agrees_with_timeout_but_early_exits_change_the_bound(self):
        hold = (94500, 23, 720, 1200)
        gaps = [hold[2:]] * 45
        rates = [Fraction(5, 45)] * 45
        even = prefix_totals(gaps, rates, [Fraction(30, 45)] * 45, 27)
        early = prefix_totals(gaps, rates, [1] * 30 + [0] * 15, 27)
        timeout = list(walk_impacts(hold, 27, gaps, min_rate=5))[-1]
        self.assertEqual(even[-1], timeout.net(30))
        self.assertEqual(early[-1], even[-1])
        self.assertEqual(min(even), 0)
        self.assertEqual(min(early), Fraction(-261, 2))
        self.assertEqual(early.index(min(early)), 30)

    def test_recovery_uses_time_between_stops_and_stays_within_hold(self):
        times = [0, 100, 110, 190, 200, 260]
        self.assertEqual(gradual(times, 27, 1, 4),
                         [27, 27, Fraction(243, 10), Fraction(27, 10), 0, 0])
        with self.assertRaises(ValueError):
            gradual(times, 27, 1, 2)
        with self.assertRaises(ValueError):
            prefix_totals([(300, 600)], [1], [], 27)
        with self.assertRaises(ValueError):
            prefix_totals([(300, 600)], [1], [-1], 27)
