"""Check each decision against the target printed in its own release."""

import re
from fractions import Fraction

from baseline import read_rates
from fetch_releases import ROOT
from statements import corpus

TARGET = re.compile(
    r"target for the overnight rate (?:by \d+ basis points )?(?:at|to) "
    r"(?:the effective lower bound of )?"
    r"((?:\d+ *)?(?:[¼½¾]|[123]/4|1/2)|\d+(?:\.\d+)?) *(?:%|per ?cent\b)"
)
QUARTERS = {"¼": 25, "½": 50, "¾": 75}


def announced_bp(text):
    match = TARGET.search(text.split("\n", 1)[0])
    if not match:
        raise ValueError("Missing overnight target in opening paragraph")
    value = match[1]
    if value[-1] in QUARTERS:
        return 100 * int(value[:-1].strip() or "0") + QUARTERS[value[-1]]
    bp = 100 * sum(Fraction(part) for part in value.split())
    if bp.denominator != 1:
        raise ValueError(f"Fractional basis points in {value}")
    return int(bp)


def check_targets(rates, releases):
    for (day, expected), release in zip(rates, releases, strict=True):
        if release["date"] != day.isoformat():
            raise ValueError(f"{day}: wrong statement date")
        actual = announced_bp(release["text"])
        if actual != expected:
            raise ValueError(f"{day}: statement says {actual} bp, CSV says {expected} bp")


if __name__ == "__main__":
    rates = read_rates(ROOT / "decisions.csv")
    check_targets(rates, corpus())
    print(f"Matched {len(rates)} targets to dated statements.")
