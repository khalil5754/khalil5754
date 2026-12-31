"""Price a finite number of places on the 02:15 when riders head to Farr."""

import sys
from bisect import bisect_right
from collections import defaultdict
from fractions import Fraction
from itertools import accumulate
from zipfile import ZipFile

from recovery import gradual, timeout_trip


def stop_spacings(spacing, n):
    """Seconds per arrival, either common or one value per pickup stop."""
    values = tuple(spacing) if isinstance(spacing, (tuple, list)) else (spacing,) * n
    if len(values) != n or any(s <= 0 for s in values):
        raise ValueError("Need a positive arrival spacing at every pickup stop")
    return values


def arrivals(before, delay, spacing):
    """Paired counts for an evenly spaced stream with a uniform random start."""
    if spacing <= 0 or before < 0 or delay < 0:
        raise ValueError("Check spacing, gap and delay")
    # The same phase determines both counts. Split the phase interval
    # wherever either bus would pick up one more passenger.
    a, r = divmod(before, spacing)
    b, s = divmod(before + delay, spacing)
    cuts = sorted({0, r, s, spacing})
    for left, right in zip(cuts, cuts[1:]):
        yield int(a) + (left < r), int(b) + (left < s), Fraction(right - left, spacing)


def alternating(times, spacing, uneven):
    """Counts before each time for alternating short and long arrival gaps.

    Two streams share a random phase in a cycle of length twice the mean
    gap. At uneven=0 they interleave evenly. At one they coincide.
    """
    if spacing <= 0 or not 0 <= uneven <= 1 or not times or min(times) < 0:
        raise ValueError("Check arrival times, spacing and unevenness")
    cycle = 2 * spacing
    offset = spacing * (1 - uneven)
    parts = [divmod(t, cycle) for t in times]
    # The second stream wraps at -offset. Each count changes only at
    # that wrap or when either stream crosses a pickup or cutoff.
    cuts = {0, cycle, (-offset) % cycle}
    for _, r in parts:
        cuts.update((r, (r - offset) % cycle))
    cuts = sorted(cuts)
    for phase, end in zip(cuts, cuts[1:]):
        second = (phase + offset) % cycle
        yield (*(2 * int(n) + (phase < r) + (second < r) for n, r in parts),
               float((end - phase) / cycle))


def distribution(options):
    """Convolve independent stops, keeping the two departures paired."""
    total = {(0, 0): Fraction(1)}
    for stop in options:
        updated = defaultdict(Fraction)
        for x, y, chance in stop:
            for (a, b), mass in total.items():
                updated[a + x, b + y] += mass * chance
        total = updated
    return total


def capacity_scores(gaps, delays, farr=39, aboard=30, spacing=528):
    """Return expected seconds saved and probability of a strict gain by capacity."""
    if not 2 <= aboard <= farr < len(gaps) == len(delays):
        raise ValueError("Check initial load, destination and route")
    if any(not spacing <= before or not 0 <= d < after or before + d > 2 * spacing
           for (before, after), d in zip(gaps, delays)):
        raise ValueError("Need one or two arrivals per stop and unchanged bus order")
    streams = [list(arrivals(before, d, spacing))
               for (before, _), d in zip(gaps[:-1], delays)]
    # One original rider exits per stop until all are off. At least one
    # boards at every stop before Farr, all going to Farr. Once full, the
    # bus stays full until Farr, so clipping the total is exact.
    counts = distribution(streams[:farr])
    # From Farr onward everyone rides one stop, so capacity never binds.
    # Each additional boarding saves the gap to the next bus at the exit.
    tail = distribution([[(0, (b-a)*gaps[j][1] - b*delays[j], p) for a, b, p in stop]
                         for j, stop in enumerate(streams[farr:], farr + 1)])
    values, masses = zip(*sorted((score, p) for (_, score), p in tail.items()))
    cumulative = list(accumulate(masses, initial=Fraction(0)))
    mean_tail = sum(x*p for x, p in zip(values, masses))
    original_cost = sum(delays[:aboard])

    def score(capacity):
        if capacity < aboard:
            raise ValueError("Initial load exceeds capacity")
        mean = mean_tail - original_cost
        win = Fraction(0)
        for (a, b), mass in counts.items():
            on_time, held = min(a, capacity), min(b, capacity)
            gain = (held - on_time) * gaps[farr][1] - held * delays[farr]
            mean += mass * gain
            # Ties do not count as wins.
            win += mass * (1 - cumulative[bisect_right(values, original_cost - gain)])
        return mean, win

    return score


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as archive:
        hold, gaps, times, stops = timeout_trip(archive)
    print("Recovery stop / capacity / expected passenger-minutes saved / chance of saving time")
    for end in (39, 44):
        score = capacity_scores(gaps, gradual(times, hold, 29, end))
        for cap in (50, 53, 54, 55, 60, 78):
            net, probability = score(cap)
            print(stops[end], cap, round(float(net / 60), 3), f"{float(probability):.2%}")
