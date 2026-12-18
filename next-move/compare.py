"""Replay the same announcements with and without policy language."""

from math import log

import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from baseline import moves, read_rates
from edits import edits, phrases
from evaluation import folds
from fetch_releases import ROOT
from rate_model import features, forecast
from statements import corpus


def documents(releases):
    releases = list(releases)
    for record, (_, day, added, removed) in zip(releases[1:], edits(releases), strict=True):
        counts = phrases(record["text"])
        for sign, changes in [("+", added), ("-", removed)]:
            counts.update({sign + phrase: n for phrase, n in changes.items()})
        yield day, counts


def with_text(history, docs):
    rates = list(features(history))
    labels = [move for _, move in moves(history)][1:]
    words = [docs[day] for day, _ in history[1:]]
    scaler = StandardScaler().fit(rates[:-1])
    language = make_pipeline(DictVectorizer(), TfidfTransformer()).fit(words[:-1])
    x = hstack([scaler.transform(rates), language.transform(words)], format="csr")
    model = LogisticRegression(C=1.0, max_iter=1000).fit(x[:-1], labels)
    return dict(zip(model.classes_, model.predict_proba(x[-1:])[0], strict=True))


def compare(rates, releases):
    docs = dict(documents(releases))
    if list(docs) != [day for day, _ in rates[1:]]:
        raise ValueError("Missing or misaligned policy discussion")
    outcomes = dict(moves(rates))
    for training, issued, day in folds(day for day, _ in rates):
        history = rates[:len(training) + 2]
        assert history[-1][0] == issued
        yield day, outcomes[day], outcomes[issued], forecast(history), with_text(history, docs)


def gain(losses):
    base, text = losses.mean(axis=-2).T
    return 100 * (1 - text / base)


def omit_one(losses):
    """Rescore the original forecasts without each meeting in turn."""
    if len(losses) < 2:
        raise ValueError("Need at least two meetings")
    return np.array([gain(np.delete(losses, i, axis=0)) for i in range(len(losses))])


def interval(losses, block):
    # Resample consecutive pairs of losses together, wrapping at the last meeting.
    n = len(losses)
    rng = np.random.default_rng(2025)
    starts = rng.integers(n, size=(10000, (n + block - 1) // block, 1))
    ids = ((starts + np.arange(block)) % n).reshape(len(starts), -1)[:, :n]
    return np.percentile(gain(losses[ids]), [2.5, 97.5])


if __name__ == "__main__":
    calls = list(compare(read_rates(ROOT / "decisions.csv"), corpus()))
    losses = []
    switches = caught = alarms = 0
    correct = np.zeros(4, dtype=int)
    print("Decision   Actual    Rates    Text   Loss saved")
    for day, actual, last, base, text in calls:
        a, b = -log(base[actual]), -log(text[actual])
        losses.append((a, b))
        guesses = ["hold", last, max(base, key=base.get), max(text, key=text.get)]
        switches += actual != last
        caught += actual != last and guesses[-1] == actual
        alarms += actual == last and guesses[-1] != last
        correct += [guess == actual for guess in guesses]
        print(f"{day} {actual:5}   {base[actual]:.4f}  {text[actual]:.4f}  {a-b:+.4f}")
    losses = np.array(losses)
    print("Correct (hold, repeat, rates, text)", correct)
    print("Text model caught", caught, "of", switches, "switches. False alarms", alarms)
    print("Mean losses", losses.mean(axis=0), "relative improvement (%)", gain(losses))
    print("Wins", sum(a > b for a, b in losses))
    for block in (4, 8):
        print("95% range (%) with block length", block, interval(losses, block))
    years = np.array([day.year for day, *_ in calls])
    for year in np.unique(years):
        print("Omit", year, gain(losses[years != year]))
    sensitivity = omit_one(losses)
    for i in (sensitivity.argmin(), sensitivity.argmax()):
        print(f"Omit {calls[i][0]} from scoring: {sensitivity[i]:+.2f}%")
