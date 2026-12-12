"""Score four energy plans and draw the hourly replay for July 14."""
import argparse
import csv
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent


def score(rows, key, ratio):
    gaps = [float(r["mwh"]) - float(r[key]) for r in rows]
    short = mean(max(x, 0) for x in gaps)
    extra = mean(max(-x, 0) for x in gaps)
    return mean(map(abs, gaps)), sum(x > 0 for x in gaps), ratio * short + extra


def draw(rows):
    day = [r for r in rows if r["time"].startswith("2026-07-14")]
    assert len(day) == 24
    fields = [("mwh", "Meter readings", "#75edce"), ("weather", "Forecast", "#75a6ff"),
              ("typical", "Typical hour", "#ffb77b")]
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 341" '
           'font-family="sans-serif" font-size="15" fill="#cfdaec">',
           '<rect width="760" height="341" rx="12" fill="#0b151e"/>',
           '<text x="24" y="32" font-size="18">July 14, 2026 · MWh</text>']

    def y(mwh):
        return 284 - (mwh - 400) * .18

    for tick in range(400, 1601, 300):
        out.append(f'<text x="18" y="{y(tick)+5}">{tick:,}</text>'
                   f'<path d="M65 {y(tick)}H732" stroke="#273547"/>')
    for hour in [0, 6, 12, 18, 23]:
        out.append(f'<text x="{65+29*hour}" y="315" text-anchor="middle">{hour:02}:00</text>')
    for i, (field, title, c) in enumerate(fields):
        points = " ".join(f"{65+29*h},{y(float(r[field])):.1f}" for h, r in enumerate(day))
        out.append(f'<text x="{342+i*138}" y="32" fill="{c}">{title}</text>'
                   f'<polyline fill="none" stroke-width="3" stroke="{c}" points="{points}"/>')
    (ROOT / "july-14.svg").write_text("\n".join(out + ["</svg>"]), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ratio", type=float, default=9, help="Shortfall cost per MWh relative to excess")
    parser.add_argument("--hot", action="store_true", help="Only hours forecast at 25 C or higher")
    args = parser.parse_args()
    if not 0 < args.ratio < float("inf"):
        parser.error("Use a finite, positive ratio")
    with (ROOT / "toronto-forecast.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    draw(rows)
    sample = [r for r in rows if not args.hot or float(r["temp"]) >= 25]
    print(f"{len(sample):,} hours. A shortfall costs {args.ratio:g} times as much as excess.")
    print("plan        MAE (MWh)  hours short  loss/hour")
    for key in ["typical", "weather", "q90", "high"]:
        mae, short, loss = score(sample, key, args.ratio)
        print(f"{key:10}  {mae:9.2f}  {short:11,}  {loss:9.2f}")
