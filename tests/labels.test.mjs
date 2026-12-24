import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { LABEL_BOXES } from "../src/sim/labels.js";
import { checkContent } from "../tools/content.mjs";
import { LANGS } from "../src/text/index.js";

const manifest = (id) => JSON.parse(readFileSync(new URL(`../models/${id}/manifest.json`, import.meta.url), "utf8"));

test("label boxes are well formed, inside their church, and not already tagged in the model", () => {
  for (const [id, boxes] of Object.entries(LABEL_BOXES)) {
    const m = manifest(id);
    const tagged = new Set(m.quiz.map((q) => q.id));
    for (const b of boxes) {
      assert.ok(!tagged.has(b.id), `${id}.${b.id}: tagged in the model, drop its box`);
      for (let a = 0; a < 3; a++) {
        assert.ok(b.min[a] < b.max[a], `${id}.${b.id} axis ${a}`);
        assert.ok(b.min[a] >= m.bounds.min[a] && b.max[a] <= m.bounds.max[a], `${id}.${b.id} outside`);
      }
    }
  }
});

test("a label box and its text need each other, and the text needs a source", () => {
  const ok = { label: "A", gloss: "B.", source: ["research/x.md#F1"] };
  const read = () => "---\nstatus: approved\n---\n## Facts\n- F1: x\n";
  const errors = (labels, labelIds) => checkContent({ labels }, read, { labelIds }).errors;
  assert.deepEqual(errors({ "c.a": ok }, ["c.a", "c.a"]), []);
  assert.equal(errors({ "c.a": ok }, []).length, 1);
  assert.equal(errors({}, ["c.a", "c.a"]).length, 1);
  assert.equal(errors({ "c.a": { ...ok, source: [] } }, ["c.a"]).length, 1);
  assert.equal(errors({ "c.a": { ...ok, gloss: "" } }, ["c.a"]).length, 1);
});

// The label is read while walking: a sentence or two, in every language.
test("label texts stay short", () => {
  for (const [code, { TEXT }] of Object.entries(LANGS)) {
    for (const [id, e] of [...Object.entries(TEXT.quiz), ...Object.entries(TEXT.labels)]) {
      if (e.gloss) assert.ok(e.gloss.length <= 215, `${code} ${id}: ${e.gloss.length} characters`);
    }
  }
});
