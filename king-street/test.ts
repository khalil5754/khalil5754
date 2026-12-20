import assert from "node:assert/strict";
import test from "node:test";
import {
  experiment,
  screen,
  streetcar,
  sweep,
  phase,
  signals,
} from "./king-model.ts";

const config = { departure: 48, limit: 10, demand: 520, seed: 504, only: -1 };

test("The University lead vanishes before Bay", () => {
  const e = experiment(config);
  assert.deepEqual(e.priority.holds, [{ index: 3, from: 148, seconds: 10 }]);
  assert.deepEqual(
    e.base.times.map((t, i) => t - e.priority.times[i]),
    [0, 0, 0, 35, 14, 0],
  );
  assert.equal(e.base.arrival, 269);
  assert.equal(e.priority.arrival, 269);
  assert.deepEqual([e.cost, e.affected, Math.max(...e.changes)], [706, 47, 53]);
  assert.equal(streetcar({ ...config, limit: 9 }).holds.length, 0);
});

test("A one-second extension can avoid a whole cycle downstream", () => {
  const e = experiment({ ...config, departure: 55 });
  assert.deepEqual(
    e.priority.holds.map((h) => h.seconds),
    [1, 1],
  );
  assert.deepEqual([e.saved, e.cost, e.affected], [80, 92, 20]);
});

test("Vehicles stay in order and clear King only on green", () => {
  for (const departure of [48, 55, 64]) {
    const e = experiment({ ...config, departure, demand: 760 });
    for (const { lane, before, after } of e.rows) {
      const light = lane.lights.find((l) => l.king);
      for (const [j, car] of after.entries()) {
        assert.equal(car.entry, before[j].entry);
        assert(car.exit >= before[j].exit);
        assert.equal(car.positions.length, car.exit - car.entry + 1);
        if (j) assert(car.exit > after[j - 1].exit);
        if (!light) continue;
        const i = car.positions.findIndex((x) => x > light.s);
        const t = car.entry + i - 1;
        const p = phase(t, signals[lane.index].offset);
        assert(p >= 40 && p < 76);
        for (const h of e.priority.holds) {
          if (h.index === lane.index)
            assert(t < h.from || t >= h.from + h.seconds + 4);
        }
      }
    }
  }
});

test("The sweep agrees with full replays and switching off priority changes nothing", () => {
  const all = sweep(config);
  for (const day of all) {
    const trip = experiment({ ...config, departure: day.departure }, false);
    assert.deepEqual([day.cost, day.saved], [trip.cost, trip.saved]);
  }
  assert(
    sweep({ ...config, limit: 0 }).every(
      (r) => !r.cost && !r.saved && !r.holds,
    ),
  );
  assert.equal(
    all.reduce((sum, t) => sum + t.cost, 0),
    8145,
  );
  assert.equal(
    all.reduce((sum, t) => sum + t.saved, 0),
    4255,
  );
});

test("A decision at Spadina never sees the eventual stop durations", () => {
  const all = sweep(config);
  const exact = screen(config, 0, all);
  assert.equal(exact.driverGain, 2203);
  assert.equal(exact.riderLoss, 0);
  const result = screen(config, 4, all);
  assert.deepEqual(result, {
    cases: 6480,
    skipped: 20,
    missed: 170,
    driverGain: 208251,
    riderLoss: 5940,
  });
  for (const row of all) {
    for (const j of [12, 16, 20])
      for (const y of [12, 16, 20]) {
        const cfg = { ...config, departure: row.departure };
        const detailed = streetcar(cfg, j, y);
        const fast = streetcar(cfg, j, y, false);
        assert.deepEqual(detailed.times, fast.times);
        assert.equal(detailed.arrival, fast.arrival);
      }
  }
});
import {
  rush,
  arrivalCosts,
  anchors,
  audit,
  clockPlan,
  sensitivity,
  origin,
  scheduled,
} from "./king-model.ts";
import { corridor, timetable } from "./king-data.ts";

test("Signal log supports three paired starts. No extra timing observations are imputed", () => {
  assert.deepEqual(
    anchors.map((site) => site.map((e) => e.offset)),
    [[], [], [23, 63], [], [28, 67, 67], [72, 69]],
  );
  assert.deepEqual(clockPlan(rush()), [40, 71, 23, 32, 28, 72]);
  assert.deepEqual(clockPlan(rush(6, true)), [40, 71, 63, 32, 67, 69]);
  assert.deepEqual(
    corridor.map((c) => c.transit),
    [true, true, true, false, true, false],
  );
});
test("Changing Bay reverses which scheduled trip saves the most", () => {
  for (const [offset, expected] of [
    [72, [68, 12]],
    [32, [5, 75]],
  ] as const) {
    const results = [6, 7].map((pm) => {
      const cfg = rush(pm);
      cfg.offsets![5] = offset;
      const full = experiment(cfg);
      assert.equal(full.saved, sensitivity(cfg)[5][offset]);
      assert.equal(full.cost, arrivalCosts(cfg, 1)[0].cost);
      return full.saved;
    });
    assert.deepEqual(results, expected);
  }
});
test("The City counts are inputs. Queueing shifts the number crossing within a bin", () => {
  const cfg = rush();
  const run = experiment(cfg);
  assert.deepEqual(
    audit(cfg, run).map((r) => [r.observed, r.model]),
    [
      [75, 80],
      [123, 118],
      [38, 36],
      [250, 258],
      [58, 62],
      [222, 214],
    ],
  );
  const costs = arrivalCosts(cfg)
    .map((a) => a.cost)
    .sort((a, b) => a - b);
  assert.deepEqual([costs[0], costs[25], costs[50]], [0, 32, 178]);
});
test("All scheduled trips retain their local clock, recorded path and paired arrivals", () => {
  assert.equal(timetable.length, 18);
  for (const [pm, trip] of timetable.entries()) {
    const cfg = rush(pm);
    assert.equal(origin(cfg) + scheduled(pm), trip[0]);
    const full = experiment(cfg);
    assert.equal(full.cost, sweep(cfg)[cfg.departure].cost);
    assert.equal(
      full.saved,
      streetcar({ ...cfg, limit: 0 }, 16, 16, false).arrival -
        streetcar(cfg, 16, 16, false).arrival,
    );
    assert(full.priority.holds.every((h) => corridor[h.index].transit));
    for (const row of full.rows) {
      assert(row.loss.every((d) => d >= 0));
      assert(
        row.before.every(
          (car, i) =>
            car.entry === row.after[i].entry &&
            car.positions.length === car.exit - car.entry + 1,
        ),
      );
    }
    const off = experiment({ ...cfg, limit: 0 }, false);
    assert.equal(off.saved + off.cost, 0);
  }
});
