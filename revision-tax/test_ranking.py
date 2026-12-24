import unittest

from direction import block_interval
from ranking import gaps, omissions
from replay import replay


class RankingTest(unittest.TestCase):
    def test_median_compared_with_both_rules_in_matching_vintages(self):
        row = ("issued", "target", 2, 4, 5, 1, -2, 2, 3)
        self.assertEqual(gaps(row, "AR", "median"), (2, 2))
        self.assertEqual(gaps(row, "repeat", "median"), (1, 3))
        self.assertEqual(gaps(row, "median", "repeat"), (-1, -3))

    def test_same_first_release_for_both_rules_and_vintages(self):
        # AR misses by 1 and 3. Repeating the last rate misses by 4 and 1.
        row = ("issued", "target", -2, -1, 1, -6, -3)
        self.assertEqual(gaps(row), (-3, 2))

    def test_drop_same_month_and_preserve_ties(self):
        pairs = [(-2, 1), (2, 1), (-1, -3)]
        self.assertEqual(list(omissions(pairs)), [(1, -1), (-1, -1), (0, 1)])

    def test_gap_already_in_percentage_points(self):
        bounds = block_interval([0.25, -0.5, 1], 3, draws=50, scale=1)
        self.assertEqual(bounds, (0.25, 0.25))

    def test_persistence_cannot_use_the_target_or_future_revisions_to_it(self):
        months = [f"{2010+i//12}-{i%12+1:02d}" for i in range(64)]
        data = {i: {m: 100+j for j, m in enumerate(months[:62+i])} for i in range(3)}
        data[2][months[61]] = 150
        first = next(replay(data))
        self.assertAlmostEqual(first[5], 100 / 160)
        self.assertAlmostEqual(first[6], -1000 / 160)
        data[2][months[62]] = 999
        self.assertEqual(first, next(replay(data)))
        self.assertAlmostEqual(first[2], 100 / 161)
