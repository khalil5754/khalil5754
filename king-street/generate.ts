import { readFileSync } from "node:fs";
import { validate } from "./score.ts";
const rows = JSON.parse(readFileSync(process.argv[2], "utf8"));
if (rows.length !== 258)
  throw Error("Report coverage changed. Recheck all source dates.");
const study = validate(rows);
console.log(
  "// Derived statistics from TransSee route 504 Link Times. See king-street/generate.ts.",
);
console.log("export const study = " + JSON.stringify(study) + ";");
