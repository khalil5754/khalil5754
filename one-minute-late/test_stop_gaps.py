import unittest
from fractions import Fraction
from itertools import product
from unittest.mock import patch

from crowding import expected, last_profitable_load
from dispatch import payoff
from downstream import extra_wait
from stop_gaps import demand_bounds, hold_gaps, intervals, safe_load, schedules, walk_impacts


class StopGapTest(unittest.TestCase):
    def test_walk_screen_matches_dispatch_with_station_gaps(self):
        hold = (94500, 23, 720, 1200)
        fixed = list(walk_impacts(hold, 27, [hold[2:]], min_rate=5))
        self.assertEqual([i.net(30) for i in fixed],
                         [payoff(hold, 27, t) for t in range(23, 44)])
        self.assertEqual(safe_load(fixed), 37)
        self.assertGreater(fixed[4].transfer_gain, 0)
        self.assertEqual(fixed[5].transfer_gain, 0)
        self.assertGreater(fixed[5].net(30), 0)
        self.assertLess(fixed[5].net(38), 0)
        variable = list(walk_impacts(hold, 27, [hold[2:]]))
        self.assertIsNone(safe_load(variable))
        self.assertEqual(variable[5].net(30), -810)
        # At the break-even rate, a timeout saves exactly zero.
        rate = Fraction(30 * 60, 1200 - 720 - 27)
        self.assertEqual(safe_load(walk_impacts(hold, 27, [hold[2:]], rate)), 29)

    def test_worst_demand_matches_exhaustive_integer_splits_for_every_walk(self):
        hold = (600, 7, 600, 840)
        for gaps in ([(600, 660), (600, 620)], [(600, 660), (720, 600)]):
            for lower in (0, 3, 5):
                impacts = list(walk_impacts(hold, 27, gaps, lower))
                for item in impacts:
                    costs = [sum(extra_wait(a, b, item.delay, Fraction(n))
                                 for (a, b), n in zip(gaps, split))
                             for split in product(range(6), repeat=2)
                             if lower <= sum(split) <= 5]
                    self.assertEqual(item.later_cost, max(costs))
        for deadline, gaps, rate in ((28, gaps, 0), (27, [], 0), (27, gaps, 6)):
            with self.assertRaises(ValueError):
                list(walk_impacts(hold, deadline, gaps, rate))

    def test_neighbours_can_skip_station_and_change_between_stops(self):
        tables = {
            "trips": [dict(route_id="45", trip_id=t, service_id=s,
                           trip_headsign="45A Kipling towards Steeles")
                      for t, s in zip("ABCDE", "11112")],
            "stop_times": [],
        }
        # D skips Kipling, then allows pickup at X but not Y. E is inactive.
        for trip, times in zip("ABCDE", [(0, 2, 4), (10, 12, 14), (20, 22, 24),
                                         (5, 8, 9), (6, 9, 11)]):
            for i, (stop, minute) in enumerate(zip("KXY", times)):
                skip = trip == "D" and stop != "X"
                tables["stop_times"].append(dict(
                    trip_id=trip, stop_id=stop, stop_sequence=str(i),
                    departure_time=f"24:{minute:02}:00", pickup_type="1" if skip else "0"))
        tables["stop_times"].reverse()
        day = "20270102"
        samples = {day: {"departures": [86400, 87000, 87600]}}
        with (patch("stop_gaps.rows", side_effect=lambda z, name: tables[name]),
              patch("stop_gaps.active_services", return_value={day: {"1"}}),
              patch("stop_gaps.station_stops", return_value={"K"})):
            _, buses, times = next(schedules(None, samples))
            self.assertEqual(list(intervals(buses[87000], times)), [(240, 600), (600, 600)])
            samples[day]["departures"].pop()
            with self.assertRaises(ValueError):
                next(schedules(None, samples))

    def test_rate_is_shared_and_only_later_wait_changes(self):
        hold = (600, 10, 600, 720)
        base = expected(hold)
        self.assertEqual(expected(hold, [(600, 720)] * 45), base)
        local = expected(hold, [(600, 720), (720, 600)])
        self.assertEqual(local.transfer_gain, base.transfer_gain)
        self.assertEqual(local.delay, base.delay)
        # Mean gap difference rises from -120 to 0 seconds.
        self.assertEqual(local.later_cost - base.later_cost, Fraction(5, 60) * 120 * base.delay)
        self.assertEqual(last_profitable_load([base]), 53)
        self.assertGreater(base.net(45), 0)
        self.assertLess(local.net(45), 0)

    def test_missing_neighbours_and_overtaking_are_not_priced(self):
        for times in ([600, 900], [300, 600], [300, 600, 630], [300, 600, 600]):
            with self.assertRaises(ValueError):
                list(intervals([(1, "X", 600)], {"X": times}))
        with self.assertRaises(ValueError):
            expected((600, 10, 600, 720), [])

    def test_bounds_match_all_quarter_shares_with_half_share_cap(self):
        hold = (600, 10, 600, 720)
        gaps = [(480, 360), (600, 720), (540, 540), (420, 600)]
        # Assign four equal groups, at most two per stop. Include mixtures
        # across three or four stops as well as the extreme allocations.
        scores = []
        for counts in product(range(3), repeat=4):
            if sum(counts) == 4:
                allocation = [gap for gap, n in zip(gaps, counts) for _ in range(n)]
                scores.append(expected(hold, allocation).net(45))
        low, high = demand_bounds(hold, gaps, 2)
        self.assertEqual((low.net(45), high.net(45)), (min(scores), max(scores)))
        self.assertLess(low.net(45), 0)
        self.assertGreater(high.net(45), 0)

    def test_tighter_caps_nest_and_end_at_uniform_demand(self):
        hold = (600, 7, 600, 840)
        gaps = [(600, 840), (660, 840), (720, 840)]
        low, high = demand_bounds(hold, gaps, 1)
        self.assertEqual(low, expected(hold, [gaps[-1]]))
        self.assertEqual(high, expected(hold, [gaps[0]]))
        for k in (2, 3):
            new_low, new_high = demand_bounds(hold, gaps, k)
            self.assertLessEqual(low.net(45), new_low.net(45))
            self.assertGreaterEqual(high.net(45), new_high.net(45))
            low, high = new_low, new_high
        self.assertEqual(low, high)
        self.assertEqual(low, expected(hold, gaps))
        for k in (0, 1.5, 4):
            with self.assertRaises(ValueError):
                demand_bounds(hold, gaps, k)

    def test_one_stop_cannot_take_two_shares_on_a_loop(self):
        sample = {"arrivals": [370], "departures": [0, 600, 1320]}
        buses = {600: [(2, "X", 700), (3, "X", 800)]}
        with self.assertRaisesRegex(ValueError, "repeated visits"):
            list(hold_gaps(sample, buses, {}))
