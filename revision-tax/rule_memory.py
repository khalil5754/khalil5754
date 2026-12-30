"""How long can one GDP miss change which forecasting rule gets used?"""

import sys
from collections import Counter
from math import fsum
from statistics import mean, quantiles
from typing import NamedTuple
from zipfile import ZipFile

from direction import block_interval
from error_caps import gaps
from replay import ALL, industry_vintages
from sectors import GOODS, SERVICES, matched


class Pick(NamedTuple):
    month: str
    raw: bool
    capped: bool
    raw_error: float
    capped_error: float

    @property
    def saved(self):
        return self.raw_error - self.capped_error


def errors(row):
    return row.error + row.vs_updated, row.error


def choose(history):
    """True selects the selective rule. Ties favour always updating."""
    prior = [errors(r) for r in history]
    if not prior:
        raise ValueError("Need past first releases")
    cap = quantiles([e for pair in prior for e in pair], n=10, method="inclusive")[-1]
    return fsum(r.vs_updated for r in history) > 0, fsum(gaps(prior, cap)) > 0


def replay(rows, span, start=60):
    """At update time the preceding target has just received its first estimate."""
    if not 1 <= span <= start < len(rows):
        raise ValueError("Need complete windows and at least one test month")
    for i in range(start, len(rows)):
        raw, capped = choose(rows[i-span:i])
        # Neither score is clipped when the new target arrives.
        losses = errors(rows[i])
        yield Pick(rows[i].month, raw, capped, losses[raw], losses[capped])


def influence(rows, span, start=60):
    """Omit one score from each raw comparison without extending the window."""
    flips = Counter()
    for i in range(start, len(rows)):
        past = rows[i-span:i]
        original = fsum(r.vs_updated for r in past) > 0
        for omitted in past:
            alternative = fsum(r.vs_updated for r in past if r.month != omitted.month) > 0
            if original != alternative:
                flips[omitted.month] += 1
    return flips


def report(panel):
    for label, rows in zip((GOODS, SERVICES), matched(panel)):
        test = rows[60:]
        print(label, len(test), test[0].month, "through", test[-1].month)
        updated, selective = zip(*(errors(r) for r in test))
        median_errors = [r.error + r.vs_median for r in test]
        print("MAE always update / selective / median",
              *(round(mean(x), 5) for x in (updated, selective, median_errors)))
        for span in (36, 48, 60):
            picks = list(replay(rows, span))
            dates = [p.month for p in picks if not p.raw]
            savings = [p.saved for p in picks]
            bounds = block_interval(savings, 12, draws=50000, scale=1, comparisons=6)
            print(span, "raw chose always update", len(dates), dates[:1], dates[-1:])
            print("Capped chose always update / different rules / different errors",
                  sum(not p.capped for p in picks), sum(p.raw != p.capped for p in picks),
                  sum(x != 0 for x in savings))
            print("MAE raw / capped", round(mean(p.raw_error for p in picks), 5),
                  round(mean(p.capped_error for p in picks), 5))
            print("Mean saved / adjusted bounds / excluding 2020 from scoring",
                  *(round(v, 5) for v in (mean(savings), *bounds,
                                          mean(p.saved for p in picks if p.month[:4] != "2020"))))
            print("Omitted score and number of raw choices changed", dict(influence(rows, span)))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as archive, archive.open("36100491.csv") as f:
        report(industry_vintages(f, (ALL, GOODS, SERVICES)))
