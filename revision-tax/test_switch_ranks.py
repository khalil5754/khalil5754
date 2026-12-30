import unittest

from refresh import Calls
from selector import evaluate
from switch_ranks import averages, jackknife, leads, reversals
from switches import Replay


def history(month, updates):
    # Original forecasts 1 and 5, actual 2. Keeping 1 beats updating by 2.
    old = evaluate(month, Calls(1, 1, 5), 0, 2)
    return [Replay(old, evaluate(month, Calls(50, 50, 30 if update else 80), 0, 2))
            for update in updates]


class SwitchRankTest(unittest.TestCase):
    def test_original_benchmarks_and_replayed_choices(self):
        path = history("2019-01", [True, False])
        self.assertEqual(leads(path), [2, 0, 2])
        self.assertEqual(leads(path, "vs_median"), [1, -1, 1])
        self.assertEqual(leads(path, group="freeze 2020"), [2, 0, 2])
        self.assertEqual(leads(history("2020-01", [True, False]), group="freeze 2020"),
                         [2, 2, 2])

    def test_attribution_keeps_other_months_in_denominator(self):
        paths = [history("2019-01", [True, False]), history("2019-02", [True, True])]

        def scores(group):
            return averages([leads(p, group=group) for p in paths])

        self.assertEqual(scores("all"), [2, 0, 1])
        self.assertEqual(scores("temporary"), [2, 1, 2])
        self.assertEqual(scores("still changed"), [2, 1, 1])

    def test_ties_are_not_reversals_and_first_replay_is_zero(self):
        self.assertEqual(reversals([-1, 2, 0, -1, 3]), [0, 3])
        self.assertEqual(reversals([0, -1, 1]), [])
        self.assertEqual(reversals([1, 0, -1]), [1])

    def test_unchanged_month_can_determine_whether_ranking_flips(self):
        rows = [[-3, -3], [4, 2], [0, 0]]
        self.assertEqual(reversals(averages(rows)), [0])
        self.assertEqual(list(jackknife(rows)), [[2, 1], [-1.5, -1.5], [0.5, -0.5]])
        with self.assertRaises(ValueError):
            averages([[1, 2], [1]])
