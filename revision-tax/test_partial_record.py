import unittest
from itertools import product

from partial_record import compare, contribution, leads
from refresh import Calls
from selector import evaluate
from switches import Replay
from track_record import records


def decision(month, frozen, updated, anchor):
    return evaluate(month, Calls(frozen, frozen, updated), anchor, 0)


class PartialRecordTest(unittest.TestCase):
    def test_crossed_score_matches_direct_absolute_errors(self):
        for old, new, anchor in product((-3, 1, 2), repeat=3):
            values = decision("a", old, new, anchor)
            for choice in (decision("a", 1, 2, 1), decision("a", 1, 2, 2)):
                chosen = new if choice.update else old
                self.assertEqual(contribution(choice, values), abs(new) - abs(chosen))
        with self.assertRaises(ValueError):
            contribution(choice, decision("b", 1, 2, 2))

    def test_only_one_partial_record_changes_the_rule(self):
        # The old rule kept 1 rather than 4. The rebuilt rule took 1
        # rather than 3. Keeping the old choice now means taking 3.
        a = Replay(decision("a", 1, 4, 1), decision("a", 3, 1, 1))
        b = Replay(decision("b", 1, 2, 1), decision("b", 1, 2, 1))
        c = Replay(decision("c", 1, 6, 1), decision("c", 1, 9, 1))
        # Offsets two and one are the latest available on the decision date.
        histories = [[b, b, a, b], [a, b, a], [c, b]]
        month, totals, costs = next(compare(histories, 2, start=2))
        self.assertEqual(month, "c")
        self.assertEqual(totals, {"both": 4, "choices": -1, "values": 1, "neither": 1})
        self.assertEqual(costs, {"both": 0, "choices": 5, "values": 0, "neither": 0})
        histories[2][0] = Replay(decision("c", 9, 1, 9), c.revised)
        self.assertEqual(leads(histories, 2, 2), totals)
        self.assertEqual(next(compare(histories, 2, start=2))[2]["choices"], -8)

    def test_endpoints_and_tie_match_original_scorecards(self):
        a = Replay(decision("a", 2, 3, 2), decision("a", 3, 2, 3))
        b = Replay(decision("b", 1, 2, 1), decision("b", 1, 2, 1))
        c = Replay(decision("c", 3, 4, 3), decision("c", 1, 2, 1))
        histories = [[a] * 4, [b] * 3, [c] * 2]
        baseline = records(histories, 2, 2)
        _, totals, costs = next(compare(histories, 2, start=2))
        self.assertEqual(totals["both"], baseline["saved"].lead)
        self.assertEqual(totals["neither"], baseline["as of"].lead)
        self.assertEqual(totals["neither"], 0)
        self.assertEqual(costs["neither"], 1)
        with self.assertRaises(ValueError):
            leads(histories, 2, 3)
