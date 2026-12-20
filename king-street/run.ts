import { experiment, screen, signals, sweep } from "./king-model.ts";

const [departure = 48, riders = 42, limit = 10, demand = 520, seed = 504] =
  process.argv.slice(2).map(Number);
if (
  ![departure, riders, limit, demand, seed].every(Number.isInteger) ||
  departure < 0 ||
  departure >= 80 ||
  riders < 1 ||
  riders > 150 ||
  limit < 0 ||
  limit > 15 ||
  ![260, 520, 760].includes(demand) ||
  seed < 0 ||
  seed > 999999
)
  throw Error(
    "Use departure 0–79, riders 1–150, limit 0–15, traffic 260/520/760 and seed 0–999999.",
  );

const options = { departure, limit, demand, seed, only: -1 };
const trip = experiment(options);
console.table(
  signals.map(({ name }, i) => ({
    street: name,
    extended: trip.priority.holds.find((h) => h.index === i)?.seconds ?? 0,
    normal: trip.base.times[i],
    priority: trip.priority.times[i],
    lead: trip.base.times[i] - trip.priority.times[i],
  })),
);
console.log("Seconds since 5 pm", {
  normal: trip.base.arrival,
  priority: trip.priority.arrival,
});
console.log({
  riders,
  secondsSavedPerRider: trip.saved,
  driversDelayed: trip.affected,
  driverSecondsLost: trip.cost,
  netSecondsSaved: riders * trip.saved - trip.cost,
});

const departures = sweep(options);
const total = departures.reduce((s, t) => s + t.saved, 0);
const cost = departures.reduce((s, t) => s + t.cost, 0);
console.log("Across 80 departures", {
  driverSecondsLost: cost,
  secondsSavedPerRider: total,
  minimumRidersForStrictGain: total ? Math.floor(cost / total) + 1 : null,
});
console.table(
  [0, 1, 2, 4, 8, 12].map((radius) => {
    const r = screen(options, radius, departures);
    return {
      radius,
      ...r,
      netPerTrip: (r.driverGain - riders * r.riderLoss) / r.cases,
    };
  }),
);
