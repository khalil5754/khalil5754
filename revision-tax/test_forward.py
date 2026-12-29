import unittest
from datetime import date
from unittest.mock import patch

from forward import LOCKED, current, forecasts, score, verify
from replay import growth
from robust import median_line


class ForwardTest(unittest.TestCase):
    def test_vector_filter_and_duplicate_check(self):
        header = b'"REF_DATE","VECTOR","VALUE"\n'
        record = b'"2026-10","v65201210","2390916"\n'
        other = b'"2026-10","v65201483","2397451"\n'
        self.assertEqual(current(iter([header, other, record])), {"2026-10": 2390916})
        with self.assertRaises(ValueError):
            current(iter([header, record, record]))

    def test_two_step_prediction_uses_the_same_line_and_the_first_forecast(self):
        months = [f"{2016+i//12}-{i%12+1:02d}" for i in range(8, 130)]
        series = {m: 1000 + i*i + i % 3 for i, m in enumerate(months)}
        calls = forecasts(series)
        values = [growth(series, m) for m in months[1:]]
        line = median_line(list(zip(values, values[1:])))
        first = line.predict(values[-1])
        self.assertEqual(calls["Theil-Sen"], (round(first, 10), round(line.predict(first), 10)))
        self.assertEqual(calls["Repeat October"], (round(values[-1], 10),) * 2)
        with self.assertRaises(ValueError):
            forecasts(dict(series, **{"2026-11": 100}))
        with patch("forward.LOCKED", calls), self.assertRaises(ValueError):
            verify(series)  # Even matching calls cannot authenticate different inputs.

    def test_first_vintage_denominator_and_frozen_second_call(self):
        jan, feb, mar = date(2027, 1, 29), date(2027, 2, 26), date(2027, 3, 31)
        data = {jan: {"2026-10": 200, "2026-11": 200},
                feb: {"2026-11": 100, "2026-12": 101},
                mar: {"2026-11": 150, "2026-12": 105, "2027-01": 103}}
        first, second = score(data)
        self.assertEqual(first[:3], ("2026-11", jan, 0))
        self.assertAlmostEqual(second[2], 1)
        for name, pair in LOCKED.items():
            self.assertEqual(first[3][name], (pair[0], False))
            self.assertAlmostEqual(second[3][name][0], 1 - pair[1])
            self.assertTrue(second[3][name][1])
        self.assertEqual(list(score({jan: data[jan]})), [first])
        self.assertEqual(list(score({})), [])
        with self.assertRaises(ValueError):
            list(score({feb: data[feb]}))
