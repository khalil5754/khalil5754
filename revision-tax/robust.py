"""Does a median slope make GDP forecasts more stable or more accurate?"""

import sys
from itertools import combinations, pairwise
from statistics import mean, median
from typing import NamedTuple
from zipfile import ZipFile

from direction import block_interval
from replay import Line, first_revision_inputs, fit, replay, vintages


def theil_sen(values):
    return median_line(list(pairwise(values)))


def median_line(pairs):
    slopes = [(d - b) / (c - a) for (a, b), (c, d) in combinations(pairs, 2)
              if a != c]
    # With no variation in the lag, predict the median response.
    slope = median(slopes) if slopes else 0
    intercept = median(y - slope * x for x, y in pairs)
    return Line(0, intercept, slope)


class Scores(NamedTuple):
    movement: float
    error: float


def score(model, old, new, actual):
    original = model(old).predict(old[-1])
    revised = model(new).predict(new[-1])
    # Only the original forecast was available before the first release.
    return Scores(abs(revised - original), abs(original - actual))


def compare(data, rows, pairs=60):
    for month, actual, old, new in first_revision_inputs(data, rows, pairs):
        yield month, score(fit, old, new, actual), score(theil_sen, old, new, actual)


def report(results, comparisons=1):
    print("Mean absolute forecast movement and original error (percentage points)")
    print("Least squares / Theil-Sen / difference (Theil-Sen minus LS)")
    for omit in (None, "2020-04", "2020-05", "2020"):
        sample = [r for r in results if not omit or not r[0].startswith(omit)]
        if not sample:
            continue
        print("All" if not omit else "Without " + omit, len(sample))
        for metric in Scores._fields:
            pairs = [(getattr(a, metric), getattr(b, metric)) for _, a, b in sample]
            changes = [b - a for a, b in pairs]
            print(metric, *(round(mean(col), 5) for col in zip(*pairs)),
                  round(mean(changes), 5))
            if not omit and len(sample) >= 6:
                bounds = block_interval(changes, 6, scale=1)
                print("Paired 95% interval", *(round(x, 5) for x in bounds))
                if comparisons > 1:
                    adjusted = block_interval(changes, 6, scale=1, comparisons=comparisons)
                    print("Bonferroni across", comparisons, "comparisons",
                          *(round(x, 5) for x in adjusted))
    for month, a, b in results:
        if month in ("2020-04", "2020-05"):
            print(month, "movement", a.movement, b.movement, "error", a.error, b.error)


def report_windows(data, rows, windows=(36, 60, 120)):
    """Reuse every first release. Never drop early targets for longer fits."""
    targets = list(rows)
    comparisons = len(windows) * len(Scores._fields)
    for pairs in windows:
        results = list(compare(data, targets, pairs))
        print("Monthly lag pairs", pairs)
        report(results, comparisons)


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as z, z.open("36100491.csv") as f:
        data = vintages(f)
    report_windows(data, replay(data))
