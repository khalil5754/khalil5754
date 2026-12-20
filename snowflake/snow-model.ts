/** Each column is a growth round. Each row is a separate arm. */
export const histories = {
  Dendrite: [
    56, 96, 62, 23, 8, 32, 84, 100, 28, 11, 42, 96, 68, 19, 8, 78, 100, 46,
  ],
  Pulse: [8, 12, 19, 96, 24, 10, 6, 12, 100, 19, 8, 6, 14, 97, 21, 9, 6, 16],
  Thaw: [100, 96, 94, 82, 75, 62, 40, 25, 10, 7, 5, 3, 2, 4, 8, 13, 21, 36],
  Flat: Array<number>(18).fill(50),
};
export const rounds = histories.Dendrite.length;

export function randomStream(seed: number) {
  // Mulberry32. Reuse the same local draws when the weather is edited.
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let x = Math.imul(state ^ (state >>> 15), 1 | state);
    x ^= x + Math.imul(x ^ (x >>> 7), 61 | x);
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}

export function grow(history: number[], noise: number, seed: number) {
  const next = randomStream(seed);
  return Array.from({ length: 6 }, () =>
    history.map((h) => ((1 - noise) * h) / 100 + noise * next()),
  );
}

function mean(xs: number[]) {
  return xs.reduce((sum, x) => sum + x, 0) / xs.length;
}

export function predict(arms: number[][], held: number) {
  const training = arms.filter((_, i) => i !== held);
  return arms[held].map((_, j) => mean(training.map((row) => row[j])));
}

export function score(arms: number[][], weight = 1) {
  let matched = 0,
    flat = 0,
    mixed = 0;
  arms.forEach((truth, i) => {
    const predicted = predict(arms, i);
    const baseline = mean(predicted);
    truth.forEach((length, j) => {
      matched += (length - predicted[j]) ** 2;
      flat += (length - baseline) ** 2;
      mixed += (length - (baseline + weight * (predicted[j] - baseline))) ** 2;
    });
  });
  const n = arms.length * arms[0].length;
  return { matched: matched / n, flat: flat / n, mixed: mixed / n };
}

// Expected squared errors, conditional on the chosen history, over fresh seeds.
export function theory(history: number[], noise: number) {
  const centre = mean(history);
  const variance = mean(history.map((h) => ((h - centre) / 100) ** 2));
  const local = noise ** 2 / 12;
  const n = history.length;
  const shared = (1 - noise) ** 2 * variance;
  const penalty = (1 - 1 / n) / 60;
  const extra = penalty * noise ** 2;
  const common = local * (1 + 1 / (5 * n));
  return {
    matched: local * (1 + 1 / 5),
    flat: shared + local * (1 + 1 / (5 * n)),
    crossing: Math.sqrt(variance) / (Math.sqrt(variance) + Math.sqrt(penalty)),
    // The two predictors share the pooled noise. Only the deviations shrink.
    optimal: extra + shared === 0 ? 0.5 : shared / (shared + extra),
    mixed: (weight: number) =>
      common + (1 - weight) ** 2 * shared + weight ** 2 * extra,
  };
}
