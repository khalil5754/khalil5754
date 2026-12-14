"""Score two guesses made just after each rate announcement."""

import csv
from datetime import date
from itertools import pairwise
from pathlib import Path


def read_rates(path):
    with path.open(newline="") as source:
        rows = [(date.fromisoformat(r["date"]), int(r["target_bp"]))
                for r in csv.DictReader(source)]
    if any(a[0] >= b[0] for a, b in pairwise(rows)):
        raise ValueError("Announcement dates must increase strictly")
    return rows


def moves(rates):
    for (_, previous), (day, current) in pairwise(rates):
        yield day, "cut" if current < previous else "hike" if current > previous else "hold"


def replay(rates):
    for (issued, guess), (meeting, actual) in pairwise(moves(rates)):
        yield issued, meeting, guess, actual


if __name__ == "__main__":
    rates = read_rates(Path(__file__).with_name("decisions.csv"))
    calls = list(replay(rates))
    print("Issued      Meeting     Repeat  Actual")
    for issued, meeting, guess, actual in calls:
        print(f"{issued}  {meeting}  {guess:6}  {actual}")
    print("Repeat:", sum(g == a for _, _, g, a in calls), "/", len(calls))
    print("Hold:  ", sum(a == "hold" for _, _, _, a in calls), "/", len(calls))
