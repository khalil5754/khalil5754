import unittest

from leverage import compare_swaps, diagnose, swaps
from replay import replay
from restore import ANCHOR, movements, shapley
from robust import Scores, compare
from training import (CONTROLS, compare_training, matched_sets, monthly_contrasts,
                      monthly_sets, stability_gaps, training_sets)


class TrainingTest(unittest.TestCase):
    def setUp(self):
        # November 2009 through January 2021, plus two later releases.
        self.months = [f"{2009+i//12}-{i%12+1:02d}" for i in range(10, 147)]
        self.data = {i: {m: 1000+j*2+(j % 5) for j, m in enumerate(self.months[:135+i])}
                     for i in range(3)}

    def test_restoration_matches_both_endpoints_and_ignores_future_growth(self):
        self.data[1]["2021-01"] += 3
        rows = list(replay(self.data))
        month, labels, values = next(movements(self.data, rows))
        self.assertEqual((month, len(labels), len(values)), ("2021-02", 12, 4096))
        self.assertNotIn(ANCHOR, labels)
        single = next(compare_swaps(self.data, rows))[1]["2020-03 -> 2020-04"]
        full = next(compare_training(self.data, rows))[1]["Original"][0]
        self.assertAlmostEqual(values[0], single.movement)
        self.assertAlmostEqual(values[-1], full.movement)
        self.assertAlmostEqual(sum(shapley(values)), full.movement - single.movement)
        self.data[1]["2021-02"] *= 2
        self.data[2]["2020-03"] *= 2
        self.assertEqual(next(movements(self.data, rows)), (month, labels, values))

    def test_single_pair_swaps_have_the_same_119_observations(self):
        history = self.months[:135]
        samples = training_sets(history)
        fits = dict(swaps(history))
        base = fits.pop("Backfill")
        self.assertEqual(sorted(base), samples["Replace"])
        self.assertEqual(base[-1], samples["Replace"][0])
        self.assertEqual(len(fits), 13)
        self.assertEqual({pairs[-1] for pairs in fits.values()},
                         set(samples["Original"]) - set(samples["Drop"]))
        for pairs in fits.values():
            self.assertEqual(pairs[:-1], base[:-1])
            self.assertEqual(len(set(pairs)), 120)
        with self.assertRaisesRegex(ValueError, "13 pairs"):
            # A window ending in March 2030 no longer covers January 2020.
            list(swaps([f"{2019+i//12}-{i%12+1:02d}" for i in range(135)]))

    def test_frozen_line_only_updates_the_last_input(self):
        old = [(0, 0), (1, 2), (2, 4)]
        new = [(0, 0), (1, -1), (2, -2)]
        score = diagnose(old, new, 2, 3, 5)
        self.assertAlmostEqual(score.leverage, 5 / 6)
        self.assertEqual(score.slope, 2)
        self.assertEqual((score.frozen, score.movement, score.error), (2, 7, 1))

    def test_swaps_match_backfill_and_exclude_target_and_future_data(self):
        self.data[1]["2021-01"] += 3
        rows = list(replay(self.data))
        month, scores = next(compare_swaps(self.data, rows))
        base = next(compare_training(self.data, rows))[1]["Replace"][0]
        self.assertAlmostEqual(scores["Backfill"].movement, base.movement)
        self.assertAlmostEqual(scores["Backfill"].error, base.error)
        self.data[1]["2021-02"] *= 2
        self.data[2]["2020-03"] *= 2
        self.assertEqual(next(compare_swaps(self.data, rows)), (month, scores))
        self.assertEqual(list(compare_swaps(self.data, [(0, "2026-10", 0)])), [])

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

    def test_monthly_swaps_preserve_size_and_only_change_the_two_lags(self):
        samples = monthly_sets(self.months[:135])
        original = set(samples["Original"])
        replaced = set(samples["Replace"])
        for number in range(1, 13):
            month = f"2020-{number:02d}"
            adjacent = {p for p in original if month in p}
            self.assertEqual(len(adjacent), 2)
            removed = samples["Remove", month]
            restored = samples["Restore", month]
            for pairs in (removed, restored):
                self.assertEqual(len(pairs), 120)
                self.assertEqual(pairs, sorted(set(pairs)))
            self.assertEqual(original - set(removed), adjacent)
            self.assertEqual(set(restored) - replaced, adjacent)
            self.assertEqual(removed[:2], samples["Replace"][11:13])
            self.assertEqual(restored[:11], samples["Replace"][2:13])

    def test_monthly_shifts_use_different_baselines_and_ignore_new_targets(self):
        def scores(gap):
            return Scores(10, 0), Scores(10 + gap, 0)

        sample = {"Original": scores(-2), "Replace": scores(4)}
        for number in range(1, 13):
            month = f"2020-{number:02d}"
            sample["Remove", month] = scores(3)
            sample["Restore", month] = scores(-1)
        results = [("2026-08", sample), ("2026-09", dict(sample, Original=scores(1))),
                   ("2026-10", {})]
        shifts = list(monthly_contrasts(results))
        self.assertEqual(len(shifts), 24)
        self.assertEqual(shifts[0], ("Remove", "2020-01", 3, [5, 2]))
        self.assertEqual(shifts[-1], ("Restore", "2020-12", -1, [-5, -5]))

    def test_revising_a_level_can_affect_the_next_growth_rate(self):
        rows = list(replay(self.data))
        self.data[1]["2020-03"] += 300
        # Changing the March level changes March and April growth. Removing
        # March alone must still allow the April-to-May pair to change.
        _, scores = next(compare_training(self.data, rows, monthly=True))
        self.assertGreater(scores["Remove", "2020-03"][0].movement, 0)
        self.assertEqual(scores["Restore", "2020-09"][0].movement, 0)
        self.assertGreater(scores["Restore", "2020-03"][0].movement, 0)
