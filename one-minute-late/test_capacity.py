import unittest
from fractions import Fraction
from itertools import product

from capacity import arrivals, capacity_scores
from recovery import destination_scores


class CapacityTest(unittest.TestCase):
    def test_pair_counts_use_one_phase_even_across_a_spacing_boundary(self):
        self.assertEqual(list(arrivals(5, 2, 4)),
                         [(2, 2, Fraction(1, 4)), (1, 2, Fraction(1, 2)), (1, 1, Fraction(1, 4))])
        self.assertEqual(list(arrivals(7, Fraction(3, 2), 4)),
                         [(2, 3, Fraction(1, 8)), (2, 2, Fraction(5, 8)), (1, 2, Fraction(1, 4))])

    def test_match_rider_by_rider_replay_for_every_phase_on_a_short_route(self):
        gaps = [(4, 11), (4, 10), (4, 9), (4, 8), (4, 7), (4, 6)]
        delays = [2, 2, 2, 1, 1, 0]
        score = capacity_scores(gaps, delays, farr=3, aboard=2, spacing=3)

        def arrival_sum(phases, profile, cap):
            # Two original riders. Everyone boarding before stop 3 exits
            # there. All others ride one stop. Times relative to the
            # scheduled arrival of this bus at each rider's destination.
            riding = [0, 1]
            total = profile[0] + profile[1]
            for i, phase in enumerate(phases):
                riding = [dest for dest in riding if dest > i]
                dest = max(3, i + 1)
                before, after = gaps[i]
                for t in range(phase - before, after, 3):
                    if t < profile[i] and len(riding) < cap:
                        total += profile[dest]
                        riding.append(dest)
                    else:
                        total += gaps[dest][1]
            return total

        for cap in range(2, 7):
            gains = [arrival_sum(p, [0]*6, cap) - arrival_sum(p, delays, cap)
                     for p in product(range(3), repeat=5)]
            self.assertEqual(score(cap), (Fraction(sum(gains), len(gains)),
                                          Fraction(sum(g > 0 for g in gains), len(gains))))

    def test_unlimited_mean_matches_destination_model_and_ties_are_not_wins(self):
        gaps = [(720, 1200)] * 45
        delays = [27] * 30 + list(range(14, -1, -1))
        rates = [Fraction(5, 44)] * 44 + [0]
        original, trips = destination_scores(gaps, rates, [1]*30 + [0]*15, delays)
        expected = original + sum(row[max(0, 38-i)] for i, row in enumerate(trips))
        self.assertEqual(capacity_scores(gaps, delays)(78)[0], expected)
        self.assertEqual(capacity_scores(gaps, [0]*45)(54), (0, 0))
        with self.assertRaises(ValueError):
            capacity_scores(gaps, delays)(29)
        with self.assertRaises(ValueError):
            capacity_scores(gaps, delays, spacing=750)
