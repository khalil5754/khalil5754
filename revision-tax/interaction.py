"""Does April to May change what June to July does to accuracy and stability?"""

import sys
from math import fsum
from statistics import mean
from zipfile import ZipFile

from direction import block_interval
from leverage import vintage_inputs
from replay import replay, vintages
from restore import ANCHOR, subset_forecasts
from training import training_sets


SPRING = ("2020-04", "2020-05")
SUMMER = ("2020-06", "2020-07")


def design(history, reverse=False):
    """Reserve a separate older pair for each switch in the two-by-two design."""
    samples = training_sets(history)
    if len(samples["Drop"]) != 107:
        raise ValueError("Need all 13 pairs touching 2020")
    # As in restore.py, March -> April replaces the oldest row. Set the
    # next two aside so adding June -> July displaces the same row with
    # or without April -> May, for every subset of the other ten pairs.
    a, b, *core = samples["Replace"][1:]
    if reverse:
        a, b = b, a
    core.append(ANCHOR)
    others = [p for p in samples["Original"] if p not in core and p not in (SPRING, SUMMER)]
    cells = {(spring, summer): core + [SPRING if spring else a, SUMMER if summer else b]
             for spring in (False, True) for summer in (False, True)}
    return cells, others


def changes(cells):
    """Within each background subset, add June -> July, then difference the effects."""
    absent, present = [[b - a for a, b in zip(cells[s, False], cells[s, True], strict=True)]
                       for s in (False, True)]
    return absent, present, [b - a for a, b in zip(absent, present, strict=True)]


def compare(data, rows, reverse=False, *, predict=subset_forecasts):
    for target, actual, history, old, revised in vintage_inputs(data, rows):
        cells, others = design(history, reverse)
        movement, error = {}, {}
        for key, base in cells.items():
            before, after = [predict(r, r[history[-1]], base, others)
                             for r in (old, revised)]
            movement[key] = [abs(b - a) for a, b in zip(before, after, strict=True)]
            # Only the forecast made before the release can earn an accuracy score.
            error[key] = [abs(a - actual) for a in before]
        yield target, changes(movement), changes(error)


def summarize(series):
    """Count signs across backgrounds. Resample dates, keeping all backgrounds together."""
    monthly = [fsum(row) / len(row) for row in series]
    averages = [fsum(col) / len(series) for col in zip(*series, strict=True)]
    return monthly, sum(v < 0 for v in averages), min(averages), max(averages)


def report(results):
    print(len(results), "targets", results[0][0], "through", results[-1][0])
    print("Metric / April -> May / mean change / adjusted interval / negative subsets"
          " / subsets / min / max")
    for j, metric in enumerate(("movement", "error"), 1):
        for k, label in enumerate(("absent", "present", "present minus absent")):
            series = [row[j][k] for row in results]
            monthly, negative, low, high = summarize(series)
            # Two metrics, three contrasts and two assignments of the older rows.
            bounds = block_interval(monthly, 6, draws=50000, scale=1, comparisons=12)
            print(metric, label, round(mean(monthly), 5), *(round(x, 5) for x in bounds),
                  negative, len(series[0]), round(low, 5), round(high, 5))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as z, z.open("36100491.csv") as f:
        data = vintages(f)
    for reverse in (False, True):
        print("Older pairs reversed:", reverse)
        report(list(compare(data, replay(data), reverse)))
