import unittest
from itertools import product
from statistics import mean

from dwell import ALIGHT, BOARD, simulate
from early_exit import sweep
from transfer import outcomes


class DwellTest(unittest.TestCase):
    def test_zero_dwell_matches_single_exit_and_all_to_farr(self):
        gaps = [(720, 1200)] * 45
        delays = [27] * 30 + list(range(9, 0, -1)) + [0] * 6
        base, scores = sweep(gaps, delays)
        self.assertAlmostEqual(simulate(gaps, delays, 0, early=None).minutes, base / 60)
        self.assertAlmostEqual(simulate(gaps, delays, 0).minutes, scores[0, 29] / 60)
        self.assertEqual(simulate(gaps, [0]*45, 5).minutes, 0)

    def test_paired_riders_with_queues_capacity_and_feedback(self):
        gaps = [(4, 40), (3, 39), (5, 38), (4, 38), (3, 39), (4, 40)]
        delays = [2, 2, 1, 0, 0, 0]

        def replay(phases, cap, alight, exits_at, transfers, spacing):
            buses = [list(exits_at), list(exits_at)]
            buses[1].extend([3] * transfers)
            extra_time = 2 * transfers
            saved = gaps[3][1] * transfers
            for i, phase in enumerate(phases):
                lag = delays[i] + extra_time
                saved -= buses[1].count(i) * lag
                exits = buses[1].count(i) - buses[0].count(i)
                before, after = gaps[i]
                change = 0
                for bus, riders in enumerate(buses):
                    riders[:] = [d for d in riders if d > i]
                    for k, t in enumerate(range(phase - before, after, spacing[i])):
                        if t >= (lag if bus else 0) or len(riders) >= cap:
                            break
                        dest = 2 if (i, k) == (0, 0) else max(3, i + 1)
                        riders.append(dest)
                        change += 1 if bus else -1
                        saved += gaps[dest][1] * (1 if bus else -1)
                extra_time += 2 * change + alight * exits
            return saved - len(buses[1]) * extra_time

        cases = [(cap, alight, (0, 1)) for cap, alight in product((2, 3, 4, 6), (0, 1))]
        cases.extend([(3, 1, ()), (3, 1, (1,)), (3, 1, (0, 1, 1)), (4, 1, (0, 0, 1, 1))])
        for cap, alight, exits_at in cases:
            for transfers, spacing in product((0, 2), ((3,) * 5, (2, 3, 5, 4, 3))):
                # The tagged rider at the first stop must fit on both buses.
                if cap < len(exits_at) + transfers + int(0 not in exits_at):
                    continue
                expected = mean(replay(p, cap, alight, exits_at, transfers, spacing)
                                for p in product(*map(range, spacing)))
                result = simulate(gaps, delays, 2, alight=alight, capacity=cap,
                                  aboard=len(exits_at), exit_stops=2, early=2,
                                  farr=3, spacing=spacing, transfers=transfers)
                self.assertAlmostEqual(result.minutes, expected / 60)

    def test_pair_displaces_two_riders_with_identical_destination(self):
        args = dict(early=None, aboard=0, capacity=2, farr=2, spacing=5, transfers=2)
        result = simulate([(5, 40)] * 3, [2, 1, 0], 1, **args)
        self.assertEqual(result.extra, 0)
        self.assertEqual(result.transfer_seconds, 80)
        self.assertEqual(result.to_farr, -80)
        self.assertEqual(result.minutes, 0)
        with self.assertRaises(ValueError):
            simulate([(5, 40)] * 3, [2, 1, 0], 1, **dict(args, aboard=1))

    def test_pair_boards_only_on_fast_walk(self):
        gaps = [(720, 1200)] * 45
        times = list(range(0, 4500, 100))
        miss, catch = outcomes(gaps, times, 26, 51, None)
        self.assertEqual(miss.transfer_seconds, 0)
        self.assertAlmostEqual(catch.transfer_seconds, 2 * (1200 - BOARD * catch.extra))
        for wait in (6, 27):
            with self.assertRaises(ValueError):
                outcomes(gaps, times, wait, 51, None)

    def test_exit_time_only_matters_after_farr(self):
        gaps = [(720, 1200)] * 6
        delays = [27, 27, 12, 0, 0, 0]
        args = dict(early=2, farr=3, aboard=2, capacity=6)
        baseline = simulate(gaps, delays, BOARD, **args)
        both = simulate(gaps, delays, BOARD, alight=ALIGHT, **args)
        self.assertEqual(baseline[:3], both[:3])
        self.assertEqual(baseline.extra, both.extra)
        self.assertNotEqual(baseline.beyond, both.beyond)
        with self.assertRaises(ValueError):
            simulate(gaps, delays, BOARD, alight=-1, **args)

    def test_reject_unsupported_exit_and_overtaking_on_any_path(self):
        gaps = [(4, 10)] * 3
        args = dict(capacity=3, aboard=1, farr=2, spacing=3)
        for early in (0, 2):
            with self.assertRaises(ValueError):
                simulate(gaps, [2, 1, 0], 1, early=early, **args)
        with self.assertRaises(ValueError):
            simulate(gaps, [2, 1, 0], 9, early=1, **args)
