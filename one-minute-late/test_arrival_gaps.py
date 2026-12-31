import unittest
from fractions import Fraction
from itertools import product
from statistics import mean

from capacity import alternating
from dwell import simulate
from neighbours import corrections
from spillover import counts


class ArrivalGapTest(unittest.TestCase):
    def test_equal_gaps_match_regular_counts_and_pairs_keep_the_mean(self):
        times = (7, Fraction(17, 2), 19)
        regular = list(counts(7, Fraction(3, 2), 12, 5))
        for uneven in (0, Fraction(1, 4), 1):
            rows = list(alternating(times, 5, uneven))
            self.assertAlmostEqual(sum(p for *_, p in rows), 1)
            for i, t in enumerate(times):
                self.assertAlmostEqual(sum(r[i] * r[-1] for r in rows), t / 5)
            if uneven == 0:
                for *key, p in regular:
                    self.assertAlmostEqual(sum(w for *k, w in rows if k == key), p)
            if uneven == 1:
                self.assertTrue(all(v % 2 == 0 for *key, _ in rows for v in key))
        with self.assertRaises(ValueError):
            list(alternating(times, 5, 2))

    def test_three_stops_against_individual_arrivals(self):
        # Eight seconds per cycle, starting anywhere in the cycle. Generate
        # the preceding cycle too so its second rider can still be waiting.
        def replay(phases, short, pair, ends):
            a, b, demand = 0, pair, 2
            saved = 0
            for i, phase in enumerate(phases):
                lag = [2, 1, 0][i] + b - a
                if i < 2:
                    saved -= lag  # one original rider exits
                limit = 3 if i == 0 else 4
                for start in range(phase - 14, ends[i], 8):
                    for t in (start, start + short):
                        if -6 <= t < ends[i]:
                            demand += 1
                            a += int(t < 0 and a < limit)
                            b += int(t < lag and b < limit)
            saved += (b - a) * 20 - b * (b - a)

            def extra(boarded):
                return sum(j // 4 for j in range(demand - boarded))

            return saved, extra(a) - extra(b)

        for short, pair in product((0, 2), (0, 2)):
            uneven = 1 - Fraction(short, 4)
            args = dict(aboard=2, spacing=4, transfers=pair, early=None, farr=3,
                        capacity=4, uneven=uneven)
            first = simulate([(6, 20)] * 4, [2, 1, 0, 0], 1, **args)
            values = corrections(6, [2, 1, 0], 4, pair, windows=(7, 8), dwell=1,
                                 aboard=2, spacing=4, uneven=uneven, prefix_only=True)
            if short == pair == 0:
                # At nine seconds all three stops can see two pairs after
                # the first pickup. The last bus can leave riders behind.
                with self.assertRaisesRegex(ValueError, "last-bus"):
                    corrections(6, [2, 1, 0], 4, pair, windows=(7, 9), dwell=1,
                                aboard=2, spacing=4, uneven=uneven, prefix_only=True)
            self.assertEqual(set(values), {(0, 0), (0, 1), (0, 2)})
            for (_, last), gain in values.items():
                results = [replay(phases, short, pair, ends)
                           for ends in product((7, 8), repeat=3)
                           if len(set(ends[:last+1])) == 1
                           for phases in product(range(8), repeat=3)]
                self.assertAlmostEqual(first.minutes * 60, mean(s for s, _ in results))
                self.assertAlmostEqual(gain, mean(g for _, g in results))
