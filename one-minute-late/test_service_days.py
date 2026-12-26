import unittest
from io import BytesIO
from zipfile import ZipFile

from kipling import timetable, timetables
from service_days import evaluate, snapshots


class ServiceDayTest(unittest.TestCase):
    def test_exception_replaces_regular_service_and_respects_boarding_flags(self):
        with ZipFile(BytesIO(), "w") as z:
            z.writestr("calendar.txt", "service_id,start_date,end_date,monday,tuesday\n"
                       "normal,20261220,20270102,1,1\n")
            z.writestr("calendar_dates.txt", "service_id,date,exception_type\n"
                       "normal,20261222,2\nspecial,20261222,1\n")
            z.writestr("stops.txt", "stop_id,stop_name\nK,Kipling Station\n")
            z.writestr("trips.txt", "service_id,trip_id,route_id,trip_headsign\n"
                       "normal,A,2,Kipling Station\nnormal,B,45,45A Kipling towards Steeles\n"
                       "special,C,2,Kipling Station\nspecial,D,45,45A Kipling towards Steeles\n")
            z.writestr("stop_times.txt", "trip_id,stop_id,arrival_time,departure_time,"
                       "pickup_type,drop_off_type\nA,K,01:00:00,,0,0\nB,K,,01:10:00,0,0\n"
                       "C,K,24:00:00,,0,0\nD,K,,24:10:00,0,0\n"
                       "C,K,25:00:00,,0,1\nD,K,,25:10:00,1,0\n")
            days = timetables(z, ["20261221", "20261222"])
            self.assertEqual(days["20261221"], ([3600], [4200]))
            self.assertEqual(days["20261222"], ([86400], [87000]))
            self.assertEqual(timetable(z, "20261222"), days["20261222"])

    def test_last_bus_is_unpriced_and_distinct_from_existing_miss(self):
        self.assertEqual(evaluate([420, 421], [600]), (1, 1, 0, 0, True, 0, 0))

    def test_four_distinct_alternatives_to_tuesday(self):
        samples = snapshots()
        self.assertEqual(len({(tuple(t["arrivals"]), tuple(t["departures"]))
                              for t in samples.values()}), 5)
        expected = {
            "20261222": (0, 1, 7, 5, False, -0.33, 6.03),
            "20261226": (17, 0, 4, 4, True, 32.97, 32.97),
            "20261227": (17, 0, 3, 3, True, 15.91, 15.91),
            "20261231": (0, 0, 6, 6, True, 79.48, 79.48),
            "20270102": (1, 0, 7, 5, False, 24.27, 29.94),
        }
        for day, result in expected.items():
            *counts, a, b = evaluate(**samples[day])
            self.assertEqual((*counts, round(a, 2), round(b, 2)), result)
