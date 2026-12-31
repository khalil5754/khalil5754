"""Does it matter if the queues for the 02:35 grow together?"""

import sys
from functools import cache
from zipfile import ZipFile

from capacity import stop_spacings
from dwell import BOARD
from recovery import gradual, timeout_case, timeout_schedule
from spillover import backlog, check_tail, queues
from transfer import DEADLINE, outcomes


def score_windows(gaps, times, wait, *, spacing=528):
    """Keep the 02:15 decision and both walks fixed as later demand changes."""
    before, gap = gaps[0]
    if len(set(gaps)) != 1:
        raise ValueError("Need constant gaps")
    cap = 52
    intervals = stop_spacings(spacing, len(gaps) - 1)
    miss, catch = outcomes(gaps, times, wait, cap, None, spacing=intervals)
    cases = [(0.4, gradual(times, DEADLINE, 29, 39)[:39], 0, miss),
             (0.6, gradual(times, wait, 29, 39)[:39], 2, catch)]

    @cache
    def score(*windows):
        if not windows or min(windows) <= max(wait, DEADLINE) + cap * BOARD:
            raise ValueError("Cutoffs must follow even the latest first pickup")
        saved = 0
        for p, delays, pair, trip in cases:
            states = queues(before, delays, gap, cap, pair, windows=windows,
                            spacing=intervals[:39])
            loads = backlog(states, cap)
            if loads[-1] != (0, 0):
                raise ValueError("Cannot price a missed last bus")
            extra = sum(a - b for a, b in loads[:-1]) * gap / 60
            saved += p * (trip.minutes + extra)
        return saved

    return score


def first_gain(score, low, high):
    """First whole second with a strictly positive score in a monotone bracket."""
    if low >= high or score(low) > 0 or score(high) <= 0:
        raise ValueError("Need a nonpositive and a positive endpoint")
    while high - low > 1:
        mid = (low + high) // 2
        if score(mid) > 0:
            high = mid
        else:
            low = mid
    return high


def report(archive):
    _, gaps, bus, buses, timetable = timeout_schedule(archive)
    gap = gaps[0][1]
    check_tail(bus, buses, timetable, gap)
    score = score_windows(gaps, [t for _, _, t in buses[bus]], timeout_case()[1][1])
    # The held bus boards at least as many riders through Farr. As total
    # demand rises, each later queue difference grows or stays constant.
    crossing = first_gain(score, 150, gap)
    print("Arrival cutoff in seconds / passenger-minutes saved")
    for t in (300, 600, crossing - 1, crossing, 900, gap):
        print(t, round(score(t), 5))
    independent = score(300, 900)
    shared = (score(300) + score(900)) / 2
    print("Independent / shared", round(independent, 5), round(shared, 5))
    if independent < 0 < shared:
        print("Break-even share of nights with one common draw",
              f"{-independent / (shared - independent):.3%}")


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as schedule:
        report(schedule)
