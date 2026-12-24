import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { BOOKS, bookStyle, splitInitial, readingPose, lerpPose, ease, bookFrame, fitDistance, rng, seedOf } from "../src/sim/book.js";
import { FACES } from "../src/sim/lettering.js";

const KINDS = ["rubric", "gilded", "interlace", "foliate", "flourished", "whitevine", "woodcut", "cinnabar"];
const HEADS = ["ansata", "pi", "knot", "alternate", "rubric", "gold", "fleuron", "zastavka"];

test("every built period has a book with a known initial, headpiece and face", () => {
  const periods = JSON.parse(readFileSync(new URL("../src/world/periods.json", import.meta.url)));
  const list = Array.isArray(periods) ? periods : periods.periods ?? Object.values(periods).flat();
  const built = list.filter((p) => p.layout).map((p) => p.id);
  assert.ok(built.length >= 8);
  for (const id of built) {
    const b = BOOKS[id];
    assert.ok(b, `no book for ${id}`);
    assert.ok(KINDS.includes(b.kind), `${id}: initial ${b.kind}`);
    assert.ok(HEADS.includes(b.head), `${id}: head ${b.head}`);
    assert.ok(FACES[b.face], `${id}: face ${b.face}`);
    assert.ok([1, 2].includes(b.columns));
    for (const k of ["page", "ink", "rubric", "cover", "edge"]) assert.match(b[k], /^#[0-9a-f]{6}$/, `${id}.${k}`);
  }
  assert.equal(bookStyle("nowhere"), BOOKS.romanesque);
});

test("splitInitial keeps opening punctuation and the rest", () => {
  assert.deepEqual(splitInitial("Gothic took shape"), { lead: "", letter: "G", rest: "othic took shape" });
  assert.deepEqual(splitInitial("„Četiri"), { lead: "„", letter: "Č", rest: "etiri" });
  assert.equal(splitInitial("..."), null);
  assert.equal(splitInitial(""), null);
});

test("the reading pose looks straight down the desk's normal at the book", () => {
  const tilt = 0.45;
  const p = readingPose([10, 1, -3], tilt, 0.5);
  assert.equal(p.yaw, -Math.PI / 2);
  // the view direction (yaw -pi/2 faces +x) at that pitch points back at the centre
  const dir = [Math.cos(p.pitch), Math.sin(p.pitch)];
  const to = [10 - p.x, 1 - p.y];
  const len = Math.hypot(...to);
  assert.ok(Math.abs(dir[0] - to[0] / len) < 1e-9 && Math.abs(dir[1] - to[1] / len) < 1e-9);
  assert.ok(Math.abs(len - 0.5) < 1e-9);
  assert.equal(p.z, -3);
});

test("lerpPose eases and turns the short way round", () => {
  const a = { x: 0, y: 0, z: 0, yaw: 3, pitch: 0 };
  const b = { x: 2, y: 1, z: 0, yaw: -3, pitch: -1 };
  assert.deepEqual(lerpPose(a, b, 0), a);
  const end = lerpPose(a, b, 1);
  assert.ok(Math.abs(end.x - 2) < 1e-12 && Math.abs(end.pitch + 1) < 1e-12);
  assert.ok(Math.abs(Math.cos(end.yaw) - Math.cos(-3)) < 1e-9 && Math.abs(Math.sin(end.yaw) - Math.sin(-3)) < 1e-9);
  const mid = lerpPose(a, b, 0.5);
  assert.ok(mid.yaw > 3, "through pi, not through 0");
  assert.equal(ease(-1), 0);
  assert.equal(ease(2), 1);
});

test("the book fills the asked share of the screen, and the eye's distance fits it", () => {
  const f = bookFrame(1920, 1080, 1.46, 0.62);
  assert.ok(Math.abs(f.frac - 0.62) < 1e-9);
  const tall = bookFrame(1000, 400, 1.46, 0.62);
  assert.ok(tall.h <= 0.86 * 400 + 1e-9 && tall.frac < 0.62);
  const hfov = 2 * Math.atan(Math.tan((70 * Math.PI) / 360) * (16 / 9));
  const d = fitDistance(0.54, hfov, 0.62, 0.1, 5);
  assert.ok(Math.abs(0.54 / (2 * d * Math.tan(hfov / 2)) - 0.62) < 1e-9);
  assert.equal(fitDistance(0.54, hfov, 0.01, 0.3, 0.9), 0.9);
});

test("the ornament's random numbers repeat for the same seed", () => {
  const a = rng(seedOf("gothic:G"));
  const b = rng(seedOf("gothic:G"));
  for (let i = 0; i < 5; i++) assert.equal(a(), b());
  assert.notEqual(seedOf("a"), seedOf("b"));
});
