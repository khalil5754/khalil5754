"""Forecast the next decision from the rate history available at issue time."""

from itertools import pairwise
from math import log

from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from baseline import moves, read_rates
from evaluation import folds
from fetch_releases import ROOT


def features(history):
    changes = [0, 0]
    for (_, previous), (_, rate) in pairwise(history):
        changes.append(rate - previous)
        yield rate, changes[-1], changes[-2], changes[-3]


def forecast(history):
    rows = list(features(history))
    # Each row predicts the following move. The last row has no label yet.
    labels = [move for _, move in moves(history)][1:]
    model = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=1000))
    model.fit(rows[:-1], labels)
    probabilities = model.predict_proba(rows[-1:])[0]
    return dict(zip(model.classes_, probabilities, strict=True))


def replay(rates):
    positions = {day: i for i, (day, _) in enumerate(rates)}
    outcomes = dict(moves(rates))
    for _, issued, target in folds(day for day, _ in rates):
        history = rates[:positions[issued] + 1]
        yield target, forecast(history), outcomes[target]


if __name__ == "__main__":
    calls = list(replay(read_rates(ROOT / "decisions.csv")))
    print("Decision     Cut    Hold   Hike   Actual")
    for day, p, actual in calls:
        print(f"{day}   {p['cut']:.3f}  {p['hold']:.3f}  {p['hike']:.3f}  {actual}")
    loss = -sum(log(p[y]) for _, p, y in calls) / len(calls)
    print(f"Mean log loss over {len(calls)} decisions = {loss:.4f}")
