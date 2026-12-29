import unittest
from datetime import date

from refresh import Calls
from selector import backtest, choose, evaluate


class SelectorTest(unittest.TestCase):
    def test_equal_distances_keep_original_and_equal_errors_share_credit(self):
        self.assertFalse(choose(-1, 3, 1))
        self.assertFalse(choose(2, 2, 0))
        score = evaluate("2020-01", Calls(-1, 500, 3), 3, 1)
        self.assertTrue(score.update)
        self.assertEqual(score.correct, 0.5)
        self.assertEqual((score.vs_frozen, score.vs_updated), (0, 0))

    def test_choice_is_blind_to_outcome_and_revisions_only_call(self):
        win = evaluate("2020-01", Calls(-4, 1, 2), 0, 3)
        loss = evaluate("2020-01", Calls(-4, -4, 2), 0, -4)
        self.assertTrue(win.update and loss.update)
        self.assertEqual((win.correct, win.error, win.vs_frozen, win.vs_median), (1, 1, 6, 2))
        self.assertEqual((loss.correct, loss.error, loss.vs_frozen, loss.vs_median), (0, 6, -6, -2))
        keep = evaluate("2020-01", Calls(0, 1, -3), 1, -2)
        self.assertFalse(keep.update)
        self.assertEqual((keep.correct, keep.vs_frozen, keep.vs_updated), (0, 0, -1))

    def test_original_median_and_release_specific_growth_survive_future_revisions(self):
        months = [f"2021-{i:02}" for i in range(1, 8)]
        data = {
            date(2021, 6, 1): dict(zip(months, [100, 100, 125, 100])),
            date(2021, 7, 1): dict(zip(months, [200, 150, 100, 80, 88])),
            date(2021, 8, 1): dict(zip(months, [100, 105, 115, 100, 100, 105])),
        }
        results = backtest(data, pairs=2)
        row, = results["Repeat last"]
        # Original median 0 chooses +10 over -20. Revised median -25
        # would keep -20. First growth is +5 using the new denominator.
        self.assertEqual(row.month, "2021-06")
        self.assertTrue(row.update)
        self.assertAlmostEqual(row.error, 5)
        self.assertAlmostEqual(row.vs_frozen, 20)
        self.assertAlmostEqual(row.vs_median, 0)
        data[date(2021, 9, 1)] = dict(zip(months, [100, 101, 120, 115, 99, 80, 95]))
        longer = backtest(data, pairs=2)
        for name in results:
            self.assertEqual(longer[name][0], results[name][0])
            self.assertEqual(len(longer[name]), 2)
