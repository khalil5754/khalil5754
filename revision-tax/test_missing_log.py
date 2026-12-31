import unittest
from fractions import Fraction
from itertools import product

from missing_log import ambiguous, anchor, replay
from precision import bounds
from selector import Decision, choose


class MissingLogTest(unittest.TestCase):
    def test_decisions_against_quarter_unit_grid_including_ties(self):
        for triple in product(range(-2, 3), repeat=3):
            cells = [range(4*x-2, 4*x+3) for x in triple]
            actions = {choose(*values) for values in product(*cells)}
            self.assertEqual(ambiguous(*triple), len(actions) == 2)
        # A tie is enough to keep the old forecast, never enough to update.
        self.assertTrue(ambiguous(2, 1, 0))
        self.assertFalse(ambiguous(1, 2, 0))

    def test_unknown_decisions_enclose_all_independent_logs(self):
        rates = [0, -2, 1, 1, 3, -1]
        original = [True, False, True, True]
        for unknown in ({0}, {1, 2}, set(range(4))):
            options = [(True, False) if j in unknown else (x,) for j, x in enumerate(original)]
            all_logs = [bounds(rates, actions) for actions in product(*options)]
            outer = bounds(rates, original, unknown=unknown)
            self.assertEqual(outer.low, min(b.low for b in all_logs))
            self.assertEqual(outer.high, max(b.high for b in all_logs))
            self.assertEqual(outer.printed, bounds(rates, original).printed)

    def test_anchor_uses_original_window_and_exact_growth(self):
        levels = [999, 100, 101, 102, 104]
        data = {f"2020-{i:02}": v for i, v in enumerate(levels, 1)}
        self.assertEqual(anchor(data, 2), 1)
        with self.assertRaises(ValueError):
            anchor(data, 4)

    def test_missing_flags_and_current_release_never_enter_reconstruction(self):
        # Printed 0.22 and 0.09 favour the update at a median of 0.15.
        # At full precision the old forecast is closer.
        old, new, m = (Fraction(x, 1000) for x in (216, 87, 154))
        self.assertFalse(choose(old, new, m))
        first = Decision("2020-03", False, 0, float(old), 0, float(new - old), 0)
        current = first._replace(month="2020-04")
        for flag, future in product((False, True), (-10, 10)):
            rows = [first._replace(update=flag), current]
            _, _, lead = next(replay([old, new, 0, future], [m, future], rows, 2, 1, start=1))
            self.assertEqual(lead.printed, 0)
            self.assertLess(lead.low, 0)
            self.assertEqual(lead.high, 0)
