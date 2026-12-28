"""Compare three door deadlines before the walk is known."""

import json
from fractions import Fraction

from downstream import connections, extra_wait
from service_days import snapshots


# Curated contrasts, not a random sample. Departure times use the service clock.
ROUNDS = (("20261226", 33780), ("20261227", 33180), ("20261222", 32160),
          ("20261226", 26760), ("20270102", 54660), ("20270102", 74760))


def payoff(hold, deadline, ready):
    """Net passenger-seconds if the pair reaches the door at second ready."""
    _, _, before, after = hold
    if not 0 <= deadline <= 27 or ready <= 0:
        raise ValueError("Check the door deadline and arrival time")
    caught = ready <= deadline
    delay = ready + 3 if caught else deadline
    gain = 2 * (after - delay) if caught else 0
    return gain - 30 * delay - extra_wait(before, after, delay, Fraction(5))


def value(hold, deadline, spread=0):
    """Average over both walks and equally likely whole-second timing errors."""
    wait = hold[1]
    if not 0 < wait <= 27:
        raise ValueError("Reserve three seconds to board")
    if not isinstance(spread, int) or not 0 <= spread < wait:
        raise ValueError("All arrivals must remain after the scheduled departure")
    total = 0
    for center, chance in ((wait, Fraction(3, 5)), (wait + 20, Fraction(2, 5))):
        for ready in range(center - spread, center + spread + 1):
            total += chance * payoff(hold, deadline, ready)
    return total / (2 * spread + 1)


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


def deadlines(hold, scores):
    """Choose from the original game scores before introducing any walk error."""
    wait = hold[1]
    choices = (0, wait, 27)
    chosen = choices[scores.index(max(scores))]  # Shorter wait wins ties.
    return wait, 27, chosen, min(27, chosen + 2) if chosen else 0


def sensitivity(cases):
    fixed = [(hold, deadlines(hold, scores)) for _, hold, scores in cases]
    for spread in (0, 1, 2):
        totals = [sum(value(h, ds[i], spread) for h, ds in fixed) for i in range(4)]
        yield spread, totals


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
    print("Walk error (+/- seconds) / first arrival / full deadline / game / game plus 2 s")
    for spread, totals in sensitivity(cases):
        print(spread, *(round(float(v / 60), 2) for v in totals))
