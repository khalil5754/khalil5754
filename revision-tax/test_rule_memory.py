import unittest

from rule_memory import choose, influence, replay
from selector import Decision


def history(gaps):
    # Positive gaps favour keeping the earlier forecast.
    return [Decision(f"2020-{i:02}", False, float(g > 0), max(0, -g), 0, g, 0)
            for i, g in enumerate(gaps, 1)]


class RuleMemoryTest(unittest.TestCase):
    def test_cap_pooled_past_losses_but_charge_full_next_miss(self):
        rows = history([1] * 9 + [-100, 50])
        pick, = replay(rows, 10, start=10)
        self.assertEqual((pick.raw, pick.capped), (False, True))
        self.assertEqual((pick.raw_error, pick.capped_error, pick.saved), (50, 0, 50))
        # With both exceptional errors above the cap, that month contributes
        # zero. Clipping the difference instead would erase the small lead.
        past = history([1] + [0] * 8 + [-100])
        past[9] = past[9]._replace(error=102)
        self.assertEqual(choose(past), (False, True))

    def test_current_and_future_outcomes_cannot_change_the_pick(self):
        def first(outcomes):
            return next(replay(history([2, 2, 2] + outcomes), 3, start=3))

        a, b = first([1, -500]), first([-500, 1])
        self.assertEqual((a.raw, a.capped), (True, True))
        self.assertEqual((b.raw, b.capped), (True, True))
        self.assertNotEqual(a.capped_error, b.capped_error)

    def test_one_score_expires_and_omission_never_backfills(self):
        rows = history([1, 1, 1, -10, 1, 1, 1, 1])
        picks = list(replay(rows, 3, start=3))
        self.assertEqual([p.raw for p in picks], [True, False, False, False, True])
        self.assertEqual(influence(rows, 3, start=3), {"2020-04": 3})
        # Removing +2 leaves two offsetting scores. The older +9 stays out.
        self.assertEqual(influence(history([9, 2, -1, 1, 0]), 3, start=4), {"2020-02": 1})

    def test_tie_favours_updating_and_short_windows_fail(self):
        self.assertEqual(choose(history([1, -1])), (False, False))
        with self.assertRaises(ValueError):
            list(replay(history([1, 1, 1]), 3, start=2))
