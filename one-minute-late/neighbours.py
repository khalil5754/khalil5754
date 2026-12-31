"""How many consecutive stops need to share a busy period?"""

import sys
from collections import defaultdict
from fractions import Fraction
from functools import cache
from math import isclose
from zipfile import ZipFile

from busy_stops import score_windows
from capacity import alternating, stop_spacings
from dwell import BOARD
from recovery import gradual, timeout_case, timeout_schedule
from spillover import backlog, check_tail, counts
from transfer import DEADLINE, outcomes


def corrections(before, delays, capacity, pair, *, windows=(300, 900), aboard=30,
                spacing=528, dwell=BOARD, uneven=0, prefix_only=False):
    """Expected extra headways saved for each inclusive interval of stops."""
    n = len(delays)
    if not 0 <= aboard <= n or aboard + pair > capacity or pair not in (0, 2):
        raise ValueError("Check load and transfers")
    intervals = stop_spacings(spacing, n)

    @cache
    def arrivals(spacing, lag, window):
        if not 0 <= lag < window:
            raise ValueError("Arrival window must cover both pickups")
        if uneven:
            return list(alternating((before, before + lag, before + window), spacing, uneven))
        return list(counts(before, lag, window, spacing))

    @cache
    def moves(i, a, b, window):
        # Same phase for both first pickups and the end of arrivals.
        choices = windows if window is None else (window,)
        limit = capacity - max(0, aboard - i - 1)
        lag = delays[i] + (b - a) * dwell
        return [(min(limit, a + x), min(limit, b + y), z, p / len(choices))
                for w in choices for x, y, z, p in arrivals(intervals[i], lag, w)]

    def advance(states, i, window):
        updated = defaultdict(float)
        for (a, b, total), prob in states.items():
            for u, v, z, p in moves(i, a, b, window):
                updated[u, v, total + z] += prob * p
        return updated

    @cache
    def suffix(i, a, b, total):
        # After the shared interval each stop draws independently again.
        if i == n:
            loads = backlog({(a, b, total): 1}, capacity)
            if loads[-1] != (0, 0):
                raise ValueError("Cannot price last-bus misses")
            return sum(go - hold for go, hold in loads[:-1])
        return sum(p * suffix(i + 1, u, v, total + z)
                   for u, v, z, p in moves(i, a, b, None))

    prefix = {(0, pair, 2): 1.0}
    result = defaultdict(float)
    for first in range(1 if prefix_only else n):
        for window in windows:
            states = prefix
            for last in range(first, n):
                states = advance(states, last, window)
                gain = sum(p * suffix(last + 1, a, b, total)
                           for (a, b, total), p in states.items())
                result[first, last] += gain / len(windows)
        prefix = advance(prefix, first, None)
    suffix.cache_clear()
    return result


def sweep(gaps, times, wait, *, spacing=528):
    before, gap = gaps[0]
    cap = 52
    intervals = stop_spacings(spacing, len(gaps) - 1)
    reference = score_windows(gaps, times, wait, spacing=intervals)
    independent = reference(300, 900)
    shared = (reference(300) + reference(900)) / 2
    miss, catch = outcomes(gaps, times, wait, cap, None, spacing=intervals)
    scores = defaultdict(float)
    for p, seconds, pair, trip in ((0.4, DEADLINE, 0, miss), (0.6, wait, 2, catch)):
        delays = gradual(times, seconds, 29, 39)[:39]
        for key, extra in corrections(before, delays, cap, pair, spacing=intervals[:39]).items():
            scores[key] += p * (trip.minutes + extra * gap / 60)
    if not (isclose(scores[0, 38], shared, abs_tol=1e-9)
            and all(isclose(scores[i, i], independent, abs_tol=1e-9) for i in range(39))):
        raise ValueError("Endpoint scores disagree")
    return scores


def profiles():
    """Shift arrivals to each third in turn without changing total demand."""
    yield "Even", (528,) * 44
    for increase in (10, 20, 50):
        busy = Fraction(52800, 100 + increase)
        quiet = Fraction(52800, 100 - increase // 2)
        for third in range(3):
            before = tuple(busy if i // 13 == third else quiet for i in range(39))
            yield f"Third {third + 1} +{increase}%", before + (528,) * 5


def report(archive):
    _, gaps, bus, buses, timetable = timeout_schedule(archive)
    check_tail(bus, buses, timetable, gaps[0][1])
    times = [t for _, _, t in buses[bus]]
    wait = timeout_case()[1][1]
    for label, spacing in profiles():
        print(label)
        summarize(sweep(gaps, times, wait, spacing=spacing))


def summarize(scores):
    print("Size / placements / gains / min and max passenger-minutes saved")
    for size in range(1, 40):
        values = [scores[i, i + size - 1] for i in range(40 - size)]
        print(size, len(values), sum(v > 0 for v in values),
              round(min(values), 7), round(max(values), 7))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as schedule:
        report(schedule)
