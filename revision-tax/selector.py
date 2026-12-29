"""Should a GDP forecaster accept an update that moves closer to typical growth?"""

import sys
from statistics import mean, median
from typing import NamedTuple
from zipfile import ZipFile

from direction import block_interval, sign
from refresh import MODELS, windows
from replay import vintages


class Decision(NamedTuple):
    month: str
    update: bool
    correct: float
    error: float
    vs_frozen: float
    vs_updated: float
    vs_median: float


def choose(frozen, updated, anchor):
    """Keep the old call on a tie. The outcome is unavailable here."""
    return abs(updated - anchor) < abs(frozen - anchor)


def evaluate(month, calls, anchor, actual):
    update = choose(calls.frozen, calls.refreshed, anchor)
    a = abs(calls.frozen - actual)
    b = abs(calls.refreshed - actual)
    chosen, other = (b, a) if update else (a, b)
    correct = (1 + sign(other - chosen)) / 2
    return Decision(month, update, correct, chosen, a - chosen, b - chosen,
                    abs(anchor - actual) - chosen)


def backtest(data, pairs=120):
    results = {name: [] for name in MODELS}
    for month, actual, original, calls in windows(data, pairs):
        anchor = median(original)
        for name, pair in calls.items():
            results[name].append(evaluate(month, pair, anchor, actual))
    return results


def report(results):
    metrics = ("correct", "vs_frozen", "vs_updated", "vs_median")
    for name, rows in results.items():
        print(name, len(rows), rows[0].month, "through", rows[-1].month)
        print("Updates / better choices / ties / mean absolute error",
              sum(r.update for r in rows), sum(r.correct == 1 for r in rows),
              sum(r.correct == 0.5 for r in rows), round(mean(r.error for r in rows), 5))
        for metric in metrics:
            values = [getattr(r, metric) for r in rows]
            bounds = block_interval(values, 6, draws=50000, scale=1,
                                    comparisons=len(metrics) * len(results))
            print(metric, "mean and adjusted interval",
                  *(round(x, 5) for x in (mean(values), *bounds)))
            if metric == "correct":
                continue
            peak = max(range(len(rows)), key=lambda i: abs(values[i]))
            rest = values[:peak] + values[peak+1:]
            print("Largest absolute contribution", rows[peak].month, round(values[peak], 5),
                  "mean without it", round(mean(rest), 5))
            print("Mean outside 2020", round(mean(x for x, r in zip(values, rows)
                                                  if not r.month.startswith("2020-")), 5))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as z, z.open("36100491.csv") as f:
        report(backtest(vintages(f)))
