"""Score the same holds using scheduled departures at each later 45A stop."""

import sys
from bisect import bisect_left
from collections import defaultdict
from zipfile import ZipFile

from crowding import expected, last_profitable_load
from downstream import CAP, connections, select
from kipling import active_services, northbound_45a, rows, seconds, station_stops
from service_days import snapshots


def schedules(z, samples):
    active = active_services(z, samples)
    station = station_stops(z)
    services = {r["trip_id"]: r["service_id"] for r in rows(z, "trips")
                if northbound_45a(r)}
    calls = defaultdict(list)
    for r in rows(z, "stop_times"):
        if r["trip_id"] in services and r["pickup_type"] != "1":
            calls[r["trip_id"]].append((int(r["stop_sequence"]), r["stop_id"],
                                        seconds(r["departure_time"])))
    for day, ids in active.items():
        trips = (trip for key, trip in calls.items() if services[key] in ids)
        buses, times = index_stops(trips, station)
        if sorted(buses) != samples[day]["departures"]:
            raise ValueError(f"45A departures differ on {day}")
        yield day, buses, times


def index_stops(trips, station):
    buses = {}
    times = defaultdict(list)
    for trip in trips:
        ordered = sorted(trip)
        for i, (_, stop, departure) in enumerate(ordered):
            # A trip without pickup at Kipling can still serve later stops.
            times[stop].append(departure)
            if stop in station:
                if departure in buses:
                    raise ValueError("Ambiguous station departure")
                buses[departure] = ordered[i+1:]
    return buses, {stop: sorted(values) for stop, values in times.items()}


def intervals(calls, times):
    for _, stop, departure in calls:
        departures = times[stop]
        i = bisect_left(departures, departure)
        if not 0 < i < len(departures) - 1 or departures[i] != departure:
            raise ValueError(f"Missing neighbouring departures at {stop}")
        after = departures[i+1] - departure
        if after <= CAP:
            raise ValueError(f"Hold could change departure order at {stop}")
        yield departure - departures[i-1], after


def compare(sample, buses, times):
    # Keep the original five-arrivals-per-minute selection fixed.
    for hold in select(connections(**sample), buffer=15, per_minute=5):
        bus = hold[0]
        gaps = list(intervals(buses[bus], times))
        yield bus, len(gaps), expected(hold), expected(hold, gaps)


if __name__ == "__main__":
    samples = snapshots()
    print("Date / departure / stops / minutes saved at 30 and 45 aboard"
          " / last profitable load (station then stop gaps for each)")
    with ZipFile(sys.argv[1]) as archive:
        for day, buses, times in schedules(archive, samples):
            for bus, count, original, local in compare(samples[day], buses, times):
                clock = f"{bus // 3600:02}:{bus // 60 % 60:02}"
                scores = [round(float(item.net(n) / 60), 2)
                          for n in (30, 45) for item in (original, local)]
                print(day, clock, count, *scores, last_profitable_load([original]),
                      last_profitable_load([local]))
