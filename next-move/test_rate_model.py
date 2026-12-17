import unittest

from baseline import read_rates
from fetch_releases import ROOT
from rate_model import features, replay


class RateModelTest(unittest.TestCase):
    def test_newest_change_first_and_missing_lags_zero(self):
        rates = list(enumerate([100, 125, 125, 75, 50]))
        self.assertEqual(list(features(rates)), [
            (125, 25, 0, 0),
            (125, 0, 25, 0),
            (75, -50, 0, 25),
            (50, -25, -50, 0),
        ])

    def test_valid_probabilities_for_every_decision(self):
        calls = list(replay(read_rates(ROOT / "decisions.csv")))
        self.assertEqual(len(calls), 32)
        for _, p, actual in calls:
            self.assertEqual(set(p), {"cut", "hold", "hike"})
            self.assertAlmostEqual(sum(p.values()), 1)
            self.assertTrue(all(0 < value < 1 for value in p.values()))
            self.assertIn(actual, p)

    def test_changing_the_outcome_cannot_change_its_forecast(self):
        rates = read_rates(ROOT / "decisions.csv")
        day, original, actual = next(replay(rates))
        altered = [(d, 900 if d >= day else bp) for d, bp in rates]
        _, revised, new_actual = next(replay(altered))
        self.assertNotEqual(actual, new_actual)
        self.assertEqual(original, revised)
