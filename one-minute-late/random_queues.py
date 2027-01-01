"""Random arrivals before Farr, with waiting measured through the last 45A."""

import sys
from math import exp, sqrt
from random import Random
from statistics import NormalDist
from zipfile import ZipFile

from dwell import ALIGHT, BOARD
from recovery import gradual, timeout_case, timeout_schedule
from spillover import check_tail
from transfer import DEADLINE


def tail_bound(mu, k):
    """Upper bound on P(Poisson(mu) >= k) by a geometric series."""
    if not 0 <= mu < k:
        raise ValueError("Need a threshold above the mean")
    term = exp(-mu)
    for j in range(1, k + 1):
        term *= mu / j
    return term / (1 - mu / (k + 1))


def miss_bound(before, group, *, stops=39, aboard=30, capacity=52, end=900, spacing=528):
    """Chance anyone misses the last bus, under either policy.

    Use the longest cutoff everywhere. If the first bus fills at or after
    the final original exit, total demand must exceed four busloads.
    Otherwise split on the last full stop n (zero if never full). After n
    everyone waiting at scheduled pickup boards, so only count new arrivals
    there. Sum unconditional tail bounds over these possible bottlenecks.
    """
    if not 0 < aboard <= stops or capacity < aboard + 2 or group < 1:
        raise ValueError("Check load and group size")
    bound = 0
    for n in (*range(aboard), stops):
        loaded = capacity - max(0, aboard - n) if n else 0
        mu = (n * before + stops * end) / (spacing * group)
        # Include both transfers in demand even when they catch the first bus.
        bound += tail_bound(mu, (3 * capacity + loaded - 2) // group + 1)
    return min(1, bound)


def poisson(random, mu):
    """Small independent Poisson increments, with no count cutoff."""
    if not 0 <= mu <= 10:
        raise ValueError("Expected a small nonnegative mean")
    threshold = exp(-mu)
    p = random()
    n = 0
    while p > threshold:
        n += 1
        p *= random()
    return n


def finish(a, b, demand, gap, capacity):
    """Extra seconds saved after bus two, then last misses under go and hold."""
    extra = 0
    for j in (1, 2, 3):
        go = max(0, demand - a - j * capacity)
        hold = max(0, demand - b - j * capacity)
        if j < 3:
            extra += (go - hold) * gap
    return extra, go, hold


def night(random, gaps, delays, pair, group, *, aboard=30, capacity=52, farr=39,
          shared=(1, 10, 39), board=float(BOARD), alight=float(ALIGHT), observe=None):
    """Use one arrival history for both departures and all cutoff patterns."""
    before, gap = gaps[0]
    rate = 1 / (528 * group)
    a, b = 0, pair
    saved = 0
    demand = 2
    later = []
    for i in range(farr):
        lag = delays[i] + board * (b - a)
        if not 0 <= lag < 300:
            raise ValueError("Pickups must precede the first cutoff")
        if i < aboard:
            saved -= lag
        limit = capacity - max(0, aboard - i - 1)
        common = group * poisson(random, before * rate)
        if observe is not None:
            observe(common)
        during = group * poisson(random, lag * rate)
        a = min(limit, a + common)
        b = min(limit, b + common + during)
        demand += common + during + group * poisson(random, (300 - lag) * rate)
        later.append((random() < 0.5, group * poisson(random, 600 * rate)))

    # Everyone newly aboard exits at Farr. After Farr keep the original
    # regularly spaced arrivals and one-stop trips, including exit delays.
    extra = b - a
    lag = board * extra
    saved += extra * gap - b * lag
    for _ in gaps[farr:-1]:
        if not 0 <= lag < gap:
            raise ValueError("Boarding delay changes bus order")
        phase = random() * 528
        x = min(capacity, int((before + phase) // 528))
        y = min(capacity, int((before + lag + phase) // 528))
        exited = extra
        extra += y - x
        lag = board * extra + alight * exited
        saved += (y - x) * gap - y * lag

    values = []
    for k in shared:
        total = demand + sum(count for i, (coin, count) in enumerate(later)
                             if (later[0][0] if i < k else coin))
        correction, go, hold = finish(a, b, total, gap, capacity)
        values.append(((saved + correction) / 60, go, hold))
    return values


def report(archive, draws=100000):
    _, gaps, bus, buses, timetable = timeout_schedule(archive)
    check_tail(bus, buses, timetable, gaps[0][1])
    if len(set(gaps)) != 1 or gaps[0][1] < 900:
        raise ValueError("Need constant gaps and arrivals ending by bus two")
    times = [t for _, _, t in buses[bus]]
    wait = timeout_case()[1][1]
    delays = [list(map(float, gradual(times, t, 29, 39))) for t in (DEADLINE, wait)]
    z = NormalDist().inv_cdf(1 - 0.025 / 10)
    for group in (1, 2):
        random = Random(4510 + group).random
        totals = [0.0] * 5
        squares = [0.0] * 5
        misses = [[0, 0] for _ in range(3)]
        wins = [0] * 3
        for _ in range(draws):
            catch = random() < 0.6
            rows = night(random, gaps, delays[catch], 2 * catch, group)
            values = []
            for i, (v, go, hold) in enumerate(rows):
                values.append(v)
                wins[i] += v > 0
                misses[i][0] += go
                misses[i][1] += hold
            values.extend((values[1] - values[0], values[2] - values[0]))
            for i, v in enumerate(values):
                totals[i] += v
                squares[i] += v * v
        print(group, draws, "nights with gains", wins, "last misses go / hold", misses,
              "per-night probability bound", miss_bound(gaps[0][0], group))
        for label, total, square in zip(("1", "10", "39", "10-1", "39-1"), totals, squares):
            mean = total / draws
            radius = z * sqrt((square / draws - mean * mean) / (draws - 1))
            print(label, *(round(x, 4) for x in (mean, mean - radius, mean + radius)))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as schedule:
        report(schedule)
