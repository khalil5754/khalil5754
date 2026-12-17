import unittest
from datetime import date

from check_targets import announced_bp, check_targets

PREFIX = "The Bank held its target for the overnight rate "


class TargetTest(unittest.TestCase):
    def test_formats(self):
        for phrase, expected in [
            ("at 1 1/4 per cent", 125),
            ("to 1½%", 150),
            ("at the effective lower bound of ¼ percent", 25),
            ("by 50 basis points to ¾ percent", 75),
            ("at 2.75%, with the Bank Rate at 3%", 275),
        ]:
            with self.subTest(phrase=phrase):
                self.assertEqual(announced_bp(PREFIX + phrase), expected)

    def test_reject_ambiguous_or_missing_level(self):
        for phrase in ["by 25 basis points, with the Bank Rate at 3%", "at 2.755%",
                       "unchanged.\n" + PREFIX + "at 3%"]:
            with self.assertRaises(ValueError):
                announced_bp(PREFIX + phrase)

    def test_detect_bad_join_and_bad_label(self):
        rates = [(date(2024, 4, 10), 500)]
        for day, level in [("2024-03-06", "5%"), ("2024-04-10", "4.75%")]:
            with self.assertRaises(ValueError):
                check_targets(rates, [{"date": day, "text": PREFIX + "at " + level}])
