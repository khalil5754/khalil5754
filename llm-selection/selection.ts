export type Mix = [number, number, number];
export type Model = { id: string; name: string; cents: number; dims: Mix };
export type Pair = {
  a: string;
  b: string;
  lo: number;
  hi: number;
  diff: number;
};
export type Benchmark = {
  models: Model[];
  intervals: Pair[];
  updated: string;
  version: string;
};
export const equal: Mix = [1 / 3, 1 / 3, 1 / 3];
export const corners: Mix[] = [
  [1, 0, 0],
  [0, 1, 0],
  [0, 0, 1],
];
const eps = 1e-9;
export function value(m: Model, w: Mix) {
  return m.dims.reduce((s, d, i) => s + d * w[i], 0);
}
export function ranking(models: Model[], weights: Mix, cap: number) {
  const eligible = models.filter((m) => m.cents <= cap);
  if (!eligible.length) throw Error("No eligible model");
  const peaks = corners.map((_, i) =>
    Math.max(...eligible.map((m) => m.dims[i])),
  );
  return models
    .map((model) => ({
      model,
      eligible: model.cents <= cap,
      score: value(model, weights),
      regret: Math.max(...model.dims.map((s, i) => peaks[i] - s)),
    }))
    .sort((a, b) =>
      Math.abs(b.score - a.score) < eps
        ? a.model.cents - b.model.cents
        : b.score - a.score,
    );
}
export function robust(rows: ReturnType<typeof ranking>) {
  return rows
    .filter((r) => r.eligible)
    .sort((a, b) => a.regret - b.regret || a.model.cents - b.model.cents)[0];
}
// For a given pair of models, the difference in score is linear in the
// weights. Clip the simplex against each rival's break-even line.
export function region(m: Model, available: Model[]) {
  let polygon = corners.slice();
  for (const rival of available) {
    if (rival === m) continue;
    const out: Mix[] = [];
    for (const [i, a] of polygon.entries()) {
      const b = polygon[(i + 1) % polygon.length];
      const x = value(m, a) - value(rival, a),
        y = value(m, b) - value(rival, b);
      if (x >= 0) out.push(a);
      if (x < 0 !== y < 0)
        out.push(a.map((u, j) => u + ((b[j] - u) * x) / (x - y)) as Mix);
    }
    polygon = out;
  }
  return polygon;
}
export function fraction(vertices: Mix[]) {
  return Math.abs(
    vertices.reduce((sum, [a, b], i) => {
      const [c, d] = vertices[(i + 1) % vertices.length];
      return sum + a * d - b * c;
    }, 0),
  );
}
export function regions(models: Model[], cap: number) {
  const choices = models.filter((m) => m.cents <= cap);
  return choices
    .map((model) => {
      const vertices = region(model, choices);
      return { model, vertices, share: fraction(vertices) };
    })
    .filter((r) => r.share > eps)
    .sort((a, b) => b.share - a.share);
}
export function adjust(w: Mix, key: number, share: number) {
  const rest = 1 - w[key];
  return w.map((x, i) =>
    i === key ? share : (1 - share) * (rest < eps ? 0.5 : x / rest),
  ) as Mix;
}
export function interval(pairs: Pair[], a: string, b: string) {
  const p = pairs.find(
    (p) => (p.a === a && p.b === b) || (p.b === a && p.a === b),
  );
  if (!p) throw Error("Pair missing");
  return p.a === a ? p : { a, b, diff: -p.diff, lo: -p.hi, hi: -p.lo };
}
export const colors: Record<string, string> = {
  "muse-ember-1.1": "#f2d073",
  "gpt-6.2-sol": "#7fdcfe",
  "gemini-4-argon": "#b69bff",
  "claude-sonnet-5-5": "#ff9f76",
  "gpt-6.3-astra": "#52e2c1",
  "claude-opus-5-5": "#ffd56c",
  "gemini-4-neon": "#68acff",
  "claude-fable-5-2": "#72e2ff",
  "gemini-4-carbon": "#d995f6",
};
export const point = ([r, h, c]: Mix) => [
  24 + 312 * c + 156 * h,
  26 + 260 * (r + c),
];
export const toMix = (x: number, y: number): Mix => {
  const h = Math.max(0, Math.min(1, 1 - (y - 26) / 260));
  const c = Math.max(0, Math.min(1 - h, (x - 24) / 312 - h / 2));
  return [1 - h - c, h, c];
};
export function polygons(models: Model[], cap: number) {
  return regions(models, cap)
    .map(
      ({ model, vertices }) =>
        `<polygon points="${vertices.map((v) => point(v).join(",")).join(" ")}" fill="${colors[model.id]}" fill-opacity=".82" stroke="#09121c" stroke-width="1.4"/>`,
    )
    .join("");
}
