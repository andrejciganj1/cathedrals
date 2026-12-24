import { test } from "node:test";
import assert from "node:assert/strict";
import { toWorld, toLocal, boxToWorld, aabbToWorld } from "../src/sim/place.js";

const P = { pos: [14, 95] };

test("place round-trips", () => {
  assert.deepEqual(toWorld(P, [1, 2, 3]), [15, 2, 98]);
  assert.deepEqual(toLocal(P, toWorld(P, [1, 2, 3])), [1, 2, 3]);
  assert.deepEqual(boxToWorld(P, { x0: 0, x1: 4, z0: -2, z1: -1 }), { x0: 14, x1: 18, z0: 93, z1: 94 });
});

test("aabbToWorld translates min and max, keeps y", () => {
  assert.deepEqual(aabbToWorld(P, { min: [0, 0, -5], max: [40, 18, 5] }), { min: [14, 0, 90], max: [54, 18, 100] });
});

test("boxToWorld keeps extra fields such as an id", () => {
  assert.deepEqual(boxToWorld(P, { x0: 0, x1: 1, z0: 0, z1: 1, id: "door" }), { x0: 14, x1: 15, z0: 95, z1: 96, id: "door" });
});
