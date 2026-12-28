import unittest

from interaction import SPRING, SUMMER, changes, compare, design, summarize
from replay import fit_pairs, growth, replay
from training import training_sets


class InteractionTest(unittest.TestCase):
    def setUp(self):
        months = [f"{2009+i//12}-{i%12+1:02d}" for i in range(10, 147)]
        self.history = months[:135]
        self.data = {i: {m: 1000 + 2*j + (j % 5) for j, m in enumerate(months[:135+i])}
                     for i in range(3)}
        self.data[1]["2021-01"] += 3
        self.rows = list(replay(self.data))

    def test_each_switch_always_displaces_its_own_older_pair(self):
        samples = training_sets(self.history)
        for reverse in (False, True):
            cells, others = design(self.history, reverse)
            a, b = samples["Replace"][1:3]
            if reverse:
                a, b = b, a
            self.assertEqual(len(others), 10)
            self.assertEqual(set(cells[True, True][10:] + others), set(samples["Original"]))
            for spring in (False, True):
                off, on = cells[spring, False], cells[spring, True]
                self.assertEqual(off[:-1], on[:-1])
                self.assertEqual((off[-1], on[-1]), (b, SUMMER))
                self.assertEqual(off[-2], SPRING if spring else a)
                for base in (off, on):
                    self.assertEqual(base[:10], samples["Replace"][3:13])
                    self.assertEqual(len(set(base)), 120)
                    self.assertTrue(set(base).isdisjoint(others))

    def test_score_original_against_first_release_and_refit_only_for_movement(self):
        target, movement, error = next(compare(self.data, self.rows))
        self.assertEqual(target, "2021-02")
        actual = growth(self.data[1], target)
        cells, others = design(self.history)
        for mask in (0, 37, 1023):
            selected = [p for i, p in enumerate(others) if mask & (1 << i)]
            for i in (0, 1):
                scores = []
                for summer in (False, True):
                    dates = cells[bool(i), summer][len(selected):] + selected
                    forecasts = []
                    for series in (self.data[0], self.data[1]):
                        pairs = [(growth(series, x), growth(series, y)) for x, y in dates]
                        forecasts.append(fit_pairs(pairs).predict(growth(series, "2021-01")))
                    old, new = forecasts
                    scores.append((abs(new - old), abs(old - actual)))
                self.assertAlmostEqual(movement[i][mask], scores[1][0] - scores[0][0])
                self.assertAlmostEqual(error[i][mask], scores[1][1] - scores[0][1])
        self.data[1]["2021-02"] *= 2
        self.data[2]["2020-05"] *= 2
        self.assertEqual(next(compare(self.data, self.rows)), (target, movement, error))

    def test_difference_of_differences_and_signs_after_averaging_dates(self):
        cells = {(False, False): [5, 4], (False, True): [3, 8],
                 (True, False): [9, 2], (True, True): [10, 3]}
        self.assertEqual(changes(cells), ([-2, 4], [1, 1], [3, -3]))
        self.assertEqual(summarize([[-2, 4], [2, -6]]), ([1, -2], 1, -1, 0))
