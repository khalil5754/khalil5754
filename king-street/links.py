"""Read saved TransSee Link Times reports. Python 3.11+, standard library.
See README for the public report links. This script only reads local files.
The output is an intermediate file. Publish the summary from generate.ts.
"""
import datetime as dt
import html
import json
from pathlib import Path
import re
import sys

folder = Path(sys.argv[1])
days = [str(dt.date(2026, 11, 30) + dt.timedelta(days=i))
        for i in range(19) if i % 7 < 5]


def clean(cell):
    return " ".join(html.unescape(re.sub("<[^>]+>", " ", cell)).split())


def parse(name, day, destination):
    text = (folder / name).read_text(encoding="utf-8")
    assert f"Spadina Ave East Side on King St West → {destination}" in clean(text)
    # 17:00 Toronto = 22:00 UTC for the entire study period.
    zero = dt.datetime.fromisoformat(day + "T22:00:00+00:00")
    for row in re.findall("<tr>(.*?)</tr>", text, re.S):
        if "trippath?" not in row:
            continue
        key = re.search(r"id=(\d+)", row)[1]
        cells = [clean(c) for _, c in re.findall(r"<(\w+)\b[^>]*>(.*?)</\1>", row, re.S)]
        assert len(cells) >= 5
        if not 4400 <= int(cells[1]) <= 4663:
            continue
        assert len(cells) == 8 and cells[7].startswith("East")
        stamps = re.findall('datetime="(.*?)"', row)
        start, end = [int((dt.datetime.fromisoformat(s) - zero).total_seconds())
                      for s in stamps]

        def seconds(value):
            m, s = map(int, value.split(":"))
            return 60 * m + s

        assert end > start and end - start == seconds(cells[4])
        yield key, start, end, seconds(cells[5])


def checkpoint(name, dest):
    return {(k, start): end for k, start, end, _ in parse(name, "2026-12-04", dest)}


john = checkpoint("split11183.html", "John St East Side")
station = checkpoint("split11181.html", "University Ave East Side")
rows = []
for day in days:
    groups = {}
    for k, start, end, listed in parse(day + ".html", day, "Bay St East Side"):
        if k not in groups:
            groups[k] = []
        groups[k].append((start, end, listed))
    for k, items in groups.items():
        assert len({x[1] for x in items}) == 1
        start, end, listed = max(items)
        if -3600 <= start < 7200:
            row = dict(day=day, start=start, end=end, listed=listed, early=min(items)[0])
            if day == "2026-12-04" and start >= 3600 + 27 * 60:
                row.update(john=john[k, start], station=station[k, start])
                assert start < row["john"] < row["station"] < end
            rows.append(row)
print(json.dumps(sorted(rows, key=lambda r: (r["day"], r["start"]))))
