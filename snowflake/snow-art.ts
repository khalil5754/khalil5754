import { grow, histories, predict } from "./snow-model.ts";

export const firstSeed = 1948;
export const firstNoise = 0.18;
const root3 = Math.sqrt(3);
const round = (x: number) => Math.round(x * 10) / 10;
const coord = (x: number, y: number) => round(x) + "," + round(y);
const hex = (r: number) =>
  Array.from({ length: 6 }, (_, i) =>
    coord(Math.sin((i * Math.PI) / 3) * r, -Math.cos((i * Math.PI) / 3) * r),
  ).join(" ");

function arm(
  row: number[],
  time: number,
  focus: number,
  amber: boolean,
  outline: boolean,
) {
  // Stack crystalline faces in compound paths. Coordinates are local to one arm.
  let low = "",
    high = "",
    lines = "",
    glints = "",
    bands = "",
    lit = "";
  const front = time * 480;
  function lance(
    x: number,
    y: number,
    direction: number,
    length: number,
    width: number,
    highlight = false,
  ) {
    if (length < 1) return;
    const c = Math.cos(direction),
      s = Math.sin(direction);
    const p = (d: number, b: number) =>
      coord(x + c * d - s * b, y + s * d + c * b);
    const w = Math.min(width, length * 0.32);
    const neck = length - w * 1.65;
    const start = p(0, 0),
      tip = p(length, 0);
    const a = p(w, -w * 0.68),
      b = p(neck, -w);
    const d = p(w, w * 0.68),
      e = p(neck, w);
    const rim =
      "M" + start + "L" + a + " " + b + " " + tip + " " + e + " " + d + "Z";
    low += "M" + start + "L" + d + " " + e + " " + tip + "Z";
    high += "M" + start + "L" + a + " " + b + " " + tip + "Z";
    lines += rim;
    if (highlight) lit += rim;
    if (length > 10) {
      glints +=
        "M" +
        start +
        "L" +
        tip +
        "M" +
        b +
        "L" +
        p(length - 3 * w, 0) +
        " " +
        e;
      if (w > 4) {
        bands +=
          "M" +
          p(w * 1.5, -w * 0.4) +
          "L" +
          p(neck, -w * 0.62) +
          " " +
          p(length - w, 0) +
          " " +
          p(neck, w * 0.62) +
          " " +
          p(w * 1.5, w * 0.4) +
          "Z";
      }
    }
  }
  row.forEach((value, i) => {
    const r = 59 + i * 22;
    if (front <= r) return;
    // A short collar is present even at zero. Score only the extension beyond it.
    const capacity = Math.min(0.83 * r, 0.91 * (480 - r), 184);
    const target = 7 + value * capacity;
    const length = Math.min(target, (front - r) * 1.16);
    for (const side of [-1, 1]) {
      const a = -Math.PI / 2 + (side * Math.PI) / 3;
      const w = 3.2 + 3.5 * value;
      // Smaller needles grow from the exposed edge of each lateral branch.
      for (let j = 19; j < length - 8; j += 13) {
        const size = Math.min((length - j) * 0.67, 15.6);
        const x = (side * j * root3) / 2,
          y = -r - j / 2;
        lance(x, y, -Math.PI / 2, size, 2.5, i === focus);
      }
      lance(0, -r, a, length, w, i === focus);
      if (length > 35) {
        // The terminal facets meet at the same measured branch tip.
        const k = length - 18;
        lance((side * k * root3) / 2, -r - k / 2, a, 18, 5.9, i === focus);
      }
    }
  });
  lance(0, 0, -Math.PI / 2, front, 10.5);
  for (let r = 25; r < front - 14; r += 22) {
    const w = 8.5;
    glints += "M" + coord(-w, -r) + "L0," + (-r - 5) + " " + coord(w, -r);
  }
  for (const size of [55, 37, 22]) {
    if (front > size) lance(0, -front + size, -Math.PI / 2, size, size * 0.21);
  }
  const edge = amber ? "#ffd391" : "#dffaff";
  if (outline)
    return `<path d="${lines}" fill="none" stroke="${edge}" stroke-width="2.3"/>`;
  return `<path d="${low}" fill="${amber ? "#aa6440" : "#468fbb"}"/>
    <path d="${high}" fill="${amber ? "#ffd593" : "#a7e2ff"}"/>
    <path d="${bands}" fill="${amber ? "#b56a26" : "#28658d"}" opacity=".64"/>
    <path d="${lines}" fill="none" stroke="${edge}" stroke-width="1.05"/>
    <path d="${glints}" fill="none" stroke="#fff" stroke-width="1.35" opacity=".88"/>
    ${lit ? `<path d="${lit}" fill="#ffb14e" stroke="#fff1c9" stroke-width="2.3"/>` : ""}`;
}

export type View = "crystal" | "predict" | "reveal";
export function crystal(
  arms: number[][],
  time = 1,
  view: View = "crystal",
  focus = -1,
  held = 0,
) {
  const radius = Math.min(1, time * 8);
  let svg = "";
  const forecast = view === "crystal" ? [] : predict(arms, held);
  for (let i = 0; i < 6; i++) {
    const special = view !== "crystal" && held === i;
    svg += `<g transform="rotate(${i * 60})">`;
    if (!special || view === "reveal")
      svg += arm(arms[i], time, focus, false, false);
    if (special) svg += arm(forecast, time, -1, true, view === "reveal");
    svg += "</g>";
  }
  return (
    svg +
    `<g transform="scale(${radius})" stroke="#c6efff" stroke-width="1.6">
    <polygon points="${hex(61)}" fill="#296995"/>
    <polygon points="${hex(53)}" fill="#77bddb"/>
    <polygon points="${hex(43)}" fill="#184566"/>
    ${arms.map((_, i) => `<path transform="rotate(${i * 60})" d="M0 0L-12 -22 0 -51 12 -22Z" fill="#a2e2ff"/><path transform="rotate(${i * 60})" d="M0 0V-51L12 -22Z" stroke="none" fill="#427da5"/>`).join("")}
    <polygon points="${hex(16)}" fill="#e8fdff"/>
    <polygon points="${hex(10)}" fill="#598ebb"/>
  </g>`
  );
}

export function cover() {
  const flake = crystal(grow(histories.Dendrite, firstNoise, firstSeed));
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-525 -525 1050 1050">
    <defs><radialGradient id="frost"><stop stop-color="#3080ac" stop-opacity=".6"/><stop offset="1" stop-color="#3863ae" stop-opacity="0"/></radialGradient></defs>
    <circle r="525" fill="url(#frost)"/>
    <g transform="rotate(12)">${flake}</g></svg>`;
}
