"""Only wait if a late walk still pays for the hold."""

import json
from pathlib import Path

from hold import opportunities
from uncertainty import outcome


def candidates(arrivals, departures):
    """The original predicted misses with known later service."""
    gaps = {a: b - a for a, b in zip(departures, departures[1:])}
    for ready, wait in opportunities(arrivals, departures, 180, 60, 30):
        bus = ready - wait
        if bus in gaps:
            yield wait, gaps[bus]


def margin(wait, gap, riders=2, onboard=30, cap=30):
    """Extra whole seconds affordable with a strictly positive saving."""
    if wait <= 0:
        raise ValueError("Expected arrival must be after departure")
    outcome(wait, gap, riders, onboard, cap)
    last_gain = (riders * gap - 1) // (riders + onboard)
    return min(cap, last_gain) - wait


def guarded(cases, buffer, error):
    if buffer < 0:
        raise ValueError("Walk buffer cannot be negative")
    # The driver chooses using the predicted wait and the buffer alone.
    for wait, gap in cases:
        if margin(wait, gap) >= buffer:
            yield outcome(wait + error, gap, 2)[1]


if __name__ == "__main__":
    times = json.loads(Path(__file__).with_name("20261222.json").read_text())
    cases = list(candidates(**times))
    print("Buffer (s)  Selected  Net passenger-minutes at +0, +5, +10, +15 s")
    for buffer in (0, 5, 10, 15):
        totals = [sum(guarded(cases, buffer, e)) for e in (0, 5, 10, 15)]
        print(buffer, len(list(guarded(cases, buffer, 0))),
              *(round(t / 60, 1) for t in totals))
