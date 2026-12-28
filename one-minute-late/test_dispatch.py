import json
import unittest
from fractions import Fraction
from pathlib import Path

from crowding import expected
from dispatch import decisions, rounds, value


class DispatchTest(unittest.TestCase):
    def test_embedded_calls_and_scores_match_the_timetables(self):
        page = Path(__file__).with_name("dispatch.html").read_text(encoding="utf-8")
        cases = page.split('<script id="cases" type="application/json">')[1].split("</script>")[0]
        self.assertEqual(json.loads(cases), list(rounds()))
        self.assertEqual(len(list(rounds())), 6)

    def test_deadline_matches_existing_model_and_does_not_see_the_walk(self):
        cases = list(decisions())
        self.assertEqual(len(cases), 53)
        for _, hold, (go, early, full) in cases:
            self.assertEqual(go, 0)
            self.assertEqual(full, expected(hold).net(30))
            if hold[1] == 27:
                self.assertEqual(early, full)
        # At seven seconds the early deadline catches only the faster pair.
        # Their bus leaves at ten seconds. A failed wait still costs seven.
        caught = 2 * 590 - 30 * 10 - Fraction(100, 12)
        missed = -30 * 7 - Fraction(49, 12)
        self.assertEqual(value((600, 7, 600, 600), 7), (3 * caught + 2 * missed) / 5)

    def test_one_second_reverses_the_choice(self):
        seven, eight = list(rounds())[:2]
        self.assertEqual(seven[2:5], [7, 600, 600])
        self.assertEqual(eight[2:5], [8, 600, 600])
        self.assertGreater(seven[-1], seven[-2])
        self.assertLess(eight[-1], eight[-2])
        with self.assertRaises(ValueError):
            value((600, 8, 600, 600), 28)
