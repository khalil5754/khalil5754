import unittest
from datetime import date

from replay import growth, replay


class VintageTest(unittest.TestCase):
    def test_median_uses_growth_through_the_same_cutoff_in_each_vintage(self):
        months = [f"{2010+i//12}-{i%12+1:02d}" for i in range(64)]
        releases = {i: {m: 100+j for j, m in enumerate(months[:62+i])}
                    for i in range(3)}
        releases[2] = {m: 200+j for j, m in enumerate(months)}
        row = next(replay(releases))
        # The 61 rates decrease, putting the 31st rate in the middle.
        self.assertAlmostEqual(row[7], 100 / 130)
        self.assertAlmostEqual(row[8], 100 / 230)
        self.assertAlmostEqual(row[2], 100 / 161)
        releases[2][months[62]] = 10000
        releases[2][months[63]] = 1
        self.assertEqual(row, next(replay(releases)))

    def test_growth_crosses_year_boundary(self):
        values = {"2019-12": 100, "2020-01": 103}
        self.assertAlmostEqual(growth(values, "2020-01"), 3)

    def test_future_revisions_only_affect_revised_model(self):
        months = [f"{2010+i//12}-{i%12+1:02d}" for i in range(64)]
        releases = {date(2015, i+3, 1): {m: 100+j for j, m in enumerate(months[:62+i])}
                    for i in range(3)}
        first = next(replay(releases))
        latest = releases[max(releases)]
        latest[months[-1]] = 5000
        self.assertEqual(first, next(replay(releases)))
        latest[months[61]] += 10
        changed = next(replay(releases))
        self.assertEqual(first[:4], changed[:4])
        self.assertNotEqual(first[4], changed[4])
