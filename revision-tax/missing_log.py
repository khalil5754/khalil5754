"""Can a rounded first estimate and its original median replace an update log?"""

import sys
from fractions import Fraction
from math import fsum
from statistics import median
from zipfile import ZipFile

from precision import bounds, first_rate
from replay import ALL, industry_vintages
from sectors import GOODS, SERVICES, matched
from selector import choose


def anchor(vintage, pairs=120):
    """Use only the growth history available at the frozen forecast."""
    months = sorted(vintage)[-pairs-2:]
    if len(months) != pairs + 2:
        raise ValueError("Missing growth history")
    return median(Fraction(100 * (vintage[b] - vintage[a]), vintage[a])
                  for a, b in zip(months, months[1:]))


def ambiguous(old, new, center):
    """Can the strict update test go either way inside closed rounding cells?"""
    # Work in half units. For a given median the nearest and farthest
    # distances to a cell change slope only at integer half units.
    keep = update = False
    for m in range(2 * center - 1, 2 * center + 2):
        a, b = abs(2 * old - m), abs(2 * new - m)
        update |= max(0, b - 1) < a + 1
        keep |= max(0, a - 1) <= b + 1
    return keep and update


def replay(rates, medians, rows, digits, span, start=60):
    if not 1 <= span <= start < len(rows) or len(rates) != len(rows) + 2:
        raise ValueError("Need complete past windows and test months")
    if len(medians) != len(rows) or digits < 0:
        raise ValueError("Check medians and precision")
    scale = 10**digits
    printed = [round(r * scale) for r in rates]
    inputs = [(printed[i], printed[i+1], round(m * scale)) for i, m in enumerate(medians)]
    decisions = [choose(*x) for x in inputs]
    unclear = [ambiguous(*x) for x in inputs]
    for i in range(start, len(rows)):
        past = slice(i-span, i)
        unknown = {j for j, flag in enumerate(unclear[past]) if flag}
        # The newest past target is release i+1. Rebuild its flag using
        # releases i-1 and i. Never use the new target at i+2.
        lead = bounds(printed[i-span:i+2], decisions[past], unknown=unknown)
        saved = fsum(r.vs_updated for r in rows[past])
        if not lead.low - 1e-8 <= saved * 2 * scale <= lead.high + 1e-8:
            raise ValueError("Original score outside reconstructed bounds")
        yield rows[i].month, saved, lead


def report(panel):
    for label, rows in zip((GOODS, SERVICES), matched(panel)):
        data = [v for _, v in sorted(panel[label].items())]
        rates = [first_rate(v) for v in data]
        medians = [anchor(v) for v in data[:-2]]
        if any(choose(rates[i], rates[i+1], m) != rows[i].update
               for i, m in enumerate(medians)):
            raise ValueError("Original flags do not match exact growth rates")
        print(label, len(rows), rows[0].month, "through", rows[-1].month)
        for digits in (1, 2, 3, 4):
            scale = 10**digits
            triples = [tuple(round(x * scale) for x in (rates[i], rates[i+1], m))
                       for i, m in enumerate(medians)]
            changed = [(r.month, t) for r, t in zip(rows, triples) if choose(*t) != r.update]
            print(digits, "flags changed / ambiguous", len(changed),
                  sum(ambiguous(*t) for t in triples))
            if digits >= 2:
                print("Changed months (old, new, median in printed units)", changed)
            for span in (36, 48, 60):
                cases = list(replay(rates, medians, rows, digits, span))
                flips = sum((s > 0) != (b.printed > 0) for _, s, b in cases)
                margin, month = min(((b.low if s > 0 else -b.high) / (2 * scale), month)
                                    for month, s, b in cases)
                print(span, "months / changed / unverified / worst margin and date",
                      len(cases), flips, sum(b.uncertain for _, _, b in cases), margin, month)


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as archive, archive.open("36100491.csv") as f:
        report(industry_vintages(f, (ALL, GOODS, SERVICES)))
