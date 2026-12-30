"""Which GDP update rule wins as the cap on each absolute error changes?"""

import sys
from collections import defaultdict
from fractions import Fraction
from math import inf
from random import Random
from statistics import mean, quantiles
from zipfile import ZipFile

from direction import block_interval
from replay import ALL, industry_vintages
from sectors import GOODS, SERVICES
from switches import paths


def pairs(path):
    """Return (always update, selected) errors using only the original numbers."""
    old = path[0].original
    update = old.error + old.vs_updated
    keep = old.error + old.vs_frozen
    choices = [old.update] + [r.revised.update for r in path]
    return [(update, update if choice else keep) for choice in choices]


def wins(errors, direction=1):
    """Open intervals of caps where selection (+1) or always updating (-1) wins."""
    changes = defaultdict(int)
    for a, b in errors:
        # Each capped loss stops rising at its own error. Use exact ratios
        # of the stored floats so cancellation cannot turn a tie into a win.
        changes[Fraction(a)] -= direction
        changes[Fraction(b)] += direction
    left = total = slope = 0
    ranges = []
    for right in sorted(changes):
        end = total + slope * (right - left)
        if max(total, end) > 0:
            lo = left if total > 0 else left - total / slope
            hi = right if end > 0 else right - end / slope
            if total > 0:
                lo = ranges.pop()[0]
            ranges.append((lo, hi))
        left, total = right, end
        slope += changes[right]
    if total > 0:
        ranges[-1] = (ranges[-1][0], inf)
    return ranges


def common(columns, direction):
    ranges = [(0, inf)]
    for errors in columns:
        intervals = wins(errors, direction)
        ranges = [(max(a, x), min(b, y)) for a, b in ranges for x, y in intervals
                  if max(a, x) < min(b, y)]
    return ranges


def gaps(errors, cap):
    return [min(a, cap) - min(b, cap) for a, b in errors]


def band_radius(errors, length=12, draws=50000):
    """Circular block bootstrap of the largest absolute deviation over all caps."""
    n = len(errors)
    if not 1 <= length <= n:
        raise ValueError("Block length must fit the sample")
    # Both the sample and every resample are linear between observed errors.
    # Their absolute difference therefore peaks at one of these knots.
    knots = sorted({v for a, b in errors if a != b for v in (a, b)})
    if not knots:
        return 0
    columns = [gaps(errors, c) for c in knots]
    center = [sum(col) for col in columns]
    blocks, tail = divmod(n, length)

    def sums(size):
        return [[sum((col + col)[i:i+size]) for col in columns] for i in range(n)]

    full, partial = sums(length), sums(tail)
    rng = Random(491)
    maxima = []
    for _ in range(draws):
        sample = [full[rng.randrange(n)] for _ in range(blocks)]
        if tail:
            sample.append(partial[rng.randrange(n)])
        maxima.append(max(abs(sum(values) - m) for values, m in zip(zip(*sample), center)) / n)
    # Split the 5% budget across the two real-time sector curves.
    return quantiles(maxima, n=40, method="inclusive")[-1]


def report(panel):
    for label, histories in paths(panel):
        columns = list(zip(*(pairs(path) for path in histories), strict=True))
        print(label, len(histories), "months")
        for direction, rule in ((1, "Selective"), (-1, "Always update")):
            for name, group in (("real time", columns[:1]), ("all choices", columns)):
                print(rule, name, [(round(float(a), 6), round(float(b), 6))
                                   for a, b in common(group, direction)])
        for cap in (1, 10, inf):
            values = [mean(gaps(col, cap)) for col in columns]
            print("Cap / real-time lead / min and max including replays", cap,
                  *(round(x, 6) for x in (values[0], min(values), max(values))))
        bounds = block_interval(gaps(columns[0], 1), 12, draws=50000, scale=1, comparisons=2)
        print("Real-time interval at 1", *(round(x, 6) for x in bounds))
        print("Real-time simultaneous band radius", round(band_radius(columns[0]), 6))
        for path, (a, b) in zip(histories, columns[0]):
            if a != b and max(a, b) > 8:
                print(path[0].original.month, "updated / selected", round(a, 5), round(b, 5))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as archive, archive.open("36100491.csv") as f:
        report(industry_vintages(f, (ALL, GOODS, SERVICES)))
