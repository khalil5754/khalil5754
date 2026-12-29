"""Who gets the last place on the 02:15 when passengers arrive together?"""

import sys
from collections import defaultdict
from math import exp, fsum
from typing import NamedTuple
from zipfile import ZipFile

from capacity import arrivals
from recovery import gradual, timeout_trip


class Result(NamedTuple):
    seconds: float
    win: float
    admitted: float
    displaced: float


def counts(seconds, spacing, group, limit):
    """Poisson groups, with enough arrivals to fill the bus pooled at limit."""
    mean = float(seconds / (spacing * group))
    p = exp(-mean)
    if not p:
        raise ValueError("Arrival rate outside numerical range")
    terms = []
    for k in range((limit + group - 1) // group):
        terms.append(p)
        yield k * group, p
        p *= mean / (k + 1)
        if k + 1 > mean and p < 1e-18:
            return
    tail = 1 - fsum(terms)
    if tail > 0:
        yield limit, tail


def advance(states, limit, options):
    """Update paired loads heading to Farr. Earlier arrivals board first."""
    updated = defaultdict(float)
    admitted = 0.0
    for x, y, probability in options:
        p = float(probability)
        for (on_time, held), mass in states.items():
            a = min(limit, on_time + x)
            b = min(limit, held + y)
            weight = mass * p
            updated[a, b] += weight
            # Only riders arriving during the delay can be newly admitted.
            admitted += weight * max(0, b - held - x)
    return updated, admitted


def replay(gaps, delays, capacity, group=None, *, aboard=30, farr=39, spacing=528):
    """Compare both departures on the same queues. None gives regular arrivals."""
    if not 0 < aboard <= farr < len(gaps) == len(delays) or capacity < aboard:
        raise ValueError("Check initial load, capacity and destination")
    if spacing <= 0 or (group is not None and (not isinstance(group, int) or group < 1)):
        raise ValueError("Need positive spacing and whole groups")
    if any(delays[farr:]) or any(before < 0 or not 0 <= d < after
                                 for (before, after), d in zip(gaps, delays)):
        raise ValueError("Need unchanged bus order and recovery by Farr")

    states = {(0, 0): 1.0}
    admitted = 0.0
    for i in range(farr):
        # One original passenger exits per stop. A vacant place later
        # cannot rescue a passenger passed up at an earlier stop.
        limit = capacity - max(0, aboard - i - 1)
        before, delay = gaps[i][0], delays[i]
        if group is None:
            states, extra = advance(states, limit, arrivals(before, delay, spacing))
        else:
            # Independent Poisson increments before and during the delay.
            common = counts(before, spacing, group, limit)
            states, _ = advance(states, limit, ((n, n, p) for n, p in common))
            late = counts(delay, spacing, group, limit)
            states, extra = advance(states, limit, ((0, n, p) for n, p in late))
        admitted += extra

    cost = sum(delays[:aboard])
    gap = gaps[farr][1]
    added = fsum((b - a) * p for (a, b), p in states.items())
    win = fsum(p for (a, b), p in states.items() if (b - a) * gap > cost)
    # Every new boarding either increases the load at Farr or replaces
    # someone who would have boarded the on-time departure farther along.
    return Result(added * gap - float(cost), win, admitted, admitted - added)


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as archive:
        hold, gaps, times, _ = timeout_trip(archive)
    delays = gradual(times, hold, 29, 39)
    print("Capacity / arrivals / minutes saved / chance of saving time / admitted / displaced")
    for cap in (53, 54, 55):
        for size in (None, 1, 2, 4):
            result = replay(gaps, delays, cap, size)
            print(cap, size or "regular", f"{result.seconds / 60:+.2f}", f"{result.win:.2%}",
                  f"{result.admitted:.3f}", f"{result.displaced:.3f}")
