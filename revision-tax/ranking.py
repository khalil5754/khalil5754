"""Compare the fitted AR(1) with repeating last month's growth."""

from collections import Counter
from statistics import mean

from direction import block_interval, sign


def gaps(row):
    """Absolute error of AR minus persistence, in growth percentage points."""
    _, _, actual, original, revised, last, last_revised = row
    return (abs(original - actual) - abs(last - actual),
            abs(revised - actual) - abs(last_revised - actual))


def omissions(pairs):
    """Drop one score at a time from both vintages. Never refit the forecasts."""
    for i in range(len(pairs)):
        kept = pairs[:i] + pairs[i+1:]
        yield tuple(sign(mean(series)) for series in zip(*kept))


def report_ranking(rows):
    pairs = [gaps(r) for r in rows]
    original, revised = zip(*pairs)
    shift = [b - a for a, b in pairs]
    print("Mean absolute error in percentage points: AR / repeat last month")
    for label, i, j in (("As published", 3, 5), ("Revised", 4, 6)):
        print(label, *(round(mean(abs(r[k] - r[2]) for r in rows), 5) for k in (i, j)))

    print("AR minus repeat, then change in gap (revised minus published)")
    for label, values in (("Published gap", original), ("Revised gap", revised),
                          ("Change", shift)):
        print(label, round(mean(values), 5))
        for length in (3, 6, 12):
            if length <= len(rows):
                bounds = block_interval(values, length, scale=1)
                print(length, "month blocks, 95% interval", *(round(x, 5) for x in bounds))

    if len(rows) > 1:
        print("Omit one month, winner in each vintage (-1 AR, 0 tie, 1 repeat)",
              dict(Counter(omissions(pairs))))
        for label in ("2020-05", "2020"):
            kept = [p for r, p in zip(rows, pairs) if not r[1].startswith(label)]
            if 0 < len(kept) < len(rows):
                print("Gaps excluding", label, *(round(mean(v), 5) for v in zip(*kept)))
