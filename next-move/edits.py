"""Compare the discussion in consecutive releases using short phrases."""

import argparse
import re
from collections import Counter
from datetime import date
from itertools import pairwise

from statements import corpus


def phrases(text):
    # Leave the opening decision to the rate-history baseline.
    paragraphs = text.split("\n\n")[1:]
    if not any(p.strip() for p in paragraphs):
        raise ValueError("Missing policy discussion")
    counts = Counter()
    for paragraph in paragraphs:
        for clause in re.split(r"(?<!\d)\.|\.(?!\d)|[!?;:]", paragraph):
            words = re.findall(r"\d+(?:\.\d+)?%?|[^\W\d_]+", clause.casefold())
            counts.update(" ".join(group) for group in zip(words, words[1:], words[2:]))
    return counts


def edits(releases):
    for previous, current in pairwise(releases):
        start = date.fromisoformat(previous["date"])
        end = date.fromisoformat(current["date"])
        if start >= end:
            raise ValueError("Releases must be in chronological order")
        before = phrases(previous["text"])
        after = phrases(current["text"])
        yield start, end, after - before, before - after


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("date", type=date.fromisoformat)
    args = parser.parse_args()
    for start, end, added, removed in edits(corpus()):
        if end == args.date:
            print(f"{start} to {end}")
            for sign, changes in [("+", added), ("-", removed)]:
                for phrase, count in changes.items():
                    print(sign, count, phrase)
            break
    else:
        parser.error("Choose a decision date with a preceding statement.")
