import { test } from "node:test";
import assert from "node:assert/strict";
import { plan, resolveStatus, veilReady, settledFrames, loadingNote } from "../src/sim/stream.js";

const C = [{ id: "a", pos: [0, 100] }, { id: "b", pos: [0, 600] }];

test("loads near, keeps within hysteresis, unloads far", () => {
  assert.deepEqual(plan({ x: 0, z: 0 }, C, new Set(), 250, 400), { load: ["a"], unload: [] });
  assert.deepEqual(plan({ x: 0, z: 450 }, C, new Set(["a"]), 250, 400), { load: ["b"], unload: [] });
  assert.deepEqual(plan({ x: 0, z: 550 }, C, new Set(["a", "b"]), 250, 400), { load: [], unload: ["a"] });
});

test("load and unload lists are sorted nearest first", () => {
  const D = [{ id: "far", pos: [0, 200] }, { id: "near", pos: [0, 50] }, { id: "mid", pos: [100, 0] }];
  assert.deepEqual(plan({ x: 0, z: 0 }, D, new Set(), 250, 400).load, ["near", "mid", "far"]);
  const E = [{ id: "x", pos: [0, 900] }, { id: "y", pos: [0, 500] }];
  assert.deepEqual(plan({ x: 0, z: 0 }, E, new Set(["x", "y"]), 250, 400).unload, ["y", "x"]);
});

test("a model that fails to load or is stale shows a placeholder", () => {
  assert.equal(resolveStatus({ manifest: true, model: "error" }), "placeholder");
  assert.equal(resolveStatus({ manifest: true, model: "stale" }), "placeholder");
  assert.equal(resolveStatus({ manifest: false }), "placeholder");
  assert.equal(resolveStatus({ manifest: false, model: "ok" }), "placeholder");
  assert.equal(resolveStatus({ manifest: true, model: "ok" }), "loaded");
});

test("a church whose model is still loading draws nothing (no grey block)", () => {
  assert.equal(resolveStatus({ manifest: true }), "pending");
});

test("the start veil waits for the churches near the start, not for far ones, and not forever", () => {
  const start = { x: 0, z: 0 };
  const near = (status) => ({ pos: [0, 100], status });
  const far = { pos: [0, 600], status: "pending" };
  assert.equal(veilReady(start, [near("pending"), far], 250, 1, 8), false);
  assert.equal(veilReady(start, [near("loaded"), far], 250, 1, 8), true);
  assert.equal(veilReady(start, [near("failed")], 250, 1, 8), true, "a failed church shows its placeholder");
  assert.equal(veilReady(start, [near("placeholder")], 250, 1, 8), true);
  assert.equal(veilReady(start, [near("pending")], 250, 8, 8), true, "maxWait");
  assert.equal(veilReady(start, [], 250, 0, 8), true, "the start screen has no churches");
});

import { missingMeshes } from "../src/sim/stream.js";

const MAN = { lightmaps: { a_stone: {}, a_wood: {} }, windows: [{ mesh: "a_glass_w1" }, { mesh: "a_glass_w2" }] };
const model = (meshes) => (name) => meshes[name] ?? { isMesh: false, hasUv1: false };
const ALL = {
  a_stone: { isMesh: true, hasUv1: true }, a_wood: { isMesh: true, hasUv1: true },
  a_glass_w1: { isMesh: true, hasUv1: false }, a_glass_w2: { isMesh: true, hasUv1: false },
};

test("missingMeshes: a complete model has nothing missing", () => {
  assert.deepEqual(missingMeshes(MAN, model(ALL)), []);
});
test("missingMeshes: names a lightmap mesh and a window mesh that are absent", () => {
  const m = { ...ALL, a_wood: undefined, a_glass_w2: undefined };
  assert.deepEqual(missingMeshes(MAN, model(m)), ["a_wood", "a_glass_w2"]);
});
test("missingMeshes: a name that is not a mesh counts as missing", () => {
  assert.deepEqual(missingMeshes(MAN, model({ ...ALL, a_stone: { isMesh: false, hasUv1: true } })), ["a_stone"]);
});
test("missingMeshes: a lightmapped mesh without uv1 is stale, a window without uv1 is fine", () => {
  assert.deepEqual(missingMeshes(MAN, model({ ...ALL, a_stone: { isMesh: true, hasUv1: false } })), ["a_stone (no uv1)"]);
});
test("missingMeshes: manifest without lightmaps or windows", () => {
  assert.deepEqual(missingMeshes({}, () => ({ isMesh: false })), []);
});

test("the veil counts frames drawn with nothing left to warm up, and starts again when work appears", () => {
  let n = 0;
  n = settledFrames(n, true);
  assert.equal(n, 0);
  n = settledFrames(settledFrames(n, false), false);
  assert.equal(n, 2);
  assert.equal(settledFrames(n, true), 0);
});

test("a slow load is told, with the files counted over all churches; a fast one is not", () => {
  const p = [{ done: 3, total: 10 }, { done: 1, total: 4 }];
  assert.equal(loadingNote(p, 1, 1.5, "Loading"), null, "too early");
  assert.equal(loadingNote([{ done: 0, total: 0 }], 5, 1.5, "Loading"), null, "no manifest yet");
  assert.equal(loadingNote(p, 2, 1.5, "Loading"), "Loading 4 / 14");
});
