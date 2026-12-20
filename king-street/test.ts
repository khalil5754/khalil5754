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
