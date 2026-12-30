"""How much would temporary changes of forecast affect absolute error?"""

import sys
from statistics import mean
from typing import NamedTuple
from zipfile import ZipFile

from direction import block_interval
from replay import ALL, industry_vintages
from sectors import GOODS, SERVICES
from switches import differences, paths


class Impact(NamedTuple):
    month: str
    saved: float
    added: float
    gross_all: float

    @property
    def net(self):
        return self.saved - self.added


def impact(path):
    """Use the endpoint only to classify paths. Score every earlier snapshot."""
    if len(path) < 2:
        raise ValueError("Need at least one snapshot before the endpoint")
    gains = [r.switch_gain for r in path[:-1]]
    # Keep all months in the denominator, even those with no hidden switch.
    changed = differences(path)
    hidden = any(changed) and not changed[-1]
    saved = mean(max(g, 0) for g in gains) if hidden else 0
    added = mean(max(-g, 0) for g in gains) if hidden else 0
    return Impact(path[0].original.month, saved, added, mean(map(abs, gains)))


def hidden_share(rows):
    total = sum(r.gross_all for r in rows)
    return sum(r.saved + r.added for r in rows) / total if total else None


def report(panel):
    for label, paths_by_month in paths(panel):
        rows = [impact(path) for path in paths_by_month]
        net = [r.net for r in rows]
        bounds = block_interval(net, 12, draws=50000, scale=1, comparisons=2)
        share = hidden_share(rows)
        largest = max(rows, key=lambda r: abs(r.net))
        print(label, len(rows), rows[0].month, "through", rows[-1].month)
        print("Share of absolute changes hidden at 12",
              f"{share:.1%}" if share is not None else "undefined")
        print("Mean saved / added / net saved / adjusted bounds (percentage points)",
              *(round(x, 5) for x in (mean(r.saved for r in rows),
                                      mean(r.added for r in rows), mean(net), *bounds)))
        print("Largest hidden effect / net saved that month / mean without it",
              largest.month, round(largest.net, 5),
              round(mean(r.net for r in rows if r.month != largest.month), 5))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as z, z.open("36100491.csv") as f:
        report(industry_vintages(f, (ALL, GOODS, SERVICES)))
