import { writeFileSync } from "node:fs";
import { crystal, firstSeed } from "./snow-art.ts";
import { grow, histories, score, theory } from "./snow-model.ts";

const [name = "Dendrite", level = "crossing", id = String(firstSeed)] =
  process.argv.slice(2);
if (!Object.hasOwn(histories, name))
  throw Error("Choose Dendrite, Pulse, Thaw or Flat.");
const history = histories[name as keyof typeof histories];
const r = level === "crossing" ? theory(history, 0).crossing : Number(level);
const seed = Number(id);
if (
  !(r >= 0 && r <= 1) ||
  !Number.isInteger(seed) ||
  seed < 0 ||
  seed > 4294967295
)
  throw Error("Use randomness in [0, 1] and an unsigned 32-bit seed.");

const risk = theory(history, r);
const arms = grow(history, r, seed);
const observed = score(arms, risk.optimal);
const count = 10000;
const mean = { matched: 0, flat: 0, mixed: 0 };
for (let i = 0; i < count; i++) {
  const s = score(grow(history, r, 70001 + i), risk.optimal);
  mean.matched += s.matched / count;
  mean.flat += s.flat / count;
  mean.mixed += s.mixed / count;
}

console.log({
  name,
  seed,
  randomness: r,
  crossing: risk.crossing,
  weight: risk.optimal,
});
console.table({
  "This crystal": observed,
  "10,000 seeds": mean,
  Expected: {
    matched: risk.matched,
    flat: risk.flat,
    mixed: risk.mixed(risk.optimal),
  },
});
const file = `crystal-${name}-${seed}-${r.toFixed(4)}.svg`;
writeFileSync(
  file,
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-540 -540 1080 1080">
<title>${name} · seed ${seed} · randomness ${r}</title>
<rect x="-540" y="-540" width="1080" height="1080" fill="#08182c"/>
${crystal(arms)}</svg>`,
);
console.log("Saved", file);
