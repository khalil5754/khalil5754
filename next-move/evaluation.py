"""Generate forecast dates and training dates without exposing future labels."""

from datetime import date

from baseline import read_rates
from fetch_releases import ROOT

FIRST = date(2022, 1, 26)
LAST = date(2025, 12, 10)


def folds(dates):
    """Yield training issue dates, current issue date and date to score."""
    dates = tuple(dates)
    if any(a >= b for a, b in zip(dates, dates[1:])):
        raise ValueError("Decision dates must increase strictly")
    # The first release has no preceding move or statement to compare with.
    for i in range(2, len(dates) - 1):
        if FIRST <= dates[i + 1] <= LAST:
            # The label for issue i-1 became known at today's announcement.
            yield dates[1:i], dates[i], dates[i + 1]


if __name__ == "__main__":
    dates = [day for day, _ in read_rates(ROOT / "decisions.csv")]
    print("Issued      Score on    Training examples")
    for training, issued, target in folds(dates):
        print(f"{issued}  {target}  {len(training)}")
