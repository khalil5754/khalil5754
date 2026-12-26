import unittest
from fractions import Fraction

from boarding import savings
from crowding import Impact, evaluate_load, expected, last_profitable_load
from downstream import connections, select
from service_days import snapshots


class CrowdingTest(unittest.TestCase):
    def test_break_even_is_not_a_saving(self):
        self.assertIsNone(last_profitable_load([]))
        self.assertIsNone(last_profitable_load([Impact(10, 11, 1)]))
        self.assertEqual(last_profitable_load([Impact(65, 5, 2)]), 29)
        self.assertEqual(last_profitable_load([Impact(66, 5, 2)]), 30)
        with self.assertRaises(ValueError):
            Impact(65, 5, 2).net(-1)

    def test_timeout_costs_time_even_without_a_transfer(self):
        # Three catches at 13 seconds and two timeouts at 27 seconds.
        item = expected((600, 10, 600, 600))
        self.assertEqual(item.transfer_gain, Fraction(3 * 2 * 587, 5))
        self.assertEqual(item.delay, Fraction(3 * 13 + 2 * 27, 5))
        self.assertEqual(item.later_cost, Fraction(3 * 13**2 + 2 * 27**2, 60))
        self.assertEqual(item.net(34) - item.net(35), item.delay)

    def test_original_costs_and_both_sides_of_each_cutoff(self):
        for times in snapshots().values():
            for rate in (0, 5):
                holds = list(select(connections(**times), 15, rate))
                for hold in holds:
                    baseline = sum(p * savings([hold], e, 3, "finish")
                                   for p, e in ((0.6, 0), (0.4, 20)))
                    self.assertAlmostEqual(expected(hold).net(30), baseline)
                limit = last_profitable_load(map(expected, holds))
                self.assertGreater(evaluate_load(**times, rate=rate, onboard=limit)[2], 0)
                self.assertLessEqual(evaluate_load(**times, rate=rate, onboard=limit+1)[2], 0)

    def test_tuesday_check_uses_expected_savings_before_the_walk(self):
        tuesday = snapshots()["20261222"]
        limit, count, fixed, kept, saved = evaluate_load(**tuesday, rate=5, onboard=35)
        self.assertEqual((limit, count, kept), (33, 5, 3))
        self.assertAlmostEqual(fixed, -1.7716666667)
        self.assertAlmostEqual(saved, 3 * 20.65 / 60)
        self.assertEqual(evaluate_load(**tuesday, rate=5, onboard=40)[3:], (0, 0))
