"""Compare three GDP rules on the same first releases."""

from collections import Counter
from itertools import combinations
from statistics import mean

from direction import block_interval, sign


# First column of each (as published, revised) forecast pair in a replay row.
MODELS = {"AR": 3, "repeat": 5, "median": 7}


def gaps(row, left="AR", right="repeat"):
    """Left minus right absolute error, once per vintage in percentage points."""
    a, b = MODELS[left], MODELS[right]
    return tuple(abs(row[a+i] - row[2]) - abs(row[b+i] - row[2]) for i in (0, 1))


def omissions(pairs):
    """Drop one score at a time from both vintages. Never refit the forecasts."""
    for i in range(len(pairs)):
        kept = pairs[:i] + pairs[i+1:]
        yield tuple(sign(mean(series)) for series in zip(*kept))


def report_paths(paths, horizon=12):
    """Hold the evaluation sample fixed within each comparison."""
    complete = [(m, p) for m, p in paths if len(p) > horizon]
    recent = [p[0] for _, p in paths if len(p) <= horizon]
    if recent:
        print("Original gap on", len(recent), "excluded targets", round(mean(recent), 5))
    for label, sample, limit in (("All", paths, 1), ("Common", complete, horizon)):
        if not sample:
            continue
        print(label, len(sample), "targets", sample[0][0], "through", sample[-1][0])
        print("Releases later / AR minus repeat / change / 95% interval for change")
        for age in range(limit + 1):
            gap = mean(p[age] for _, p in sample)
            changes = [p[age] - p[0] for _, p in sample]
            bounds = ()
            if age and len(sample) >= 6:
                bounds = block_interval(changes, 6, scale=1)
            print(age, round(gap, 5), round(mean(changes), 5),
                  *(round(b, 5) for b in bounds))


def report_sources(rows):
    """Describe the first revision and check the most influential refit."""
    largest = max(rows, key=lambda r: abs(r[4]))
    print("Largest absolute refit contribution", largest[0], round(largest[4], 5))
    print("Targets / original gap / next gap / last input / refit (percentage points)")
    for label, sample in (
        ("All", rows),
        ("Without " + largest[0], [r for r in rows if r[0] != largest[0]]),
        ("Without 2020", [r for r in rows if not r[0].startswith("2020-")]),
    ):
        if sample:
            print(label, len(sample), *(round(mean(col), 5) for col in list(zip(*sample))[1:]))
    if len(rows) >= 6:
        for name, index in (("Last input", 3), ("Refit", 4)):
            bounds = block_interval([r[index] for r in rows], 6, scale=1)
            print(name, "95% interval", *(round(x, 5) for x in bounds))


def report_ranking(rows):
    print("Mean absolute error in percentage points", *MODELS)
    for i, label in enumerate(("As published", "Revised")):
        print(label, *(round(mean(abs(r[k+i] - r[2]) for r in rows), 5)
                       for k in MODELS.values()))
    for left, right in combinations(MODELS, 2):
        report_pair(rows, left, right)


def report_pair(rows, left, right):
    pairs = [gaps(r, left, right) for r in rows]
    original, revised = zip(*pairs)
    shift = [b - a for a, b in pairs]
    print(left, "minus", right, "then change in gap (revised minus published)")
    for label, values in (("Published gap", original), ("Revised gap", revised),
                          ("Change", shift)):
        print(label, round(mean(values), 5))
        for length in (3, 6, 12):
            if length <= len(rows):
                bounds = block_interval(values, length, scale=1)
                print(length, "month blocks, 95% interval", *(round(x, 5) for x in bounds))

    if len(rows) > 1:
        print(f"Omit one month, winner in each vintage (-1 {left}, 0 tie, 1 {right})",
              dict(Counter(omissions(pairs))))
        for label in ("2020-05", "2020"):
            kept = [p for r, p in zip(rows, pairs) if not r[1].startswith(label)]
            if 0 < len(kept) < len(rows):
                print("Gaps excluding", label, *(round(mean(v), 5) for v in zip(*kept)))
