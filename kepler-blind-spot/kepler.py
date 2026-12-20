"""Count observable transits for every possible six-hour starting phase."""

import argparse
import csv
import re
from collections import Counter
from math import comb
from pathlib import Path
from urllib.request import urlopen

BASE = "https://archive.stsci.edu/pub/kepler/lightcurves/0100/010031470/"
START = 131.25  # BKJD, aligned to a six-hour boundary
N = 4 * 365 * 4
Q = set(range(1, 18)) - {7, 11, 15}


def observations(folder):
    import numpy as np
    from astropy.io import fits

    counts = np.zeros(N, dtype=int)
    seen = set()
    for path in sorted(folder.glob("kplr010031470-*_llc.fits")):
        with fits.open(path) as hdus:
            head = hdus[0].header
            quarter = head["QUARTER"]
            if not quarter:
                continue
            assert head["KEPLERID"] == 10031470 and quarter not in seen
            seen.add(quarter)
            data = hdus[1].data
            t = data["TIME"]
            keep = (
                np.isfinite(t)
                & np.isfinite(data["PDCSAP_FLUX"])
                & (data["SAP_QUALITY"] == 0)
            )
            bins = np.floor((t[keep] - START) * 4).astype(int)
            assert np.all((bins >= 0) & (bins < N))
            np.add.at(counts, bins, 1)
    assert seen == Q and counts.max() <= 13
    return counts


def rebuild(folder, download):
    if download:
        folder.mkdir(exist_ok=True)
        with urlopen(BASE, timeout=45) as response:
            files = re.findall(
                r'href="(kplr010031470-[0-9]+_llc\.fits)"', response.read().decode()
            )
        for name in files:
            path = folder / name
            if not path.exists():
                with urlopen(BASE + name, timeout=45) as response:
                    path.write_bytes(response.read())
    counts = observations(folder)
    with open("kepler.csv", "w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["start_bkjd", "clean_samples"])
        writer.writerows((START + i / 4, int(c)) for i, c in enumerate(counts))


def load_counts():
    counts = []
    with open("kepler.csv", newline="") as f:
        for i, row in enumerate(csv.DictReader(f)):
            count = int(row["clean_samples"])
            if float(row["start_bkjd"]) != START + i / 4 or not 0 <= count <= 13:
                raise ValueError(f"Invalid six-hour bin at index {i}")
            counts.append(count)
    if len(counts) != N:
        raise ValueError(f"Expected {N} bins, got {len(counts)}")
    return counts


def coverage(counts, period, minimum):
    """Return usable crossings per phase and the expected pass rate after shuffling."""
    mask = [c >= minimum for c in counts]
    hits = [sum(mask[i::period]) for i in range(period)]
    total, usable = len(mask), sum(mask)

    def chance(n):
        # Draw n distinct bins from the full record. At least three must be usable.
        return sum(
            comb(usable, k) * comb(total - usable, n - k) for k in range(3, n + 1)
        ) / comb(total, n)

    n, extra = divmod(total, period)
    # The first 'extra' phases get one more crossing before the record ends.
    baseline = (period - extra) * chance(n)
    if extra:
        baseline += extra * chance(n + 1)
    return hits, baseline / period


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=365, help="orbital period (180 to 480)")
    parser.add_argument("--minimum", type=int, default=6, help="clean readings per transit")
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--fits", type=Path, help="rebuild CSV from local MAST files")
    sources.add_argument("--download", action="store_true", help="fetch FITS and rebuild CSV")
    args = parser.parse_args()
    if not 180 <= args.days <= 480 or not 1 <= args.minimum <= 13:
        parser.error("Choose 180 to 480 days and a minimum of 1 to 13 readings.")
    if args.download or args.fits:
        rebuild(args.fits or Path("kepler-fits"), args.download)

    counts = load_counts()
    period = args.days * 4
    hits, baseline = coverage(counts, period, args.minimum)
    passed = sum(h >= 3 for h in hits)
    print(f"{args.days} days, at least {args.minimum} readings per transit")
    print(f"At least three usable transits: {passed}/{period} ({passed / period:.2%})")
    print(f"Expected after shuffling: {baseline:.2%}")
    print("Usable transits -> number of starts:", dict(sorted(Counter(hits).items())))
    if args.days == 365:
        # Subtract a day with wraparound at the start of the orbit.
        flips = [i for i, h in enumerate(hits) if h == 4 and hits[i - 4] == 0]
        print(f"Four to zero when moved a day earlier: {len(flips)}")
        for i in flips:
            for phase in ((i - 4) % period, i):
                print(f"Day {START + phase / 4:g}:", counts[phase::period])


if __name__ == "__main__":
    main()
