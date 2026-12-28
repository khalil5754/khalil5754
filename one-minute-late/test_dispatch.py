import json
import unittest
from fractions import Fraction
from pathlib import Path

from crowding import expected
from dispatch import deadlines, decisions, rounds, sensitivity, value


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

    def test_one_second_spread_keeps_the_deadline_inclusive(self):
        # Two of the three fast arrivals board. All three slow ones miss.
        hold = (600, 7, 600, 600)
        def caught(d):
            return 2 * (600 - d) - 30 * d - Fraction(d*d, 12)

        miss = -30 * 7 - Fraction(49, 12)
        self.assertEqual(value(hold, 7, 1), (caught(9) + caught(10) + 3 * miss) / 5)
        self.assertEqual(value(hold, 0, 2), 0)
        for spread in (-1, 0.5, 7):
            with self.assertRaises(ValueError):
                value(hold, 7, spread)

    def test_grace_changes_only_short_holds_and_never_exceeds_the_cap(self):
        hold = (600, 26, 600, 600)
        self.assertEqual(deadlines(hold, [0, 0, -1]), (26, 27, 0, 0))
        self.assertEqual(deadlines(hold, [0, 1, 1]), (26, 27, 26, 27))
        self.assertEqual(deadlines(hold, [0, 1, 2]), (26, 27, 27, 27))

    def test_compare_same_cases_without_reselecting_for_each_spread(self):
        cases = list(decisions())
        results = dict(sensitivity(iter(cases)))
        self.assertEqual(results[0][2], sum(max(scores) for _, _, scores in cases))
        self.assertGreater(results[0][0], results[0][1])
        self.assertLess(results[1][0], 0)
        self.assertGreater(results[1][1], 0)
        self.assertLess(results[0][3], results[0][2])
        self.assertGreater(results[2][3], results[2][2])
