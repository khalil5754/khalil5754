"""Estimate the waiting cost at later stops if the hold follows the bus."""

import json
from bisect import bisect_left
from pathlib import Path

from hold import opportunities
from uncertainty import outcome

CAP = 30


def extra_wait(before, after, hold, per_minute):
    """Extra passenger-seconds with constant combined arrivals at later stops."""
    if before <= 0 or not 0 <= hold < after or per_minute < 0:
        raise ValueError("Check the two bus intervals, hold and arrival rate")
    # At each stop, an interval of length t contributes rate * t**2 / 2.
    return per_minute * hold * (before - after + hold) / 60


def connections(arrivals, departures):
    """Predicted misses where both neighbouring bus intervals are known."""
    for ready, wait in opportunities(arrivals, departures, 180, 60, CAP):
        bus = ready - wait
        i = bisect_left(departures, bus)
        if i == 0 or i + 1 == len(departures):
            continue
        before = bus - departures[i - 1]
        after = departures[i + 1] - bus
        yield bus, wait, before, after


def replay(arrivals, departures, per_minute):
    for bus, wait, before, after in connections(arrivals, departures):
        _, saved = outcome(wait, after, 2, cap=CAP)
        yield bus, saved, extra_wait(before, after, wait, per_minute)


def select(cases, buffer, per_minute):
    """Keep only holds that still save time at the latest expected arrival."""
    if buffer < 0 or per_minute < 0:
        raise ValueError("Check the walk buffer and arrival rate")
    for bus, wait, before, after in cases:
        latest = wait + buffer
        status, saved = outcome(latest, after, 2, cap=CAP)
        # While the transfer is caught, net saving is concave in hold time.
        # Its limit at zero from the right is positive, so check the far end.
        if status == "caught" and saved > extra_wait(before, after, latest, per_minute):
            yield bus, wait, before, after


def score(selected, error, per_minute):
    """Price a fixed list of decisions, including waits that time out."""
    for bus, wait, before, after in selected:
        late = wait + error
        _, saved = outcome(late, after, 2, cap=CAP)
        held = min(CAP, max(0, late))
        yield bus, saved - extra_wait(before, after, held, per_minute)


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

    print("15 s buffer, five arrivals/min at later stops in both evaluations")
    print("Rate used to decide  Holds  Net minutes at +0 and +15 s  Losing buses at +15 s")
    for rate in (0, 5):
        selected = list(select(connections(**times), 15, rate))
        base = sum(value for _, value in score(selected, 0, 5))
        late = list(score(selected, 15, 5))
        losses = [f"{bus // 3600:02}:{bus // 60 % 60:02}"
                  for bus, value in late if value < 0]
        print(rate, len(selected), round(base / 60, 1),
              round(sum(value for _, value in late) / 60, 1), losses)
