"""Score the same holds using scheduled departures at each later 45A stop."""

import sys
from bisect import bisect_left
from collections import defaultdict
from fractions import Fraction
from zipfile import ZipFile

from crowding import Impact, expected, last_profitable_load
from dispatch import decisions
from downstream import CAP, connections, extra_wait, select
from kipling import active_services, northbound_45a, rows, seconds, station_stops
from service_days import snapshots
from walk_bounds import policies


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


def hold_gaps(sample, buses, times):
    # Keep the original five-arrivals-per-minute selection fixed.
    for hold in select(connections(**sample), buffer=15, per_minute=5):
        calls = buses[hold[0]]
        if len({stop for _, stop, _ in calls}) != len(calls):
            raise ValueError("Cannot assign a stop share to repeated visits")
        yield hold, list(intervals(calls, times))


def clock(bus):
    return f"{bus // 3600:02}:{bus // 60 % 60:02}"


def demand_bounds(hold, gaps, k):
    """Worst and best outcomes when no stop gets more than 1/k of arrivals."""
    if not isinstance(k, int) or not 1 <= k <= len(gaps):
        raise ValueError("Need a feasible whole number of stops")
    # For any delay d, a stop's cost per arrival is proportional to
    # d * (before - after + d). The same ordering works for both walks.
    # Moving demand to a costlier stop until it hits the cap gives the
    # minimum saving. With a 1/k cap this fills exactly k stops.
    ranked = sorted(gaps, key=lambda pair: pair[0] - pair[1])
    return expected(hold, ranked[-k:]), expected(hold, ranked[:k])


def report_bounds(cases):
    print("Date / departure / max stop share / min and max minutes saved at 45 aboard"
          " / min and max last profitable load")
    varied = 0
    for day, hold, gaps in cases:
        if len({a - b for a, b in gaps}) == 1:
            continue
        varied += 1
        for k in sorted({1, 5, 10, 20, len(gaps)}):
            if k <= len(gaps):
                bounds = demand_bounds(hold, gaps, k)
                print(day, clock(hold[0]), f"1/{k}",
                      *(round(float(item.net(45) / 60), 2) for item in bounds),
                      *(last_profitable_load([item]) for item in bounds))
    print("Sensitive to where people wait", varied, "of", len(cases))


def walk_impacts(hold, deadline, gaps, min_rate=0):
    """Keep the deadline fixed. Allow any split of min_rate to five arrivals/min."""
    if not gaps or not 0 < deadline <= CAP - 3 or not 0 <= min_rate <= 5:
        raise ValueError("Check later stops, door deadline and demand range")
    _, wait, _, after = hold
    # Cost is linear in demand. Put all riders at the costliest stop.
    # When even that stop benefits from a hold, fewer arrivals are worse.
    before_stop, after_stop = max(gaps, key=lambda pair: pair[0] - pair[1])
    for ready in range(wait, wait + 21):
        caught = ready <= deadline
        delay = ready + 3 if caught else deadline
        gain = 2 * (after - delay) if caught else 0
        unit = extra_wait(before_stop, after_stop, delay, Fraction(1))
        yield Impact(gain, max(min_rate * unit, 5 * unit), delay)


def safe_load(impacts):
    """Each walk must pay for itself. Averaging could hide a failed transfer."""
    limits = [last_profitable_load([item]) for item in impacts]
    return None if None in limits else min(limits)


def report_screen(trips):
    print("Range-only holds / later stops / last profitable load at 5 and at 0-5"
          " arrivals per minute / worst passenger-minutes at 30 aboard")
    screens = []
    for day, hold, deadline, gaps in trips:
        fixed = list(walk_impacts(hold, deadline, gaps, min_rate=5))
        variable = list(walk_impacts(hold, deadline, gaps))
        screens.append(variable)
        print(day, clock(hold[0]), len(gaps), safe_load(fixed), safe_load(variable),
              *(round(float(min(i.net(30) for i in group) / 60), 2)
                for group in (fixed, variable)))
    print("Aboard / fixed holds / worst minutes / kept after load check / worst minutes")
    for n in (30, 35, 40):
        floors = [min(i.net(n) for i in group) for group in screens]
        kept = [f for f in floors if f > 0]
        print(n, len(floors), round(float(sum(floors) / 60), 2),
              len(kept), round(float(sum(kept) / 60), 2))


if __name__ == "__main__":
    samples = snapshots()
    cases = []
    candidates = list(decisions())
    holds = {key: hold for key, hold, _ in candidates}
    planned = {key: rules["Range only"][0] for key, rules in policies(candidates)
               if rules["Range only"][0]}
    trips = []
    print("Date / departure / stops / minutes saved at 30 and 45 aboard"
          " / last profitable load (station then stop gaps for each)")
    with ZipFile(sys.argv[1]) as archive:
        for day, buses, times in schedules(archive, samples):
            for (date, bus), deadline in planned.items():
                if day == date:
                    trips.append((day, holds[day, bus], deadline, list(intervals(buses[bus], times))))
            for hold, gaps in hold_gaps(samples[day], buses, times):
                cases.append((day, hold, gaps))
                original, local = expected(hold), expected(hold, gaps)
                scores = [round(float(item.net(n) / 60), 2)
                          for n in (30, 45) for item in (original, local)]
                print(day, clock(hold[0]), len(gaps), *scores, last_profitable_load([original]),
                      last_profitable_load([local]))
    report_bounds(cases)
    if len(trips) != len(planned):
        raise ValueError("Incomplete coverage of planned holds")
    report_screen(trips)
