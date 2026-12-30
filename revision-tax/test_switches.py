import unittest

from refresh import Calls
from sectors import ALL, GOODS, SERVICES
from selector import evaluate
from switches import Replay, compare, differences, paths
from track_record import records


class SwitchTest(unittest.TestCase):
    def test_choice_only_scores_both_directions_with_original_numbers(self):
        def decision(a, b, actual=1):
            return evaluate("2020-01", Calls(a, a, b), 0, actual)

        keep = decision(1, 5)
        update = decision(3, 1)
        self.assertEqual(Replay(keep, update).switch_gain, -4)
        self.assertEqual(Replay(update, keep).switch_gain, -2)
        self.assertEqual(Replay(keep, decision(100, 200)).switch_gain, 0)
        self.assertEqual(Replay(decision(1, 5, 5), decision(100, 10, 5)).switch_gain, 4)
        self.assertEqual(Replay(decision(0, 2), update).switch_gain, 0)

    def panel(self):
        months = [f"2022-{i:02}" for i in range(1, 8)]
        return {label: {
            1: dict(zip(months, [100, 100, 125, 100])),
            2: dict(zip(months, [200, 150, 100, 80, 88])),
            3: dict(zip(months, [100, 105, 115, 100, 100, 105])),
            4: dict(zip(months, [100, 110, 99, 99, 198, 120, 140])),
        } for label in (ALL, GOODS, SERVICES)}

    def test_same_day_rebuild_can_reverse_before_the_outcome_is_known(self):
        panel = self.panel()
        short = dict(paths(panel, pairs=2, horizon=1))[GOODS]
        self.assertEqual(len(short), 2)
        # At the update release the revised median is -25. Rebuilding
        # prefers -20 to +10, then flips back with the outcome release.
        self.assertEqual(differences(short[0]), [True, False])
        self.assertAlmostEqual(short[0][0].switch_gain, -20)
        self.assertEqual(short[0][1].switch_gain, 0)
        panel[GOODS][3]["2022-06"] = 70
        changed = dict(paths(panel, pairs=2, horizon=1))[GOODS][0]
        self.assertEqual(differences(changed), [True, False])
        self.assertGreater(changed[0].switch_gain, 0)

    def test_common_horizon_drops_short_paths_and_agrees_with_latest(self):
        panel = self.panel()
        path, = dict(paths(panel, pairs=2, horizon=2))[GOODS]
        self.assertEqual(differences(path), [True, False, True])
        self.assertEqual(path[-1], dict(compare(panel, pairs=2))[GOODS][0])
        self.assertEqual(dict(paths(panel, pairs=2, horizon=3))[GOODS], [])
        with self.assertRaises(ValueError):
            list(paths(panel, pairs=2, horizon=-1))

    def test_rebuilding_the_scorecard_stops_before_the_current_answer(self):
        panel = self.panel()

        def picks():
            rows = dict(paths(panel, pairs=2, horizon=4, partial=True))[GOODS]
            self.assertEqual(list(map(len, rows)), [3, 2])
            return records(rows, 1, span=1)

        initial = picks()
        self.assertEqual(initial["as of"].lead, 0)
        self.assertAlmostEqual(initial["latest"].lead, 90)
        # Change both an old input and the current outcome on the next release.
        panel[GOODS][4].update({"2022-05": 99, "2022-07": 999})
        later = picks()
        self.assertEqual(later["saved"], initial["saved"])
        self.assertEqual(later["as of"], initial["as of"])
        self.assertNotEqual(later["latest"], initial["latest"])

    def test_all_past_scores_use_one_vintage_and_ties_favour_updating(self):
        def history(month, gaps):
            def row(gap):
                return evaluate(month, Calls(0, 0, 10), 0, (10 - gap) / 2)

            return [Replay(row(1), row(gap)) for gap in gaps]

        # The as-of diagonal picks +3 at age two and -3 at age one.
        paths_by_month = [history("2020-03", [0, 1, 3, 5]),
                          history("2020-04", [1, -3, 1]), history("2020-05", [-9, 2])]
        result = records(paths_by_month, 2, span=2)
        self.assertEqual(result["saved"].lead, 2)
        self.assertEqual(result["latest"].lead, 6)
        self.assertEqual(result["as of"].lead, 0)
        self.assertFalse(result["as of"].selective)
        self.assertTrue(result["as of"].hinges_on_april)
        with self.assertRaises(ValueError):
            records(paths_by_month, 1, span=2)

    def test_latest_vintage_stops_at_each_cutoff_and_truth_stays_fixed(self):
        panel = self.panel()

        def first():
            return dict(compare(panel, pairs=2))[GOODS][0]

        row = first()
        # Actual +5. Original picks +10 over -20. Revised picks 0 over +100.
        self.assertTrue(row.original.update)
        self.assertFalse(row.revised.update)
        self.assertAlmostEqual(row.switch_gain, -20)
        self.assertAlmostEqual(row.revised.error, 5)
        self.assertAlmostEqual(row.revised.vs_updated, 90)
        self.assertAlmostEqual(row.revised.vs_median, 0)
        panel[GOODS][4].update({"2022-06": 30, "2022-07": 70})
        self.assertEqual(first(), row)
        panel[GOODS][4]["2022-05"] = 99
        tied = first()
        self.assertEqual(tied.original, row.original)
        self.assertFalse(tied.revised.update)
        self.assertEqual(tied.revised.correct, 0.5)
