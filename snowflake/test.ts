import assert from "node:assert/strict";
import test from "node:test";
import { grow, histories, predict, score, theory } from "./snow-model.ts";

const h = histories.Dendrite;
test("no local noise gives six identical arms, pure noise ignores the weather", () => {
  const arms = grow(h, 0, 13);
  for (const arm of arms) assert.deepEqual(arm, arms[0]);
  assert.deepEqual(grow(h, 1, 42), grow(histories.Flat, 1, 42));
  assert.equal(theory(histories.Flat, 0.3).optimal, 0);
});

test("the hidden arm cannot change its own prediction", () => {
  const arms = grow(h, 0.3, 17);
  const before = predict(arms, 3);
  arms[3].fill(0);
  assert.deepEqual(before, predict(arms, 3));
});

test("permutation leaves the crossing unchanged, equal blending wins there", () => {
  const { crossing } = theory(h, 0);
  assert(Math.abs(theory(h.toReversed(), 0).crossing - crossing) < 1e-12);
  const risk = theory(h, crossing);
  assert(Math.abs(risk.flat - risk.matched) < 1e-12);
  assert(Math.abs(risk.optimal - 0.5) < 1e-12);
  assert(risk.mixed(0.5) < risk.flat);
});

test("mean errors over fresh seeds agree with the formulas", () => {
  for (const noise of [0.18, theory(h, 0).crossing, 1]) {
    const risk = theory(h, noise);
    const rows = Array.from({ length: 3000 }, (_, i) =>
      score(grow(h, noise, i), risk.optimal),
    );
    for (const key of ["matched", "flat", "mixed"] as const) {
      const actual = rows.reduce((sum, s) => sum + s[key], 0) / rows.length;
      const expected = key === "mixed" ? risk.mixed(risk.optimal) : risk[key];
      assert(Math.abs(actual - expected) < 0.001);
    }
  }
});
