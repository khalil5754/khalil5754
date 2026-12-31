"""How far does a full 02:35 push the queue for Farr?"""

import sys
from collections import defaultdict
from functools import cache
from math import isclose
from zipfile import ZipFile

from capacity import stop_spacings
from dwell import BOARD
from recovery import gradual, timeout_case, timeout_schedule
from transfer import DEADLINE, outcomes


def check_tail(bus, buses, timetable, gap):
    """Require three more matching trips and no other pickups at these stops."""
    later = [bus + gap * i for i in (1, 2, 3)]
    if sorted(t for t in buses if t > bus) != later:
        raise ValueError("Expected three equally spaced departures")
    for (_, stop, t), *following in zip(buses[bus], *(buses[b] for b in later), strict=True):
        expected = [t + b - bus for b in later]
        if ([(s, u) for _, s, u in following] != [(stop, u) for u in expected]
                or [u for u in timetable[stop] if u > t] != expected):
            raise ValueError("Later service differs along the route")


def counts(before, lag, gap, spacing):
    """One random phase per stop shared by both policies and the second bus."""
    if not 0 <= lag < gap or not 0 < spacing <= before:
        raise ValueError("Check pickup order and spacing")
    parts = [divmod(t, spacing) for t in (before, before + lag, before + gap)]
    cuts = sorted({0, spacing, *(r for _, r in parts)})
    for left, right in zip(cuts, cuts[1:]):
        yield (*(int(n) + (left < r) for n, r in parts), float((right - left) / spacing))


def queues(before, delays, gap, capacity, transfers, *, aboard=30, spacing=528, dwell=BOARD,
           windows=None):
    """Joint counts on the first bus (go, hold) and demand through the second.

    All new riders go to Farr. One original rider exits per stop until gone.
    Both transfers arrive before the second bus even when the hold fails.
    If given, draw an arrival cutoff independently at each stop, uniformly
    over windows in seconds after the scheduled first pickup.
    """
    if not 0 <= aboard <= len(delays) or transfers not in (0, 2) or aboard + 2 > capacity:
        raise ValueError("Check exits and space for the pair")
    if windows is None:
        windows = (gap,)
    if not windows or max(windows) > gap:
        raise ValueError("Arrivals must end by the second bus")
    intervals = stop_spacings(spacing, len(delays))

    @cache
    def options(i, extra):
        lag = delays[i] + dwell * extra
        return [(a, b, total, p / len(windows)) for window in windows
                for a, b, total, p in counts(before, lag, window, intervals[i])]

    states = {(0, transfers, 2): 1.0}
    for i in range(len(delays)):
        limit = capacity - max(0, aboard - i - 1)
        updated = defaultdict(float)
        for (a, b, total), mass in states.items():
            for x, y, z, p in options(i, b - a):
                updated[min(limit, a + x), min(limit, b + y), total + z] += mass * p
        states = updated
    return states


def backlog(states, capacity):
    """Expected riders still waiting after each of the three later buses."""
    def remaining(policy, buses):
        return sum(p * max(0, key[2] - key[policy] - buses * capacity)
                   for key, p in states.items())

    return [(remaining(0, i), remaining(1, i)) for i in (1, 2, 3)]


def last_misses(states, capacity, stops, before, gap, max_lag, spacing=528):
    """Keep arrivals going to the last bus. Count people, never price a miss."""
    # Even the shortest interval after the first bus must bring enough
    # new riders to fill an empty bus, for every possible arrival phase.
    if max_lag < 0 or stops * ((gap - max_lag) // spacing) < capacity:
        raise ValueError("Cannot guarantee full later buses")
    demand = 2 + stops * (before + 3 * gap) / spacing
    return tuple(demand - 3 * capacity - sum(key[i] * w for key, w in states.items())
                 for i in (0, 1))


def report(archive):
    _, gaps, bus, buses, timetable = timeout_schedule(archive)
    times = [t for _, _, t in buses[bus]]
    before, gap = gaps[0]
    check_tail(bus, buses, timetable, gap)
    if len(set(gaps)) != 1:
        raise ValueError("Need constant gaps")
    wait = timeout_case()[1][1]
    print("Places / saved minutes with room / with queues / fewer waiting after buses 2 and 3",
          "/ sustained last misses go / hold")
    for cap in (51, 52, 53):
        base = missed_go = missed_hold = 0
        fewer = [0, 0]
        miss, catch = outcomes(gaps, times, wait, cap, None)
        for p, seconds, pair, trip in ((0.4, DEADLINE, 0, miss), (0.6, wait, 2, catch)):
            delays = gradual(times, seconds, 29, 39)[:39]
            states = queues(before, delays, gap, cap, pair)
            extra = sum((b - a) * w for (a, b, _), w in states.items())
            if not isclose(extra, trip.extra, abs_tol=1e-10):
                raise ValueError("First-bus counts disagree")
            loads = backlog(states, cap)
            if loads[-1] != (0, 0):
                raise ValueError("Pulse leaves unpriced last-bus misses")
            base += p * trip.minutes
            for i, (a, b) in enumerate(loads[:-1]):
                fewer[i] += p * (a - b)
            # At most a full bus of extra boarding time before Farr.
            go, hold = last_misses(states, cap, len(delays), before, gap, seconds + BOARD * cap)
            missed_go += p * go
            missed_hold += p * hold
        corrected = base + sum(fewer) * gap / 60
        print(cap, *(round(v, 6) for v in (base, corrected, *fewer, missed_go, missed_hold)))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as schedule:
        report(schedule)
