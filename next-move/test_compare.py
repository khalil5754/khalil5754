import unittest

import numpy as np

from baseline import read_rates
from compare import compare, documents, gain, interval, omit_one
from fetch_releases import ROOT


class ComparisonTest(unittest.TestCase):
    def setUp(self):
        self.rates = read_rates(ROOT / "decisions.csv")
        self.records = [
            {"date": day.isoformat(), "text": "Opening.\n\nPrice growth is slowing."}
            for day, _ in self.rates
        ]

    def test_changes_have_direction(self):
        self.records[1]["text"] = "Opening.\n\nPrice growth is rising."
        docs = dict(documents(self.records))
        counts = docs[self.rates[1][0]]
        self.assertEqual(counts["+growth is rising"], 1)
        self.assertEqual(counts["-growth is slowing"], 1)
        self.assertNotIn("opening price growth", counts)

    def test_unpublished_words_do_not_change_the_prediction(self):
        first = next(compare(self.rates, self.records))
        for r in self.records:
            if r["date"] >= first[0].isoformat():
                r["text"] = "Opening.\n\nFuture words are unavailable."
        self.assertEqual(first, next(compare(self.rates, self.records)))
        self.assertAlmostEqual(sum(first[-1].values()), 1)

    def test_paired_resampling_keeps_proportional_losses_together(self):
        losses = np.array([[1, .9], [4, 3.6], [2, 1.8]])
        self.assertAlmostEqual(gain(losses), 10)
        np.testing.assert_allclose(interval(losses, 2), [10, 10])

    def test_omit_both_scores_for_one_meeting(self):
        losses = np.array([[1, 2], [3, 1], [1, 1]])
        np.testing.assert_allclose(omit_one(losses), [50, -50, 25])
        with self.assertRaises(ValueError):
            omit_one(losses[:1])
