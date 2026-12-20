// Run with Node 24+. The scoring code imports the original, unchanged simulator.
import { phase, rush, streetcar } from "./king-model.ts";
import { timetable } from "./king-data.ts";

export type Observation = {
  day: string;
  start: number;
  end: number;
  early: number;
  listed: number;
  john?: number;
  station?: number;
};
const sum = (a: number[]) => a.reduce((x, y) => x + y, 0);
const mean = (a: number[]) => sum(a) / a.length;
const sort = (a: number[]) => a.slice().sort((a, b) => a - b);
const round = (x: number) => Math.round(x * 10) / 10;
export function predict(start: number) {
  const pm = timetable.reduce(
    (best, t, i) =>
      Math.abs(t[0] - start) < Math.abs(timetable[best][0] - start) ? i : best,
    0,
  );
  const cfg = { ...rush(pm), departure: phase(start, 0) };
  const duration = (limit: number) =>
    streetcar({ ...cfg, limit }, 16, 16, false).arrival - cfg.departure;
  return {
    model: duration(10),
    ordinary: duration(0),
    pace: timetable[pm][3] - timetable[pm][0],
  };
}

// Give every light the same wait in turn. Later offsets cannot change
// earlier arrivals. The all-red case reaches the upper bound with zero holds.
export function extreme(pm: number, wait: number) {
  const cfg = { ...rush(pm), limit: 0 };
  for (let i = 0; i < 6; i++) {
    const trip = streetcar(cfg);
    let at = trip.times[i];
    while (at > cfg.departure && trip.positions[at - 1] === trip.positions[at])
      at--;
    cfg.offsets![i] = phase(at + wait, 0);
  }
  return streetcar(cfg).arrival - cfg.departure;
}

// Maximum age of the younger car in any pair still in transit.
export function longestAge(rows: Observation[]) {
  let max = 0;
  for (const a of rows)
    for (const b of rows) {
      if (a === b || a.day !== b.day) continue;
      max = Math.max(max, Math.min(a.end, b.end) - Math.max(a.start, b.start));
    }
  return max;
}

export function scores(rows: Observation[]) {
  const pairs = rows.map((r) => ({
    ...predict(r.start),
    listed: r.listed,
    actual: r.end - r.start,
  }));
  function score(key: "listed" | "model" | "ordinary" | "pace") {
    const errors = pairs.map((r) => r[key] - r.actual);
    return {
      times: sort(pairs.map((r) => r[key])),
      bias: sum(errors),
      absolute: sum(errors.map(Math.abs)),
      within: errors.filter((x) => Math.abs(x) <= 60).length,
    };
  }
  return {
    actual: sort(pairs.map((r) => r.actual)),
    model: score("model"),
    ordinary: score("ordinary"),
    listed: score("listed"),
    pace: score("pace"),
  };
}

export function validate(rows: Observation[]) {
  const days = Array.from(new Set(rows.map((r) => r.day)))
    .sort()
    .map((day) => {
      const group = rows.filter((r) => r.day === day);
      return { day, overlap: longestAge(group), ...scores(group) };
    });
  // Paired day bootstrap. Preserve bunching, weight trips equally within
  // each replicate and do not claim that adjacent weekdays are independent.
  let state = 504;
  const gap = sort(
    Array.from({ length: 10000 }, () => {
      let diff = 0,
        n = 0;
      for (let j = 0; j < days.length; j++) {
        state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
        const d = days[Math.floor((days.length * state) / 4294967296)];
        diff += d.model.absolute - d.listed.absolute;
        n += d.actual.length;
      }
      return diff / n;
    }),
  );
  const sample = scores(rows);
  const bounds = timetable.map((_, i) => [extreme(i, 0), extreme(i, 44)]);
  const low = Math.min(...bounds.map((b) => b[0])),
    high = Math.max(...bounds.map((b) => b[1]));
  const changed = rows.filter((r) => r.start !== r.early).length;
  const early = mean(
    rows.map((r) => Math.abs(predict(r.early).model - (r.end - r.early))),
  );
  const late = rows.filter((r) => r.end - r.start > high).length;
  const longest = rows
    .filter((r) => r.station != null)
    .map((r) => [
      r.start,
      r.john!,
      r.station!,
      r.end,
      r.start + predict(r.start).model,
    ]);
  return {
    days,
    low,
    high,
    late,
    changed,
    early: round(early),
    longest,
    gap: [round(gap[249]), round(gap[9749])],
    fasterThanBoth: sample.actual.filter((x) => x < low).length,
  };
}
