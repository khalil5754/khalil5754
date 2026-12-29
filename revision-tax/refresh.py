"""What did one more GDP release buy a two-step forecast?"""

import sys
from datetime import date
from statistics import mean
from typing import NamedTuple
from zipfile import ZipFile

from direction import block_interval, sign
from replay import fit, growth, vintages
from robust import theil_sen


MODELS = {"Least squares": fit, "Theil-Sen": theil_sen, "Repeat last": None}


class Calls(NamedTuple):
    frozen: float
    revisions_only: float
    refreshed: float

    def gains(self, actual):
        a, b, c = (abs(x - actual) for x in self)
        return a - b, b - c, a - c


def serial(month):
    d = date.fromisoformat(month + "-01")
    return 12 * d.year + d.month


def predict(model, rates, steps):
    value = rates[-1]
    if model is not None:
        line = model(rates)
        for _ in range(steps):
            value = line.predict(value)
    return value


def windows(data, pairs=120):
    """Keep the original growth history separate from both later releases."""
    if not isinstance(pairs, int) or pairs < 2:
        raise ValueError("Need at least two lag pairs")
    days = sorted(data)
    for first, second, third in zip(days, days[1:], days[2:]):
        origin, update, truth = data[first], data[second], data[third]
        history = sorted(origin)[-pairs-2:]
        middle, target = max(update), max(truth)
        months = [serial(m) for m in history + [middle, target]]
        if len(history) != pairs + 2 or any(b != a + 1 for a, b in zip(months, months[1:])):
            raise ValueError(f"Expected consecutive GDP months from {first} through {third}")
        # The intermediate release can revise the entire original window.
        # Add its newest observation only in the third call, dropping the
        # oldest lag pair to keep the training length unchanged.
        old = [growth(origin, m) for m in history[1:]]
        revised = [growth(update, m) for m in history[1:]]
        rolled = revised[1:] + [growth(update, middle)]
        calls = {name: Calls(predict(model, old, 2), predict(model, revised, 2),
                             predict(model, rolled, 1))
                 for name, model in MODELS.items()}
        yield target, growth(truth, target), old, calls


def compare(data, pairs=120):
    """Use consecutive releases, keeping the outcome vintage fixed across calls."""
    for target, actual, _, calls in windows(data, pairs):
        yield target, actual, calls


def report(rows):
    print("First releases", len(rows), rows[0][0], "through", rows[-1][0])
    for name in MODELS:
        gains = [(month, calls[name].gains(y)) for month, y, calls in rows]
        results = [sign(g[-1]) for _, g in gains]
        print(name, "updates better / tied / worse", *(results.count(s) for s in (1, 0, -1)))
        for label, column in zip(("Revisions", "Rolling forward", "Total"),
                                 zip(*(g for _, g in gains))):
            lo, hi = block_interval(column, 6, draws=50000, scale=1, comparisons=3 * len(MODELS))
            print(label, "mean absolute error saved and adjusted interval",
                  *(round(x, 5) for x in (mean(column), lo, hi)))
        largest, change = max(gains, key=lambda row: abs(row[1][-1]))
        print("Largest absolute change", largest, round(change[-1], 5))
        print("Mean without that month", round(mean(g[-1] for m, g in gains if m != largest), 5))
        print("Mean without 2020 targets", round(mean(g[-1] for m, g in gains
                                                      if not m.startswith("2020-")), 5))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as z, z.open("36100491.csv") as f:
        report(list(compare(vintages(f))))
