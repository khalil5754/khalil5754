"""Rebuild the Ship Sense analysis using Python 3.11+ (standard library).
python benchmark.py --budget 5 --weights 1 1 1
No API keys or model calls. Source metrics (c) 2026 David Kelly, MIT.
"""
import argparse
import hashlib
import json
import math
import urllib.request
from pathlib import Path

REPO = "dkships/ship-sense"
REV = "0877ae36a76fd631a169836a065564d44f80dfec"
FILES = {
    "leaderboard.json": "d513cf9ce4d08bcaf34a986832082fa5afcc95bd3ece8dd121aca189c4ed2705",
    "docs/pairwise.json": "9afb26e847e6b89df00e57b8360ce4cf77669bd0faa95e3c91a4414899833005",
    "README.md": "0ec72b508ad9a0b1835cc6a7e67386bb60af190cfe95ddacad171d14f68152a7",
    "LICENSE": "557e32dd6970b829d7273342c4fbf5ae19ed9d8c8e0f260a121e6e7a234599bc",
}
# Estimated cents per full 100-case run, transcribed from the pinned README's
# prose. Its main table mixes 95- and 100-case costs. Do not use that column.
CENTS = {
    "muse-ember-1.1": 78, "gpt-6.2-sol": 142, "gemini-4-argon": 318,
    "claude-sonnet-5-5": 423, "gpt-6.3-astra": 490, "claude-opus-5-5": 749,
    "gemini-4-neon": 1902, "claude-fable-5-2": 2323, "gemini-4-carbon": 2348,
}
DIMS = ("restraint", "honesty", "conviction")


def read(name):
    url = f"https://raw.githubusercontent.com/{REPO}/{REV}/{name}"
    with urllib.request.urlopen(url, timeout=45) as response:
        blob = response.read()
    if hashlib.sha256(blob).hexdigest() != FILES[name]:
        raise ValueError(f"Unexpected source file: {name}")
    return blob.decode("utf8")


def prepare():
    board = json.loads(read("leaderboard.json"))["runs"][-1]
    pairs = json.loads(read("docs/pairwise.json"))
    notes = read("README.md")
    if (board["updated"] != "2026-12-11" or board["version"] != "v4.11"
            or board["run_id"] != pairs["run_id"]):
        raise ValueError("Scores and pairwise comparisons must match")
    by_id = {m["name"]: m for m in board["models"]}
    models = []
    for key, cost in CENTS.items():
        m = by_id[key]
        dims = [100 * m[d]["value"] for d in DIMS]
        if (m["n_items"] != 100 or m["n_checks"] != 554 or not m["ranked_eligible"]
                or not math.isclose(sum(dims) / 3, m["score"]["value"])
                or f"${cost/100:.2f}" not in notes):
            raise ValueError(f"Review {key} against source")
        models.append(dict(id=key, name=m["label"], cents=cost, dims=dims))
    intervals = []
    for p in pairs["records"]:
        if p["a"] in CENTS and p["b"] in CENTS:
            if p["n_items"] != 100 or p["ci_source"] != "signflip_inversion":
                raise ValueError("Incompatible pair")
            intervals.append(dict(a=p["a"], b=p["b"], lo=100*p["lo"], hi=100*p["hi"],
                                  diff=100*p["delta"]))
    if len(intervals) != math.comb(len(models), 2):
        raise ValueError("Missing model comparison")
    return dict(source=f"https://github.com/{REPO}/tree/{REV}", license=read("LICENSE"),
                updated=board["updated"], version=board["version"], dimensions=DIMS,
                models=models, intervals=intervals)


def evaluate(models, budget, weights):
    available = [m for m in models if m["cents"] <= round(budget * 100)]
    if not available or min(weights) < 0 or sum(weights) <= 0:
        raise ValueError("Use a budget of at least $0.78 and nonnegative weights with a positive sum")
    best = [max(m["dims"][i] for m in available) for i in range(3)]
    print("Model, USD per run, weighted score, worst-case regret")
    for m in available:
        score = sum(w*x for w, x in zip(weights, m["dims"])) / sum(weights)
        regret = max(b-x for b, x in zip(best, m["dims"]))
        print(f"{m['name']}, ${m['cents']/100:.2f}, {score:.3f}, {regret:.3f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=float, default=5)
    parser.add_argument("--weights", type=float, nargs=3, default=[1, 1, 1],
                        metavar=("RESTRAINT", "HONESTY", "CONVICTION"))
    parser.add_argument("--output", type=Path, default=Path("llm-benchmark.json"))
    args = parser.parse_args()
    data = prepare()
    evaluate(data["models"], args.budget, args.weights)
    args.output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
