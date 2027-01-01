"""What if the only saved numbers are the first GDP growth estimates?"""

import sys
from fractions import Fraction
from math import fsum
from statistics import median
from zipfile import ZipFile

from missing_log import ambiguous
from precision import bounds, first_rate
from refresh import serial
from replay import ALL, industry_vintages
from sectors import GOODS, SERVICES, matched
from selector import choose


def median_paths(data, pairs=120):
    """Revisit the same reference months as successive releases arrive."""
    windows = []
    paths = []
    for vintage in data:
        months = sorted(vintage)
        if len(months) < pairs + 2 or serial(months[-1]) - serial(months[0]) + 1 != len(months):
            raise ValueError("Incomplete growth history")
        windows.append(months[-pairs-1:])
        paths.append([])
        growth = {b: Fraction(100 * (vintage[b] - vintage[a]), vintage[a])
                  for a, b in zip(months, months[1:])}
        for window, path in zip(windows, paths):
            path.append(median(growth[m] for m in window))
    return paths


def rebuild(printed, paths, i, span):
    """Replay with the current median and bound all earlier median choices.

    Path j starts at the original forecast on release j. The newest public
    release is i+1, one before the first estimate of the test target.
    All inputs are in units of the last printed digit.
    """
    if not 1 <= span <= i or i + 2 > len(printed):
        raise ValueError("Need a full scorecard and the update release")
    decisions = []
    unknown = set()
    for k, j in enumerate(range(i-span, i)):
        old, new = printed[j:j+2]
        age = i + 1 - j
        if len(paths[j]) <= age:
            raise ValueError("Incomplete median path")
        # The practical replay needs only the current vintage. Older
        # vintages enter the retrospective sensitivity check below.
        action = choose(old, new, paths[j][age])
        decisions.append(action)
        for m in set(paths[j][:age+1]):
            if choose(old, new, m) != action or ambiguous(old, new, m):
                unknown.add(k)
                break
    lead = bounds(printed[i-span:i+2], decisions, unknown=unknown)
    return decisions, lead


def report(panel):
    for label, rows in zip((GOODS, SERVICES), matched(panel)):
        data = [v for _, v in sorted(panel[label].items())]
        rates = [first_rate(v) for v in data]
        medians = median_paths(data)
        if any(choose(rates[i], rates[i+1], medians[i][0]) != r.update
               for i, r in enumerate(rows)):
            raise ValueError("Original medians do not reproduce the log")
        print(label, rows[60].month, "through", rows[-1].month)
        for digits in (1, 2):
            scale = 10**digits
            printed = [round(x * scale) for x in rates]
            paths = [[round(x * scale) for x in p] for p in medians]
            different = set()
            median_changes = set()
            fixed = [choose(printed[j], printed[j+1], paths[j][0]) for j in range(len(rows))]
            for span in (36, 48, 60):
                margins = []
                flips = unclear = 0
                for i in range(60, len(rows)):
                    decisions, lead = rebuild(printed, paths, i, span)
                    past = rows[i-span:i]
                    different.update(r.month for r, d in zip(past, decisions) if r.update != d)
                    median_changes.update(r.month for r, d, old in zip(past, decisions, fixed[i-span:i])
                                          if d != old)
                    saved = fsum(r.vs_updated for r in past)
                    if not lead.low - 1e-8 <= saved * 2 * scale <= lead.high + 1e-8:
                        raise ValueError("Original lead outside the bounds")
                    flips += (saved > 0) != (lead.printed > 0)
                    unclear += lead.uncertain
                    worst = lead.low if saved > 0 else -lead.high
                    margins.append((worst / (2 * scale), rows[i].month, saved))
                margin, month, original = min(margins)
                print(digits, span, "cases / flips / unverified", len(margins), flips, unclear,
                      "worst margin / month / original lead", margin, month, round(original, 5))
            print("Distinct past months with a changed decision", len(different), sorted(different))
            print("Changed vs rounded original median", len(median_changes), "of", len(rows) - 1)


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as archive, archive.open("36100491.csv") as f:
        report(industry_vintages(f, (ALL, GOODS, SERVICES)))
