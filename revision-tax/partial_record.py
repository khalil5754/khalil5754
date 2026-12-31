"""What if I saved the update decisions but lost the forecast values?"""

import sys
from math import fsum
from statistics import mean
from zipfile import ZipFile

from direction import block_interval
from replay import ALL, industry_vintages
from sectors import GOODS, SERVICES
from switches import paths


def contribution(choice, values):
    """Always-update error minus selective error, with a common first estimate."""
    if choice.month != values.month:
        raise ValueError("Choice and forecasts must cover the same month")
    # Both vs_* fields subtract the same chosen error, which cancels.
    return 0 if choice.update else values.vs_updated - values.vs_frozen


def leads(histories, i, span):
    """Cross saved and reconstructed inputs in the trailing scorecard only."""
    if not 1 <= span <= i < len(histories):
        raise ValueError("Need a complete history before the test month")
    # Earlier path j starts on release j+1. The current update is release i+1.
    past = [histories[j][i-j] for j in range(i-span, i)]
    return {
        "both": fsum(r.original.vs_updated for r in past),
        "choices": fsum(contribution(r.original, r.revised) for r in past),
        "values": fsum(contribution(r.revised, r.original) for r in past),
        "neither": fsum(r.revised.vs_updated for r in past),
    }


def compare(histories, span, start=60):
    """Measure the cost of each archive relative to keeping both inputs."""
    if not span <= start < len(histories):
        raise ValueError("Need common test months")
    for i in range(start, len(histories)):
        totals = leads(histories, i, span)
        # A zero lead picks always-update. Score only the original live calls.
        current = histories[i][0].original
        costs = {name: ((totals["both"] > 0) - (lead > 0)) * current.vs_updated
                 for name, lead in totals.items()}
        yield current.month, totals, costs


def report(panel):
    windows = (36, 48, 60)
    for label, histories in paths(panel, horizon=len(panel[ALL]), partial=True):
        for span in windows:
            rows = list(compare(histories, span))
            print(label, span, len(rows), rows[0][0], "through", rows[-1][0])
            for name in ("choices", "values", "neither"):
                changes = [m for m, t, _ in rows if (t[name] > 0) != (t["both"] > 0)]
                costs = [c[name] for _, _, c in rows]
                print(name, "rule changes / added MAE", len(changes), round(mean(costs), 5))
                print("Nonzero costs", [(m, round(c[name], 5)) for m, _, c in rows if c[name]])
                if name == "neither":
                    continue
                delta = [c[name] - c["neither"] for _, _, c in rows]
                bounds = block_interval(delta, 12, draws=50000, scale=1,
                                        comparisons=2 * 2 * len(windows))
                print("Added MAE vs rebuilding both / adjusted bounds",
                      *(round(x, 5) for x in (mean(delta), *bounds)))


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as archive, archive.open("36100491.csv") as f:
        report(industry_vintages(f, (ALL, GOODS, SERVICES)))
