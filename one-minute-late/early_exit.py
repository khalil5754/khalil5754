"""Move the first arrival at one stop to an earlier destination than Farr."""

import sys
from collections import defaultdict
from math import fsum
from zipfile import ZipFile

from capacity import arrivals
from queues import counts
from recovery import gradual, timeout_trip


def departures(streams, limits, delays, gap):
    """Expected passenger-seconds saved against everyone taking the next bus."""
    # Before pickup j, n through riders remain. If one gets off here,
    # the place gets reused iff the original bus would turn someone away
    # at j or later. Merely filling the last place isn't enough.
    refill = [None] * len(limits) + [[0.0] * (limits[-1] + 1)]
    for j in reversed(range(len(limits))):
        refill[j] = [fsum(p * (1 if n + x > limits[j] else refill[j+1][n+x])
                          for x, p in streams[j]) for n in range(limits[j] + 1)]

    def board(loads, stop, track_first=False):
        after = defaultdict(float)
        for n, mass in loads.items():
            for x, p in streams[stop]:
                if track_first and (not x or n == limits[stop]):
                    continue
                after[min(n + x, limits[stop])] += mass * p
        return after

    loads = {0: 1.0}
    changes = {}
    for i in range(len(limits)):
        # Keep only paths where this stop's first arrival got on. On
        # all other paths their destination makes no difference here.
        tagged = board(loads, i, track_first=True)
        loads = board(loads, i)
        for j in range(i + 1, len(limits)):
            changes[i, j] = fsum(p * (gap * refill[j][n] - float(delays[j]))
                                  for n, p in tagged.items())
            tagged = board(tagged, j)
    return gap * fsum(n * p for n, p in loads.items()), changes


def sweep(gaps, delays, random=False, *, capacity=53, aboard=30, farr=39, spacing=528):
    """Baseline and new mean savings in seconds for each single trip change."""
    if not 0 < aboard <= farr < len(gaps) == len(delays) or capacity < aboard or spacing <= 0:
        raise ValueError("Check load, spacing and route")
    gap = gaps[farr][1]
    if any(delays[farr:]) or any(before < 0 or after != gap or not 0 <= d < after
                                 for (before, after), d in zip(gaps, delays)):
        raise ValueError("Need a constant next-bus gap, unchanged order and recovery by Farr")

    limits = [capacity - max(0, aboard - i - 1) for i in range(farr)]

    def run(profile):
        streams = []
        for i, limit in enumerate(limits):
            before, delay = gaps[i][0], profile[i]
            if random:
                # Preserve the distinction between exactly full and overflow.
                stream = list(counts(before + delay, spacing, 1, limit + 1))
            else:
                stream = [(y, float(p)) for _, y, p in arrivals(before, delay, spacing)]
            streams.append(stream)
        return departures(streams, limits, profile, gap)

    # Only means are compared, so separate marginal distributions suffice.
    on_time, a = run([0] * farr)
    held, b = run(delays)
    baseline = held - on_time - float(sum(delays[:aboard]))
    return baseline, {key: baseline + b[key] - a[key] for key in a}


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as archive:
        hold, gaps, times, stops = timeout_trip(archive)
    delays = gradual(times, hold, 29, 39)
    for random in (False, True):
        base, scores = sweep(gaps, delays, random)
        print("Random singles" if random else "Regular", "baseline minutes", base / 60)
        print("Positive means", sum(x > 0 for x in scores.values()), "of", len(scores))
        for pick in (min, max):
            i, j = pick(scores, key=scores.get)
            print(pick.__name__, stops[i], "to", stops[j], scores[i, j] / 60)
        for j in (29, 38):
            print(stops[0], "to", stops[j], scores[0, j] / 60)
