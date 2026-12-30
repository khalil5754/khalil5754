import unittest
from fractions import Fraction
from math import inf
from random import Random
from statistics import mean, quantiles

from error_caps import band_radius, common, gaps, pairs, wins
from refresh import Calls
from selector import evaluate
from switch_ranks import leads
from switches import Replay


class CapTest(unittest.TestCase):
    def test_cap_both_losses_before_subtraction_and_ignore_revised_sizes(self):
        old = evaluate("2020-04", Calls(1, 1, 6), 0, 3)
        new = evaluate(old.month, Calls(200, 200, 80), 0, 3)
        path = [Replay(old, new), Replay(old, old)]
        self.assertEqual(pairs(path), [(3, 2), (3, 3), (3, 2)])
        self.assertEqual(gaps(pairs(path), 1), [0, 0, 0])
        self.assertEqual(gaps(pairs(path), inf), leads(path))

    def test_two_crossings_inside_segments_and_strict_consensus(self):
        errors = [(2, 1), (3, 5), (3, 5), (11, 7)]
        self.assertEqual(wins(errors), [(1, Fraction(7, 2)), (10, inf)])
        self.assertEqual(wins(errors, -1), [(Fraction(7, 2), 10)])
        self.assertEqual(common([errors, [(5, 2)]], 1), [(2, Fraction(7, 2)), (10, inf)])
        self.assertEqual(common([errors, [(1, 1)]], -1), [])

    def test_exclude_an_isolated_tie_and_a_flat_tied_region(self):
        self.assertEqual(wins([(2, 1), (2, 3), (4, 3)]), [(1, 3), (3, inf)])
        self.assertEqual(wins([(2, 1), (2, 3), (5, 4)]), [(1, 3), (4, inf)])
        self.assertEqual(wins([(2, 1), (1, 2)]), [])

    def test_uniform_band_against_direct_resampling_with_wrapped_tail(self):
        errors = [(2, 1), (5, 2), (4, 7), (1, 1), (0, 3)]
        rng = Random(491)
        maxima = []
        for _ in range(200):
            sample = []
            for size in (3, 2):
                start = rng.randrange(5)
                sample.extend((errors * 2)[start:start + size])
            maxima.append(max(abs(mean(gaps(sample, c)) - mean(gaps(errors, c)))
                              for c in range(8)))
        expected = quantiles(maxima, n=40, method="inclusive")[-1]
        self.assertAlmostEqual(band_radius(errors, 3, 200), expected)
        self.assertEqual(band_radius(errors, 5, 100), 0)
        self.assertEqual(band_radius([(2, 2)], 1), 0)
