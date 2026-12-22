"""How often can the longer walk occur before a different hold rule wins?"""

import json
from pathlib import Path

from downstream import connections, score, select


def break_even(usual, longer):
    """Long-walk share at which a positive advantage falls to zero."""
    if usual <= 0:
        raise ValueError("The first rule must start ahead")
    if longer > 0:
        return None
    return usual / (usual - longer)


def totals(holds, error):
    """Net passenger-seconds versus leaving on time across separate scenarios."""
    return sum(value for _, value in score(holds, error, per_minute=5))


def comparisons(arrivals, departures, errors):
    cases = list(connections(arrivals, departures))
    # Freeze both decisions before observing which walk occurs.
    original = list(select(cases, buffer=15, per_minute=0))
    revised = list(select(cases, buffer=15, per_minute=5))
    a, b = totals(original, 0), totals(revised, 0)
    for error in errors:
        if error <= 0:
            raise ValueError("The alternative walk must exceed three minutes")
        x, y = totals(original, error), totals(revised, error)
        yield (error, break_even(a - b, x - y),
               break_even(a, x), break_even(b, y))


if __name__ == "__main__":
    times = json.loads(Path(__file__).with_name("20261222.json").read_text())
    print("Longer walk (+s) | 7 vs 5 holds | 7 vs on time | 5 vs on time")
    for error, *shares in comparisons(**times, errors=(10, 15, 20, 21)):
        print(error, *("no tie" if p is None else f"{p:.1%}" for p in shares), sep=" | ")
