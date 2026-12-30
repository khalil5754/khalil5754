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


def destination_scores(gaps, arrivals, exits, delays):
    """Net seconds for original riders and savings by possible downstream trip."""
    if not gaps or not len(gaps) == len(arrivals) == len(exits) == len(delays) or arrivals[-1]:
        raise ValueError("Match stops and leave the terminal without boardings")
    if min(arrivals) < 0 or min(exits) < 0:
        raise ValueError("Negative passenger count")
    if any(not 0 <= d < after for d, (_, after) in zip(delays, gaps)):
        raise ValueError("Delay must preserve bus order")
    original = -sum(n * d for n, d in zip(exits, delays))
    trips = []
    for i, rate in enumerate(arrivals[:-1]):
        # Everyone waiting before the scheduled pickup still boards this
        # bus. Arrivals during the delay would have taken the next bus.
        waiting = Fraction(rate) * gaps[i][0] / 60
        extra = Fraction(rate) * delays[i] / 60
        trips.append([extra * (gaps[j][1] - delays[j]) - waiting * delays[j]
                      for j in range(i + 1, len(gaps))])
    return original, trips


def bounds(original, trips):
    """Each origin can put all demand on any single later destination."""
    return tuple(original + sum(map(f, trips)) for f in (min, max))


def paired_change(fast, slow):
    """Hold destinations fixed when comparing the two recovery times."""
    change = [[s - f for f, s in zip(a, b, strict=True)]
              for a, b in zip(fast[1], slow[1], strict=True)]
    return slow[0] - fast[0], change


def check_neighbours(buses, bus, gaps):
    """The next departure at pickup must serve the same destination."""
    for side, sign in ((0, -1), (1, 1)):
        neighbour = buses[bus + sign * gaps[0][side]]
        for (_, stop, t), (_, other, u), gap in zip(buses[bus], neighbour, gaps, strict=True):
            if stop != other or u - t != sign * gap[side]:
                raise ValueError("Expected the same neighbouring trips at every stop")


def timeout_case():
    day, bus = "20261231", 26 * 3600 + 15 * 60
    case, = [row for row in decisions() if row[0] == (day, bus)]
    return case


def timeout_schedule(archive):
    case = timeout_case()
    (day, bus), _, _ = case
    _, rules = next(policies([case]))
    hold = rules["Range only"][0]
    if not 0 < hold < case[1][1] + 20:
        raise ValueError("Expected a timeout with a 3:20 walk")
    _, buses, timetable = next(schedules(archive, {day: snapshots()[day]}))
    calls = buses[bus]
    gaps = list(intervals(calls, timetable))
    if len(gaps) != 45 or len({stop for _, stop, _ in calls}) != 45:
        raise ValueError("Expected 45 distinct pickup stops")
    check_neighbours(buses, bus, gaps)
    return hold, gaps, bus, buses, timetable


def timeout_trip(archive):
    hold, gaps, bus, buses, _ = timeout_schedule(archive)
    calls = buses[bus]
    names = {r["stop_id"]: r["stop_name"] for r in rows(archive, "stops")}
    times = [t for _, _, t in calls]
    return hold, gaps, times, [names[stop] for _, stop, _ in calls]


def report(archive):
    hold, gaps, times, stops = timeout_trip(archive)
    # Steeles is the last call even though the feed permits pickup there.
    arrivals = [Fraction(5, 44)] * 44 + [0]
    early = [1] * 30 + [0] * 15
    print("Timeout seconds", hold, "with five arrivals/min and 30 aboard")
    print("Exits / no recovery / worst minutes / stops still delayed")
    for label, exits in (("Even", [Fraction(30, 45)] * 45), ("Early", early)):
        totals = prefix_totals(gaps, arrivals, exits, hold)
        print(label, float(totals[-1] / 60), float(min(totals) / 60), totals.index(min(totals)))
    print("Early exits, recovery starts after", stops[29])
    print("Arrivals per origin / back on time at / wait only / destination min and max (minutes)")
    for rate in (Fraction(5, 44), Fraction(5, 45)):
        rates = [rate] * 44 + [0]
        profiles = []
        for end in (39, 44):
            delays = gradual(times, hold, 29, end)
            net = sum(savings(gaps, rates, early, delays))
            scores = destination_scores(gaps, rates, early, delays)
            profiles.append(scores)
            print(rate, stops[end],
                  *(round(float(x / 60), 3) for x in (net, *bounds(*scores))))
        original, changes = paired_change(*profiles)
        one_stop = original + sum(row[0] for row in changes)
        # Before Farr (index 39), switch a common share from one stop to
        # Farr. Everyone boarding at or beyond Farr still rides one stop.
        farr = original + sum(row[38-i] if i < 39 else row[0] for i, row in enumerate(changes))
        print("Steeles minus Farr savings: bounds / one stop / Farr-bound",
              *(round(float(x / 60), 3) for x in (*bounds(original, changes), one_stop, farr)))
        if one_stop * farr < 0:
            print("Break-even share", f"{float(one_stop / (one_stop - farr)):.2%}")


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as z:
        report(z)
