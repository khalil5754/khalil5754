"""Let a change in boarding counts shift the pickup time at every later stop."""

import sys
from collections import defaultdict
from fractions import Fraction
from functools import cache
from math import fsum
from typing import NamedTuple
from zipfile import ZipFile

from capacity import arrivals
from recovery import gradual, timeout_trip


class Result(NamedTuple):
    original: float
    early_exit: float
    to_farr: float
    beyond: float
    extra: float

    @property
    def minutes(self):
        return fsum(self[:4]) / 60


def simulate(gaps, delays, dwell, *, early=29, capacity=53, aboard=30, farr=39, spacing=528):
    """Mean seconds saved by destination and extra boardings before Farr."""
    if not 0 < aboard <= farr < len(gaps) == len(delays) or capacity < aboard:
        raise ValueError("Check load, capacity and route")
    if early is not None and not 0 < early < farr:
        raise ValueError("The first rider at stop zero must exit before Farr")
    if spacing <= 0 or gaps[0][0] < spacing or dwell < 0 or min(delays) < 0:
        raise ValueError("Need a guaranteed first rider and nonnegative delays")

    @cache
    def options(before, lag):
        return [(x, y, float(p)) for x, y, p in arrivals(before, lag, spacing)]

    def offset(i, extra):
        lag = Fraction(delays[i]) + Fraction(dwell) * extra
        if not 0 <= lag < gaps[i][1]:
            raise ValueError("Boarding delay changes bus order")
        return lag

    # a and b are cumulative boardings after Kipling, including passengers
    # who already got off. The timetable covers the on-time bus's dwell.
    states = {(0, 0): 1.0}
    original = tagged = to_farr = beyond = extra = 0.0
    for i, (before, after) in enumerate(gaps):
        updated = defaultdict(float)
        for (a, b), mass in states.items():
            lag = offset(i, b - a)
            if i < aboard:
                original -= mass * float(lag)
            if i == early:
                tagged -= mass * float(lag)
            if i == farr:
                through = b - int(early is not None)
                to_farr += mass * ((b - a) * after - through * float(lag))
                extra += mass * (b - a)
            if i == len(gaps) - 1:
                continue

            # Freeze the queue on arrival. New dwell affects later stops only.
            for x, y, p in options(before, lag):
                if i < farr:
                    released = int(early is not None and i >= early)
                    limit = capacity - max(0, aboard - i - 1) + released
                    u, v = min(a + x, limit), min(b + y, limit)
                else:
                    # From Farr onward everyone rides exactly one stop.
                    x, y = min(x, capacity), min(y, capacity)
                    u, v = a + x, b + y
                    arrival = offset(i + 1, v - u)
                    beyond += mass * p * ((y - x) * gaps[i+1][1] - y * float(arrival))
                updated[u, v] += mass * p
        states = updated
    return Result(original, tagged, to_farr, beyond, extra)


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as archive:
        hold, gaps, times, stops = timeout_trip(archive)
    delays = gradual(times, hold, 29, 39)
    print("First rider exits at", stops[29], "before", stops[39])
    print("Seconds per boarding / minutes saved / extra riders / minutes by destination")
    for seconds in (0, 2, 4, Fraction(423, 100), Fraction(424, 100), 5, 6):
        result = simulate(gaps, delays, seconds)
        print(float(seconds), round(result.minutes, 5), round(result.extra, 4),
              *(round(x / 60, 4) for x in result[:4]))
