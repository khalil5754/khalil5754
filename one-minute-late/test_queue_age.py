import unittest

from queue_age import compare, snapshots
from queue_signal import Trial, exposure, sample


class QueueAgeTest(unittest.TestCase):
    def test_only_groups_present_before_the_reading_count(self):
        # The previous bus passed 8 and 2 seconds ago at the first
        # two stops. It hasn't reached the third stop yet.
        fractions = exposure([100, 106, 110], 100, 8)
        counter = snapshots(8, (0, 1, 2, 4, 8))
        # Pairs have waited 6, 4, 0 and 1 second respectively.
        draws = iter([0.25, 0.5, 0.25, 0.125])
        self.assertEqual(counter([4, 4, 8], fractions, 2, draws.__next__),
                         (6, 4, 4, 2, 0))

    def test_readings_need_a_positive_gap_and_a_departure_baseline(self):
        for gap, ages in [(0, (0,)), (8, ()), (8, (1,)), (8, (0, 2, 2)), (8, (0, -1))]:
            with self.assertRaises(ValueError):
                snapshots(gap, ages)

    def test_reading_history_preserves_the_original_departure_and_outcomes(self):
        gaps = [(720, 1200)] * 45
        delays = [[t] * 39 + [0] * 6 for t in (26, 23)]
        args = gaps, delays, [0.5] * 39, 2, 20, 77
        aged = sample(*args, counter=snapshots(720, (0, 60, 180, 360)))
        for original, row in zip(sample(*args), aged, strict=True):
            self.assertEqual(row[1:], original[1:])
            self.assertEqual(row.counts[0], original.counts[0])
            self.assertEqual(row.counts[-1], 0)
            self.assertEqual(list(row.counts), sorted(row.counts, reverse=True))
            self.assertTrue(all(x % 2 == 0 for x in row.counts))

    def test_paired_differences_include_nights_with_no_action_change(self):
        rows = [Trial((2,), 8, 1, 0), Trial((3,), -6, 2, 1), Trial((4,), 3, 4, 3)]
        # Tightening the cutoff saves 0, 6 and -3 passenger-minutes.
        changed, missed, gain, se = compare(rows, 0, 4, 2)
        self.assertEqual((changed, missed, gain), (2, 6, 1))
        self.assertAlmostEqual(se**2, 7)
        self.assertEqual(compare(rows, 0, 2, 4), (2, 4, -1, se))
