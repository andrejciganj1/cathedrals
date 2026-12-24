import { test } from "node:test";
import assert from "node:assert/strict";
import { shadowTargets, unionBounds, distanceToBounds } from "../src/sim/shadow.js";

const box = (x0, z0, x1, z1, h = 20) => ({ min: [x0, 0, z0], max: [x1, h, z1] });
const ROM = { id: "romanesque", bounds: box(14, 83, 62, 107, 30) };
const GOT = { id: "gothic", bounds: box(14, 220, 90, 250, 50) };
const ids = (l) => l.map((c) => c.id);

test("inside a church's bounds only that church is covered", () => {
  assert.deepEqual(ids(shadowTargets({ x: 30, z: 95 }, [ROM, GOT], 250)), ["romanesque"]);
});
test("outside, every church within range is covered, nearest first", () => {
  // at (0, 150): the Romanesque is 45 m away, the Gothic 71 m
  assert.ok(distanceToBounds(0, 150, ROM.bounds) < distanceToBounds(0, 150, GOT.bounds));
  assert.deepEqual(ids(shadowTargets({ x: 0, z: 150 }, [GOT, ROM], 250)), ["romanesque", "gothic"]);
  assert.deepEqual(ids(shadowTargets({ x: 0, z: 5 }, [ROM, GOT], 250)), ["romanesque", "gothic"]);
});
test("a church beyond range is left out, but the nearest is always covered", () => {
  assert.deepEqual(ids(shadowTargets({ x: 0, z: 5 }, [ROM, GOT], 100)), ["romanesque"]);
  assert.deepEqual(ids(shadowTargets({ x: 0, z: -900 }, [ROM, GOT], 100)), ["romanesque"]);
});
test("churches without bounds (manifest not loaded) are skipped; none gives none", () => {
  assert.deepEqual(ids(shadowTargets({ x: 0, z: 5 }, [{ id: "x", bounds: null }, GOT], 250)), ["gothic"]);
  assert.deepEqual(shadowTargets({ x: 0, z: 5 }, [], 250), []);
  assert.equal(unionBounds([]), null);
});
test("unionBounds spans all boxes", () => {
  assert.deepEqual(unionBounds([ROM, GOT]), { min: [14, 0, 83], max: [90, 50, 250] });
});
