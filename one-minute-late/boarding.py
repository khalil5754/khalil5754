"""Does the 30-second deadline apply to starting or finishing boarding?"""

import json
from pathlib import Path

from downstream import CAP, connections, extra_wait, select


def departure(late, boarding, deadline):
    """Return delay and whether the two riders caught the bus together."""
    if late <= 0 or not 0 <= boarding <= CAP:
        raise ValueError("Expected a missed bus and a boarding time within the cap")
    if deadline not in ("start", "finish"):
        raise ValueError("Choose start or finish")
    cutoff = CAP if deadline == "start" else CAP - boarding
    if late > cutoff:
        # No one is at the door by the last possible start. Leave immediately.
        return cutoff, False
    return late + boarding, True


def savings(holds, error, boarding, deadline):
    """Passenger-seconds saved over leaving on time, across separate holds."""
    total = 0
    for _, wait, before, after in holds:
        delay, caught = departure(wait + error, boarding, deadline)
        if caught:
            total += 2 * (after - delay)
        total -= 30 * delay + extra_wait(before, after, delay, per_minute=5)
    return total


def compare(arrivals, departures, boarding, deadline, error):
    """Keep the original lists of holds and the 60/40 walk mix fixed."""
    cases = list(connections(arrivals, departures))
    for rate in (0, 5):
        holds = list(select(cases, buffer=15, per_minute=rate))
        usual = savings(holds, 0, boarding, deadline)
        longer = savings(holds, error, boarding, deadline)
        yield (0.6 * usual + 0.4 * longer) / 60


if __name__ == "__main__":
    times = json.loads(Path(__file__).with_name("20261222.json").read_text())
    print("Passenger-minutes saved at 3:20 and 3:21 (seven then five holds each)")
    print("Boarding seconds / deadline / seven / five / seven / five")
    for seconds in (0, 1, 3, 5, 6, 10):
        for rule in ("finish", "start"):
            values = [v for e in (20, 21) for v in compare(
                **times, boarding=seconds, deadline=rule, error=e)]
            print(seconds, rule, *(f"{v:.3f}" for v in values))
