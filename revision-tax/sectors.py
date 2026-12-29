"""Test the repeat-last update rule on goods and services at matched releases."""

import sys
from statistics import mean
from zipfile import ZipFile

from direction import block_interval
from replay import ALL, industry_vintages
from selector import backtest


GOODS = "Goods-producing industries [T002]"
SERVICES = "Services-producing industries [T003]"
METRICS = ("correct", "vs_frozen", "vs_updated", "vs_median")


def matched(panel, pairs=120):
    """Require each sector to share the national release dates and cutoffs."""
    national = panel[ALL]
    if len(national) < 3:
        raise ValueError("Need at least three national releases")
    for label in (GOODS, SERVICES):
        series = panel[label]
        if series.keys() != national.keys():
            raise ValueError(f"Unmatched release dates for {label}")
        for day in national:
            months = sorted(national[day])[-(pairs + 2):]
            if sorted(series[day])[-(pairs + 2):] != months:
                raise ValueError(f"Unmatched reference months for {label} on {day}")
    return tuple(backtest(panel[label], pairs)["Repeat last"] for label in (GOODS, SERVICES))


def contrasts(goods, services, metric):
    """Subtract within each target month before resampling across time."""
    if [r.month for r in goods] != [r.month for r in services]:
        raise ValueError("Mismatched targets")
    a = [getattr(r, metric) for r in goods]
    b = [getattr(r, metric) for r in services]
    return a, b, [x - y for x, y in zip(a, b)]


def report(goods, services):
    print(len(goods), "first releases", goods[0].month, "through", goods[-1].month)
    for label, rows in ((GOODS, goods), (SERVICES, services)):
        print(label, "updates / better choices / ties", sum(r.update for r in rows),
              sum(r.correct == 1 for r in rows), sum(r.correct == 0.5 for r in rows))
    for metric in METRICS:
        print(metric, "mean / adjusted bounds / mean excluding 2020 targets")
        for name, values in zip(("Goods", "Services", "Difference"),
                                contrasts(goods, services, metric)):
            bounds = block_interval(values, 6, draws=50000, scale=1,
                                    comparisons=3 * len(METRICS))
            outside = [x for x, r in zip(values, goods) if not r.month.startswith("2020-")]
            print(name, *(round(x, 5) for x in (mean(values), *bounds, mean(outside))))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as z, z.open("36100491.csv") as f:
        data = industry_vintages(f, (ALL, GOODS, SERVICES))
    print("Releases", len(data[ALL]), min(data[ALL]), max(data[ALL]))
    report(*matched(data))
