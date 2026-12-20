"""Summarize the timing experiment offline, or refresh the table from timing.py."""

import argparse
import csv
import json
from pathlib import Path


def export():
    data = json.loads(Path("transit-timing.json").read_text())
    with open("timing.csv", "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["seed", "method", "pairs", "controls", *data["hours"]])
        for run in data["runs"]:
            if run["jitter"] == 0.4:
                writer.writerow([run["seed"], "mean", data["n"], run["controls"][0],
                                 *run["flags"][0]])
            writer.writerow([run["seed"], f'cnn-{run["jitter"]}', data["n"],
                             run["controls"][1], *run["flags"][1]])


def read(seed):
    with open("timing.csv", newline="") as f:
        rows = csv.DictReader(f)
        hours = rows.fieldnames[4:]
        methods = {r["method"]: r for r in rows if int(r["seed"]) == seed}
    return hours, methods


def draw(hours, methods):
    n = int(methods["mean"]["pairs"])
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 408" width="800" height="408">',
        '<title>Transits recovered as the viewing window shifts, seed 444</title>',
        '<rect width="800" height="408" rx="14" fill="#101e30"/>',
        '<g font-family="Arial,sans-serif" font-size="16" fill="#c6d6e7">',
        f'<text x="32" y="38" fill="white" font-size="21">Transits caught out of {n}</text>',
    ]
    for count in range(0, n + 1, 50):
        y = 330 - count
        svg.append(f'<path d="M62 {y}H630" stroke="#344458"/>')
        svg.append(f'<text x="49" y="{y + 5}" text-anchor="end">{count}</text>')
    for hour in hours:
        h = float(hour)
        if h.is_integer():
            label = f"{h:+g}h" if h else "On time"
            svg.append(f'<text x="{350 + 92*h}" y="369" text-anchor="middle">{label}</text>')
    for method, label, colour in [
        ("mean", "Mean", "#f7c76b"),
        ("cnn-0.4", "±24 min", "#ff907d"),
        ("cnn-3.0", "±3 hrs", "#64dfc4"),
    ]:
        row = methods[method]
        points = [(350 + 92*float(h), 330 - int(row[h])) for h in hours]
        coords = " ".join(f"{x},{y}" for x, y in points)
        svg.append(f'<polyline points="{coords}" fill="none" stroke="{colour}" stroke-width="3"/>')
        for x, y in points:
            svg.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{colour}"/>')
        value = row[hours[-1]]
        svg.append(f'<text x="643" y="{points[-1][1]+5}" fill="{colour}">{value} · {label}</text>')
    svg.append("</g></svg>")
    Path("timing.svg").write_text("\n".join(svg) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="rebuild timing.csv and timing.svg")
    args = parser.parse_args()
    if args.refresh:
        export()
        draw(*read(444))
    for seed in (444, 445, 446):
        hours, methods = read(seed)
        print(f"Seed {seed} | hours from catalogue time | control flags")
        print(" " * 9, " ".join(f"{float(h):5g}" for h in hours))
        for name, row in methods.items():
            print(f"{name:9}", " ".join(f"{row[h]:5}" for h in hours), "|", row["controls"])
