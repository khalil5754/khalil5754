import unittest
from fractions import Fraction
from itertools import product

from precision import Lead, audit, bounds, first_rate
from selector import Decision


class PrecisionTest(unittest.TestCase):
    def test_overlapping_scores_against_full_grid_including_interiors(self):
        for printed in ([0, 0, 0, 0, 0], [-2, 1, 1, 0, 1], [1, -1, 2, -1, 0]):
            cells = [(2*x-1, 2*x, 2*x+1) for x in printed]
            for flags in product((False, True), repeat=3):
                def score(path):
                    return sum(abs(y - b) - abs(y - (b if update else a))
                               for a, b, y, update in zip(path, path[1:], path[2:], flags))

                values = [score(path) for path in product(*cells)]
                self.assertEqual(bounds(printed, flags),
                                 Lead(min(values), score([2*x for x in printed]), max(values)))

    def test_one_release_cannot_take_two_values(self):
        # Either score alone can reach -2. If the first does, its update
        # equals its target, so the next two forecasts are identical.
        self.assertEqual(bounds([0, 0, 0], [False]).low, -2)
        self.assertEqual(bounds([0, 0, 0, 0], [False, False]), Lead(-2, 0, 4))
        self.assertFalse(Lead(-2, 0, 0).uncertain)
        self.assertTrue(Lead(0, 1, 2).uncertain)
        with self.assertRaises(ValueError):
            bounds([0, 1], [False])

    def test_exact_decimal_rounding_and_no_test_outcome_in_lead(self):
        rate = first_rate({"2020-02": 10025, "2020-01": 10000})
        self.assertEqual(rate, Fraction(1, 4))
        # The first forecast is 0, its update is 0.25 and the target is 0.
        # At one decimal place the update rounds to even at 0.2.
        first = Decision("2020-03", False, 1, 0, 0, 0.25, 0)
        for outcome in (-10, 10):
            current = first._replace(month="2020-04", vs_updated=outcome)
            _, saved, lead = next(audit([0, rate, 0, outcome], [first, current], 1, 1, start=1))
            self.assertEqual(saved, 0.25)
            self.assertEqual(lead.printed, 4)
        with self.assertRaises(ValueError):
            list(audit([0, rate, 0, 1], [first, current], 2, 1, start=1))
