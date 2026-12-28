import unittest

from replay import replay
from robust import Scores, compare
from training import CONTROLS, compare_training, matched_sets, stability_gaps, training_sets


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

    def test_controls_use_identical_backfill_and_remove_only_the_named_year(self):
        samples = matched_sets(self.months[:135])
        for year in CONTROLS:
            pairs = samples[year]
            self.assertEqual(len(pairs), 120)
            self.assertEqual(pairs[:13], samples["Replace"][:13])
            kept = [p for p in samples["Original"] if all(int(m[:4]) != year for m in p)]
            self.assertEqual(pairs[13:], kept)
            self.assertIn(("2020-03", "2020-04"), pairs)

    def test_reject_partial_control_year_even_if_2020_is_complete(self):
        # A ten-year fit ending in June 2027 no longer covers all of 2017.
        dates = [f"{2016+i//12}-{i%12+1:02d}" for i in range(3, 138)]
        with self.assertRaisesRegex(ValueError, "2017"):
            matched_sets(dates)

    def test_controls_keep_the_same_cutoff_and_first_estimate(self):
        rows = list(replay(self.data))
        before = next(compare_training(self.data, rows, controls=True))
        self.data[1]["2021-02"] *= 2
        self.data[2]["2019-10"] *= 2
        self.assertEqual(before, next(compare_training(self.data, rows, controls=True)))

    def test_gap_is_paired_in_month_order_and_stops_at_the_frozen_endpoint(self):
        scores = {y: (Scores(4, 1), Scores(2, 9)) for y in CONTROLS}
        scores["Replace"] = (Scores(1, 9), Scores(5, 1))
        later = {key: pair[::-1] for key, pair in scores.items()}
        gaps = stability_gaps([("2026-08", scores), ("2026-09", later), ("2026-10", {})])
        self.assertEqual(gaps[2020], [4, -4])
        self.assertEqual(gaps[2017], [-2, 2])
