import unittest
from fractions import Fraction
from unittest.mock import patch

from crowding import expected, last_profitable_load
from stop_gaps import intervals, schedules


class StopGapTest(unittest.TestCase):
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
