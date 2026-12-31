import unittest
from fractions import Fraction
from itertools import product
from statistics import mean

from capacity import stop_spacings
from neighbours import corrections, profiles
from transfer import outcomes


class NeighbourTest(unittest.TestCase):
    def test_profiles_redistribute_only_pre_farr_arrivals(self):
        cases = dict(profiles())
        self.assertEqual(len(cases), 10)
        for intervals in cases.values():
            self.assertEqual(intervals[39:], (528,) * 5)
            self.assertEqual(sum(Fraction(60, t) for t in intervals), 5)
        for intervals in ((300, 400), (300, 0, 500)):
            with self.assertRaises(ValueError):
                stop_spacings(intervals, 3)

    def test_regular_arrivals_can_fill_both_departures_for_every_phase(self):
        gaps = [(720, 1200)] * 45
        times = list(range(0, 4500, 100))
        for _, spacing in list(profiles())[-3:]:
            # At least one new rider at every stop and two at the busiest
            # thirteen. One original rider exits at each of the first 30.
            self.assertEqual(sum(720 // t for t in spacing[:39]), 52)
            for trip in outcomes(gaps, times, 23, 52, None, spacing=spacing):
                self.assertAlmostEqual(trip.extra, 0)
                self.assertLess(trip.minutes, 0)

    def test_every_group_against_explicit_coins_and_arrivals(self):
        def saved(pair, windows, phases, spacing):
            # Count riders on each first bus and let later buses take
            # four at a time from whichever queue remains.
            go, hold, demand = 0, pair, 2
            for i, (end, phase) in enumerate(zip(windows, phases)):
                times = range(phase - 6, end, spacing[i])
                lag = [2, 1, 0][i] + hold - go
                places = 3 if i == 0 else 4
                go = min(places, go + sum(t < 0 for t in times))
                hold = min(places, hold + sum(t < lag for t in times))
                demand += len(times)

            def waits(boarded):
                queue = demand - boarded
                return sum((k // 4) for k in range(queue))

            return waits(go) - waits(hold)

        for pair, spacing in product((0, 2), ((4, 4, 4), (4, 5, 6))):
            values = corrections(6, [2, 1, 0], 4, pair, windows=(7, 10),
                                 aboard=2, spacing=spacing, dwell=1)
            self.assertEqual(len(values), 6)
            for (first, last), value in values.items():
                outcomes = [saved(pair, windows, phases, spacing)
                            for windows in product((7, 10), repeat=3)
                            if len(set(windows[first:last+1])) == 1
                            for phases in product(*map(range, spacing))]
                self.assertAlmostEqual(value, mean(outcomes))

    def test_never_price_riders_stranded_by_the_last_bus(self):
        with self.assertRaisesRegex(ValueError, "last-bus"):
            corrections(6, [2, 1, 0], 4, 0, windows=(7, 30), aboard=2, spacing=4, dwell=1)
