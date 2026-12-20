// Street geometry adapted from City of Toronto Centreline.
// Contains information licensed under the Open Government Licence – Toronto.
// Time is in whole seconds. Grid coordinates are approximate metres, increasing east and south.
export type Point = [number, number];
export const cycle = 80;
export const signals = [
  { name: "Peter", x: -147, y: -162, offset: 40 },
  { name: "John", x: 70, y: -165, offset: 71 },
  { name: "Simcoe", x: 376, y: -168, offset: 36 },
  { name: "University", x: 484, y: -170, offset: 32 },
  { name: "York", x: 590, y: -170, offset: 30 },
  { name: "Bay", x: 866, y: -174, offset: 24 },
];
export const start = -345,
  end = 900;
export const phase = (t: number, offset: number) =>
  (((t - offset) % cycle) + cycle) % cycle;
export type Hold = { index: number; from: number; seconds: number };
export type Trip = {
  positions: number[];
  times: number[];
  holds: Hold[];
  arrival: number;
};
export type Settings = {
  departure: number;
  limit: number;
  demand: number;
  seed: number;
  only: number;
};

export function streetcar(
  { departure, limit, only }: Settings,
  john = 16,
  york = 16,
  record = true,
): Trip {
  const positions: number[] = [],
    times: number[] = [],
    holds: Hold[] = [];
  let x = start,
    t = departure;
  if (record) positions[t] = x;
  function advance(to: number) {
    if (!record) {
      t += Math.ceil((to - x) / 9);
      x = to;
      return;
    }
    while (x < to) {
      x = Math.min(x + 9, to);
      positions[++t] = x;
    }
  }
  function wait(seconds: number) {
    if (!record) {
      t += seconds;
      return;
    }
    while (seconds-- > 0) positions[++t] = x;
  }
  signals.forEach(({ x: crossing, offset }, i) => {
    advance(crossing - 10);
    const p = phase(t, offset);
    if (p >= 36) {
      const seconds = p - 35;
      if (seconds <= limit && (only === -1 || only === i)) {
        holds.push({ index: i, from: t - p + 36, seconds });
      } else wait(cycle - p);
    }
    times.push(t);
    if (i === 1 || i === 4) {
      advance(crossing + 30);
      wait(i === 1 ? john : york);
    }
  });
  advance(end);
  return { positions, times, holds, arrival: t };
}

export type Lane = {
  name: string;
  points: Point[];
  distance: number[];
  length: number;
  index: number;
  lights: { s: number; offset: number; king: boolean }[];
  speed: number;
  flow: number;
  sideways: number;
};
export const lanes: Lane[] = [];
function road(
  name: string,
  points: Point[],
  direction: number,
  index: number,
  flow: number,
  lights: [number, number][],
  speed = 10,
  sideways = 5,
) {
  for (const forward of [1, -1]) {
    if (direction && forward !== direction) continue;
    const line = forward === 1 ? points : points.slice().reverse();
    const distance = [0];
    for (let i = 1; i < line.length; i++)
      distance.push(
        distance[i - 1] +
          Math.hypot(line[i][0] - line[i - 1][0], line[i][1] - line[i - 1][1]),
      );
    lanes.push({
      name,
      points: line,
      distance,
      length: distance.at(-1)!,
      index,
      flow,
      speed,
      sideways,
      lights: lights
        .map(([j, offset]) => ({
          s: distance[forward === 1 ? j : line.length - 1 - j] - 11,
          offset,
          king: index >= 0 && points[j][1] === signals[index].y,
        }))
        .sort((a, b) => a.s - b.s),
    });
  }
}
// The six streets that cross King. Simcoe runs south here and York runs north.
// The other signals stay on their original clocks in both replays.
const northSouth = [
  [
    [-152, -545],
    [-151, -435],
    [-148, -309],
    [-147, -162],
    [-146, -10],
    [-148, 140],
  ],
  [
    [64, -544],
    [67, -457],
    [67, -311],
    [70, -165],
    [71, -12],
    [73, 138],
  ],
  [
    [370, -547],
    [371, -461],
    [373, -314],
    [376, -168],
    [379, -15],
    [379, 136],
    [385, 411],
    [385, 629],
    [397, 748],
  ],
  [
    [440, -551],
    [443, -462],
    [463, -315],
    [484, -170],
    [500, -17],
    [513, 136],
  ],
  [
    [584, -551],
    [585, -463],
    [588, -317],
    [590, -170],
    [591, -17],
    [593, 135],
    [598, 411],
    [601, 567],
    [622, 751],
  ],
  [
    [852, -554],
    [860, -468],
    [865, -320],
    [866, -174],
    [870, -22],
    [873, 135],
    [884, 458],
    [884, 589],
    [904, 702],
  ],
] as Point[][];
export const kingLine: Point[] = [
  [-375, -160],
  ...signals.map(({ x, y }): Point => [x, y]),
  [990, -176],
];
const offsets = [7, 32, 62, 74, 5, 36];
northSouth.forEach((line, i) => {
  const lights: [number, number][] = [];
  for (let j = 1; j < line.length - 1; j++) {
    const offset =
      j === 3
        ? signals[i].offset
        : j === 1
          ? offsets[i]
          : j === 2
            ? offsets[i] + 14
            : j === 4
              ? offsets[i] + 32
              : j === 5
                ? offsets[i] + 46
                : offsets[i] + j * 6;
    lights.push([j, offset % cycle]);
  }
  road(
    signals[i].name,
    line,
    i === 2 ? 1 : i === 4 ? -1 : 0,
    i,
    [0.78, 0.64, 0.75, 1, 0.9, 1][i],
    lights,
  );
});
const west: Point[] = [
  [-380, -541],
  [-378, -432],
  [-376, -309],
  [-375, -160],
  [-376, 5],
  [-374, 155],
];
for (const j of [0, 1, 2, 4, 5]) {
  const cross = [west[j], ...northSouth.map((p) => p[j])];
  const lights = offsets
    .slice(0, -1)
    .map((o, i): [number, number] => [
      i + 1,
      (o + ({ 0: 60, 1: 0, 2: 14, 4: 32, 5: 46 }[j] ?? 0)) % cycle,
    ]);
  road(
    ["Queen", "Richmond", "Adelaide", "", "Wellington", "Front"][j],
    cross,
    j === 1 || j === 4 ? -1 : j === 2 ? 1 : 0,
    -1,
    0.79,
    lights,
  );
}
road(
  "Spadina",
  [...west, [-371, 317], [-368, 408], [-370, 641], [-368, 738]],
  0,
  -1,
  0.95,
  [
    [1, 60],
    [2, 74],
    [3, 33],
    [4, 12],
    [5, 26],
    [7, 40],
    [8, 56],
  ],
);
road(
  "Queens Quay",
  [
    [-368, 738],
    [79, 732],
    [397, 748],
    [622, 751],
    [904, 702],
  ],
  0,
  -1,
  0.57,
  [
    [1, 2],
    [2, 31],
    [3, 53],
  ],
);
road(
  "Gardiner east",
  [
    [-370, 631],
    [77, 648],
    [398, 627],
    [601, 567],
    [740, 520],
    [884, 470],
  ],
  1,
  -1,
  1.65,
  [],
  17,
  2,
);
road(
  "Gardiner west",
  [
    [-370, 618],
    [17, 633],
    [285, 630],
    [384, 618],
    [601, 554],
    [735, 508],
    [884, 458],
  ],
  -1,
  -1,
  1.65,
  [],
  17,
  2,
);

export function locate(lane: Lane, s: number) {
  const { points, distance } = lane;
  let i = 1;
  while (i < points.length - 1 && s > distance[i]) i++;
  const [a, b] = points[i - 1],
    [x, y] = points[i];
  const length = distance[i] - distance[i - 1],
    dx = (x - a) / length,
    dy = (y - b) / length;
  return {
    x: a + (s - distance[i - 1]) * dx - dy * lane.sideways,
    y: b + (s - distance[i - 1]) * dy + dx * lane.sideways,
    angle: Math.atan2(dy, dx),
  };
}

export type Car = {
  id: number;
  entry: number;
  exit: number;
  positions: number[];
};
export function arrivals(lane: Lane, settings: Settings) {
  // Each lane has its own repeatable arrival stream. Clocks are independent of the streetcar.
  let state = (settings.seed * 65537 + lanes.indexOf(lane) * 7919 + 39) >>> 0;
  const entries: number[] = [];
  const rate = (settings.demand * lane.flow) / 3600;
  let next = -180;
  for (let t = -180; t < 360; t++) {
    state = (Math.imul(1664525, state) + 1013904223) >>> 0;
    if (t >= next && state / 4294967296 < rate / (1 - rate)) {
      entries.push(t);
      next = t + 2;
    }
  }
  return entries;
}

export function traffic(
  lane: Lane,
  entries: number[],
  hold?: Hold,
  record = true,
) {
  const cars = entries.map(
    (entry, id): Car => ({ id, entry, exit: 0, positions: [] }),
  );
  const distance = new Float64Array(cars.length);
  const light = new Uint8Array(cars.length);
  const released = lane.lights.map(() => -Infinity);
  const gap = 10;
  let first = 0,
    count = 0;
  for (let t = -180; first < cars.length; t++) {
    if (t > 1800) throw Error("Queue failed to clear");
    while (count < cars.length && entries[count] <= t) {
      distance[count] =
        count === first ? 0 : Math.min(0, distance[count - 1] - gap);
      count++;
    }
    let leader = Infinity;
    for (let j = first; j < count; j++) {
      const car = cars[j],
        s = distance[j];
      if (record) car.positions.push(s);
      let boundary = leader - gap;
      const k = light[j],
        signal = lane.lights[k];
      if (signal) {
        const p = phase(t, signal.offset);
        const delay =
          signal.king &&
          hold &&
          t >= hold.from &&
          t < hold.from + 4 + hold.seconds
            ? hold.seconds
            : 0;
        const green =
          lane.index >= 0 || lane.name === "Spadina"
            ? p >= 40 + delay && p < 76
            : p < 36;
        if (!green || t - released[k] < 2)
          boundary = Math.min(boundary, signal.s);
      }
      // Front to back, one second per step. Brake on approach and keep a ten-metre gap.
      const room = Math.max(0, boundary - s);
      const next = s + Math.min(lane.speed, room, 1 + 0.65 * room);
      if (signal && next > signal.s) {
        released[k] = t;
        light[j]++;
      }
      distance[j] = next;
      leader = next;
      if (next >= lane.length) {
        car.exit = t + 1;
        if (record) car.positions.push(lane.length);
        first++;
      }
    }
  }
  return cars;
}

export function experiment(settings: Settings, record = true) {
  const base = streetcar({ ...settings, limit: 0 }),
    priority = streetcar(settings);
  const rows = lanes.map((lane) => {
    if (!record && lane.index < 0)
      return {
        lane,
        before: [] as Car[],
        after: [] as Car[],
        loss: [] as number[],
      };
    const entries = arrivals(lane, settings);
    const hold = priority.holds.find((h) => h.index === lane.index);
    const before = traffic(lane, entries, undefined, record);
    const after = hold ? traffic(lane, entries, hold, record) : before;
    return {
      lane,
      before,
      after,
      loss: after.map((car, i) => car.exit - before[i].exit),
    };
  });
  const changes = rows.flatMap((row) => row.loss);
  return {
    base,
    priority,
    rows,
    changes,
    saved: base.arrival - priority.arrival,
    cost: changes.reduce((a, b) => a + b, 0),
    affected: changes.filter((x) => x > 0).length,
  };
}

function costOfHolds(settings: Settings) {
  // Reuse each lane's normal run. A given crossing can have at most one extension.
  const cache = new Map<string, number>();
  const inputs = lanes
    .filter((l) => l.index >= 0)
    .map((lane) => {
      const entries = arrivals(lane, settings);
      return { lane, entries, base: traffic(lane, entries, undefined, false) };
    });
  return (trip: Trip) => {
    let cost = 0;
    for (const hold of trip.holds) {
      const key = hold.index + "-" + hold.from + "-" + hold.seconds;
      if (!cache.has(key)) {
        let loss = 0;
        for (const { lane, entries, base } of inputs) {
          if (lane.index !== hold.index) continue;
          traffic(lane, entries, hold, false).forEach(
            (c, i) => (loss += c.exit - base[i].exit),
          );
        }
        cache.set(key, loss);
      }
      cost += cache.get(key)!;
    }
    return cost;
  };
}

export function sweep(settings: Settings) {
  const costOf = costOfHolds(settings);
  return Array.from({ length: cycle }, (_, departure) => {
    const trip = streetcar({ ...settings, departure });
    const baseline = streetcar({ ...settings, departure, limit: 0 });
    return {
      departure,
      cost: costOf(trip),
      saved: baseline.arrival - trip.arrival,
      holds: trip.holds.length,
    };
  });
}

// Compare two policies on identical trips. The prediction uses only the planned
// stop lengths. On departures it admits, both policies make identical requests.
export function screen(
  settings: Settings,
  radius: number,
  forecasts = sweep(settings),
) {
  const costOf = costOfHolds(settings);
  let driverGain = 0,
    riderLoss = 0,
    missed = 0,
    skipped = 0;
  const cases = cycle * (2 * radius + 1) ** 2;
  for (const { departure, saved } of forecasts) {
    if (saved > 0) continue;
    skipped++;
    const cfg = { ...settings, departure };
    for (let j = 16 - radius; j <= 16 + radius; j++) {
      for (let y = 16 - radius; y <= 16 + radius; y++) {
        const actual = streetcar(cfg, j, y, false);
        const ordinary = streetcar({ ...cfg, limit: 0 }, j, y, false);
        const loss = ordinary.arrival - actual.arrival;
        if (loss > 0) missed++;
        riderLoss += loss;
        driverGain += costOf(actual);
      }
    }
  }
  return { cases, skipped, missed, driverGain, riderLoss };
}
