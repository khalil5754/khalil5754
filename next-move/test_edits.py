import unittest

from edits import edits, phrases


def release(day, body):
    return {"date": day, "text": "The decision goes here.\n\n" + body}


class EditTest(unittest.TestCase):
    def test_skip_opening_and_respect_boundaries(self):
        text = "Rate held at 5%.\n\nCPI reached 2.5%. Demand slowed.\n\nPrices rose."
        self.assertEqual(phrases(text), {"cpi reached 2.5%": 1})

    def test_change_in_frequency_and_direction(self):
        march = release("2024-03-06", "Prices fell again. Prices fell again.")
        april = release("2024-04-10", "Prices fell again. Growth picked up.")
        _, _, added, removed = next(edits([march, april]))
        self.assertEqual(added, {"growth picked up": 1})
        self.assertEqual(removed, {"prices fell again": 1})

    def test_earlier_edits_ignore_future_releases(self):
        history = [release("2024-03-06", "Demand is strong."),
                   release("2024-04-10", "Demand is slowing.")]
        future = release("2024-06-05", "Demand is slowing.")
        self.assertEqual(list(edits(history)), list(edits(history + [future]))[:1])

    def test_reject_reverse_order_and_missing_discussion(self):
        with self.assertRaisesRegex(ValueError, "chronological"):
            list(edits([release("2024-04-10", "A"), release("2024-03-06", "B")]))
        with self.assertRaisesRegex(ValueError, "Missing"):
            phrases("Only an opening.")
