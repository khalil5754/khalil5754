import unittest
from datetime import date

from baseline import read_rates
from evaluation import FIRST, LAST, folds
from fetch_releases import ROOT


class FoldTest(unittest.TestCase):
    def setUp(self):
        self.dates = [day for day, _ in read_rates(ROOT / "decisions.csv")]

    def test_fixed_window(self):
        rows = list(folds(self.dates))
        self.assertEqual(len(rows), 32)
        self.assertEqual(rows[0][1:], (date(2021, 12, 8), FIRST))
        self.assertEqual(rows[-1][2], LAST)
        self.assertEqual(list(folds(self.dates + [date(2026, 1, 1)])), rows)

    def test_only_resolved_labels_enter_training(self):
        next_date = dict(zip(self.dates, self.dates[1:]))
        for training, issued, target in folds(self.dates):
            self.assertEqual(training[0], self.dates[1])
            self.assertEqual(next_date[training[-1]], issued)
            self.assertTrue(all(next_date[d] <= issued for d in training))
            self.assertEqual(next_date[issued], target)

    def test_reject_duplicate_or_reversed_dates(self):
        for dates in [self.dates * 2, [FIRST, FIRST]]:
            with self.assertRaises(ValueError):
                list(folds(dates))
