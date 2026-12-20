"""Estimate the waiting cost at later stops if the hold follows the bus."""

import json
from bisect import bisect_left
from pathlib import Path

from hold import opportunities
from uncertainty import outcome


def extra_wait(before, after, hold, per_minute):
    """Extra passenger-seconds with constant combined arrivals at later stops."""
    if before <= 0 or not 0 <= hold < after or per_minute < 0:
        raise ValueError("Check the two bus intervals, hold and arrival rate")
    # At each stop, an interval of length t contributes rate * t**2 / 2.
    return per_minute / 60 * hold * (before - after + hold)


def replay(arrivals, departures, per_minute):
    for ready, wait in opportunities(arrivals, departures, 180, 60, 30):
        bus = ready - wait
        i = bisect_left(departures, bus)
        if i == 0 or i + 1 == len(departures):
            continue
        before = bus - departures[i - 1]
        after = departures[i + 1] - bus
        _, saved = outcome(wait, after, 2)
        cost = extra_wait(before, after, wait, per_minute)
        yield bus, saved, cost


if __name__ == "__main__":
    times = json.loads(Path(__file__).with_name("20261222.json").read_text())
    print("Arrivals/min  Holds  Net gains  Extra waiting (min)  Net saving (min)")
    for rate in (0, 2, 5, 10):
        cases = list(replay(**times, per_minute=rate))
        wins = sum(saved > cost for _, saved, cost in cases)
        waiting = sum(cost for _, _, cost in cases)
        total = sum(saved for _, saved, _ in cases)
        print(rate, len(cases), wins, round(waiting / 60, 2),
              round((total - waiting) / 60, 2))
