"""How much does 2020 still matter when scoring starts in 2021?"""

import sys
from itertools import pairwise
from statistics import mean
from zipfile import ZipFile

from direction import block_interval
from replay import fit_pairs, growth, replay, vintages
from robust import Scores, median_line


def training_sets(history):
    """Form lags first so December 2019 never predicts January 2021."""
    # The first level supplies the denominator for the first growth rate.
    pairs = list(pairwise(history[1:]))
    for a, b in pairwise(history):
        year, month = map(int, a.split("-"))
        if b != f"{year + (month == 12)}-{month % 12 + 1:02d}":
            raise ValueError("Missing or unordered reference month")
    def outside_2020(pair):
        return all(not month.startswith("2020-") for month in pair)

    clean = list(filter(outside_2020, pairs))
    if len(clean) < 120:
        raise ValueError("Need 120 pairs outside 2020")
    full = pairs[-120:]
    return {"Original": full, "Drop": list(filter(outside_2020, full)), "Replace": clean[-120:]}


def compare_training(data, rows):
    following = dict(pairwise(sorted(data)))
    for issued, month, actual, *_ in rows:
        # From February onward, the forecast input is a growth rate dated after 2020.
        if month < "2021-02":
            continue
        history = sorted(data[issued])[-135:]  # 120 pairs, up to 13 replacements, two levels
        samples = training_sets(history)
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


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as z, z.open("36100491.csv") as f:
        data = vintages(f)
    report(list(compare_training(data, replay(data))))
