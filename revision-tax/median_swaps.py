"""Repeat the two-pair GDP interaction with an exact Theil-Sen fit."""

import sys
from itertools import combinations
from statistics import mean, median
from zipfile import ZipFile

from direction import block_interval
from interaction import compare, summarize
from replay import replay, vintages


def middle(slopes, included):
    """Median of sorted slopes whose positions are set in included."""
    count = included.bit_count()
    if not count:
        return 0  # Same constant-lag convention as robust.median_line.

    def select(rank):
        # Search from the high end. Shifting past i counts slopes above i.
        lo, hi = 0, len(slopes) - 1
        while lo < hi:
            i = (lo + hi) // 2
            if (included >> (i + 1)).bit_count() > rank:
                lo = i + 1
            else:
                hi = i
        return slopes[lo]

    value = select(count // 2)
    return value if count % 2 else (value + select(count // 2 - 1)) / 2


def median_forecasts(rates, last, base, additions):
    """Sort once, then exclude slopes touching any row absent from a fit."""
    pairs = [(rates[a], rates[b]) for a, b in base + additions]
    ranked = sorted(((d - b) / (c - a), i, j)
                    for (i, (a, b)), (j, (c, d)) in combinations(enumerate(pairs), 2)
                    if a != c)
    incident = [0] * len(pairs)
    slopes = []
    for position, (slope, i, j) in enumerate(ranked):
        slopes.append(slope)
        incident[i] |= 1 << position
        incident[j] |= 1 << position
    # Each selected addition displaces one of the oldest base rows.
    kept = [(1 << len(slopes)) - 1]
    for i in range(len(additions)):
        kept.append(kept[-1] & ~incident[i])
    forecasts = []
    for mask in range(1 << len(additions)):
        k = mask.bit_count()
        included = kept[k]
        sample = pairs[k:len(base)]
        for j in range(len(additions)):
            if mask & (1 << j):
                sample.append(pairs[len(base) + j])
            else:
                included &= ~incident[len(base) + j]
        slope = middle(slopes, included)
        forecasts.append(median(y - slope*x for x, y in sample) + slope*last)
    return forecasts


def paired_effects(least, robust):
    """Pair models before resampling, retaining the same dates and subsets."""
    results = []
    for a, b in zip(least, robust, strict=True):
        if a[0] != b[0]:
            raise ValueError("Mismatched forecast dates")
        results.append((a[0], *[[y - x for x, y in zip(a[j][2], b[j][2], strict=True)]
                               for j in (1, 2)]))
    return results


def report(least, robust):
    paired = paired_effects(least, robust)
    print(len(paired), "targets", paired[0][0], "through", paired[-1][0])
    print("Metric / contrast / mean / adjusted interval / negative subsets / total")
    for j, metric in enumerate(("movement", "error"), 1):
        series = [[row[j][k] for row in robust] for k in range(3)]
        series.append([row[j] for row in paired])
        labels = ("absent", "present", "interaction", "interaction minus least squares")
        for label, values in zip(labels, series, strict=True):
            monthly, negatives, _, _ = summarize(values)
            # Four contrasts, two outcomes, two older-pair assignments.
            bounds = block_interval(monthly, 6, draws=50000, scale=1, comparisons=16)
            print(metric, label, round(mean(monthly), 5), *(round(x, 5) for x in bounds),
                  negatives, len(values[0]))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as z, z.open("36100491.csv") as f:
        data = vintages(f)
    for reverse in (False, True):
        print("Older pairs reversed:", reverse)
        report(list(compare(data, replay(data), reverse)),
               list(compare(data, replay(data), reverse, predict=median_forecasts)))
