"""Cross-check announcement targets against the Bank of Canada's daily series."""

import json
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen

from baseline import read_rates


def verify(rates, observations):
    for day, target in rates:
        # Friday announcements can take effect on Monday.
        row = next((r for r in observations if r["d"] > day.isoformat()), None)
        if not row or row["d"] > (day + timedelta(days=7)).isoformat():
            raise ValueError(f"{day}: missing daily data")
        observed = Decimal(row["V39079"]["v"]) * 100
        if observed != target:
            raise ValueError(f"{day}: expected {target} bp, found {observed} on {row['d']}")


if __name__ == "__main__":
    rates = read_rates(Path(__file__).with_name("decisions.csv"))
    start = rates[0][0]
    end = rates[-1][0] + timedelta(days=7)
    url = "https://www.bankofcanada.ca/valet/observations/V39079/json"
    with urlopen(f"{url}?start_date={start}&end_date={end}", timeout=30) as response:
        verify(rates, json.load(response)["observations"])
    print(f"Verified {len(rates)} targets against V39079.")
