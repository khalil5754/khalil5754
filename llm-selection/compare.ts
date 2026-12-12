import { readFileSync, writeFileSync } from "node:fs";
import assert from "node:assert/strict";
import {
  equal,
  interval,
  regions,
  robust,
  ranking,
  colors,
  polygons,
  value,
  type Benchmark,
} from "./selection.ts";

const { models, intervals }: Benchmark = JSON.parse(
  readFileSync("llm-benchmark.json", "utf8"),
);
const cap = Math.round(Number(process.argv[2] ?? 5) * 100);
if (!Number.isFinite(cap) || cap < 78)
  throw Error("Use a budget of at least $0.78");
const rows = ranking(models, equal, cap);
const areas = regions(models, cap);
assert(Math.abs(areas.reduce((sum, r) => sum + r.share, 0) - 1) < 1e-8);
for (const { model, vertices } of areas) {
  for (const w of vertices) {
    for (const rival of models.filter((m) => m.cents <= cap)) {
      assert(value(model, w) >= value(rival, w) - 1e-7);
    }
  }
}
const fixed = rows.find((r) => r.eligible)!;
const hedge = robust(rows);
console.table(
  rows
    .filter((r) => r.eligible)
    .map(({ model, score, regret }) => ({
      model: model.name,
      USD: (model.cents / 100).toFixed(2),
      mean: score.toFixed(2),
      worstGap: regret.toFixed(2),
      area:
        (
          (areas.find((r) => r.model.id === model.id)?.share ?? 0) * 100
        ).toFixed(2) + "%",
    })),
);
console.log("Smallest worst-case gap:", hedge.model.name);
if (fixed.model !== hedge.model) {
  const p = interval(intervals, fixed.model.id, hedge.model.id);
  console.log(
    "Equal-weight leader minus minimax pick, individual 95% paired interval:",
    p.lo.toFixed(2),
    "to",
    p.hi.toFixed(2),
  );
}
if (cap === 500) {
  assert.equal(fixed.model.name, "GPT-6.3 Astra");
  assert.equal(hedge.model.name, "Muse Ember 1.1");
  assert.equal(areas.length, 3);
  assert(!areas.some((r) => r.model === hedge.model));
}
const legend = areas
  .map(
    ({ model, share }, i) =>
      `<g transform="translate(390 ${104 + i * 35})"><circle r="6" fill="${colors[model.id]}"/><text x="17" y="5">${model.name}</text><text x="310" y="5" text-anchor="end">${(100 * share).toFixed(1)}%</text></g>`,
  )
  .join("");
writeFileSync(
  "budget-" + cap + ".svg",
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 740 342" font-family="sans-serif" fill="#e8f1ff" font-size="17"><rect width="740" height="342" rx="12" fill="#0b151e"/>
<g transform="translate(10 10)">${polygons(models, cap)}<text x="180" y="15" text-anchor="middle">Honesty</text><text x="22" y="310">Restraint</text><text x="338" y="310" text-anchor="end">Conviction</text><circle cx="180" cy="199.33" r="7" stroke="white" stroke-width="3" fill="#091522"/></g>
<text x="385" y="61" font-weight="bold">Share of area at $${(cap / 100).toFixed(2)} USD</text>${legend}<text x="385" y="311" font-size="15">The dot gives each score equal weight.</text></svg>\n`,
);
