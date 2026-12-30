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


def paths(panel, pairs=120, horizon=12, *, partial=False):
    """Rebuild through a common horizon unless partial paths are requested.

    None selects only the latest release. Partial paths stop at the last
    available release without padding the missing tail.
    """
    if horizon is not None and (not isinstance(horizon, int) or horizon < 0):
        raise ValueError("Expected a nonnegative release count")
    for label, decisions in zip((GOODS, SERVICES), matched(panel, pairs)):
        data = panel[label]
        days = sorted(data)
        rows = []
        for i, old in enumerate(decisions):
            first, second, third = days[i:i+3]
            if old.month != max(data[third]):
                raise ValueError("Mismatched first release")
            # The second release is already public at the update decision.
            if horizon is None:
                dates = days[-1:]
            else:
                dates = days[i+1:i+2+horizon]
                if not partial and len(dates) != horizon + 1:
                    break
            months = sorted(data[first])[-(pairs + 1):]
            middle = max(data[second])
            actual = growth(data[third], old.month)
            path = []
            for day in dates:
                vintage = data[day]
                rates = [growth(vintage, m) for m in months]
                # A single vintage at two cutoffs. The revisions-only
                # call equals the frozen one within that vintage.
                calls = Calls(rates[-1], rates[-1], growth(vintage, middle))
                new = evaluate(old.month, calls, median(rates), actual)
                path.append(Replay(old, new))
            rows.append(path)
        yield label, rows


def compare(panel, pairs=120):
    for label, rows in paths(panel, pairs, horizon=None):
        yield label, [path[0] for path in rows]


def differences(path):
    return [r.original.update != r.revised.update for r in path]


def report_paths(panel):
    hidden = []
    for label, rows in paths(panel):
        flags = [differences(path) for path in rows]
        months = [path[0].original.month for path in rows]
        print(label, len(rows), months[0], "through", months[-1])
        print("Different from original, releases 0 to 12", [sum(col) for col in zip(*flags)])
        missed = [any(row) and not row[-1] for row in flags]
        print("Ever different / back to original at 12", sum(map(any, flags)), sum(missed))
        for month, row, returned in zip(months, flags, missed):
            if returned:
                print(month, "different at releases", [i for i, changed in enumerate(row) if changed])
        hidden.append(missed)
    # Keep both sectors and each entire path together when resampling.
    shares = [mean(pair) for pair in zip(*hidden, strict=True)]
    bounds = block_interval(shares, 12, draws=50000)
    print("Share missed by endpoint (%) and 95% interval",
          *(round(x, 2) for x in (100 * mean(shares), *bounds)))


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
        panel = industry_vintages(f, (ALL, GOODS, SERVICES))
    report(panel)
    report_paths(panel)
