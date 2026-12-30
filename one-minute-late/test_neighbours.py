import unittest
from itertools import product
from statistics import mean

from neighbours import corrections


class NeighbourTest(unittest.TestCase):
    def test_every_group_against_explicit_coins_and_arrivals(self):
        def saved(pair, windows, phases):
            # Count riders on each first bus and let later buses take
            # four at a time from whichever queue remains.
            go, hold, demand = 0, pair, 2
            for i, (end, phase) in enumerate(zip(windows, phases)):
                times = range(phase - 6, end, 4)
                lag = [2, 1, 0][i] + hold - go
                places = 3 if i == 0 else 4
                go = min(places, go + sum(t < 0 for t in times))
                hold = min(places, hold + sum(t < lag for t in times))
                demand += len(times)

            def waits(boarded):
                queue = demand - boarded
                return sum((k // 4) for k in range(queue))

            return waits(go) - waits(hold)

        for pair in (0, 2):
            values = corrections(6, [2, 1, 0], 4, pair, windows=(7, 10),
                                 aboard=2, spacing=4, dwell=1)
            self.assertEqual(len(values), 6)
            for (first, last), value in values.items():
                outcomes = [saved(pair, windows, phases)
                            for windows in product((7, 10), repeat=3)
                            if len(set(windows[first:last+1])) == 1
                            for phases in product(range(4), repeat=3)]
                self.assertAlmostEqual(value, mean(outcomes))

    def test_never_price_riders_stranded_by_the_last_bus(self):
        with self.assertRaisesRegex(ValueError, "last-bus"):
            corrections(6, [2, 1, 0], 4, 0, windows=(7, 30), aboard=2, spacing=4, dwell=1)
