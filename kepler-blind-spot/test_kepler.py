from itertools import combinations
import unittest

from kepler import coverage, load_counts


class CoverageTest(unittest.TestCase):
    def test_shuffle_with_unequal_numbers_of_crossings(self):
        # All ways to distribute five covered intervals across eight bins.
        rates = []
        for indices in combinations(range(8), 5):
            counts = [int(i in indices) for i in range(8)]
            hits, expected = coverage(counts, 3, 1)
            rates.append(sum(h >= 3 for h in hits) / 3)
        self.assertAlmostEqual(expected, sum(rates) / len(rates))

    def test_one_day_earlier(self):
        counts = load_counts()
        self.assertEqual(sum(counts), 38877)
        for minimum, passed, flips in [(4, 973, []), (6, 848, [1251]), (8, 677, None)]:
            hits, _ = coverage(counts, 1460, minimum)
            self.assertEqual(sum(h >= 3 for h in hits), passed)
            changes = [i for i, h in enumerate(hits) if h == 4 and hits[i - 4] == 0]
            self.assertEqual(len(changes), 3 if flips is None else len(flips))
            if flips is not None:
                self.assertEqual(changes, flips)
