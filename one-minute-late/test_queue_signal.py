import unittest
from random import Random

from queue_signal import Trial, census, evaluate, exposure, fit, sample
from random_queues import night


class QueueSignalTest(unittest.TestCase):
    def test_departure_clock_and_pair_arrivals(self):
        fractions = exposure([100, 105, 110, 120], 100, 10)
        self.assertEqual(fractions, [1, 0.5, 0, 0])
        # The previous bus has yet to clear the last two stops. At the
        # second stop one pair arrived before departure and one after.
        draws = iter([0.9, 0.49, 0.51])
        self.assertEqual(census([2, 4, 2, 8], fractions, 2, draws.__next__), (4, 6, 16))
        with self.assertRaises(ValueError):
            exposure([99], 100, 10)
        with self.assertRaises(ValueError):
            census([2], fractions, 1, lambda: 0)

    def test_cutoff_uses_total_time_and_never_splits_tied_counts(self):
        rows = [Trial((x,), v, 0, 0) for x, v in [(2, -1), (1, 7), (1, -4), (3, 1)]]
        self.assertEqual(fit(rows, 0), 1)
        self.assertEqual(fit(rows[:1], 0), -1)
        self.assertEqual(fit(rows[1:], 0), float("inf"))
        with self.assertRaises(ValueError):
            fit([], 0)

    def test_test_nights_score_misses_and_costs_under_the_chosen_action(self):
        rows = [Trial((1,), -1, 3, 2), Trial((2,), -6, 1, 0),
                Trial((3,), 3, 2, 0), Trial((0,), 10, 1, 0)]
        held, wins, missed, change, error = evaluate(rows, 0, 1)
        self.assertEqual((held, wins, missed, change), (2, 1, 5, 0.75))
        self.assertAlmostEqual(error**2, (36 + 9 - 4 * 0.75**2) / 12)
        self.assertEqual(evaluate(rows, 0, float("inf"))[3:], (0, 0))

    def test_observing_arrival_times_leaves_the_nights_unchanged(self):
        gaps = [(720, 1200)] * 45
        delays = [[t] * 39 + [0] * 6 for t in (26, 23)]
        random = Random(77).random
        for row in sample(gaps, delays, [0.5] * 39, 2, 40, 77):
            catch = random() < 0.6
            original = night(random, gaps, delays[catch], 2 * catch, 2)[0]
            self.assertEqual(row[1:], original)
            now, same, all_stops = row.counts
            self.assertLessEqual(now, same)
            self.assertEqual(same, all_stops)
            self.assertEqual(now % 2, 0)
