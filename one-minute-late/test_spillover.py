import unittest
from collections import Counter
from itertools import product

from busy_stops import first_gain
from spillover import backlog, check_tail, counts, last_misses, queues


class SpilloverTest(unittest.TestCase):
    def enumerate_queues(self, pair, cutoffs):
        expected = Counter()
        for windows in product(cutoffs, repeat=3):
            for phases in product(range(4), repeat=3):
                a, b, total = 0, pair, 2
                for i, (phase, end) in enumerate(zip(phases, windows)):
                    times = range(phase - 6, end, 4)
                    lag = [2, 1, 0][i] + b - a
                    limit = min(3 + i, 4)
                    a = min(limit, a + sum(t < 0 for t in times))
                    b = min(limit, b + sum(t < lag for t in times))
                    total += len(times)
                expected[a, b, total] += 1
        return {k: v / expected.total() for k, v in expected.items()}

    def test_independent_windows_match_all_combinations_of_cutoffs_and_arrivals(self):
        def run(*windows):
            return queues(6, [2, 1, 0], 11, 4, 2, aboard=2, spacing=4, dwell=1,
                          windows=windows)

        mixed = run(7, 11)
        self.assertEqual(mixed, self.enumerate_queues(2, (7, 11)))
        shared = Counter(run(7)) + Counter(run(11))
        shared = {k: v / 2 for k, v in shared.items()}
        self.assertNotEqual(mixed, shared)
        for i in range(3):
            self.assertEqual(sum(k[i] * p for k, p in mixed.items()),
                             sum(k[i] * p for k, p in shared.items()))
        for windows in ((), (4, 11), (7, 12)):
            with self.assertRaises(ValueError):
                run(*windows)

    def test_first_gain_leaves_on_ties_and_requires_a_crossing(self):
        scores = [-3, -1, 0, 0, 1, 4]
        self.assertEqual(first_gain(scores.__getitem__, 0, 5), 4)
        for low, high in ((0, 3), (4, 5), (3, 1)):
            with self.assertRaises(ValueError):
                first_gain(scores.__getitem__, low, high)

    def test_three_pickups_share_one_phase_at_each_stop(self):
        # Enumerate actual arrival times on a three-stop route.
        for pair in (0, 2):
            states = queues(6, [2, 1, 0], 11, 4, pair, aboard=2, spacing=4, dwell=1)
            self.assertEqual(states, self.enumerate_queues(pair, (11,)))

    def test_full_bus_passes_one_more_wait_to_the_queue(self):
        # One more boarding saves an additional gap after bus two, and
        # another after bus three only in the higher-demand case.
        states = {(2, 3, 6): 0.75, (2, 3, 9): 0.25}
        self.assertEqual(backlog(states, 3), [(1.75, 0.75), (0.25, 0), (0, 0)])
        self.assertEqual(backlog({(2, 3, 13): 1}, 3)[-1], (2, 1))
        with self.assertRaises(ValueError):
            list(counts(6, 11, 11, 4))
        with self.assertRaises(ValueError):
            queues(6, [1, 0], 11, 3, 2, aboard=2)

    def test_sustained_demand_requires_a_guaranteed_full_bus(self):
        # Two stops, 11 arrivals per stop plus the pair, nine later places.
        states = {(2, 3, 12): 1}
        self.assertEqual(last_misses(states, 3, 2, 4, 6, 2, 2), (13, 12))
        with self.assertRaises(ValueError):
            last_misses(states, 3, 2, 4, 6, 3, 2)

    def test_later_buses_must_match_at_every_stop(self):
        buses = {t: [(1, "A", t + 1), (2, "B", t + 5)] for t in (0, 10, 20, 30)}
        times = {"A": [1, 11, 21, 31], "B": [5, 15, 25, 35]}
        check_tail(0, buses, times, 10)
        with self.assertRaises(ValueError):
            check_tail(0, buses, dict(times, B=[5, 15, 25, 30, 35]), 10)
        buses[30][1] = (2, "C", 35)
        with self.assertRaises(ValueError):
            check_tail(0, buses, times, 10)
