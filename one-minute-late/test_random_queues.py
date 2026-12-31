import unittest
from itertools import product
from math import exp, factorial
from unittest.mock import patch

from random_queues import finish, miss_bound, night, poisson, tail_bound
from spillover import backlog


class RandomQueueTest(unittest.TestCase):
    def test_same_riders_until_cutoff_and_no_charge_after_last_bus(self):
        # The first stop draws a short window, the second a long one.
        # With a shared coin, the final seven riders never arrive.
        coins = iter([0.75, 0.25])
        with patch("random_queues.poisson", side_effect=[2, 1, 1, 0, 0, 1, 1, 7]) as counts:
            independent, shared = night(coins.__next__, [(720, 1200)] * 3, [2, 1, 0], 2,
                                        1, aboard=2, capacity=4, farr=2, shared=(1, 2), board=1)
        # One place opens at stop one. Only one of three waiting riders
        # boards the held bus there. Its next lag is 1 + (3 - 2).
        self.assertEqual([round(c.args[1] * 528) for c in counts.call_args_list],
                         [720, 4, 296, 600, 720, 2, 298, 600])
        base = 2 * 1200 - 4 * 2 - (4 + 2)
        self.assertEqual(independent, ((base + 4 * 1200) / 60, 1, 0))
        self.assertEqual(shared, ((base + 2 * 1200) / 60, 0, 0))

    def test_extra_wait_matches_queue_accounting(self):
        for a, b, demand in product(range(5), range(5), range(4, 21)):
            loads = backlog({(a, b, demand): 1}, 4)
            seconds = sum(x - y for x, y in loads[:-1]) * 20
            self.assertEqual(finish(a, b, demand, 20, 4), (seconds, *loads[-1]))

    def test_tail_still_pays_for_exits_after_farr(self):
        # Two transfers are the only difference. A single rider at Farr
        # pays two boardings and two exits on the way to the next stop.
        with patch("random_queues.poisson", return_value=0):
            row, = night(lambda: 0.1, [(720, 1200)] * 3, [0, 0, 0], 2, 1,
                         aboard=1, capacity=4, farr=1, shared=(1,), board=1, alight=2)
        self.assertEqual(row, ((2 * 1200 - 2 - 4 - 6) / 60, 0, 0))

    def test_last_miss_bound_covers_denials_before_final_exit(self):
        # Two stops with independent Poisson(1) groups before and after
        # pickup at each. Pool the two after-pickup counts as Poisson(2).
        def mass(k, mu):
            return exp(-mu) * mu**k / factorial(k)

        for group in (1, 2):
            probability = 0
            for x, y, z in product(range(20), repeat=3):
                boarded = min(4, min(3, group*x) + group*y)
                if 2 + group*(x+y+z) - boarded > 12:
                    probability += mass(x, 1) * mass(y, 1) * mass(z, 2)
            upper = miss_bound(group, group, stops=2, aboard=2, capacity=4,
                               end=group, spacing=1)
            self.assertLess(probability, upper)
            self.assertGreater(probability, 0)
        with self.assertRaises(ValueError):
            tail_bound(4, 4)

    def test_poisson_waiting_times(self):
        self.assertEqual(poisson(lambda: 0.9, 0), 0)
        self.assertEqual(poisson(iter([0.9, 0.8, 0.2]).__next__, 1), 2)
