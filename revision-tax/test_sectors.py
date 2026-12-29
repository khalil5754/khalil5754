import unittest
from datetime import date

from replay import vintages
from sectors import ALL, GOODS, SERVICES, contrasts, industry_vintages, matched


class SectorTest(unittest.TestCase):
    def test_extract_each_series_once_and_preserve_national_reader(self):
        header = (b'REF_DATE,GEO,Seasonal adjustment,Prices,'
                  b'North American Industry Classification System (NAICS),Release,VALUE\n')

        def row(label, level):
            return (f'"2022-01","Canada","Seasonally adjusted at annual rates",'
                    f'"Chained (2017) dollars","{label}","March 31, 2022","{level}"\n').encode()

        labels = (ALL, GOODS, SERVICES)
        lines = [header, row(ALL, 120), row(SERVICES, 82), row(GOODS, 37),
                 row(GOODS, 40).replace(b"Canada", b"Ontario"),
                 row(SERVICES, 84).replace(b"Chained (2017)", b"Current")]
        data = industry_vintages(iter(lines), labels)
        for label, expected in zip(labels, (120, 37, 82)):
            self.assertEqual(data[label], {date(2022, 3, 31): {"2022-01": expected}})
        self.assertEqual(vintages(iter(lines)), data[ALL])
        with self.assertRaises(ValueError):
            industry_vintages(iter(lines + [row(GOODS, 37)]), labels)

    def setUp(self):
        months = [f"2021-{i:02}" for i in range(1, 8)]
        self.panel = {label: {
            1: dict(zip(months, [100, 100, 125, 100])),
            2: dict(zip(months, [200, 150, 100, 80, 88])),
            3: dict(zip(months, [100, 105, 115, 100, 100, 105])),
            4: dict(zip(months, [100, 101, 120, 115, 99, 80, 95])),
        } for label in (ALL, GOODS, SERVICES)}

    def test_pair_by_month_and_use_each_sectors_first_release(self):
        self.panel[SERVICES][3]["2021-06"] = 80
        goods, services = matched(self.panel, pairs=2)
        a, b, difference = contrasts(goods, services, "correct")
        self.assertEqual((a[0], b[0], difference[0]), (1, 0, 1))
        # Both sectors choose +10 over -20. First growth is +5 and -20.
        self.assertAlmostEqual(contrasts(goods, services, "vs_frozen")[2][0], 50)
        with self.assertRaises(ValueError):
            contrasts(goods, services[::-1], "correct")

    def test_reject_mismatches_instead_of_dropping_dates(self):
        self.panel[GOODS][2]["2021-06"] = 99
        with self.assertRaisesRegex(ValueError, "reference months"):
            matched(self.panel, pairs=2)
        del self.panel[GOODS][2]
        with self.assertRaisesRegex(ValueError, "release dates"):
            matched(self.panel, pairs=2)
