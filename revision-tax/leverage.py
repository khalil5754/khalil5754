"""Can one 2020 training pair amplify revisions to much later GDP growth?"""

import sys
from itertools import pairwise
from statistics import mean
from typing import NamedTuple
from zipfile import ZipFile

from direction import block_interval
from replay import fit_pairs, growth, replay, vintages
from training import LAST_TARGET, training_sets


class Diagnostic(NamedTuple):
    slope: float
    leverage: float
    frozen: float
    movement: float
    error: float


def swaps(history):
    """The first 119 rows are identical. Only the last observation varies."""
    samples = training_sets(history)
    if len(samples["Drop"]) != 107:
        raise ValueError("Need all 13 pairs touching 2020")
    oldest, *core = samples["Replace"]
    yield "Backfill", core + [oldest]
    for pair in samples["Original"]:
        if pair not in core:
            yield " -> ".join(pair), core + [pair]


def diagnose(old, new, last, revised_last, actual):
    before, after = fit_pairs(old), fit_pairs(new)
    # Diagonal of the original least-squares hat matrix for the swapped row.
    ss = sum((x - before.mx) ** 2 for x, _ in old)
    leverage = 1 / len(old) + (old[-1][0] - before.mx) ** 2 / ss
    forecast = before.predict(last)
    return Diagnostic(before.slope, leverage,
                      abs(before.predict(revised_last) - forecast),
                      abs(after.predict(revised_last) - forecast),
                      abs(forecast - actual))


def vintage_inputs(data, rows):
    following = dict(pairwise(sorted(data)))
    for issued, target, actual, *_ in rows:
        if not "2021-02" <= target <= LAST_TARGET:
            continue
        history = sorted(data[issued])[-135:]
        if history[-1] >= target:
            raise ValueError("Forecast input must precede the target")
        # Read exactly the same months from both vintages, including the lag
        # used for prediction. The new target level is never a regressor.
        a, b = [{m: growth(data[day], m) for m in history[1:]}
                for day in (issued, following[issued])]
        yield target, actual, history, a, b


def compare_swaps(data, rows):
    for target, actual, history, a, b in vintage_inputs(data, rows):
        scores = {}
        for label, dates in swaps(history):
            old, new = [[(r[x], r[y]) for x, y in dates] for r in (a, b)]
            scores[label] = diagnose(old, new, a[history[-1]], b[history[-1]], actual)
        yield target, scores


def report(results):
    print(len(results), "targets", results[0][0], "through", results[-1][0])
    print("Pair / mean slope / slopes > 1 / leverage / frozen movement / movement / error")
    print("Intervals for changes vs backfill in movement and error, respectively")
    for label in results[0][1]:
        sample = [scores[label] for _, scores in results]
        slope, *rest = [round(mean(col), 5) for col in zip(*sample)]
        print(label, slope, sum(s.slope > 1 for s in sample), *rest)
        if label == "Backfill":
            continue
        for metric in ("movement", "error"):
            diffs = [getattr(s[label], metric) - getattr(s["Backfill"], metric)
                     for _, s in results]
            bounds = block_interval(diffs, 6, draws=50000, scale=1, comparisons=26)
            print(metric, round(mean(diffs), 5), *(round(x, 5) for x in bounds))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as z, z.open("36100491.csv") as f:
        data = vintages(f)
    report(list(compare_swaps(data, replay(data))))
