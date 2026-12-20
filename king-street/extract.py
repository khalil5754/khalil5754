"""Build the small King Street snapshot from four City of Toronto downloads.
Run with Python 3.11+. The catalog replaces old files. Keep the original
downloads in the cache for exact replication. Verify dates before updating.
Contains information licensed under the Open Government Licence - Toronto.
"""
import csv
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path
from urllib.request import urlopen

cache = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("downloads")
cache.mkdir(exist_ok=True)
api = "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/"
sources = {}


def download(slug, name):
    path = cache / name
    if not path.exists():
        with urlopen(api + "package_show?id=" + slug, timeout=45) as response:
            resources = json.load(response)["result"]["resources"]
        url = next(r["url"] for r in resources if r["name"] == name)
        with urlopen(url, timeout=120) as response:
            path.write_bytes(response.read())
    sources[slug] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


counts = download("traffic-volumes-at-intersections-for-all-modes",
                  "tmc_raw_data_2020_2029.csv")
inventory = download("traffic-signals-tabular", "Traffic Signal - 4326.csv")
logs = download("traffic-signal-timing", "Traffic Signal Timing")
schedule = download("ttc-routes-and-schedules", "TTC Routes and Schedules Data")
sites = {}
for row in csv.DictReader(inventory.open(encoding="utf-8-sig")):
    px = int(row["PX"])
    if px in [1152, 1320, 199, 77, 72, 61]:
        assert "KING ST W" in (row["MAIN_STREET"], row["SIDE1_STREET"])
        sites[px] = dict(px=px, mode=row["CONTROL_MODE"],
                         kingMain=row["MAIN_STREET"] == "KING ST W",
                         transit=row["TRANSIT_PREEMPT"] == "1", events=[])
corridor = [sites[k] for k in (1152, 1320, 199, 77, 72, 61)]
surveys = {}
with counts.open(encoding="utf-8-sig") as file:
    for r in csv.DictReader(file):
        if r["px"] not in {str(i) for i in sites} or "King St W" not in r["location_name"]:
            continue
        key = (int(r["px"]), r["count_date"], int(r["count_id"]))
        t = r["start_time"][11:16]
        if "15:45" <= t < "19:30":
            if key not in surveys:
                surveys[key] = {}
            assert t not in surveys[key]
            surveys[key][t] = [int(r[d + "_appr_cars_t"]) for d in "ns"]
expected = [f"{m//60:02}:{m%60:02}" for m in range(945,1170,15)]
for px, site in sites.items():
    key = max(k for k in surveys if k[0] == px and sorted(surveys[k]) == expected)
    site.update(date=key[1], survey=key[2], cars=[surveys[key][t] for t in expected])


def read_zip(path, filename):
    with zipfile.ZipFile(path) as z, z.open(filename) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))


# One partial day only. Keep distinct phase transitions, including concurrent phases.
for r in read_zip(logs, "traffic-signals-timing.csv"):
    px = int(r["TCS"])
    stamp = r["LAST_UPDATED"]
    assert stamp.startswith("2024-06-20T") and stamp.endswith("Z")
    if px in sites and "20" <= stamp[11:13] < "23":
        time = str(int(stamp[11:13]) - 16) + stamp[13:19]  # Toronto EDT, 12-hour clock
        event = [time, int(r["PHASE"]), r["PHASE_STATUS_TEXT"]]
        if event not in sites[px]["events"]:
            sites[px]["events"].append(event)
for site in corridor:
    site["events"].sort()

day = "20261222"  # Tuesday
active = {r["service_id"] for r in read_zip(schedule, "calendar.txt")
          if r["start_date"] <= day <= r["end_date"] and r["tuesday"] == "1"}
for r in read_zip(schedule, "calendar_dates.txt"):
    if r["date"] == day:
        (active.add if r["exception_type"] == "1" else active.discard)(r["service_id"])
trips = {r["trip_id"]: {} for r in read_zip(schedule, "trips.txt")
         if r["route_id"] == "504" and r["direction_id"] == "0"
         and r["service_id"] in active and "bus" not in r["trip_headsign"].lower()}
stops = ["15648", "15644", "15642", "15640"]
with zipfile.ZipFile(schedule) as z, z.open("stop_times.txt") as file:
    # Filter by trip before parsing the several million stop records.
    lines = io.TextIOWrapper(file, encoding="utf-8-sig")
    header = next(lines).strip().split(",")
    assert header[0] == "trip_id"
    relevant = (line for line in lines if line.partition(",")[0] in trips)
    for r in csv.DictReader(relevant, fieldnames=header):
        if r["stop_id"] in stops:
            h, m, s = map(int, r["arrival_time"].split(":"))
            assert r["arrival_time"] == r["departure_time"]
            trips[r["trip_id"]][r["stop_id"]] = (h - 17) * 3600 + m * 60 + s
runs = sorted([[a[s] for s in stops] + [int(k)] for k, a in trips.items()
               if all(s in a for s in stops) and -3600 <= a[stops[0]] < 7200])
assert runs and all(r[:4] == sorted(r[:4]) for r in runs)
print("// City of Toronto Open Data. Rebuild with extract.py. Times relative to 5 pm.")
print("export const corridor = [")
for site in corridor:
    print("  " + json.dumps(site) + ",")
print("];")
print("export const timetable = " + json.dumps(runs) + ";")
print("export const sourceHashes = " + json.dumps(sources, indent=2) + ";")
