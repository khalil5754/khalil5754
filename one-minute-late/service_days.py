"""Apply Tuesday's two rules to each distinct timetable in the holiday feed."""

import json
import sys
from datetime import date, timedelta
from pathlib import Path
from zipfile import ZipFile

from boarding import compare
from downstream import connections, select
from kipling import timetables


def snapshots():
    root = Path(__file__).parent
    return {"20261222": json.loads((root / "20261222.json").read_text()),
            **json.loads((root / "other_days.json").read_text())}


def verify(archive, samples):
    days = [(date(2026, 12, 20) + timedelta(days=i)).strftime("%Y%m%d")
            for i in range(14)]
    with ZipFile(archive) as z:
        feed = timetables(z, days)
    for day, sample in samples.items():
        if feed[day] != (sample["arrivals"], sample["departures"]):
            raise ValueError(f"Snapshot differs on {day}")
    for day, times in feed.items():
        matches = [d for d in samples if feed[d] == times]
        if len(matches) != 1:
            raise ValueError(f"Expected one matching pattern for {day}, got {matches}")
        print(day, "matches", matches[0])


def evaluate(arrivals, departures):
    """Separate last-bus exposure at a three-minute walk from priced holds."""
    last = departures[-1]
    already_missed = sum(t + 180 > last for t in arrivals)
    lost = sum(t + 180 <= last < t + 240 for t in arrivals)
    cases = list(connections(arrivals, departures))
    rules = [list(select(cases, 15, rate)) for rate in (0, 5)]
    saved = list(compare(arrivals, departures, boarding=3, deadline="finish", error=20))
    return (already_missed, lost, len(rules[0]), len(rules[1]),
            rules[0] == rules[1], *saved)


if __name__ == "__main__":
    samples = snapshots()
    if len(sys.argv) > 1:
        verify(sys.argv[1], samples)
    print("Date / trains / buses / already missed / last lost / holds (two rules)"
          " / same decisions / minutes saved (two rules)")
    for day, times in samples.items():
        *counts, first, second = evaluate(**times)
        print(day, len(times["arrivals"]), len(times["departures"]),
              *counts, round(first, 2), round(second, 2))
