"""Forecasts recorded December 29, 2026. Score only against first official releases."""

import csv
import sys
from datetime import date
from hashlib import sha256
from zipfile import ZipFile

from direction import sign
from replay import fit, growth, vintages
from robust import theil_sen


ORIGIN = date(2026, 12, 23)
TARGETS = ("2026-11", "2026-12")
INPUT_HASH = "26a9f247657c18dbce1f17eb4afe73bded2dd7cd4bd8a0bc48da55f886f42266"
# Monthly percent growth. These numbers, including the second step, stay fixed.
LOCKED = {"Least squares": (0.1913411499, 0.1876582095),
          "Theil-Sen": (0.2261101908, 0.2317881917),
          "Repeat October": (0.2030114766, 0.2030114766)}


def current(lines):
    """Read the all-industry, seasonally adjusted chained-dollar series."""
    header = next(csv.reader([next(lines).decode("utf-8-sig")]))
    selected = (line.decode() for line in lines if b'"v65201210"' in line)
    series = {}
    for row in csv.DictReader(selected, fieldnames=header):
        month = row["REF_DATE"]
        if row["VECTOR"] != "v65201210" or month in series:
            raise ValueError("Unexpected or duplicate GDP observation")
        series[month] = int(row["VALUE"])
    return series


def forecasts(series):
    months = sorted(series)[-122:]
    if len(months) != 122 or months[0] != "2016-09" or months[-1] != "2026-10":
        raise ValueError("Need the December 23 vintage ending in October 2026")
    rates = [growth(series, m) for m in months[1:]]
    result = {}
    for name, model in (("Least squares", fit), ("Theil-Sen", theil_sen)):
        line = model(rates)
        first = line.predict(rates[-1])
        result[name] = (first, line.predict(first))
    result["Repeat October"] = (rates[-1], rates[-1])
    return {name: tuple(round(x, 10) for x in pair) for name, pair in result.items()}


def verify(series):
    levels = "".join(f"{m},{series[m]}\n" for m in sorted(series)[-122:])
    if sha256(levels.encode()).hexdigest() != INPUT_HASH or forecasts(series) != LOCKED:
        raise ValueError("Inputs or forecasts differ from the recorded run. Keep the original calls.")


def score(data):
    """Never substitute a later revision if a target release is missing."""
    days = iter(sorted(day for day in data if day > ORIGIN))
    for i, target in enumerate(TARGETS):
        day = next(days, None)
        if day is None:
            return
        if max(data[day]) != target:
            raise ValueError(f"Expected the first release for {target}, check the archive")
        actual = growth(data[day], target)
        losses = {name: (abs(pair[i] - actual), sign(pair[i]) == sign(actual))
                  for name, pair in LOCKED.items()}
        yield target, day, actual, losses


def report(archive):
    data = {}
    if "36100434.csv" in archive.namelist():
        with archive.open("36100434.csv") as f:
            verify(current(f))
    else:
        with archive.open("36100491.csv") as f:
            data = vintages(f)
        if ORIGIN not in data:
            print("December 23 release pending in historical table")
            return
        verify(data[ORIGIN])
    print("Verified 122 levels and 120 training pairs")
    results = {month: (day, actual, losses) for month, day, actual, losses in score(data)}
    for i, month in enumerate(TARGETS):
        print(month, {name: calls[i] for name, calls in LOCKED.items()})
        if month not in results:
            print("No official outcome in this file")
            continue
        day, actual, losses = results[month]
        print(day, "first estimate", actual, "absolute errors in points / correct direction")
        for name, (error, hit) in losses.items():
            print(name, error, hit)


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as z:
        report(z)
