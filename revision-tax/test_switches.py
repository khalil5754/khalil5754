import unittest

from refresh import Calls
from sectors import ALL, GOODS, SERVICES
from selector import evaluate
from switches import Replay, compare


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

    def test_latest_vintage_stops_at_each_cutoff_and_truth_stays_fixed(self):
        months = [f"2022-{i:02}" for i in range(1, 8)]
        panel = {label: {
            1: dict(zip(months, [100, 100, 125, 100])),
            2: dict(zip(months, [200, 150, 100, 80, 88])),
            3: dict(zip(months, [100, 105, 115, 100, 100, 105])),
            4: dict(zip(months, [100, 110, 99, 99, 198, 120, 140])),
        } for label in (ALL, GOODS, SERVICES)}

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
