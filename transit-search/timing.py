"""Kepler Part II. Save with transits.py and transit-stars.csv.
Run python timing.py [FITS cache directory] in that folder. Same packages as transits.py.
The original experiment, python transits.py, can populate the FITS cache first.
"""

import csv
import json
from pathlib import Path

import numpy as np
import torch
import transits as lab

hours = np.arange(-6, 7) / 2
with open("transit-stars.csv") as f:
    stars = list(csv.DictReader(f))


def names(group):
    return [s["kic"] for s in stars if s["split"] == group]


def test_windows():
    # Keep the same transits at all offsets. The comparison stays half an
    # orbit after the listed time, irrespective of the timing error.
    events, controls, hosts = [], [], []
    for s in stars:
        if s["split"] != "test":
            continue
        data = lab.read(s["kic"], 6)
        p, epoch = float(s["period"]), float(s["epoch"])
        t = data[0]
        cycles = np.arange(
            np.ceil((t[0] - epoch) / p), np.ceil((t[-1] - epoch) / p)
        )
        centers = epoch + cycles * p
        off, valid = lab.windows(data, centers + p / 2)
        series = []
        for hour in hours:
            x, ok = lab.windows(data, centers + hour / 24)
            valid &= ok
            series.append(x)
        events.append(np.array(series)[:, valid, :])
        controls.append(off[valid])
        hosts += [s["name"]] * int(valid.sum())
    return np.concatenate(events, axis=1), np.concatenate(controls), hosts


def fit(seed, jitter, events, controls, hosts):
    # Same random draws within a pair, down to the initial network weights.
    lab.rng = np.random.default_rng(seed)
    torch.manual_seed(seed)
    model = lab.train(names("train"), jitter)
    calibration = np.concatenate(
        [lab.random_windows(lab.read(k, 5), 512) for k in names("calibrate")]
    )
    cut = np.quantile(lab.scores(model, calibration), 0.99, axis=0)
    on = np.array([lab.scores(model, x) > cut for x in events])
    off = lab.scores(model, controls) > cut
    print(seed, jitter, on.sum(1).T.tolist(), off.sum(0).tolist(), flush=True)
    return dict(
        seed=seed,
        jitter=jitter,
        cut=cut.tolist(),
        flags=on.sum(1).T.tolist(),
        controls=off.sum(0).tolist(),
        per_star={
            star: on[:, np.array(hosts) == star, 1].sum(1).tolist()
            for star in sorted(set(hosts))
        },
    )


if __name__ == "__main__":
    events, controls, hosts = test_windows()
    # A single observed window for the article, scaled but before clipping.
    example = events[:, hosts.index("Kepler-8 b"), :].round(4).tolist()
    results = dict(hours=hours.tolist(), n=len(hosts), example=example, runs=[])
    for seed in [444, 445, 446]:
        for jitter in [0.4, 3.0]:
            results["runs"].append(fit(seed, jitter, events, controls, hosts))
    Path("transit-timing.json").write_text(
        json.dumps(results, separators=(",", ":"))
    )
