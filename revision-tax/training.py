"""How much does 2020 still matter when scoring starts in 2021?"""

import sys
from itertools import pairwise
from statistics import mean
from zipfile import ZipFile

from direction import block_interval
from replay import fit_pairs, growth, replay, vintages
from robust import Scores, median_line


CONTROLS = (2017, 2018, 2019)
LAST_TARGET = "2026-09"  # Freeze the original comparison as new releases arrive.


def training_sets(history, omit=2020):
    """Form lags before excluding a year so no pair crosses the gap."""
    # The first level supplies the denominator for the first growth rate.
    pairs = list(pairwise(history[1:]))
    for a, b in pairwise(history):
        year, month = map(int, a.split("-"))
        if b != f"{year + (month == 12)}-{month % 12 + 1:02d}":
            raise ValueError("Missing or unordered reference month")

    def outside_year(pair):
        return all(not month.startswith(f"{omit}-") for month in pair)

    clean = list(filter(outside_year, pairs))
    if len(clean) < 120:
        raise ValueError(f"Need 120 pairs outside {omit}")
    full = pairs[-120:]
    return {"Original": full, "Drop": list(filter(outside_year, full)), "Replace": clean[-120:]}


def matched_sets(history):
    """Change the excluded year but use identical older pairs in each refit."""
    samples = training_sets(history)
    if len(samples["Drop"]) != 107:
        raise ValueError("Need all 13 pairs touching 2020")
    for year in CONTROLS:
        other = training_sets(history, year)
        if len(other["Drop"]) != 107 or other["Replace"][:13] != samples["Replace"][:13]:
            raise ValueError(f"Unmatched training window for {year}")
        samples[year] = other["Replace"]
    return samples


def monthly_sets(history):
    """Remove or restore the two adjacent lag pairs touching each growth rate."""
    samples = training_sets(history)
    full = samples["Original"]
    backfill = samples["Replace"][:13]
    if len(samples["Drop"]) != 107:
        raise ValueError("Need all 13 pairs touching 2020")
    for number in range(1, 13):
        month = f"2020-{number:02d}"
        samples["Remove", month] = backfill[-2:] + [p for p in full if month not in p]
        # Keep the 11 most recent replacements and restore the two pairs
        # in their original order. Never join observations across the gap.
        kept = [p for p in full if month in p or p in samples["Drop"]]
        samples["Restore", month] = backfill[-11:] + kept
    return samples


def compare_training(data, rows, *, controls=False, monthly=False):
    following = dict(pairwise(sorted(data)))
    for issued, month, actual, *_ in rows:
        # From February onward, the forecast input is a growth rate dated after 2020.
        if month < "2021-02":
            continue
        history = sorted(data[issued])[-135:]  # 120 pairs, up to 13 replacements, two levels
        samples = (matched_sets(history) if controls and month <= LAST_TARGET
                   else training_sets(history))
        if monthly and month <= LAST_TARGET:
            samples.update(monthly_sets(history))
        inputs = [{m: growth(data[day], m) for m in history[1:]}
                  for day in (issued, following[issued])]
        result = {}
        for label, dates in samples.items():
            forecasts = []
            for rates in inputs:
                pairs = [(rates[a], rates[b]) for a, b in dates]
                last = rates[history[-1]]
                forecasts.append([fit(pairs).predict(last) for fit in (fit_pairs, median_line)])
            result[label] = tuple(Scores(abs(new - old), abs(old - actual))
                                  for old, new in zip(*forecasts))
        yield month, result


def report(results):
    print(len(results), "targets", results[0][0], "through", results[-1][0])
    print("Least squares / Theil-Sen / gap (Theil-Sen minus least squares)")
    for metric in Scores._fields:
        for label in ("Original", "Drop", "Replace"):
            pairs = [tuple(getattr(model, metric) for model in scores[label])
                     for _, scores in results]
            gap = [b - a for a, b in pairs]
            print(metric, label, *(round(mean(col), 5) for col in zip(*pairs)),
                  round(mean(gap), 5))
            if label == "Original":
                baseline = gap
            else:
                shift = [new - old for new, old in zip(gap, baseline)]
                bounds = block_interval(shift, 6, scale=1)
                print("Paired change in gap / 95% interval", round(mean(shift), 5),
                      *(round(x, 5) for x in bounds))


def stability_gaps(results):
    """Positive means the least-squares forecast moved less after revision."""
    gaps = {year: [] for year in (*CONTROLS, 2020)}
    for month, scores in results:
        if month > LAST_TARGET:
            continue
        for year in gaps:
            least, robust = scores["Replace" if year == 2020 else year]
            gaps[year].append(robust.movement - least.movement)
    return gaps


def report_controls(results):
    gaps = stability_gaps(results)
    print(len(gaps[2020]), "matched targets through", LAST_TARGET)
    print("Year replaced / stability gap / 2020 gap minus control / adjusted interval")
    for year in CONTROLS:
        # The original fit cancels when comparing the two changes in gap.
        diff = [a - b for a, b in zip(gaps[2020], gaps[year], strict=True)]
        bounds = block_interval(diff, 6, scale=1, comparisons=len(CONTROLS))
        print(year, round(mean(gaps[year]), 5), round(mean(diff), 5),
              *(round(x, 5) for x in bounds))
    print(2020, round(mean(gaps[2020]), 5))


def monthly_contrasts(results):
    """Pair both refits with the appropriate baseline on identical targets."""
    scores = [s for month, s in results if month <= LAST_TARGET]

    def gaps(key):
        return [s[key][1].movement - s[key][0].movement for s in scores]

    for action, reference in (("Remove", "Original"), ("Restore", "Replace")):
        baseline = gaps(reference)
        for number in range(1, 13):
            month = f"2020-{number:02d}"
            gap = gaps((action, month))
            shifts = [new - old for new, old in zip(gap, baseline, strict=True)]
            yield action, month, mean(gap), shifts


def report_months(results):
    contrasts = list(monthly_contrasts(results))
    print("Action / growth month / stability gap / shift / adjusted interval for shift")
    for action, month, gap, shifts in contrasts:
        bounds = block_interval(shifts, 6, draws=50000, scale=1, comparisons=len(contrasts))
        print(action, month, round(gap, 5), round(mean(shifts), 5),
              *(round(x, 5) for x in bounds))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as z, z.open("36100491.csv") as f:
        data = vintages(f)
    results = list(compare_training(data, replay(data), controls=True, monthly=True))
    report(results)
    report_controls(results)
    report_months(results)
