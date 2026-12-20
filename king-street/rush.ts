import {
  rush,
  experiment,
  arrivalCosts,
  audit,
  clockPlan,
  signals,
  origin,
  sensitivity,
} from "./king-model.ts";
import { timetable, corridor } from "./king-data.ts";

const clock = (t: number) =>
  new Date((17 * 3600 + t) * 1000).toISOString().slice(11, 19);
const pm = Number(process.argv[2] ?? 6);
const plan = process.argv[3] ?? "first";
if (
  !Number.isInteger(pm) ||
  !timetable[pm] ||
  !["first", "last", "reverse"].includes(plan)
)
  throw Error("Use a trip number from 0 to 17, then first, last or reverse.");
const cfg = rush(pm, plan === "last");
if (plan === "reverse") cfg.offsets![5] = (cfg.offsets![5] + 40) % 80;
const run = experiment(cfg);
const observed = audit(cfg, run);
const ranges = sensitivity(cfg);
const costs = arrivalCosts(cfg)
  .map((c) => c.cost)
  .sort((a, b) => a - b);
console.table(
  timetable.map(([s, , , b, id]) => ({ id, Spadina: clock(s), Bay: clock(b) })),
);
console.log(
  "Scheduled trip",
  timetable[pm][4],
  "from Spadina at",
  clock(origin(cfg) + cfg.departure),
);
console.table(
  signals.map(({ name }, i) => ({
    street: name,
    survey: corridor[i].date,
    counted: observed[i].observed,
    simulated: observed[i].model,
    offset: clockPlan(cfg)[i],
    noPriority: clock(origin(cfg) + run.base.times[i]),
    priority: clock(origin(cfg) + run.priority.times[i]),
    minSaving: Math.min(...ranges[i]),
    maxSaving: Math.max(...ranges[i]),
  })),
);
console.log({
  secondsSavedPerRider: run.saved,
  driverSecondsLost: run.cost,
  driversDelayed: run.affected,
  driverSecondsAcross51Runs: {
    min: costs[0],
    median: costs[25],
    max: costs[50],
  },
});
