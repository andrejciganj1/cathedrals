// Usage: node tools/content_check.mjs [--publish]
import { readFileSync, readdirSync, existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { LANGS } from "../src/text/index.js";
import { checkContent, checkTranslation } from "./content.mjs";
import { TUNING } from "../src/tuning.js";
import { clericId } from "../src/sim/clergy.js";
import { LABEL_BOXES } from "../src/sim/labels.js";
import { personId } from "../src/sim/people.js";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const publish = process.argv.includes("--publish");

const readFile = (rel) => {
  const p = join(root, rel);
  return existsSync(p) ? readFileSync(p, "utf8") : null;
};

const quizIds = [];
const modelsDir = join(root, "models");
if (existsSync(modelsDir)) {
  for (const dir of readdirSync(modelsDir).sort()) {
    const mp = join(modelsDir, dir, "manifest.json");
    if (!existsSync(mp)) continue;
    const manifest = JSON.parse(readFileSync(mp, "utf8"));
    for (const t of manifest.quiz ?? []) quizIds.push(`${manifest.id ?? dir}.${t.id}`);
  }
}
// Each church's cleric (TUNING.clergy.spots, world/clergy.js) is a quiz target without a manifest box.
for (const id of Object.keys(TUNING.clergy.spots)) quizIds.push(clericId(id));

const labelIds = Object.entries(LABEL_BOXES).flatMap(([church, boxes]) => boxes.map((b) => `${church}.${b.id}`));
// Lay people (TUNING.people.spots) have a label and no question.
for (const [church, spots] of Object.entries(TUNING.people.spots)) labelIds.push(...spots.map((s) => personId(church, s.id)));

// Every language: sources, quiz ids, no em dashes. Then every translation against English.
const errors = [];
const warnings = [];
const add = (r, prefix) => {
  errors.push(...r.errors.map((e) => prefix + e));
  warnings.push(...r.warnings.map((w) => prefix + w));
};
for (const [code, { TEXT }] of Object.entries(LANGS)) add(checkContent(TEXT, readFile, { publish, quizIds, labelIds }), code === "en" ? "" : `${code}: `);
for (const [code, { TEXT, META }] of Object.entries(LANGS)) {
  if (code !== "en") add(checkTranslation(LANGS.en.TEXT, TEXT, META, { publish }), "");
}
// The research-status warnings repeat per language: print each once.
const strip = (m) => m.replace(/^[a-z]{2}: (research\/)/, "$1");
const seen = new Set();
const once = (list) => list.filter((m) => !seen.has(strip(m)) && seen.add(strip(m)));
for (const w of once(warnings)) console.log(`WARNING ${w}`);
for (const e of once(errors)) console.log(`ERROR ${e}`);
if (errors.length === 0) console.log("OK");
process.exit(errors.length === 0 ? 0 : 1);
