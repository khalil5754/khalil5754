import unittest
from datetime import date

from forward import forecasts
from refresh import Calls, compare
from replay import fit, growth


class RefreshTest(unittest.TestCase):
    def setUp(self):
        self.months = [f"{2016+i//12}-{i%12+1:02d}" for i in range(8, 130)]
        self.origin = {m: 2000 + i*i + i % 5 for i, m in enumerate(self.months)}
        self.update = dict(self.origin, **{"2026-10": 16800, "2026-11": 16900})
        self.truth = {"2026-11": 17000, "2026-12": 17170}
        self.data = {date(2026, 12, 23): self.origin, date(2027, 1, 29): self.update,
                     date(2027, 2, 26): self.truth}

    def test_frozen_path_matches_recorded_forecast_method(self):
        (month, actual, calls), = compare(self.data)
        self.assertEqual(month, "2026-12")
        self.assertAlmostEqual(actual, 1)
        for name, (_, second) in forecasts(self.origin).items():
            key = "Repeat last" if name == "Repeat October" else name
            self.assertEqual(round(calls[key].frozen, 10), second)
        self.truth["2026-12"] = 17000
        (_, actual, changed), = compare(self.data)
        self.assertEqual(actual, 0)
        self.assertEqual(changed, calls)

    def test_intermediate_month_enters_only_the_rolled_forecast(self):
        (_, _, before), = compare(self.data)
        self.update["2026-11"] = 18000
        (_, _, after), = compare(self.data)
        for name in before:
            self.assertEqual(before[name][:2], after[name][:2])
        rates = [growth(self.update, m) for m in sorted(self.update)[-121:]]
        self.assertEqual(after["Least squares"].refreshed, fit(rates).predict(rates[-1]))
        self.assertNotEqual(before["Repeat last"].refreshed, after["Repeat last"].refreshed)
        self.assertEqual(after["Repeat last"].revisions_only, growth(self.update, "2026-10"))

    def test_revisions_refit_the_original_window_and_gains_telescope(self):
        (_, _, calls), = compare(self.data)
        revised = forecasts({m: self.update[m] for m in self.months})
        self.assertEqual(round(calls["Least squares"].revisions_only, 10),
                         revised["Least squares"][1])
        self.assertEqual(Calls(-4, 2, 0).gains(1), (4, 0, 4))
        self.assertEqual(Calls(1, 3, 0).gains(1), (-2, 1, -1))

    def test_skip_incomplete_end_and_reject_missing_release_or_history(self):
        self.assertEqual(list(compare(dict(list(self.data.items())[:2]))), [])
        self.truth["2027-01"] = 17000
        with self.assertRaises(ValueError):
            list(compare(self.data))
        del self.truth["2027-01"]
        del self.origin["2020-02"]
        with self.assertRaises(ValueError):
            list(compare(self.data))
