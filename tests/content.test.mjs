import { test } from "node:test";
import assert from "node:assert/strict";
import { parseResearch, collectSources, checkContent, checkTranslation } from "../tools/content.mjs";
import { LANGS } from "../src/text/index.js";

const FILE = "---\ntitle: X\nstatus: reviewed\n---\n## Facts\n- F1: one [S1]\n- F2: two [S1]\n";
const read = (p) => (p === "research/churches/x.md" ? FILE : null);

test("parses status and fact ids", () => {
  const r = parseResearch(FILE);
  assert.equal(r.status, "reviewed");
  assert.deepEqual([...r.facts], ["F1", "F2"]);
});
test("fact ids count only inside the Facts section", () => {
  const md = "---\nstatus: draft\n---\n## Summary\n- F9: not a fact\n## Facts\n- F1: one [S1]\n## Open questions\n- F2: a note, not a fact\n";
  assert.deepEqual([...parseResearch(md).facts], ["F1"]);
});
test("collects sources with their key paths", () => {
  const s = collectSources({ a: { b: { text: "t", source: "research/churches/x.md#F1" } }, c: [{ text: "u", source: ["r#F1", "r#F2"] }] });
  assert.deepEqual(s.map((e) => e.path), ["a.b", "c.0", "c.0"]);
});
test("missing file and missing fact are errors", () => {
  const t = { a: { text: "t", source: "research/churches/nope.md#F1" }, b: { text: "u", source: "research/churches/x.md#F9" } };
  assert.equal(checkContent(t, read, { publish: false, quizIds: [] }).errors.length, 2);
});
test("text without a source is an error unless it is under ui", () => {
  assert.equal(checkContent({ eras: { r: { text: "t" } } }, read, { publish: false, quizIds: [] }).errors.length, 1);
  assert.equal(checkContent({ ui: { read: "E  Read" } }, read, { publish: false, quizIds: [] }).errors.length, 0);
});
test("non-approved source warns in dev and fails in publish mode", () => {
  const t = { a: { text: "t", source: "research/churches/x.md#F1" } };
  assert.equal(checkContent(t, read, { publish: false, quizIds: [] }).warnings.length, 1);
  assert.equal(checkContent(t, read, { publish: true, quizIds: [] }).errors.length, 1);
});
test("quiz ids: text id without manifest target is an error; manifest id without text is a warning in dev, error in publish", () => {
  const t = { quiz: { "gothic.rose-window": { question: "q", options: ["a", "b", "c"], answer: 0, explain: "e", source: "research/churches/x.md#F1" } } };
  const dev = checkContent(t, read, { publish: false, quizIds: ["gothic.flying-buttress"] });
  assert.equal(dev.errors.length, 1);
  assert.equal(dev.warnings.length, 2);
  const pub = checkContent(t, read, { publish: true, quizIds: ["gothic.flying-buttress"] });
  assert.equal(pub.errors.length, 3);
});
test("em dash in player-facing text is an error", () => {
  const t = { ui: { x: "a — b" } };
  assert.equal(checkContent(t, read, { publish: false, quizIds: [] }).errors.length, 1);
});
test("empty source array counts as no source", () => {
  assert.equal(checkContent({ a: { text: "t", source: [] } }, read, { publish: false, quizIds: [] }).errors.length, 1);
});
test("source path must be under research/ with no .. segment", () => {
  const rd = () => FILE;
  for (const src of ["docs/x.md#F1", "research/../x.md#F1"]) {
    assert.equal(checkContent({ a: { text: "t", source: src } }, rd, { publish: false, quizIds: [] }).errors.length, 1, src);
  }
});
test("approved source gives no warning in dev and no error in publish", () => {
  const rd = () => FILE.replace("reviewed", "approved");
  const t = { a: { text: "t", source: "research/churches/x.md#F1" } };
  const dev = checkContent(t, rd, { publish: false, quizIds: [] });
  assert.equal(dev.warnings.length + dev.errors.length, 0);
  assert.equal(checkContent(t, rd, { publish: true, quizIds: [] }).errors.length, 0);
});
const Q = (extra = {}) => ({ question: "q", options: ["a", "b", "c"], answer: 1, explain: "e", source: "research/churches/x.md#F1", ...extra });
test("context questions under eras.<id>.context are not orphan quiz entries and need no manifest target", () => {
  const t = { eras: { gothic: { context: [{ id: "gothic.context-1", ...Q() }, { id: "gothic.context-2", ...Q() }] } } };
  const r = checkContent(t, read, { publish: false, quizIds: [] });
  assert.deepEqual(r.errors, []);
});
test("a context question id must be <era>.context-N under its own era", () => {
  for (const id of ["gothic.rose-window", "romanesque.context-1", "gothic.context-x", "gothic.context-1 "]) {
    const t = { eras: { gothic: { context: [{ id, ...Q() }] } } };
    assert.equal(checkContent(t, read, { publish: false, quizIds: [] }).errors.length, 1, id);
  }
});
test("an era id with an underscore takes context questions too", () => {
  const t = { eras: { early_christian: { context: [{ id: "early_christian.context-1", ...Q() }] } } };
  assert.deepEqual(checkContent(t, read, { publish: false, quizIds: [] }).errors, []);
  const u = { eras: { early_christian: { context: [{ id: "early.context-1", ...Q() }] } } };
  assert.equal(checkContent(u, read, { publish: false, quizIds: [] }).errors.length, 1);
});
test("a context-style id under TEXT.quiz is still an orphan", () => {
  const t = { quiz: { "gothic.context-1": Q() } };
  assert.equal(checkContent(t, read, { publish: false, quizIds: [] }).errors.length, 1);
});
test("manifest quiz ids repeat once per box; the missing-text warning is given once per id", () => {
  const r = checkContent({}, read, { publish: false, quizIds: ["gothic.apse", "gothic.apse", "gothic.apse"] });
  assert.equal(r.warnings.length, 1);
});
test("a question needs three string options and an answer index into them", () => {
  const bad = [Q({ options: ["a", "b"] }), Q({ options: ["a", "b", 3] }), Q({ answer: 3 }), Q({ answer: -1 }), Q({ answer: 1.5 }), Q({ answer: "1" })];
  for (const q of bad) {
    const r = checkContent({ quiz: { "gothic.apse": q } }, read, { publish: false, quizIds: ["gothic.apse"] });
    assert.equal(r.errors.length, 1, JSON.stringify(q));
  }
  const ctx = { eras: { gothic: { context: [{ id: "gothic.context-1", ...Q({ answer: 5 }) }] } } };
  assert.equal(checkContent(ctx, read, { publish: false, quizIds: [] }).errors.length, 1);
  assert.equal(checkContent({ quiz: { "gothic.apse": Q() } }, read, { publish: false, quizIds: ["gothic.apse"] }).errors.length, 0);
});
test("question ids are unique across TEXT.quiz and every era's context list", () => {
  const dupCtx = { eras: { gothic: { context: [{ id: "gothic.context-1", ...Q() }, { id: "gothic.context-1", ...Q() }] } } };
  assert.equal(checkContent(dupCtx, read, { publish: false, quizIds: [] }).errors.length, 1);
  // a context id under TEXT.quiz too: one orphan error plus one duplicate error
  const dupBoth = { quiz: { "gothic.context-1": Q() }, eras: { gothic: { context: [{ id: "gothic.context-1", ...Q() }] } } };
  const r = checkContent(dupBoth, read, { publish: false, quizIds: [] });
  assert.equal(r.errors.length, 2);
  assert.ok(r.errors.some((e) => e.includes("duplicate")));
});

const BASE = {
  ui: { start: "Click to walk", read: "E  Read" },
  quiz: { "c.apse": { question: "What is this?", options: ["A", "B", "C"], answer: 1, explain: "An apse.", source: ["research/x.md#F1"] } },
};
const tr = (over) => JSON.parse(JSON.stringify({
  ui: { start: "Klikni za hodanje", read: "E  Čitaj" },
  quiz: { "c.apse": { question: "Što je ovo?", options: ["A", "B", "C"], answer: 1, explain: "Apsida.", source: ["research/x.md#F1"] } },
  ...over,
}));

test("translation: a faithful mirror passes; draft status warns, and errors in publish mode", () => {
  const r = checkTranslation(BASE, tr({}), { code: "hr", status: "draft" });
  assert.deepEqual(r.errors, []);
  assert.ok(r.warnings.some((w) => w.includes("draft")));
  assert.ok(checkTranslation(BASE, tr({}), { code: "hr", status: "draft" }, { publish: true }).errors.some((e) => e.includes("draft")));
  assert.deepEqual(checkTranslation(BASE, tr({}), { code: "hr", status: "approved" }, { publish: true }).errors, []);
});
test("translation: a changed answer, source or option count, a missing string or an extra key is an error", () => {
  const q = (patch) => tr({ quiz: { "c.apse": { ...tr({}).quiz["c.apse"], ...patch } } });
  const errs = (t) => checkTranslation(BASE, t, { code: "hr", status: "approved" }).errors;
  assert.ok(errs(q({ answer: 2 })).some((e) => e.includes("answer")));
  assert.ok(errs(q({ source: ["research/x.md#F2"] })).some((e) => e.includes("source")));
  assert.ok(errs(q({ options: ["A", "B"] })).some((e) => e.includes("list of 3")));
  assert.ok(errs(q({ explain: "  " })).some((e) => e.includes("missing translation")));
  assert.ok(errs(tr({ ui: { start: "Klikni", read: "E  Čitaj", extra: "x" } })).some((e) => e.includes("not in English")));
  assert.ok(errs(tr({ ui: { start: "Klikni" } })).some((e) => e.includes("ui.read")));
});
test("translation: an English sentence left in place warns", () => {
  const r = checkTranslation(BASE, tr({ ui: { start: "Click to walk", read: "E  Čitaj" } }), { code: "hr", status: "approved" });
  assert.ok(r.warnings.some((w) => w.includes("ui.start")));
});
test("every shipped language mirrors English", () => {
  for (const [code, { TEXT, META }] of Object.entries(LANGS)) {
    if (code === "en") continue;
    assert.equal(META.code, code);
    assert.deepEqual(checkTranslation(LANGS.en.TEXT, TEXT, META).errors, [], code);
  }
});

