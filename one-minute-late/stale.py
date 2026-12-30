"""What if the occupancy reading predates the last boardings at Kipling?"""

import sys
from itertools import accumulate
from typing import NamedTuple
from zipfile import ZipFile

from occupancy import BANDS, decide, savings
from recovery import gradual, timeout_trip


class Result(NamedTuple):
    icons: float
    cutoff: int
    alert: float
    count: float


def losses(table, down, up):
    """Worst loss from holding and from leaving for each reported count."""
    if any(not isinstance(n, int) or n < 0 for n in (down, up)):
        raise ValueError("Expected nonnegative passenger bounds")
    if not table or set(table) != set(range(len(table))):
        raise ValueError("Need every load from zero to capacity")
    result = []
    for reading in range(len(table)):
        possible = range(max(0, reading - down), min(len(table), reading + up + 1))
        gains = [value for n in possible for value in table[n]]
        result.append((max(0, -min(gains)), max(0, max(gains))))
    return result


def best_alert(costs):
    """Hold through a cutoff, then leave. Include never and always holding."""
    hold, leave = zip(*costs)
    prefix = accumulate(hold, max, initial=0)
    suffix = list(accumulate(reversed(leave), max, initial=0))[::-1]
    # A tie goes to the smallest cutoff. No monotonicity assumption.
    return min((max(h, l), i - 1) for i, (h, l) in enumerate(zip(prefix, suffix)))


def compare(table, down, up, bands=BANDS):
    costs = losses(table, down, up)
    if set().union(*bands.values()) != set(table):
        raise ValueError("Bands must cover every possible reading")
    # One decision per icon, even when the same count can have two labels.
    icons = 0
    for band in bands.values():
        hold, leave = zip(*(costs[n] for n in band))
        icons = max(icons, min(max(hold), max(leave)))
    alert, cutoff = best_alert(costs)
    count = max(min(pair) for pair in costs)
    return Result(icons, cutoff, alert, count)


def report(table):
    _, blind = decide(table, table)
    print("No reading", round(blind, 4))
    for label, symmetric in (("Boardings only", False), ("Either direction", True)):
        rows = [compare(table, n if symmetric else 0, n) for n in range(len(table))]
        print(label, "bound / icons / cutoff / alert / count")
        for n in (0, 4, 8, 11, 12, 13, 14, 20):
            print(n, *(round(x, 4) for x in rows[n]))
        for field in ("icons", "count"):
            print(field, "first bound with no benefit",
                  next(i for i, r in enumerate(rows) if getattr(r, field) >= blind))
        print("Bounds where alert matches count", sum(r.alert == r.count for r in rows))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as archive:
        hold, gaps, times, _ = timeout_trip(archive)
    report(savings(gaps, gradual(times, hold, 29, 39)))
