"""Compare three door deadlines before the walk is known."""

import json
from fractions import Fraction

from downstream import connections, extra_wait
from service_days import snapshots


# Curated contrasts, not a random sample. Departure times use the service clock.
ROUNDS = (("20261226", 33780), ("20261227", 33180), ("20261222", 32160),
          ("20261226", 26760), ("20270102", 54660), ("20270102", 74760))


def value(hold, deadline):
    """Expected passenger-seconds versus going now, including failed waits."""
    _, wait, before, after = hold
    if not 0 <= deadline <= 27 or not 0 < wait <= 27:
        raise ValueError("Reserve three seconds to board")
    total = 0
    for ready, chance in ((wait, Fraction(3, 5)), (wait + 20, Fraction(2, 5))):
        caught = ready <= deadline
        delay = ready + 3 if caught else deadline
        gain = 2 * (after - delay) if caught else 0
        total += chance * (gain - 30 * delay - extra_wait(before, after, delay, Fraction(5)))
    return total


def decisions():
    for day, times in snapshots().items():
        for hold in connections(**times):
            if hold[1] <= 27:
                yield (day, hold[0]), hold, [value(hold, d) for d in (0, hold[1], 27)]


def rounds():
    cases = {key: (hold, scores) for key, hold, scores in decisions()}
    for day, bus in ROUNDS:
        (_, wait, before, after), scores = cases[day, bus]
        yield [day, bus, wait, before, after, *[round(float(v / 60), 2) for v in scores]]


if __name__ == "__main__":
    print(json.dumps(list(rounds())))
    cases = list(decisions())
    print("Eligible scenarios", len(cases))
    for label, pick in (("Always go", lambda s: s[0]),
                        ("First arrival", lambda s: s[1]),
                        ("Full deadline", lambda s: s[2]),
                        ("Best of three per case", max)):
        seconds = sum(pick(scores) for _, _, scores in cases)
        print(label, round(float(seconds / 60), 2), "passenger-minutes saved")
