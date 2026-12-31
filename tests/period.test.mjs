import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { pickPeriod, menuEntries, periodSearch, startPose, builtPeriods, timelineGrid, nameFit } from "../src/sim/period.js";
import { LANGS } from "../src/text/index.js";

const IDS = ["romanesque", "gothic"];
const PERIODS = [
  { id: "romanesque", era: 3, stream: "west", layout: "periods/romanesque.json" },
  { id: "gothic", era: 4, stream: "west", layout: "periods/gothic.json" },
];
const t = { eras: { romanesque: { name: "Romanesque", dates: { text: "11th and 12th centuries" } }, gothic: { name: "Gothic", dates: { text: "From the 1130s" } } } };
const LAYOUT = { start: { pos: [-45, 0], yaw: -1.5708 } };
const door = (id, x, z) => ({ id, approach: { x, z, yaw: -Math.PI / 2 } });

test("pickPeriod: ?period= wins, then the stored choice, else none (the start screen)", () => {
  assert.equal(pickPeriod({ url: "gothic", stored: "romanesque" }, IDS), "gothic");
  assert.equal(pickPeriod({ url: null, stored: "romanesque" }, IDS), "romanesque");
  assert.equal(pickPeriod({}, IDS), null);
});
test("pickPeriod skips unknown or malformed ids; case does not matter", () => {
  assert.equal(pickPeriod({ url: "baroque", stored: "Gothic" }, IDS), "gothic");
  assert.equal(pickPeriod({ url: "", stored: 3 }, IDS), null);
  assert.equal(pickPeriod({ url: "baroque" }, IDS), null);
});

test("menuEntries on the start screen: every period in index order, none current, no targets", () => {
  const m = menuEntries(PERIODS, t);
  assert.deepEqual(m.map((e) => e.id), ["romanesque", "gothic"]);
  assert.equal(m[0].name, "Romanesque");
  assert.equal(m[1].dates, "From the 1130s");
  assert.ok(m.every((e) => !e.current && e.target === null && e.churches.length === 0));
});
test("menuEntries: the current period with one church targets its door and lists no churches", () => {
  const m = menuEntries(PERIODS, t, "gothic", LAYOUT, [door("gothic", -12, 0)]);
  const g = m.find((e) => e.id === "gothic");
  assert.equal(g.current, true);
  assert.deepEqual(g.target, { x: -12, z: 0, yaw: -Math.PI / 2 });
  assert.deepEqual(g.churches, []);
  assert.equal(m.find((e) => e.id === "romanesque").target, null);
});
test("menuEntries: with several churches the current period targets its start and lists them", () => {
  const cs = [door("a", 10, 20), door("b", -30, 5)];
  const m = menuEntries(PERIODS, t, "romanesque", LAYOUT, cs);
  const r = m.find((e) => e.id === "romanesque");
  assert.deepEqual(r.target, startPose(LAYOUT));
  assert.deepEqual(r.churches.map((c) => c.id), ["a", "b"]);
});
test("menuEntries falls back to the id for a period without text", () => {
  assert.equal(menuEntries([{ id: "baroque", era: 6 }], t)[0].name, "baroque");
});

// A branched index like src/world/periods.json: a shared trunk, then a western and an eastern stream.
const BRANCHED = [
  { id: "ec", era: 1, stream: "common", layout: "a" },
  { id: "pre", era: 6, stream: "west", planned: true },
  { id: "rom", era: 3, stream: "west", layout: "b" },
  { id: "got", era: 4, stream: "west", layout: "c" },
  { id: "byz", era: 2, stream: "east", alongside: ["pre", "rom", "got"], layout: "d" },
  { id: "ren", era: 5, stream: "west", layout: "e" },
  { id: "bar", era: 7, stream: "west", planned: true },
  { id: "rus", era: 8, stream: "east", planned: true },
];
const tb = { eras: { rom: { name: "Romanesque", dates: { text: "11th" } } }, timeline: { names: { pre: "Pre-Romanesque", rom: "unused" } } };

test("builtPeriods drops the planned periods", () => {
  assert.deepEqual(builtPeriods(BRANCHED).map((p) => p.id), ["ec", "rom", "got", "byz", "ren"]);
});
test("menuEntries: trunk first, then each stream in index order; planned ones flagged, without dates", () => {
  const m = menuEntries(BRANCHED, tb);
  assert.deepEqual(m.map((e) => e.id), ["ec", "pre", "rom", "got", "ren", "bar", "byz", "rus"]);
  assert.deepEqual(m.map((e) => e.stream), ["common", "west", "west", "west", "west", "west", "east", "east"]);
  const pre = m.find((e) => e.id === "pre");
  assert.equal(pre.planned, true);
  assert.equal(pre.name, "Pre-Romanesque");
  assert.equal(pre.dates, "");
  assert.equal(m.find((e) => e.id === "rom").name, "Romanesque", "eras text wins over timeline.names");
  assert.deepEqual(menuEntries(BRANCHED, tb, null, null, [], { planned: false }).map((e) => e.id), ["ec", "rom", "got", "ren", "byz"]);
});
test("menuEntries: a planned period is never current and has no target", () => {
  const e = menuEntries(BRANCHED, tb, "pre", LAYOUT, [door("x", 1, 2)]).find((x) => x.id === "pre");
  assert.equal(e.current, false);
  assert.equal(e.target, null);
});
const place = (g) => Object.fromEntries(g.cells.map((c) => [c.entry.id, [c.row, c.col, c.span]]));
test("timelineGrid with planned periods: the trunk spans both rows, Byzantine runs under Pre-Romanesque to Gothic", () => {
  const g = timelineGrid(menuEntries(BRANCHED, tb));
  assert.equal(g.cols, 6);
  assert.equal(g.trunk, 1);
  assert.deepEqual(g.rows, ["west", "east"]);
  assert.deepEqual(place(g), {
    ec: [-1, 0, 1], pre: [0, 1, 1], rom: [0, 2, 1], got: [0, 3, 1], ren: [0, 4, 1], bar: [0, 5, 1],
    byz: [1, 1, 3], rus: [1, 4, 2],
  });
  assert.deepEqual(g.cells.map((c) => c.entry.id), menuEntries(BRANCHED, tb).map((e) => e.id), "menu order");
});
test("timelineGrid without planned periods: Byzantine under the built ones it ran alongside", () => {
  const g = timelineGrid(menuEntries(BRANCHED, tb, null, null, [], { planned: false }));
  assert.equal(g.cols, 4);
  assert.deepEqual(place(g), { ec: [-1, 0, 1], rom: [0, 1, 1], got: [0, 2, 1], ren: [0, 3, 1], byz: [1, 1, 2] });
});
test("timelineGrid: a period of a side stream without `alongside` follows the previous one; the last reaches the end", () => {
  const list = [
    { id: "a", stream: "common" }, { id: "w1", stream: "west" }, { id: "w2", stream: "west" }, { id: "w3", stream: "west" },
    { id: "e1", stream: "east" }, { id: "e2", stream: "east" },
  ].map((p) => ({ alongside: [], ...p }));
  assert.deepEqual(place(timelineGrid(list)), { a: [-1, 0, 1], w1: [0, 1, 1], w2: [0, 2, 1], w3: [0, 3, 1], e1: [1, 1, 1], e2: [1, 2, 2] });
  // No streams at all: one row of trunk periods, as before the branching.
  const flat = timelineGrid([{ id: "a", stream: "common", alongside: [] }, { id: "b", stream: "common", alongside: [] }]);
  assert.deepEqual(flat.rows, []);
  assert.deepEqual(place(flat), { a: [-1, 0, 1], b: [-1, 1, 1] });
});

test("nameFit: full size when the names fit, smaller when they touch, a list when they would be too small", () => {
  const o = { size: 21, min: 14, gap: 6 };
  assert.equal(nameFit([{ name: 90, other: 60, room: 100 }], o), 1);
  assert.equal(nameFit([{ name: 90, other: 60, room: 100 }, { name: 100, other: 60, room: 86 }], o), 0.8);
  assert.equal(nameFit([{ name: 107, other: 60, room: 70 }], o), null);
  assert.equal(nameFit([{ name: 40, other: 90, room: 90 }], o), null, "the dates do not shrink");
});

test("periodSearch sets the period, keeps flags bare, drops one-shot parameters", () => {
  assert.equal(periodSearch("", "gothic"), "?period=gothic");
  assert.equal(periodSearch("?debug&hour=13&period=romanesque", "gothic"), "?debug&hour=13&period=gothic");
  assert.equal(periodSearch("?debug&view=1,2,3,4,5,6&timeline&panel=gothic&quiz=x&preview", "romanesque"), "?debug&preview&period=romanesque");
});
test("periodSearch keeps a ?lang= in step with the language chosen since; adds none", () => {
  assert.equal(periodSearch("?lang=en", "gothic", "hr"), "?lang=hr&period=gothic");
  assert.equal(periodSearch("?debug", "gothic", "hr"), "?debug&period=gothic");
});

// The data: src/world/periods.json and every period layout.
const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const json = (rel) => JSON.parse(readFileSync(join(ROOT, rel), "utf8"));
const index = json("src/world/periods.json").periods;

const built = builtPeriods(index);
const streams = json("src/world/periods.json").streams;

test("the period index: ids and eras unique, known streams, built ones with a layout, each with text in every language", () => {
  assert.ok(built.length > 0);
  assert.equal(new Set(index.map((p) => p.id)).size, index.length);
  assert.ok(index.every((p) => Number.isInteger(p.era)), "integer eras (a church model stores its era)");
  assert.equal(new Set(index.map((p) => p.era)).size, index.length);
  assert.deepEqual([...new Set(index.filter((p) => p.stream !== "common").map((p) => p.stream))], streams);
  for (const p of index) {
    assert.ok(p.stream === "common" || streams.includes(p.stream), `${p.id}: stream ${p.stream}`);
    for (const id of p.alongside ?? []) assert.ok(index.some((q) => q.id === id && q.stream === streams[0]), `${p.id}: alongside ${id}`);
    assert.equal(typeof p.layout === "string", !p.planned, `${p.id}: a layout exactly when built`);
    for (const [code, { TEXT }] of Object.entries(LANGS)) {
      assert.ok(TEXT.eras[p.id]?.name ?? (p.planned && TEXT.timeline.names[p.id]), `${code}: a name for ${p.id}`);
    }
  }
});
test("the branched timeline: Early Christian, then West and East, Byzantine alongside Pre-Romanesque to Gothic", () => {
  assert.deepEqual(streams, ["west", "east"]);
  const ids = (s) => index.filter((p) => p.stream === s).map((p) => p.id);
  assert.deepEqual(ids("common"), ["early_christian"]);
  assert.deepEqual(ids("west"), ["pre_romanesque", "romanesque", "gothic", "renaissance", "baroque", "protestant", "neoclassical", "modern"]);
  assert.deepEqual(ids("east"), ["byzantine", "russian_orthodox"]);
  assert.deepEqual(index.find((p) => p.id === "byzantine").alongside, ["pre_romanesque", "romanesque", "gothic"]);
});
test("every period layout: its id, ground, road, churches, a start west of the first door facing east", () => {
  const churchIds = new Set();
  for (const p of built) {
    const l = json(`src/world/${p.layout}`);
    assert.equal(l.id, p.id);
    assert.ok(l.ground.size > 0);
    assert.ok(l.road.width > 0 && l.road.points.length >= 2);
    assert.ok(l.churches.length >= 1);
    for (const c of l.churches) {
      assert.ok(typeof c.id === "string" && Number.isFinite(c.era) && c.pos.length === 2, `${p.id}: church ${c.id}`);
      assert.ok(!churchIds.has(c.id), `church ${c.id} in two periods`);
      churchIds.add(c.id);
    }
    const [sx, sz] = l.start.pos;
    const [dx, dz] = l.churches[0].pos;
    assert.ok(dx - sx >= 30 && dx - sx <= 70 && Math.abs(sz - dz) < 5, `${p.id}: start 30 to 70 m west of the door`);
    assert.ok(Math.abs(l.start.yaw + Math.PI / 2) < 1e-3, `${p.id}: start faces east`);
  }
});

test("menuEntries: a period with a baked night says so; a planned one never does", () => {
  const idx = [{ id: "a", era: 1, night: true }, { id: "b", era: 2 }, { id: "c", era: 3, night: true, planned: true }];
  const m = menuEntries(idx, { eras: {} });
  assert.deepEqual(m.map((e) => e.night), [true, false, false]);
});

test("the period index: a period with a night has a church with a night light set", () => {
  const { periods } = JSON.parse(readFileSync(new URL("../src/world/periods.json", import.meta.url), "utf8"));
  for (const p of periods.filter((q) => q.night)) {
    const layout = JSON.parse(readFileSync(new URL(`../src/world/${p.layout}`, import.meta.url), "utf8"));
    for (const c of layout.churches) {
      const m = JSON.parse(readFileSync(new URL(`../models/${c.id}/manifest.json`, import.meta.url), "utf8"));
      assert.ok(m.lightSets && Object.keys(m.night?.looks || {}).length, `${c.id} has no baked night`);
    }
  }
});

test("a paved square starts where its road stops (pavedFrom is the square's west edge)", async () => {
  const { surroundingsFor } = await import("../src/sim/surroundings.js");
  const { readFileSync } = await import("node:fs");
  for (const id of ["early_christian", "byzantine", "pre_romanesque", "romanesque", "gothic", "renaissance", "baroque", "protestant", "neoclassical", "russian_orthodox", "modern"]) {
    const layout = JSON.parse(readFileSync(new URL(`../src/world/periods/${id}.json`, import.meta.url)));
    assert.equal(layout.road.pavedFrom, surroundingsFor(id, layout).piazza?.x0, id);
  }
});
