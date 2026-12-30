"""Would revised GDP have changed which month's growth I repeated?"""

import sys
from statistics import mean, median
from typing import NamedTuple
from zipfile import ZipFile

from direction import block_interval
from refresh import Calls
from replay import ALL, growth, industry_vintages
from sectors import GOODS, SERVICES, matched
from selector import Decision, evaluate


class Replay(NamedTuple):
    original: Decision
    revised: Decision

    @property
    def switch_gain(self):
        # Use the retrospective choice but keep the two original forecasts.
        # Each vs_* field is benchmark error minus chosen error.
        return -(self.original.vs_updated if self.revised.update else self.original.vs_frozen)


def compare(panel, pairs=120):
    for label, decisions in zip((GOODS, SERVICES), matched(panel, pairs)):
        data = panel[label]
        days = sorted(data)
        latest = data[days[-1]]
        rows = []
        for first, second, third, old in zip(days[:-2], days[1:-1], days[2:], decisions, strict=True):
            if old.month != max(data[third]):
                raise ValueError("Mismatched first release")
            months = sorted(data[first])[-(pairs + 1):]
            rates = [growth(latest, m) for m in months]
            # One fixed vintage at two different cutoffs. With no change
            # of vintage, the revisions-only call equals the frozen one.
            calls = Calls(rates[-1], rates[-1], growth(latest, max(data[second])))
            actual = growth(data[third], old.month)
            new = evaluate(old.month, calls, median(rates), actual)
            rows.append(Replay(old, new))
        yield label, rows


def report(panel):
    for label, rows in compare(panel):
        changed = [r for r in rows if r.original.update != r.revised.update]
        print(label, len(rows), rows[0].original.month, "through", rows[-1].original.month)
        print("Switches / helped / hurt / tied on original forecasts", len(changed),
              sum(r.switch_gain > 0 for r in changed), sum(r.switch_gain < 0 for r in changed),
              sum(r.switch_gain == 0 for r in changed))
        changes = {"Choice alone": [r.switch_gain for r in rows]}
        for metric in ("vs_updated", "vs_median"):
            old = [getattr(r.original, metric) for r in rows]
            new = [getattr(r.revised, metric) for r in rows]
            print(metric, "original and revised leads", round(mean(old), 5), round(mean(new), 5))
            changes[metric] = [b - a for a, b in zip(old, new)]
        for key, values in changes.items():
            bounds = block_interval(values, 6, draws=50000, scale=1, comparisons=6)
            rest = [x for x, r in zip(values, rows) if not r.original.month.startswith("2020-")]
            print(key, "gain / adjusted bounds / gain outside 2020",
                  *(round(x, 5) for x in (mean(values), *bounds, mean(rest))))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as z, z.open("36100491.csv") as f:
        report(industry_vintages(f, (ALL, GOODS, SERVICES)))
