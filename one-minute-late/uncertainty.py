"""Stress-test the same hold decisions when walking times are misestimated."""

import json
from pathlib import Path

from hold import opportunities


def outcome(late, gap, riders, onboard=30, cap=30):
    """Return the outcome and net passenger-seconds versus leaving on time."""
    if not 0 <= cap < gap or onboard < 0 or riders <= 0:
        raise ValueError("Check the passenger counts, wait cap and bus interval")
    if late <= 0:
        return "already aboard", 0
    if late > cap:
        return "timeout", -onboard * cap
    return "caught", riders * (gap - late) - onboard * late


def replay(arrivals, departures, error, riders):
    # Decide which buses to hold using only the assumed three-minute walk.
    gaps = {a: b - a for a, b in zip(departures, departures[1:])}
    for ready, wait in opportunities(arrivals, departures, 180, 60, 30):
        bus = ready - wait
        if bus in gaps:  # No finite alternative for the last departure.
            yield outcome(wait + error, gaps[bus], riders)


if __name__ == "__main__":
    times = json.loads(Path(__file__).with_name("20261222.json").read_text())
    print("Walk error (s)  Already aboard  Caught  Timeout  Net passenger-minutes")
    for error in (-15, 0, 5, 10, 15):
        rows = list(replay(**times, error=error, riders=2))
        counts = [sum(status == s for status, _ in rows)
                  for s in ("already aboard", "caught", "timeout")]
        print(error, *counts, round(sum(value for _, value in rows) / 60, 2))
