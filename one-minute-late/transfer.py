"""If two transfers take places on the 02:15, who gets left behind?"""

import sys
from zipfile import ZipFile

from downstream import CAP
from dwell import ALIGHT, BOARD, simulate
from recovery import gradual, timeout_case, timeout_trip

DEADLINE = int(CAP - 2 * BOARD)


def outcomes(gaps, times, wait, capacity, early, *, spacing=528, uneven=0):
    """Score one hold decision under the two walks, with room for both riders."""
    if not 0 < wait <= DEADLINE < wait + 20:
        raise ValueError("Expected only the faster pair to make the deadline")

    def score(seconds, transfers):
        return simulate(gaps, gradual(times, seconds, 29, 39), BOARD, alight=ALIGHT,
                        early=early, capacity=capacity, transfers=transfers,
                        spacing=spacing, uneven=uneven)

    return score(DEADLINE, 0), score(wait, 2)


def report(archive):
    _, gaps, times, stops = timeout_trip(archive)
    wait = timeout_case()[1][1]
    print("Deadline / caught departure / missed arrival (seconds late)",
          DEADLINE, float(wait + 2 * BOARD), wait + 20)
    print("Places / Bloor exit / pair minutes / change in later boardings before Farr",
          "/ total minutes saved if missed / caught / 60% caught")
    for capacity in range(51, 56):
        for early in (29, None):
            miss, catch = outcomes(gaps, times, wait, capacity, early)
            # Relative to leaving on time, remove the pair from total new boardings.
            values = (catch.transfer_seconds / 60, catch.extra - 2, miss.minutes,
                      catch.minutes, 0.6 * catch.minutes + 0.4 * miss.minutes)
            print(capacity, stops[early if early is not None else 39],
                  *(round(x, 4) for x in values))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as schedule:
        report(schedule)
