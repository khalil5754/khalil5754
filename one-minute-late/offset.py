"""Compare moving every 45A departure with keeping the current timetable."""

import json
from bisect import bisect_left
from collections import Counter
from pathlib import Path


def compare(arrivals, departures, shift, walk=180, delay=0):
    """Count one potential transfer per train. Keep service loss separate."""
    if not departures or walk < 0 or delay < 0:
        raise ValueError("Need a bus schedule and nonnegative travel times")
    moved = [t + shift for t in departures]
    counts = Counter()
    saved = 0
    for train in arrivals:
        ready = train + walk + delay
        i = bisect_left(departures, ready)
        j = bisect_left(moved, ready)
        if i == len(departures) or j == len(moved):
            if i == j:
                counts["neither"] += 1
            else:
                counts["lost" if i < j else "gained"] += 1
            continue
        seconds = departures[i] - moved[j]
        saved += seconds
        if seconds == 0:
            counts["same"] += 1
        else:
            counts["earlier" if seconds > 0 else "later"] += 1
    return counts, saved


if __name__ == "__main__":
    times = json.loads(Path(__file__).with_name("20261222.json").read_text())
    columns = ("earlier", "later", "same", "gained", "lost", "neither")
    print("Train delay (s)  Shift (s)", *columns, "minutes saved on shared trips")
    for delay in (0, 60):
        for shift in (-60, -30, 0, 30, 60):
            counts, saved = compare(**times, shift=shift, delay=delay)
            print(delay, shift, *(counts[k] for k in columns), saved / 60)
