"""Compare GDP forecasting rules, changing only the vintage of their inputs."""

import csv
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from itertools import pairwise
from statistics import mean, median
from zipfile import ZipFile

from direction import report_direction
from ranking import report_paths, report_ranking, report_sources


ALL = "All industries [T001]"


def industry_vintages(lines, labels=(ALL,)):
    """Read the requested top-level GDP aggregates in one pass."""
    data = {label: defaultdict(dict) for label in labels}
    industry = "North American Industry Classification System (NAICS)"
    # Filter before CSV parsing. The complete table expands to almost 10 GB.
    header = next(lines).decode("utf-8-sig")
    rows = (line.decode() for line in lines if b'[T00' in line)
    for r in csv.DictReader(rows, fieldnames=next(csv.reader([header]))):
        label = r[industry]
        if (label not in data or not r["VALUE"] or r["GEO"] != "Canada"
                or r["Prices"] != "Chained (2017) dollars"
                or r["Seasonal adjustment"] != "Seasonally adjusted at annual rates"):
            continue
        day = datetime.strptime(r["Release"], "%B %d, %Y").date()
        month = r["REF_DATE"]
        if month in data[label][day]:
            raise ValueError(f"Duplicate {label} {month} for {day}")
        data[label][day][month] = int(r["VALUE"])
    return data


def vintages(lines):
    return industry_vintages(lines)[ALL]


def growth(series, month):
    year, m = map(int, month.split("-"))
    previous = f"{year}-{m-1:02}" if m > 1 else f"{year-1}-12"
    return 100 * (series[month] / series[previous] - 1)


@dataclass(frozen=True)
class Line:
    mx: float
    my: float
    slope: float

    def predict(self, last):
        return self.my + self.slope * (last - self.mx)


def fit(values):
    return fit_pairs(pairwise(values))


def fit_pairs(pairs):
    x, y = zip(*pairs)
    mx, my = mean(x), mean(y)
    slope = sum((a-mx)*(b-my) for a, b in zip(x, y)) / sum((a-mx)**2 for a in x)
    return Line(mx, my, slope)


def forecasts(series, months):
    """AR(1), persistence and median, all using the same historical cutoff."""
    values = [growth(series, m) for m in months]
    return fit(values).predict(values[-1]), values[-1], median(values)


def first_revision_inputs(data, rows, pairs=60):
    """Read one more growth rate than lag pairs, stopping before the target."""
    if not isinstance(pairs, int) or pairs < 2:
        raise ValueError("Need at least two lag pairs")
    following = dict(pairwise(sorted(data)))
    for issued, target, actual, *_ in rows:
        history = sorted(data[issued])
        if len(history) < pairs + 2:
            raise ValueError(f"Not enough history for {pairs} pairs at {issued}")
        months = history[-(pairs + 1):]
        old = [growth(data[issued], m) for m in months]
        new = [growth(data[following[issued]], m) for m in months]
        yield target, actual, old, new


def first_revision_sources(data, rows):
    """Cross the fitted line and its last input at the first revision only."""
    for target, actual, old, new in first_revision_inputs(data, rows):
        before, after = fit(old), fit(new)

        def gap(line, last):
            return abs(line.predict(last) - actual) - abs(last - actual)

        start, end = gap(before, old[-1]), gap(after, new[-1])
        last_only, fit_only = gap(before, new[-1]), gap(after, old[-1])
        # Average the two update orders so the interaction is split equally.
        last_change = ((last_only - start) + (end - fit_only)) / 2
        fit_change = ((fit_only - start) + (end - last_only)) / 2
        yield target, start, end, last_change, fit_change


def replay(data):
    latest = data[max(data)]
    for issued, released in pairwise(sorted(data)):
        seen, truth = data[issued], data[released]
        target = max(truth)
        if target <= max(seen):
            continue
        months = sorted(seen)[-61:]
        if len(months) != 61 or sorted(truth)[-2] != max(seen):
            raise ValueError(f"Check reference months at {issued}")
        original = forecasts(seen, months)
        revised = forecasts(latest, months)
        paired = [v for pair in zip(original, revised) for v in pair]
        yield (issued, target, growth(truth, target), *paired)


def revision_paths(data, rows, horizon=12):
    """AR minus repeat absolute error by release count, keeping the target fixed."""
    if horizon < 1:
        raise ValueError("Need at least one later release")
    dates = sorted(data)
    positions = {day: i for i, day in enumerate(dates)}
    for issued, target, actual, *_ in rows:
        start = positions[issued]
        months = sorted(data[issued])[-61:]
        # Even when the later file contains the target, stop at the original month.
        path = []
        for day in dates[start:start + horizon + 1]:
            ar, repeat, _ = forecasts(data[day], months)
            path.append(abs(ar - actual) - abs(repeat - actual))
        yield target, path


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as z, z.open("36100491.csv") as f:
        data = vintages(f)
    rows = list(replay(data))
    print("Releases", len(data), min(data), max(data))
    print("Forecasts", len(rows), rows[0][1], rows[-1][1])
    for name, index in [("As released", 3), ("Revised inputs", 4)]:
        print(name, "MAE in percentage points", mean(abs(r[index]-r[2]) for r in rows))
    print("Opposite signs in the latest available growth rate",
          sum(r[5]*r[6] < 0 for r in rows))
    def saved(r):
        return abs(r[3]-r[2]) - abs(r[4]-r[2])

    best = max(rows, key=saved)
    print("Error saved per forecast", mean(map(saved, rows)))
    print("Excluding largest saving", mean(saved(r) for r in rows if r != best))
    for r in (best, min(rows, key=saved)):
        print(r[0], r[1], "actual / AR pair / last pair / median pair", *r[2:])
    report_direction(rows)
    report_ranking(rows)
    report_paths(list(revision_paths(data, rows)))
    report_sources(list(first_revision_sources(data, rows)))
