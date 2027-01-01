"""What happens when the 02:15 driver gets an old queue count?"""

import sys
from bisect import bisect_left
from math import fsum, sqrt
from statistics import NormalDist
from zipfile import ZipFile

from queue_signal import exposure, fit, sample
from recovery import gradual, timeout_case, timeout_schedule
from spillover import check_tail
from transfer import DEADLINE


def snapshots(before, ages):
    """Use the same arrival time for a group at every reading age, in seconds."""
    if before <= 0 or not ages or ages[0] != 0 or any(a >= b for a, b in zip(ages, ages[1:])):
        raise ValueError("Need increasing ages starting at departure")

    def count(arrivals, fractions, group, random):
        # A stop contributes only after the previous bus passes. Its
        # queue before that belongs to a different departure.
        bins = [0] * (len(ages) + 1)
        for riders, elapsed in zip(arrivals, fractions, strict=True):
            if elapsed:
                for _ in range(riders // group):
                    seconds_waiting = before * (elapsed - random())
                    bins[bisect_left(ages, seconds_waiting)] += group
        for j in range(len(ages) - 1, 0, -1):
            bins[j] += bins[j+1]
        return tuple(bins[1:])

    return count


def compare(rows, column, first, second):
    """Passenger-minutes saved by the second cutoff over the first."""
    differences = []
    changed = misses = 0
    for row in rows:
        old = row.counts[column] <= first
        new = row.counts[column] <= second
        changed += old != new
        misses += row.hold_misses if new else row.go_misses
        differences.append((new - old) * row.gain)
    n = len(differences)
    mean = fsum(differences) / n
    se = sqrt(fsum((x - mean)**2 for x in differences) / (n * (n - 1)))
    return changed, misses, mean, se


def report(archive):
    _, gaps, bus, buses, timetable = timeout_schedule(archive)
    before, gap = gaps[0]
    check_tail(bus, buses, timetable, gap)
    if len(set(gaps)) != 1 or gap < 900:
        raise ValueError("Need constant gaps and arrivals ending by bus two")
    times = [t for _, _, t in buses[bus]]
    fractions = exposure(times[:39], bus, before)
    wait = timeout_case()[1][1]
    delays = [list(map(float, gradual(times, t, 29, 39))) for t in (DEADLINE, wait)]
    ages = (0, 60, 120, 180, 300, 480, 660)
    counter = snapshots(before, ages)
    train = list(sample(gaps, delays, fractions, 1, 50000, 7100, counter=counter))
    cutoffs = [fit(train, j) for j in range(len(ages))]
    always = float("inf")
    z = NormalDist().inv_cdf(1 - 0.025 / (3 * 2 * len(ages)))
    for group in (1, 2):
        test = list(sample(gaps, delays, fractions, group, 100000, 8100 + 10 * group,
                           counter=counter))
        print("Group / test nights / last misses go and hold", group, len(test),
              sum(r.go_misses for r in test), sum(r.hold_misses for r in test))
        print("Seconds / stops / fitted cutoff / policy / changes / misses / gain / bounds")
        for j, age in enumerate(ages):
            visible = sum(t - before < bus - age for t in times[:39])
            for label, old, new in (("fixed", always, cutoffs[0]),
                                    ("fitted", always, cutoffs[j]),
                                    ("fitted minus fixed", cutoffs[0], cutoffs[j])):
                changed, misses, mean, se = compare(test, j, old, new)
                # Skip the normal approximation for sparse disagreements.
                bounds = ()
                if changed >= 30 and se:
                    bounds = round(mean - z * se, 4), round(mean + z * se, 4)
                print(age, visible, cutoffs[j], label, changed, misses, round(mean, 4), *bounds)


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as schedule:
        report(schedule)
