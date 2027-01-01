"""How much can the driver learn from downstream queues at departure?"""

import sys
from collections import defaultdict
from math import fsum, sqrt
from random import Random
from statistics import NormalDist
from typing import NamedTuple
from zipfile import ZipFile

from random_queues import night
from recovery import gradual, timeout_case, timeout_schedule
from spillover import check_tail
from transfer import DEADLINE


class Trial(NamedTuple):
    counts: tuple
    gain: float
    go_misses: int
    hold_misses: int


def exposure(times, departure, before):
    """Fraction of each stop's gap already elapsed when the bus leaves."""
    if before <= 0 or any(t < departure for t in times):
        raise ValueError("Need downstream times and a positive gap")
    return [max(0, before - (t - departure)) / before for t in times]


def census(arrivals, fractions, group, random):
    """Count now, at scheduled pickups on the same stops, and at all pickups."""
    now = same = total = 0
    for riders, fraction in zip(arrivals, fractions, strict=True):
        total += riders
        if fraction:
            same += riders
            # Given a Poisson count, group arrival times are uniform in
            # the gap. Both people in a pair arrive at the same instant.
            now += group * sum(random() < fraction for _ in range(riders // group))
    return now, same, total


def sample(gaps, delays, fractions, group, draws, seed, *, counter=census):
    random = Random(seed).random
    clock = Random(seed + 1).random
    for _ in range(draws):
        catch = random() < 0.6
        arrivals = []
        (gain, go, hold), = night(random, gaps, delays[catch], 2 * catch, group,
                                  shared=(1,), observe=arrivals.append)
        yield Trial(counter(arrivals, fractions, group, clock), gain, go, hold)


def fit(rows, column):
    """Hold at or below the cutoff. Include both constant policies."""
    by_count = defaultdict(list)
    for row in rows:
        by_count[row.counts[column]].append(row.gain)
    if not by_count:
        raise ValueError("Need training nights")
    best = total = 0
    cutoff = -1
    for count in sorted(by_count):
        total += fsum(by_count[count])
        if total > best:
            best = total
            cutoff = count
    # Holding through the largest training count means always holding,
    # including on test nights with queues outside the training range.
    return float("inf") if cutoff == max(by_count) else cutoff


def evaluate(rows, column, cutoff):
    """Paired gains against always holding on the same test nights."""
    held = wins = misses = 0
    changes = []
    for row in rows:
        wait = row.counts[column] <= cutoff
        held += wait
        wins += wait and row.gain > 0
        misses += row.hold_misses if wait else row.go_misses
        changes.append(0 if wait else -row.gain)
    n = len(changes)
    mean = fsum(changes) / n
    se = sqrt(fsum((x - mean)**2 for x in changes) / (n * (n - 1)))
    return held, wins, misses, mean, se


def report(archive):
    _, gaps, bus, buses, timetable = timeout_schedule(archive)
    check_tail(bus, buses, timetable, gaps[0][1])
    if len(set(gaps)) != 1 or gaps[0][1] < 900:
        raise ValueError("Need constant gaps and arrivals ending by bus two")
    times = [t for _, _, t in buses[bus]]
    fractions = exposure(times[:39], bus, gaps[0][0])
    print("Stops already passed / expected riders visible",
          sum(x > 0 for x in fractions), round(sum(fractions) * gaps[0][0] / 528, 3))
    wait = timeout_case()[1][1]
    delays = [list(map(float, gradual(times, t, 29, 39))) for t in (DEADLINE, wait)]
    train = list(sample(gaps, delays, fractions, 1, 50000, 7100))
    cutoffs = [fit(train, j) for j in range(3)]
    z = NormalDist().inv_cdf(1 - 0.025 / 6)
    for group in (1, 2):
        test = list(sample(gaps, delays, fractions, group, 100000, 7200 + 10 * group))
        base = fsum(r.gain for r in test) / len(test)
        print("Group / nights / always hold / misses go and hold", group, len(test),
              round(base, 4), sum(r.go_misses for r in test), sum(r.hold_misses for r in test))
        print("Count / cutoff / holds / wins / misses / gain over holding / adjusted bounds")
        for j, label in enumerate(("departure", "future same stops", "future all stops")):
            held, wins, misses, gain, se = evaluate(test, j, cutoffs[j])
            print(label, cutoffs[j], held, wins, misses,
                  *(round(x, 4) for x in (gain, gain - z * se, gain + z * se)))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as schedule:
        report(schedule)
