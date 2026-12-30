import unittest

from refresh import Calls
from selector import evaluate
from switch_cost import Impact, hidden_share, impact
from switches import Replay


def history(actual, flags):
    def decision(a, b):
        return evaluate("2016-03", Calls(a, a, b), 0, actual)

    original = decision(1, 5)
    return [Replay(original, decision(200, 100) if flag else decision(100, 200))
            for flag in flags]


class ImpactTest(unittest.TestCase):
    def test_score_original_numbers_and_weight_every_pre_endpoint_release(self):
        # Two switches in four snapshots, each saving four points.
        rows = history(5, [True, False, True, False, False])
        self.assertEqual(impact(rows), Impact("2016-03", 2, 0, 2))
        self.assertEqual(impact(history(1, [True, False, False])),
                         Impact("2016-03", 0, 2, 2))

    def test_final_switch_disqualifies_even_if_it_reverted_earlier(self):
        visible = impact(history(1, [True, False, True]))
        hidden = impact(history(5, [True, True, False]))
        self.assertEqual(visible, Impact("2016-03", 0, 0, 2))
        self.assertEqual(hidden_share([visible, hidden]), 4 / 6)
        self.assertEqual(visible.net, 0)

    def test_offsetting_gains_and_losses_still_count_towards_share(self):
        rows = [impact(history(actual, [True, False])) for actual in (1, 5)]
        self.assertEqual([r.net for r in rows], [-4, 4])
        self.assertEqual(hidden_share(rows), 1)

    def test_ties_and_endpoint_only_switches_make_no_contribution(self):
        rows = [impact(history(3, [True, False])), impact(history(1, [False, True]))]
        self.assertIsNone(hidden_share(rows))
        with self.assertRaises(ValueError):
            impact(history(1, [False]))
