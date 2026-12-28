"""Which training pairs offset the sensitivity of the March to April fit?"""

import sys
from math import comb, fsum
from statistics import mean
from zipfile import ZipFile

from direction import block_interval
from leverage import vintage_inputs
from replay import replay, vintages
from training import training_sets


ANCHOR = ("2020-03", "2020-04")


def subset_forecasts(rates, last, base, additions):
    """Predict from every subset, replacing the oldest backfill first."""
    def moments(pair):
        x, y = (rates[m] for m in pair)
        return x, y, x*x, x*y

    # One set of least-squares sums per subset. Removing the highest set
    # bit gives a previously computed fit with one extra backfill row.
    n = len(base)
    totals = [tuple(map(fsum, zip(*map(moments, base))))]
    incoming = list(map(moments, additions))
    outgoing = list(map(moments, base[:len(additions)]))
    forecasts = []
    for mask in range(1 << len(additions)):
        if mask:
            i = mask.bit_length() - 1
            parent = totals[mask ^ (1 << i)]
            removed = outgoing[mask.bit_count() - 1]
            totals.append(tuple(a + b - c for a, b, c in zip(parent, incoming[i], removed)))
        x, y, xx, xy = totals[mask]
        slope = (xy - x*y/n) / (xx - x*x/n)
        forecasts.append(y/n + slope * (last - x/n))
    return forecasts


def shapley(values):
    """Mean marginal change across all orders, indexed by subset bit."""
    n = len(values).bit_length() - 1
    if n < 1 or len(values) != 1 << n:
        raise ValueError("Need one value for every subset, including the empty set")
    # Each position is equally likely. Given k predecessors, each subset
    # of k of the other n-1 pairs is equally likely.
    weights = [1 / (n * comb(n - 1, k)) for k in range(n)]
    for i in range(n):
        bit = 1 << i
        yield fsum((values[mask | bit] - value) * weights[mask.bit_count()]
                   for mask, value in enumerate(values) if not mask & bit)


def movements(data, rows):
    for target, _, history, old, revised in vintage_inputs(data, rows):
        samples = training_sets(history)
        if len(samples["Drop"]) != 107:
            raise ValueError("Need all 13 pairs touching 2020")
        base = samples["Replace"][1:] + [ANCHOR]
        additions = [p for p in samples["Original"] if p not in base]
        before, after = [subset_forecasts(r, r[history[-1]], base, additions)
                         for r in (old, revised)]
        movement = [abs(b - a) for a, b in zip(before, after, strict=True)]
        yield target, additions, movement


def contrasts(results):
    """Compare each pair on identical subsets, averaging over targets first."""
    pairs = results[0][1]
    if any(names != pairs or len(values) != 1 << len(pairs) for _, names, values in results):
        raise ValueError("Subset labels must match across targets")
    averages = [mean(col) for col in zip(*(r[2] for r in results))]
    effects = [list(shapley(values)) for _, _, values in results]
    for i, pair in enumerate(pairs):
        bit = 1 << i
        changes = [averages[m | bit] - value for m, value in enumerate(averages)
                   if not m & bit]
        yield pair, [row[i] for row in effects], changes


def report(results):
    print(len(results), "targets", results[0][0], "through", results[-1][0])
    print("Mean absolute movement with March -> April alone and with all pairs")
    print(*(round(mean(r[2][i] for r in results), 5) for i in (0, -1)))
    print("Pair / Shapley contribution in points / adjusted interval / subsets with"
          " less movement / total subsets / smallest and largest change")
    for pair, effects, changes in contrasts(results):
        bounds = block_interval(effects, 6, draws=50000, scale=1, comparisons=len(results[0][1]))
        print(" -> ".join(pair), round(mean(effects), 5), *(round(x, 5) for x in bounds),
              sum(d < 0 for d in changes), len(changes),
              round(min(changes), 5), round(max(changes), 5))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as z, z.open("36100491.csv") as f:
        data = vintages(f)
    report(list(movements(data, replay(data))))
