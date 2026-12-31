"""Let boardings and exits shift the pickup time at every later stop."""

import sys
from collections import defaultdict
from fractions import Fraction
from functools import cache
from math import fsum
from typing import NamedTuple
from zipfile import ZipFile

from capacity import alternating, arrivals, stop_spacings
from recovery import gradual, timeout_trip


# Miller et al. (2018), Surface Transit Speed Update Report, Figure 1.
# Both buses make the same stops, so the constant cancels.
BOARD = Fraction("1.9577")
ALIGHT = Fraction("1.1219")


class Result(NamedTuple):
    original: float
    early_exit: float
    to_farr: float
    beyond: float
    extra: float
    transfer_seconds: float

    @property
    def minutes(self):
        return (fsum(self[:4]) + self.transfer_seconds) / 60


def simulate(gaps, delays, dwell, *, alight=0, early=29, capacity=53, aboard=30,
             farr=39, spacing=528, exit_stops=None, transfers=0, uneven=0):
    """Mean seconds saved by destination and extra boardings including transfers.

    Transfers board only the held bus at Kipling, pay dwell and ride to Farr.
    The supplied delay profile excludes their boarding time.
    """
    if exit_stops is None:
        exit_stops = max(1, aboard)
    if not (0 <= aboard <= capacity and 0 < exit_stops <= farr < len(gaps) == len(delays)):
        raise ValueError("Check load, capacity and route")
    if early is not None and not 0 < early < farr:
        raise ValueError("The first rider at stop zero must exit before Farr")
    intervals = stop_spacings(spacing, len(gaps) - 1)
    if uneven and early is not None:
        raise ValueError("Alternating gaps can leave the tagged rider absent")
    if gaps[0][0] < intervals[0] or min(dwell, alight, *delays) < 0:
        raise ValueError("Need a guaranteed first rider and nonnegative delays")
    if not isinstance(transfers, int) or not 0 <= transfers <= capacity - aboard:
        raise ValueError("Transfers must fit before the first exits")
    if early is not None and capacity - aboard - transfers + aboard // exit_stops < 1:
        raise ValueError("Need room for the first rider after the initial exits")

    @cache
    def options(before, lag, spacing, variation):
        if variation:
            return list(alternating((before, before + lag), spacing, variation))
        return [(x, y, float(p)) for x, y, p in arrivals(before, lag, spacing)]

    def offset(i, extra, exited):
        lag = Fraction(delays[i]) + Fraction(dwell) * extra + Fraction(alight) * exited
        if not 0 <= lag < gaps[i][1]:
            raise ValueError("Boarding delay changes bus order")
        return lag

    # a and b are cumulative new boardings from Kipling onward, including passengers
    # who already got off. The timetable covers the on-time bus's dwell.
    # exited is the difference in cumulative exits before the current stop.
    states = {(0, transfers, 0): 1.0}
    original = tagged = to_farr = beyond = extra = pair = 0.0
    remaining = aboard
    for i, (before, after) in enumerate(gaps):
        # Round cumulative exits down, leaving no original riders after
        # exit_stops. By default one steps off at each of the first stops.
        left = max(0, aboard - (i + 1) * aboard // exit_stops)
        leaving, remaining = remaining - left, left
        updated = defaultdict(float)
        for (a, b, exited), mass in states.items():
            lag = offset(i, b - a, exited)
            original -= mass * leaving * float(lag)
            if i == early:
                tagged -= mass * float(lag)
            if i == farr:
                through = b - transfers - int(early is not None)
                pair += mass * transfers * (after - float(lag))
                to_farr += mass * ((b - transfers - a) * after - through * float(lag))
                extra += mass * (b - a)
            if i == len(gaps) - 1:
                continue

            # Until Farr the same original riders and tagged rider exit.
            # At Farr and each stop after it, everyone aboard gets off.
            # Their exit time affects the next stop, never their own arrival.
            next_exited = 0 if i < farr else b - a
            # Freeze the queue on arrival. New dwell affects later stops only.
            for x, y, p in options(before, lag, intervals[i], uneven if i < farr else 0):
                if i < farr:
                    released = int(early is not None and i >= early)
                    limit = capacity - remaining + released
                    u, v = min(a + x, limit), min(b + y, limit)
                else:
                    # From Farr onward everyone rides exactly one stop.
                    x, y = min(x, capacity), min(y, capacity)
                    u, v = a + x, b + y
                    arrival = offset(i + 1, v - u, next_exited)
                    beyond += mass * p * ((y - x) * gaps[i+1][1] - y * float(arrival))
                updated[u, v, next_exited] += mass * p
        states = updated
    return Result(original, tagged, to_farr, beyond, extra, pair)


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
    print("TTC regression: capacity / first rider exits at / boarding only / both (minutes)")
    for cap in (52, 53, 54):
        for early in (None, 29):
            values = [simulate(gaps, delays, BOARD, alight=t, capacity=cap, early=early)
                      for t in (0, ALIGHT)]
            print(cap, stops[39 if early is None else early], *(round(r.minutes, 5) for r in values))
