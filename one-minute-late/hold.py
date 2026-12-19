"""What would a dispatcher need to know before holding the 45A?"""

import json
from bisect import bisect_left
from pathlib import Path


def hold_value(ready, departures, hold, onboard, transferring):
    """Net passenger-seconds saved by holding the just-missed bus.

    Only call for a feasible hold. None marks a recovered last bus.
    """
    if min(hold, onboard, transferring) < 0:
        raise ValueError("Hold time and passenger counts must be nonnegative")
    i = bisect_left(departures, ready)
    if not i or not transferring or ready > departures[i - 1] + hold:
        raise ValueError("No transfer to recover")
    if i == len(departures):
        return None
    saved = departures[i] - (departures[i - 1] + hold)
    if saved <= 0:
        raise ValueError("Next bus leaves before or at the held departure")
    return transferring * saved - onboard * hold


def opportunities(arrivals, departures, walk, delay, hold):
    """Yield stop arrival and minimum wait for each recoverable transfer."""
    for train in arrivals:
        ready = train + walk + delay
        i = bisect_left(departures, train + walk)
        if i < len(departures) and departures[i] < ready <= departures[i] + hold:
            if i + 1 < len(departures) and departures[i + 1] <= departures[i] + hold:
                continue
            yield ready, ready - departures[i]


def scenarios(arrivals, departures, walk=180, delay=60, hold=30, *, exact=False):
    cases = list(opportunities(arrivals, departures, walk, delay, hold))
    for riders in (1, 2, 3, 4):
        totals = [hold_value(ready, departures, wait if exact else hold, 30, riders)
                  for ready, wait in cases]
        finite = [v for v in totals if v is not None]
        yield (riders, sum(v > 0 for v in finite), finite.count(0),
               sum(v < 0 for v in finite), totals.count(None))


if __name__ == "__main__":
    times = json.loads(Path(__file__).with_name("20261222.json").read_text())
    for exact in (False, True):
        print("Leave on arrival" if exact else "Wait the full 30 seconds")
        print("Transfers  Gains  Ties  Losses  Last bus saved")
        for row in scenarios(**times, exact=exact):
            print(*row)
