"""Can rebuilding old GDP forecasts change the rule used next month?"""

import sys
from math import fsum
from statistics import mean
from typing import NamedTuple
from zipfile import ZipFile

from direction import block_interval
from replay import ALL, growth, industry_vintages
from rule_memory import choose, errors
from sectors import GOODS, SERVICES
from switches import paths


class Record(NamedTuple):
    selective: bool
    capped: bool
    lead: float
    april: float

    hinges_on_april: bool


def summarize(rows):
    selective, capped = choose(rows)
    april = fsum(r.vs_updated for r in rows if r.month == "2020-04")
    other = fsum(r.vs_updated for r in rows if r.month != "2020-04")
    return Record(selective, capped, fsum(r.vs_updated for r in rows), april,
                  selective != (other > 0))


def records(histories, i, span=60):
    """Rebuild only the past scorecard. The current forecasts never enter it."""
    if not 1 <= span <= i < len(histories):
        raise ValueError("Expected a complete trailing window")
    past = histories[i-span:i]
    # Path j starts at release j+1. At release i+1 the preceding
    # target's first estimate is out, so the newest offset is one.
    sources = {
        "saved": [path[0].original for path in past],
        "as of": [path[age].revised for age, path in zip(range(span, 0, -1), past)],
        "latest": [path[-1].revised for path in past],
    }
    return {name: summarize(rows) for name, rows in sources.items()}


def report(panel):
    days = sorted(panel[ALL])
    for label, histories in paths(panel, horizon=len(days), partial=True):
        if any(len(path) != len(days) - j - 1 for j, path in enumerate(histories)):
            raise ValueError("Missing release in score history")
        choices = [records(histories, i) for i in range(60, len(histories))]
        targets = [path[0].original for path in histories[60:]]
        print(label, len(targets), targets[0].month, "through", targets[-1].month)
        for name in ("saved", "as of", "latest"):
            series = [c[name] for c in choices]
            print(name, "always update / pivotal April / always update under cap",
                  sum(not r.selective for r in series), sum(r.hinges_on_april for r in series),
                  sum(not r.capped for r in series))
            if name == "saved":
                continue
            costs = []
            for i, (target, c) in enumerate(zip(targets, choices), 60):
                old, new = c["saved"], c[name]
                losses = errors(target)
                costs.append(losses[new.selective] - losses[old.selective])
                if old.selective != new.selective:
                    print(target.month, days[i+1], "old and new total leads / errors",
                          *(round(x, 5) for x in (old.lead, new.lead, losses[old.selective],
                                                  losses[new.selective])))
                    actual = growth(panel[label][days[i+2]], target.month)
                    print("April contribution", round(old.april, 5), round(new.april, 5),
                          "first estimate", days[i+2], round(actual, 5))
            bounds = block_interval(costs, 12, draws=50000, scale=1, comparisons=4)
            print("Mean added error / adjusted bounds", *(round(x, 5) for x in (mean(costs), *bounds)))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as archive, archive.open("36100491.csv") as f:
        report(industry_vintages(f, (ALL, GOODS, SERVICES)))
