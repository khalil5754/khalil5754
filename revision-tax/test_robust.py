import unittest
from contextlib import redirect_stdout
from io import StringIO

from direction import block_interval
from replay import Line, first_revision_inputs, replay
from robust import Scores, compare, report, report_windows, score, theil_sen


class RobustForecastTest(unittest.TestCase):
    def test_windows_share_targets_and_end_at_the_original_cutoff(self):
        months = [f"{2000+i//12}-{i%12+1:02d}" for i in range(128)]
        data = {i: {m: 100+j for j, m in enumerate(months[:122+i])} for i in range(7)}
        rows = list(replay(data))
        data[1][months[121]] = 211
        data[1][months[122]] = 999
        for size in (36, 60, 120):
            month, actual, old, new = next(first_revision_inputs(data, rows, size))
            self.assertEqual((month, actual), rows[0][1:3])
            self.assertEqual(len(old), size + 1)
            self.assertAlmostEqual(old[0], 100 / (220 - size))
            self.assertEqual(old[:-1], new[:-1])
            self.assertAlmostEqual(new[-1], -900 / 220)
        with self.assertRaises(ValueError):
            next(first_revision_inputs(data, rows, 121))
        with redirect_stdout(StringIO()) as output:
            report_windows(data, iter(rows))
        self.assertEqual(output.getvalue().count("All 6\n"), 3)
        self.assertEqual(output.getvalue().count("Bonferroni across 6 comparisons"), 6)

    def test_adjusted_intervals_use_wider_tails_on_the_same_draws(self):
        values = list(range(20))
        low, high = block_interval(values, 3, draws=1000)
        lower, upper = block_interval(values, 3, draws=1000, comparisons=6)
        self.assertLess(lower, low)
        self.assertGreater(upper, high)
        with self.assertRaises(ValueError):
            block_interval(values, 3, comparisons=0)

    def test_one_extreme_response_leaves_six_of_ten_slopes_intact(self):
        line = theil_sen([1, 3, 7, 15, 31, 999])
        self.assertEqual(line, Line(0, 1, 2))

    def test_skip_vertical_pairs_but_keep_all_residuals(self):
        self.assertEqual(theil_sen([1, 1, 3, 7]), Line(0, -0.5, 2.5))
        self.assertEqual(theil_sen([2, 2, 2, 9]).predict(2), 2)

    def test_movement_uses_both_forecasts_error_uses_only_original(self):
        def repeat(values):
            return Line(0, 0, 1)

        # The two forecasts miss by the same amount on opposite sides.
        self.assertEqual(score(repeat, [1], [5], 3), Scores(4, 2))

    def test_both_models_stop_before_target_and_ignore_later_releases(self):
        months = [f"{2010+i//12}-{i%12+1:02d}" for i in range(64)]
        data = {i: {m: 100+j for j, m in enumerate(months[:62+i])} for i in range(3)}
        rows = list(replay(data))
        initial = next(compare(data, rows))
        self.assertEqual(initial[1].error, abs(rows[0][3] - rows[0][2]))
        self.assertEqual([s.movement for s in initial[1:]], [0, 0])
        data[1][months[62]] = 900
        data[2][months[61]] = 10
        self.assertEqual(next(compare(data, rows)), initial)
        data[1][months[61]] = 155
        changed = next(compare(data, rows))
        for before, after in zip(initial[1:], changed[1:]):
            self.assertEqual(before.error, after.error)
            self.assertGreater(after.movement, 0)

    def test_drop_only_the_named_scores_and_keep_sign_of_comparison(self):
        results = [("2020-04", Scores(4, 1), Scores(0, 2)),
                   ("2020-05", Scores(2, 8), Scores(3, 1)),
                   ("2021-04", Scores(0, 2), Scores(1, 3))]
        with redirect_stdout(StringIO()) as output:
            report(results)
        self.assertIn("Without 2020-04 2\nmovement 1 2 1", output.getvalue())
        self.assertIn("Without 2020-05 2\nmovement 2 0.5 -1.5\nerror 1.5 2.5 1", output.getvalue())
        self.assertIn("Without 2020 1\nmovement 0 1 1", output.getvalue())
