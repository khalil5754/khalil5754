"""Can the choice of release flip a forecast ranking on unchanged inputs?"""

import sys
from collections import Counter
from statistics import mean
from zipfile import ZipFile

from direction import block_interval, sign
from replay import ALL, industry_vintages
from sectors import GOODS, SERVICES
from switches import differences, paths


def leads(path, benchmark="vs_updated", group="all"):
    """Benchmark absolute error minus selected error, original then each replay."""
    original = path[0].original
    base = getattr(original, benchmark)
    # The final release labels the group only for retrospective attribution.
    changed = differences(path)[-1]
    include = {"all": True, "temporary": not changed, "still changed": changed,
               "freeze 2020": not original.month.startswith("2020-")}[group]
    return [base] + [base + r.switch_gain if include else base for r in path]


def averages(rows):
    return [mean(col) for col in zip(*rows, strict=True)]


def reversals(scores):
    """Return zero-based release numbers. Ties in either score do not flip."""
    return [i for i, score in enumerate(scores[1:]) if sign(score) * sign(scores[0]) < 0]


def jackknife(rows):
    """Remove one target from scoring only. Never edit later training histories."""
    for i in range(len(rows)):
        yield averages(rows[:i] + rows[i+1:])


def report(panel):
    for label, histories in paths(panel):
        rows = [leads(path) for path in histories]
        months = [p[0].original.month for p in histories]
        print(label, len(rows), months[0], "through", months[-1])
        print("Original then release / lead vs always updating / adjusted bounds (pp)")
        for i, column in enumerate(zip(*rows, strict=True)):
            bounds = block_interval(column, 12, draws=50000, scale=1,
                                    comparisons=2 * len(rows[0]))
            print(i - 1 if i else "original", *(round(v, 5) for v in (mean(column), *bounds)))
        for group in ("all", "temporary", "still changed", "freeze 2020"):
            scores = averages([leads(path, group=group) for path in histories])
            print(group, "reversals", reversals(scores))
        median = averages([leads(p, "vs_median") for p in histories])
        print("Best lead vs median", round(max(median), 5))
        outside = averages([r for m, r in zip(months, rows) if not m.startswith("2020-")])
        print("Smallest lead outside 2020", round(min(outside), 5))
        omitted = list(jackknife(rows))
        print("Counts by original sign and number of reversals with one month removed",
              dict(Counter((sign(s[0]), len(reversals(s))) for s in omitted)))
        wins_all = min(averages(rows)) > 0
        for month, path, row, scores in zip(months, histories, rows, omitted):
            if min(scores) > 0 and not wins_all:
                print("Omit to win throughout / original monthly lead / switches / minimum lead",
                      month, round(row[0], 5), sum(differences(path)),
                      round(min(scores), 5))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as z, z.open("36100491.csv") as f:
        report(industry_vintages(f, (ALL, GOODS, SERVICES)))
