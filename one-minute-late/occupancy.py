"""How much could TTC occupancy icons tell us on a missed transfer?"""

import sys
from zipfile import ZipFile

from dwell import ALIGHT, BOARD, simulate
from recovery import gradual, timeout_trip


# TTC's standard-bus descriptions include 15 in both bands. Check both.
BANDS = {"Not busy": range(16), "Busy": range(15, 41), "Very busy": range(41, 52)}


def savings(gaps, delays):
    """Mean passenger-minutes saved for each load and Bloor rider destination."""
    return {n: tuple(simulate(gaps, delays, BOARD, alight=ALIGHT, capacity=51,
                              aboard=n, exit_stops=30, early=early).minutes
                     for early in (29, None))
            for n in range(52)}


def decide(table, loads):
    """Minimize worst regret over loads and destinations, leaving on a tie."""
    gains = [value for n in loads for value in table[n]]
    # Compare with someone who knows the scenario, but still has to
    # average over queue arrivals. Leaving saves zero in every scenario.
    hold = max(0, -min(gains))
    leave = max(0, max(gains))
    return ("hold", hold) if hold < leave else ("leave", leave)


def report(table):
    for i, name in enumerate(("Taber", "Farr")):
        print(name, "loads with positive mean savings", [n for n in table if table[n][i] > 0])
    for n in (10, 11, 15, 16, 17, 30):
        print(n, "Taber / Farr", *(round(x, 4) for x in table[n]))
    print("Signal / action / worst regret in passenger-minutes")
    for name, loads in [("No count", table), *BANDS.items()]:
        action, cost = decide(table, loads)
        print(name, action, round(cost, 4))
    exact = {n: decide(table, [n]) for n in table}
    print("Exact count: hold at", [n for n, (action, _) in exact.items() if action == "hold"])
    print("Exact count: worst regret", round(max(cost for _, cost in exact.values()), 4))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as archive:
        hold, gaps, times, _ = timeout_trip(archive)
    report(savings(gaps, gradual(times, hold, 29, 39)))
