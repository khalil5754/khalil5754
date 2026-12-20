import assert from "node:assert/strict";
import test from "node:test";
import { predict, extreme, longestAge, scores } from "./score.ts";
import { timetable } from "./king-data.ts";
import { rush, streetcar } from "./king-model.ts";

test("A scheduled start reproduces the original rush-hour simulation", () => {
  timetable.forEach(([start], pm) => {
    const cfg = rush(pm);
    assert.equal(predict(start).model, streetcar(cfg).arrival - cfg.departure);
  });
  assert.equal(predict(5277).model, 508);
});

test("Even choosing the best and worst offsets leaves finite bounds", () => {
  for (let i = 0; i < timetable.length; i++) {
    assert.equal(extreme(i, 44) - extreme(i, 0), 264);
    const cfg = rush(i);
    for (let departure = 0; departure < 80; departure++) {
      const duration = streetcar({ ...cfg, departure }).arrival - departure;
      assert(duration >= extreme(i, 0) && duration <= extreme(i, 44));
    }
  }
  assert.equal(extreme(0, 44), 702);
  assert.equal(extreme(17, 0), 386);
});

const one = {
  day: "2026-12-04",
  start: 5277,
  early: 5277,
  end: 7237,
  listed: 512,
};
const two = { ...one, start: 5645, early: 5645, end: 7351, listed: 516 };

test("Two cars count only while both are travelling on the same day", () => {
  assert.equal(longestAge([one, two]), 1592);
  assert.equal(longestAge([one, { ...two, day: "2026-12-05" }]), 0);
  assert.equal(longestAge([one, { ...two, start: one.end }]), 0);
});

test("Scoring pairs before sorting preserves opposite errors", () => {
  const rows = [
    { ...one, end: one.start + 528 },
    { ...two, end: two.start + 508 },
  ];
  const result = scores(rows);
  assert.deepEqual(result.actual, result.model.times);
  assert.equal(result.model.bias, 0);
  assert.equal(result.model.absolute, 40);
});
