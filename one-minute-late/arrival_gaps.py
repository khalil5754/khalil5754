"""How much does the 45A hold decision depend on the spacing between riders?"""

import sys
from fractions import Fraction
from zipfile import ZipFile

from neighbours import corrections, profiles
from recovery import gradual, timeout_case, timeout_schedule
from spillover import check_tail
from transfer import DEADLINE, outcomes


def scores(gaps, times, wait, spacing, uneven):
    """Share the arrival cutoff from stop zero through each possible endpoint."""
    before, gap = gaps[0]
    if len(set(gaps)) != 1 or gap < 900:
        raise ValueError("Need common gaps and arrivals ending by the second bus")
    miss, catch = outcomes(gaps, times, wait, 52, None, spacing=spacing, uneven=uneven)
    base = 0.4 * miss.minutes + 0.6 * catch.minutes
    boarded = 0.4 * miss.extra + 0.6 * catch.extra
    queues = [0.0] * 39
    for p, seconds, pair in ((0.4, DEADLINE, 0), (0.6, wait, 2)):
        delays = gradual(times, seconds, 29, 39)[:39]
        extra = corrections(before, delays, 52, pair, spacing=spacing[:39],
                            uneven=uneven, prefix_only=True)
        for (_, end), headways in extra.items():
            queues[end] += p * headways * gap / 60
    return boarded, base, queues


def report(archive):
    _, gaps, bus, buses, timetable = timeout_schedule(archive)
    check_tail(bus, buses, timetable, gaps[0][1])
    times = [t for _, _, t in buses[bus]]
    wait = timeout_case()[1][1]
    print("Unevenness / extra aboard / minutes before queues / queue gain at 10",
          "/ first winning length / total wins / minutes saved at 1, 10, 13, 39")
    for label, spacing in profiles():
        if label not in ("Even", "Third 3 +10%", "Third 3 +50%"):
            continue
        print(label)
        for step in range(5):
            uneven = Fraction(step, 4)
            boarded, base, queues = scores(gaps, times, wait, spacing, uneven)
            values = [base + gain for gain in queues]
            wins = [k for k, v in enumerate(values, 1) if v > 0]
            print(uneven, *(round(x, 5) for x in (boarded, base, queues[9])),
                  min(wins, default="-"), len(wins),
                  *(round(values[k-1], 5) for k in (1, 10, 13, 39)), flush=True)


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as schedule:
        report(schedule)
