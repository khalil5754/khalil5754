import unittest
from datetime import date

from verify_rates import verify


class RateCheckTest(unittest.TestCase):
    friday = date(2020, 3, 13)

    def test_use_first_observation_after_announcement(self):
        verify([(self.friday, 75)], [
            {"d": "2020-03-13", "V39079": {"v": "1.25"}},
            {"d": "2020-03-16", "V39079": {"v": "0.75"}},
        ])

    def test_do_not_search_ahead_for_a_match(self):
        with self.assertRaisesRegex(ValueError, "expected 75"):
            verify([(self.friday, 75)], [
                {"d": "2020-03-16", "V39079": {"v": "1.25"}},
                {"d": "2020-03-17", "V39079": {"v": "0.75"}},
            ])

    def test_reject_gap_in_coverage(self):
        with self.assertRaisesRegex(ValueError, "missing daily data"):
            verify([(self.friday, 75)], [
                {"d": "2020-03-26", "V39079": {"v": "0.75"}},
            ])
