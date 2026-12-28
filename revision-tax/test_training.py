import unittest

from replay import replay
from robust import compare
from training import compare_training, training_sets


class TrainingTest(unittest.TestCase):
    def setUp(self):
        # November 2009 through January 2021, plus two later releases.
        self.months = [f"{2009+i//12}-{i%12+1:02d}" for i in range(10, 147)]
        self.data = {i: {m: 1000+j*2+(j % 5) for j, m in enumerate(self.months[:135+i])}
                     for i in range(3)}

    def test_remove_both_ends_of_each_lag_without_bridging_the_gap(self):
        samples = training_sets(self.months[:135])
        self.assertEqual([len(p) for p in samples.values()], [120, 107, 120])
        self.assertEqual(samples["Replace"][13:], samples["Drop"])
        self.assertEqual(samples["Replace"][-1], ("2019-11", "2019-12"))
        self.assertFalse(any(m.startswith("2020-") for p in samples["Replace"] for m in p))
        with self.assertRaises(ValueError):
            training_sets(self.months[1:135])
        with self.assertRaises(ValueError):
            training_sets(self.months[:30] + self.months[31:])

    def test_original_matches_ten_year_replay_and_later_target_is_excluded(self):
        self.data[1]["2021-01"] += 3
        rows = list(replay(self.data))
        month, scores = next(compare_training(self.data, rows))
        self.assertEqual(month, "2021-02")
        self.assertEqual(scores["Original"], next(compare(self.data, rows, 120))[1:])
        self.data[1]["2021-02"] *= 2
        self.data[2]["2019-10"] *= 2
        self.assertEqual(next(compare_training(self.data, rows)), (month, scores))

    def test_training_exclusion_keeps_january_as_the_forecast_input(self):
        rows = list(replay(self.data))
        self.data[1]["2020-04"] += 100
        _, scores = next(compare_training(self.data, rows))
        for label in ("Drop", "Replace"):
            self.assertEqual([s.movement for s in scores[label]], [0, 0])
        self.data[1]["2021-01"] += 20
        _, changed = next(compare_training(self.data, rows))
        for label in ("Drop", "Replace"):
            self.assertGreater(changed[label][0].movement, 0)
