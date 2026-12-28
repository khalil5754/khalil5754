"""Does the 02:15 hold still help if the pair misses and the bus catches up?"""

import sys
from fractions import Fraction
from itertools import accumulate
from zipfile import ZipFile

from dispatch import decisions
from downstream import extra_wait
from kipling import rows
from service_days import snapshots
from stop_gaps import intervals, schedules
from walk_bounds import policies


def savings(gaps, arrivals, exits, delays):
    """Passenger-seconds saved on a timeout, one contribution per stop."""
    for (before, after), rate, riders, delay in zip(gaps, arrivals, exits, delays, strict=True):
        if riders < 0:
            raise ValueError("Negative exit count")
        # Riders already aboard pay only the delay left when they alight.
        # Later riders enter the calculation through waiting time alone.
        yield -riders * delay - extra_wait(before, after, delay, Fraction(rate))


def prefix_totals(gaps, arrivals, exits, hold):
    """Total if the delay lasts k stops and then vanishes, including k=0."""
    # Every nonincreasing profile from hold to zero is a mixture of these
    # steps, weighted by successive delay drops divided by hold. The score
    # is concave in the delays, so no mixture scores below the worst step.
    full = savings(gaps, arrivals, exits, [hold] * len(gaps))
    return list(accumulate(full, initial=0))


def gradual(times, hold, start, end):
    """Recover uniformly in scheduled travel time between two stop indexes."""
    if not 0 <= start < end < len(times) or times[end] - times[start] <= hold:
        raise ValueError("Need enough scheduled travel time to recover the hold")
    span = times[end] - times[start]
    return [hold * Fraction(min(span, max(0, times[end] - t)), span) for t in times]


def report(archive):
    day, bus = "20261231", 26 * 3600 + 15 * 60
    case, = [row for row in decisions() if row[0] == (day, bus)]
    _, rules = next(policies([case]))
    hold = rules["Range only"][0]
    if not 0 < hold < case[1][1] + 20:
        raise ValueError("Expected a timeout with a 3:20 walk")
    _, buses, timetable = next(schedules(archive, {day: snapshots()[day]}))
    calls = buses[bus]
    gaps = list(intervals(calls, timetable))
    if len(gaps) != 45 or len({stop for _, stop, _ in calls}) != 45:
        raise ValueError("Expected 45 distinct pickup stops")
    names = {r["stop_id"]: r["stop_name"] for r in rows(archive, "stops")}
    times = [t for _, _, t in calls]
    arrivals = [Fraction(5, 45)] * 45
    early = [1] * 30 + [0] * 15
    print("Timeout seconds", hold, "with five arrivals/min and 30 aboard")
    print("Exits / no recovery / worst minutes / stops still delayed")
    for label, exits in (("Even", [Fraction(30, 45)] * 45), ("Early", early)):
        totals = prefix_totals(gaps, arrivals, exits, hold)
        print(label, float(totals[-1] / 60), float(min(totals) / 60), totals.index(min(totals)))
    print("Early exits, recovery starts after", names[calls[29][1]])
    for end in (39, 44):
        delays = gradual(times, hold, 29, end)
        net = sum(savings(gaps, arrivals, early, delays))
        print("Back on time at", names[calls[end][1]], float(net / 60), "minutes")


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as z:
        report(z)
