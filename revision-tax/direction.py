"""Paired changes in how often the forecasts get the direction right."""

from collections import Counter
from datetime import date
from random import Random
from statistics import mean, quantiles


def sign(value):
    """Flat is a third outcome. Score before rounding growth rates."""
    return (value > 0) - (value < 0)


def paired_hits(actual, original, revised):
    target = sign(actual)
    return sign(original) == target, sign(revised) == target


def block_interval(changes, length, draws=10000, seed=491, *, scale=100, comparisons=1):
    """Paired percentile interval with a 5% error budget across comparisons."""
    n = len(changes)
    if not 1 <= length <= n:
        raise ValueError("Block length must fit the sample")
    if not isinstance(comparisons, int) or comparisons < 1:
        raise ValueError("Need a positive number of comparisons")
    rng = Random(seed)
    # Circular blocks let the first and last months enter as often as the rest.
    # Sample the paired difference, keeping ties and exactly n months per draw.
    doubled = list(changes) * 2
    totals = []
    for _ in range(draws):
        total = 0
        for offset in range(0, n, length):
            start = rng.randrange(n)
            size = min(length, n - offset)
            total += sum(doubled[start:start + size])
        totals.append(scale * total / n)
    # Bonferroni splits each 2.5% tail across the specified family.
    cuts = quantiles(totals, n=40 * comparisons, method="inclusive")
    return cuts[0], cuts[-1]


def report_direction(rows):
    months = [date.fromisoformat(r[1] + "-01") for r in rows]
    serial = [12 * d.year + d.month for d in months]
    if not rows or any(b != a + 1 for a, b in zip(serial, serial[1:])):
        raise ValueError("Expected consecutive monthly forecasts in date order")
    hits = [paired_hits(*row[2:5]) for row in rows]
    counts = Counter(hits)
    changes = [new - old for old, new in hits]
    print("First release / months / correct as published / correct revised")
    for label, direction in (("Up", 1), ("Flat", 0), ("Down", -1)):
        group = [pair for r, pair in zip(rows, hits) if sign(r[2]) == direction]
        print(label, len(group), *(sum(pair[k] for pair in group) for k in (0, 1)))
    for r in rows:
        if sign(r[3]) != sign(r[4]):
            print("Changed call", r[1], "actual / original / revised (%)", *r[2:5])
    print("Correct in both / original only / revised only / neither",
          counts[True, True], counts[True, False], counts[False, True], counts[False, False])
    print("Accuracy (%) as published and revised",
          *(round(100 * mean(pair[k] for pair in hits), 2) for k in (0, 1)))
    print("Revised minus original (percentage points)", round(100 * mean(changes), 2))
    for length in (3, 6, 12):
        if length <= len(changes):
            lo, hi = block_interval(changes, length)
            print(length, "month blocks, 95% interval", round(lo, 2), round(hi, 2))
