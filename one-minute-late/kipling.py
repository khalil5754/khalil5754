"""What does a one-minute delay cost on the way from Line 2 to the 45A?"""

import csv
import sys
import json
from pathlib import Path
from bisect import bisect_left
from collections import defaultdict
from datetime import datetime
from io import TextIOWrapper
from statistics import median
from zipfile import ZipFile


def seconds(clock):
    h, m, s = map(int, clock.split(":"))
    return 3600*h + 60*m + s


def timetable(z, day):
    return timetables(z, [day])[day]


def rows(z, name):
    with z.open(name + ".txt") as f:
        yield from csv.DictReader(TextIOWrapper(f, encoding="utf-8-sig"))


def active_services(z, days):
    calendar = list(rows(z, "calendar"))
    active = {}
    for day in days:
        weekday = datetime.strptime(day, "%Y%m%d").strftime("%A").lower()
        active[day] = {r["service_id"] for r in calendar
                       if r["start_date"] <= day <= r["end_date"] and r[weekday] == "1"}
    for r in rows(z, "calendar_dates"):
        if r["date"] in active:
            services = active[r["date"]]
            change = services.add if r["exception_type"] == "1" else services.discard
            change(r["service_id"])
    return active


def station_stops(z):
    return {r["stop_id"] for r in rows(z, "stops")
            if r["stop_name"].split(" - ")[0] == "Kipling Station"}


def northbound_45a(r):
    return r["route_id"] == "45" and "45A Kipling towards Steeles" in r["trip_headsign"]


def timetables(z, days):
    """Read stop times once, then assemble each date from its active services."""
    active = active_services(z, days)
    stops = station_stops(z)
    trains, buses = {}, {}
    for r in rows(z, "trips"):
        if r["route_id"] == "2" and r["trip_headsign"].endswith("Kipling Station"):
            trains[r["trip_id"]] = r["service_id"]
        if northbound_45a(r):
            buses[r["trip_id"]] = r["service_id"]

    arrivals, departures = defaultdict(list), defaultdict(list)
    for r in rows(z, "stop_times"):
        if r["stop_id"] not in stops:
            continue
        trip = r["trip_id"]
        if trip in trains and r["drop_off_type"] != "1":
            arrivals[trains[trip]].append(seconds(r["arrival_time"]))
        if trip in buses and r["pickup_type"] != "1":
            departures[buses[trip]].append(seconds(r["departure_time"]))
    result = {}
    for day, services in active.items():
        a = sorted(t for s in services for t in arrivals[s])
        b = sorted(t for s in services for t in departures[s])
        if not a or not b:
            raise ValueError(f"Check the date, route names and stops for {day}")
        result[day] = a, b
    return result


def penalty(arrival, departures, walk, delay):
    """Extra seconds until bus departure. None means no later service in this feed."""
    i = bisect_left(departures, arrival + walk)
    j = bisect_left(departures, arrival + walk + delay)
    if i == len(departures):
        raise ValueError("No feasible baseline connection")
    return None if j == len(departures) else departures[j] - departures[i]


def report(arrivals, departures):
    print(len(arrivals), "arrivals,", len(departures), "departures")
    for minutes in (2, 3, 4):
        walk = minutes * 60
        eligible = [t for t in arrivals if t + walk <= departures[-1]]
        costs = [penalty(t, departures, walk, 60) for t in eligible]
        missed = [n for n in costs if n]
        print(minutes, "min walk,", len(eligible), "eligible,", len(missed),
              "later buses,", costs.count(None), "lost last bus")
        if missed:
            t = eligible[costs.index(max(missed))]
            i = bisect_left(departures, t + walk)
            print("Worst transfer (seconds after midnight)", t, departures[i:i+2])


if __name__ == "__main__":
    if len(sys.argv) == 1:
        times = json.loads(Path(__file__).with_name("20261222.json").read_text())
        report(times["arrivals"], times["departures"])
        sys.exit()
    with ZipFile(sys.argv[1]) as z:
        arrivals, departures = timetable(z, sys.argv[2])
    report(arrivals, departures)
    with open(sys.argv[3], encoding="utf-8-sig") as f:
        incidents = [int(r["Min Delay"]) for r in csv.DictReader(f)
                     if r["Station"] == "KIPLING STATION" and r["Bound"] == "W"
                     and r["Line"] == "BD" and int(r["Min Delay"] or 0) > 0]
    print(len(incidents), "positive delay reports, median minutes", median(incidents))
