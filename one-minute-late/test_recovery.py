import unittest
from fractions import Fraction
from itertools import combinations_with_replacement, product

from recovery import (bounds, check_neighbours, destination_scores, gradual, paired_change,
                      prefix_totals, savings)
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
        rates = [Fraction(5, 44)] * 44 + [0]
        even = prefix_totals(gaps, rates, [Fraction(30, 45)] * 45, 27)
        early = prefix_totals(gaps, rates, [1] * 30 + [0] * 15, 27)
        timeout = list(walk_impacts(hold, 27, gaps, min_rate=5))[-1]
        self.assertEqual(even[-1], timeout.net(30))
        self.assertEqual(early[-1], even[-1])
        self.assertEqual(min(even), 0)
        self.assertEqual(min(early), 30 * Fraction(5, 44) * 27 * 453 / 60 - 810)
        self.assertEqual(early.index(min(early)), 30)

    def test_arrival_times_by_rider_include_those_who_switch_buses(self):
        # One arrival per second at A. The next bus is 100 seconds behind
        # at A but 120 behind at C. The held bus recovers four seconds.
        gaps = [(50, 100), (60, 110), (70, 120)]
        original, trips = destination_scores(gaps, [60, 0, 0], [1, 0, 2], [6, 4, 2])
        self.assertEqual(original, -10)
        def arrival(t, held):
            if t < (6 if held else 0):
                return 202 if held else 200
            return 320

        net = sum(arrival(t, False) - arrival(t, True) for t in range(-50, 100))
        self.assertEqual(trips[0][1], net)
        self.assertEqual(trips[1], [0])
        with self.assertRaises(ValueError):
            destination_scores(gaps, [0, 0, 1], [0]*3, [0]*3)
        with self.assertRaises(ValueError):
            destination_scores(gaps, [0]*3, [0]*3, [100, 0, 0])

    def test_paired_extremes_match_enumerating_fixed_destinations(self):
        gaps = [(60, 120)] * 4
        fast, slow = [destination_scores(gaps, [2, 1, 1, 0], [2, 1, 1, 0], delays)
                      for delays in ([10, 4, 0, 0], [10, 8, 5, 0])]
        changes = []
        for choices in product(range(3), range(2), range(1)):
            a, b = [original + sum(row[k] for row, k in zip(trips, choices))
                    for original, trips in (fast, slow)]
            changes.append(b - a)
        self.assertEqual(bounds(*paired_change(fast, slow)), (min(changes), max(changes)))
        self.assertGreater(min(changes), bounds(*slow)[0] - bounds(*fast)[1])

    def test_reject_a_different_bus_intervening_partway(self):
        buses = {t: [(1, "A", t + 10), (2, "B", t + 30)] for t in (0, 60, 180)}
        check_neighbours(buses, 60, [(60, 120), (60, 120)])
        with self.assertRaises(ValueError):
            check_neighbours(buses, 60, [(60, 120), (60, 90)])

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
