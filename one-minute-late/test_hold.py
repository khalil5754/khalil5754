import unittest

from hold import hold_value, scenarios


class HoldTest(unittest.TestCase):
    def test_one_more_rider_changes_the_decision(self):
        buses = [100, 700]
        self.assertEqual(hold_value(120, buses, 30, 30, 1), -330)
        self.assertEqual(hold_value(120, buses, 30, 30, 2), 240)

    def test_exact_limit_and_last_bus(self):
        self.assertIsNone(hold_value(130, [100], 30, 30, 1))
        with self.assertRaises(ValueError):
            hold_value(131, [100], 30, 30, 1)

    def test_exclude_on_time_unreachable_and_already_missed(self):
        # With no walk, only the train at 70 needs and can use a hold.
        rows = list(scenarios([40, 70, 71, 101], [100, 580], walk=0))
        self.assertEqual(rows[1], (2, 0, 1, 0, 0))

    def test_skip_hold_if_next_bus_would_leave_first(self):
        rows = list(scenarios([50], [100, 120], walk=0))
        self.assertEqual(rows[0], (1, 0, 0, 0, 0))

    def test_shorter_hold_changes_the_sign_with_one_rider(self):
        # The rider reaches the bus ten seconds after its scheduled departure.
        fixed = next(scenarios([50], [100, 700], walk=0))
        exact = next(scenarios([50], [100, 700], walk=0, exact=True))
        self.assertEqual(fixed, (1, 0, 0, 1, 0))
        self.assertEqual(exact, (1, 1, 0, 0, 0))

    def test_depart_on_arrival_keeps_the_same_cap_and_last_bus(self):
        rows = scenarios([70, 71], [100], walk=0, exact=True)
        self.assertEqual(next(rows), (1, 0, 0, 0, 1))
