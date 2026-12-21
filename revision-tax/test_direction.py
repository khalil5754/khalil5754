import unittest
from contextlib import redirect_stdout
from io import StringIO

from direction import block_interval, paired_hits, report_direction


class DirectionTest(unittest.TestCase):
    def test_flat_is_a_separate_outcome_before_rounding(self):
        self.assertEqual(paired_hits(0, 0, -0.0001), (True, False))
        self.assertEqual(paired_hits(0.0001, 0, 1), (False, True))
        self.assertEqual(paired_hits(0, -1, 1), (False, False))
        self.assertEqual(paired_hits(-1, -0.01, -3), (True, True))

    def test_changed_forecasts_can_tie_on_accuracy(self):
        rows = [(None, "2019-12", 0, -1, 1),
                (None, "2020-01", 1, 1, 1),
                (None, "2020-02", -1, 1, -1),
                (None, "2020-03", 0, 0, 1)]
        with redirect_stdout(StringIO()) as output:
            report_direction(rows)
        result = output.getvalue()
        self.assertIn("Flat 2 1 0", result)
        self.assertIn("neither 1 1 1 1", result)
        self.assertIn("revised 50.0 50.0", result)
        self.assertEqual(result.count("Changed call"), 3)

    def test_gaps_cannot_be_treated_as_adjacent_months(self):
        with self.assertRaises(ValueError):
            report_direction([(None, "2020-01", 1, 1, 1), (None, "2020-03", 1, 1, 1)])

    def test_full_length_blocks_rotate_the_same_months(self):
        self.assertEqual(block_interval([1, 1, 0, -1], 4, draws=100), (25, 25))
        with self.assertRaises(ValueError):
            block_interval([1, 0], 3)

    def test_partial_block_and_wraparound(self):
        # Three months plus two. Each block can contribute -1 to +2.
        # Each extreme pair has probability at least 1/25, above 2.5%.
        self.assertEqual(block_interval([1, 0, -1, 0, 1], 3), (-40, 80))
