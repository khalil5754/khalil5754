import unittest
from fractions import Fraction

from dispatch import decisions, payoff, value
from walk_bounds import policies, summary, worst


class WalkBoundsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = list(decisions())
        cls.rows = list(policies(cls.cases))

    def test_point_mass_asymmetric_mix_and_endpoints(self):
        self.assertEqual(worst([4, -1, 4], 1), (-1, 1, 1))
        self.assertEqual(worst([1, 8, 8, 2], 1), (Fraction(4, 3), 0, 3))
        self.assertEqual(worst([4, -1], 0), (4, 0, 0))
        self.assertEqual(worst([4, -1], 1), (-1, 1, 1))
        with self.assertRaises(ValueError):
            worst([4, -1], 2)

    def test_each_bound_is_attainable_and_has_a_supporting_line(self):
        for _, policy in self.rows:
            for _, curve, floor in policy.values():
                _, a, b = worst(curve)
                if a == b:
                    self.assertEqual(curve[8], floor)
                else:
                    self.assertEqual((8 - a) * curve[b] + (b - 8) * curve[a], (b - a) * floor)
                # A line below all payoffs through (8, floor) guarantees at
                # least floor for every distribution with mean eight.
                left = max((curve[i] - floor) / (i - 8) for i in range(8))
                right = min((curve[i] - floor) / (i - 8) for i in range(9, 21))
                self.assertLessEqual(left, right)
                self.assertGreaterEqual(curve[8], floor)

    def test_choose_before_walking_and_keep_the_original_game_scores(self):
        for (_, hold, scores), (_, policy) in zip(self.cases, self.rows, strict=True):
            self.assertEqual(value(hold, policy["Game"][0]), max(scores))
            restricted, _, bound = policy["Restricted"]
            self.assertIn(restricted, (0, hold[1], 27))
            self.assertGreaterEqual(bound, policy["Game"][2])
            chosen, _, floor = policy["Maximin"]
            self.assertGreaterEqual(floor, bound)
            self.assertGreaterEqual(floor, 0)
            for d in range(28):
                other = worst([payoff(hold, d, hold[1] + t) for t in range(21)])[0]
                self.assertLessEqual(other, floor)
                if d < chosen:
                    self.assertLess(other, floor)

    def test_shared_mix_is_less_adverse_than_separate_mixes(self):
        count, original, common, separate, a, b = summary(self.rows, "Grace")
        self.assertEqual((count, a, b), (38, 5, 20))
        self.assertEqual(common, sum((4 * p["Grace"][1][5] + p["Grace"][1][20]) / 5
                                     for _, p in self.rows))
        self.assertLess(separate, common)
        self.assertLess(common, 0)
        self.assertGreater(original, 0)
        self.assertGreater(summary(self.rows, "Maximin")[3], 0)
