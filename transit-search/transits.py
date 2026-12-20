"""Run beside transit-stars.csv: python transits.py [FITS cache directory]
Tested with Python 3.13, numpy 2.5.5, astropy 8.0.3, torch 2.15.0 CPU.
MAST Kepler DR25 long cadence. Target manifest freezes the sample and KOI ephemerides.
"""

import csv
import json
import sys
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import torch
from astropy.io import fits
from astropy.timeseries import BoxLeastSquares
from torch import nn

CACHE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("fits")
CACHE.mkdir(exist_ok=True)
SEED = 444
rng = np.random.default_rng(SEED)
torch.manual_seed(SEED)
torch.set_num_threads(2)
torch.use_deterministic_algorithms(True)
OFFSET = np.arange(-20, 21) / 48  # 41 samples over 20 hours
CORE = np.abs(OFFSET) <= 1.5 / 24
SIDE = np.abs(OFFSET) >= 4 / 24


def read(star, q):
    k = str(star).zfill(9)
    stamp = {5: "2010174085026", 6: "2010265121752"}[q]
    path = CACHE / f"{star}-{q}.fits"
    if not path.exists():
        url = f"https://archive.stsci.edu/pub/kepler/lightcurves/{k[:4]}/{k}/kplr{k}-{stamp}_llc.fits"
        with urlopen(url, timeout=45) as resp:
            path.write_bytes(resp.read())
    with fits.open(path) as hdus:
        assert (
            hdus[0].header["KEPLERID"] == int(star)
            and hdus[0].header["QUARTER"] == q
        )
        a = hdus[1].data
        t = a["TIME"].astype(float)
        f = a["PDCSAP_FLUX"].astype(float)
        ok = np.isfinite(t) & np.isfinite(f) & (a["SAP_QUALITY"] == 0) & (f > 0)
        t, f = t[ok], f[ok]
    # Two-day running median within each quarter. Keep downward outliers.
    lo, hi = np.searchsorted(t, [t - 1, t + 1])
    base = np.array([np.median(f[i:j]) for i, j in zip(lo, hi)])
    y = 1e6 * (f / base - 1)
    mad = 1.4826 * np.median(abs(y - np.median(y)))
    return t, y, mad


def windows(data, centers):
    t, y, mad = data
    grid = centers[:, None] + OFFSET
    i = np.searchsorted(t, grid).clip(1, len(t) - 1)
    nearest = np.minimum(abs(t[i] - grid), abs(t[i - 1] - grid))
    good = (
        (nearest.max(axis=1) < 0.032)
        & (grid[:, 0] >= t[0])
        & (grid[:, -1] <= t[-1])
    )
    x = np.interp(grid, t, y) / mad
    x -= np.median(x[:, SIDE], axis=1, keepdims=True)
    return x, good


def random_windows(data, n):
    t = data[0]
    centers = rng.uniform(t.min(), t.max(), 4 * n)
    x, good = windows(data, centers)
    assert good.sum() >= n
    return x[good][:n]


def train(stars, jitter_hours=0.4):
    train_x = []
    for star in stars:
        x = random_windows(read(star, 5), 512)
        duration = rng.uniform(2, 5, (len(x), 1))
        ingress = duration * rng.uniform(0.1, 0.4, (len(x), 1))
        depth = np.exp(rng.uniform(np.log(0.5), np.log(16), (len(x), 1)))
        time = OFFSET * 24 + rng.uniform(
            -jitter_hours, jitter_hours, (len(x), 1)
        )
        shape = np.clip((duration / 2 - np.abs(time)) / ingress, 0, 1)
        train_x.extend([x, x - depth * shape])
    xx = tensor(np.concatenate(train_x))
    labels = torch.tensor([0.0, 1.0]).repeat_interleave(512).repeat(len(stars))
    model = nn.Sequential(
        nn.Conv1d(1, 8, 5, padding=2),
        nn.ReLU(),
        nn.Conv1d(8, 16, 5, padding=2),
        nn.ReLU(),
        nn.MaxPool1d(2),
        nn.Flatten(),
        nn.Linear(320, 16),
        nn.ReLU(),
        nn.Linear(16, 1),
    )
    optimizer = torch.optim.Adam(model.parameters(), lr=0.002)
    for _ in range(10):
        for idx in torch.randperm(len(xx)).split(128):
            loss = nn.functional.binary_cross_entropy_with_logits(
                model(xx[idx]).flatten(), labels[idx]
            )
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
    return model.eval()


def tensor(x):
    return torch.tensor(x.clip(-20, 20), dtype=torch.float32).unsqueeze(1)


@torch.no_grad()
def scores(model, x):
    # Both get the same centered, scaled and clipped windows.
    xx = tensor(x)
    box = -xx[:, 0, CORE].mean(1).numpy()
    return np.stack([box, model(xx).flatten().numpy()], axis=1)


def search(data):
    t, y, mad = data
    bls = BoxLeastSquares(t, y)

    def fit(grid):
        r = bls.power(grid, np.array([2, 3, 4, 5]) / 24, oversample=10)
        best = np.argmax(r.power)
        return r.period[best], r.transit_time[best], r.duration[best]

    p, _, _ = fit(1 / np.linspace(1 / 11, 1 / 1.8, 8000))
    p, epoch, dur = fit(1 / (1 / p + np.linspace(-0.00009, 0.00009, 401)))
    return p, epoch, dur


def predictions(data, p, epoch, dur):
    t, y, mad = data
    times = (
        epoch
        + np.arange(np.ceil((t[0] - epoch) / p), np.ceil((t[-1] - epoch) / p))
        * p
    )
    x, valid = windows(data, times)
    inside = np.abs((t - epoch + p / 2) % p - p / 2) < dur / 2
    depth = np.mean(y[~inside]) - np.mean(y[inside])
    return x[valid], depth


def evaluate(model, cut, star, train_data, test_data):
    p, epoch, dur = search(train_data)
    item = dict(
        name=star["name"],
        kic=star["kic"],
        period=p,
        epoch=epoch,
        hours=dur * 24,
    )
    for q, data in enumerate([train_data, test_data], 5):
        x, depth = predictions(data, p, epoch, dur)
        item[str(q)] = dict(
            depth=depth,
            n=len(x),
            hits=(scores(model, x) > cut).sum(0).tolist(),
            noise=data[2],
            samples=len(data[0]),
        )
    if star["period"]:
        period = float(star["period"])
        anchor = float(star["epoch"])
        item.update(
            catalog=period, truth=anchor, match=bool(abs(p / period - 1) < 0.01)
        )
        # Same star, same quarter, centers half an orbit apart. Require both windows.
        t = test_data[0]
        tm = (
            anchor
            + np.arange(
                np.ceil((t[0] - anchor) / period),
                np.ceil((t[-1] - anchor) / period),
            )
            * period
        )
        on, a = windows(test_data, tm)
        off, b = windows(test_data, tm + period / 2)
        item["pairs"] = (
            np.stack(
                [scores(model, on[a & b]), scores(model, off[a & b])], axis=1
            )
            .round(5)
            .tolist()
        )
    return item


def main():
    with open("transit-stars.csv") as f:
        stars = list(csv.DictReader(f))
    names = lambda split: [s["kic"] for s in stars if s["split"] == split]
    model = train(names("train"))
    calibration = np.concatenate(
        [random_windows(read(k, 5), 512) for k in names("calibrate")]
    )
    cut = np.quantile(scores(model, calibration), 0.99, axis=0)
    result = dict(
        cut=cut.tolist(),
        stars=[],
        weights=[v.detach().flatten().tolist() for v in model.parameters()],
    )
    curves = {}
    for s in stars:
        if s["split"] in ("train", "calibrate"):
            continue
        data = [read(s["kic"], q) for q in [5, 6]]
        item = evaluate(model, cut, s, *data)
        print(
            s["name"],
            round(item["period"], 5),
            item.get("match"),
            len(item.get("pairs", [])),
            item["6"]["hits"],
            item["6"]["n"],
            flush=True,
        )
        result["stars"].append(item)
        curves[s["kic"]] = [
            [t.round(7).tolist(), y.round(3).tolist()] for t, y, _ in data
        ]
    test = [s for s in result["stars"] if "pairs" in s]
    paired = np.concatenate([s["pairs"] for s in test])
    pred = paired > cut
    print(
        "period matches",
        sum(s["match"] for s in test),
        "pairs",
        len(paired),
        "positive calls",
        pred.sum(0),
    )
    counts = np.array(
        [
            [len(s["pairs"]), *(np.array(s["pairs"])[:, 0, :] > cut).sum(0)]
            for s in test
            if s["pairs"]
        ]
    )
    boot = counts[rng.integers(0, len(counts), (10000, len(counts)))].sum(1)
    diff = (boot[:, 2] - boot[:, 1]) / boot[:, 0]
    result["interval"] = np.quantile(diff, [0.025, 0.975]).tolist()
    print("recall difference", result["interval"], "cuts", cut)
    for name, obj in [("transit-results", result), ("transit-curves", curves)]:
        Path(name + ".json").write_text(
            json.dumps(obj, separators=(",", ":"), allow_nan=False)
        )


if __name__ == "__main__":
    main()
