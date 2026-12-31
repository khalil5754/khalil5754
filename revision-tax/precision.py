"""Can rounded GDP first estimates certify the next forecasting rule?"""

import sys
from fractions import Fraction
from itertools import product
from math import fsum, isclose
from typing import NamedTuple
from zipfile import ZipFile

from replay import ALL, industry_vintages
from sectors import GOODS, SERVICES, matched


class Lead(NamedTuple):
    low: int
    printed: int
    high: int

    @property
    def uncertain(self):
        # A tie goes to always updating.
        return self.low <= 0 < self.high


def gain(old, new, actual, update):
    return 0 if update else abs(new - actual) - abs(old - actual)


def bounds(printed, updates, *, unknown=()):
    """Lead in half units of the last printed digit for a given decision log.

    Each rounded rate occupies a closed interval. Within a fixed ordering of
    rates the score is linear. At a vertex, each group of equal rates must
    hit an interval endpoint. Equal-width rounding cells coincide or have
    disjoint interiors, so every rate can be taken at its own endpoint.
    For unknown decisions allow both actions independently of the rates.
    This encloses every feasible log but can include infeasible ones.
    """
    if not updates or len(printed) != len(updates) + 2:
        raise ValueError("Need two initial rates plus one per decision")
    centers = [2 * x for x in printed]
    ends = [(x - 1, x + 1) for x in centers]
    states = {key: (0, 0) for key in product(*ends[:2])}
    middle = 0
    for i, update in enumerate(updates):
        middle += gain(*centers[i:i+3], update)
        # Today's target becomes the next refreshed forecast and then
        # the frozen one. Only the two most recent endpoints need to persist.
        next_states = {}
        for (a, b), (low, high) in states.items():
            for c in ends[i+2]:
                for action in ((False, True) if i in unknown else (update,)):
                    delta = gain(a, b, c, action)
                    lo, hi = next_states.get((b, c), (low + delta, high + delta))
                    next_states[b, c] = min(lo, low + delta), max(hi, high + delta)
        states = next_states
    return Lead(min(lo for lo, _ in states.values()), middle,
                max(hi for _, hi in states.values()))


def first_rate(vintage):
    previous, current = sorted(vintage)[-2:]
    return Fraction(100 * (vintage[current] - vintage[previous]), vintage[previous])


def audit(rates, rows, span, digits, start=60):
    if not 1 <= span <= start < len(rows) or len(rates) != len(rows) + 2 or digits < 0:
        raise ValueError("Check history, test months and precision")
    scale = 10 ** digits
    printed = [round(x * scale) for x in rates]
    for i in range(start, len(rows)):
        past = rows[i-span:i]
        # Release i+1 is public at the update. Release i+2 is the test outcome.
        lead = bounds(printed[i-span:i+2], [r.update for r in past])
        saved = fsum(r.vs_updated for r in past)
        if not lead.low - 1e-8 <= saved * 2 * scale <= lead.high + 1e-8:
            raise ValueError("Original lead outside rounding bounds")
        yield rows[i], saved, lead


def report(panel):
    for label, rows in zip((GOODS, SERVICES), matched(panel)):
        rates = [first_rate(v) for _, v in sorted(panel[label].items())]
        for i, row in enumerate(rows):
            if not isclose(gain(*rates[i:i+3], row.update), row.vs_updated, abs_tol=1e-10):
                raise ValueError("First estimates do not reproduce the saved score")
        print(label, rows[60].month, "through", rows[-1].month)
        for span, digits in product((36, 48, 60), (1, 2)):
            cases = list(audit(rates, rows, span, digits))
            changed = sum((s > 0) != (b.printed > 0) for _, s, b in cases)
            unclear = [(r, b) for r, _, b in cases if b.uncertain]
            exposed = [(r, b) for r, b in unclear if r.vs_updated != 0]
            print(span, digits, "months / changed / uncertain / tie boundary / different errors",
                  len(cases), changed, len(unclear), sum(b.low == 0 for _, b in unclear),
                  len(exposed))
            if exposed:
                r, b = max(exposed, key=lambda pair: abs(pair[0].vs_updated))
                print("Largest absolute error gap / low, printed and high lead",
                      r.month, round(abs(r.vs_updated), 5), *(x / (2 * 10**digits) for x in b))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as archive, archive.open("36100491.csv") as f:
        report(industry_vintages(f, (ALL, GOODS, SERVICES)))
