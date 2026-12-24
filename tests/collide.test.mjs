import { test } from "node:test";
import assert from "node:assert/strict";
import { moveCircle, floorUnder } from "../src/sim/collide.js";

const WALLS = [{ x0: -1.8, x1: 0, z0: -10, z1: -1.5 }, { x0: -1.8, x1: 0, z0: 1.5, z1: 10 }]; // west wall with 3 m door
test("passes through a 3 m door", () => {
  const p = moveCircle({ x: -5, z: 0 }, { x: 6, z: 0 }, 0.3, WALLS);
  assert.ok(Math.abs(p.x - 1) < 1e-9 && Math.abs(p.z) < 1e-9);
});
test("blocked by a wall and slides along it", () => {
  const p = moveCircle({ x: -5, z: 5 }, { x: 6, z: 1 }, 0.3, WALLS);
  assert.ok(p.x <= -1.8 - 0.3 + 1e-9);
  assert.ok(p.z > 5.5);
});
test("never ends inside a box, even when the step is long", () => {
  const p = moveCircle({ x: -5, z: 5 }, { x: 20, z: 0 }, 0.3, WALLS);
  assert.ok(p.x <= -2.1 + 1e-9);
});
test("no boxes and zero delta", () => {
  assert.deepEqual(moveCircle({ x: 1, z: 2 }, { x: 0, z: 0 }, 0.3, []), { x: 1, z: 2, floor: 0 });
  const q = moveCircle({ x: 1, z: 2 }, { x: 3, z: -1 }, 0.3, []);
  assert.ok(Math.abs(q.x - 4) < 1e-9 && Math.abs(q.z - 1) < 1e-9);
});

// Three steps of 0.15 m up to a platform at 0.45 (x 2..5), with a wall behind it and a 0.6 m block.
const STAIR = [
  { x0: 0, x1: 5, z0: -2, z1: 2, top: 0.15 },
  { x0: 1, x1: 5, z0: -2, z1: 2, top: 0.3 },
  { x0: 2, x1: 5, z0: -2, z1: 2, top: 0.45 },
  { x0: 5, x1: 6, z0: -2, z1: 2 },
  { x0: 3, x1: 4, z0: 1, z1: 2, top: 1.05 },
];
test("walks up a stair step by step and stands on its top", () => {
  const p = moveCircle({ x: -2, z: 0 }, { x: 8, z: 0 }, 0.3, STAIR, 0, 0.3);
  assert.ok(Math.abs(p.x - 4.7) < 1e-9, "stopped by the wall behind the platform");
  assert.equal(p.floor, 0.45);
});
test("a rise above stepUp blocks like a wall; without stepUp every box blocks", () => {
  const p = moveCircle({ x: -2, z: 0 }, { x: 4, z: 0 }, 0.3, [{ x0: 0, x1: 5, z0: -2, z1: 2, top: 0.45 }], 0, 0.3);
  assert.ok(Math.abs(p.x + 0.3) < 1e-9);
  assert.equal(p.floor, 0);
  const q = moveCircle({ x: -2, z: 0 }, { x: 4, z: 0 }, 0.3, STAIR);
  assert.ok(Math.abs(q.x + 0.3) < 1e-9);
  // standing on the platform the 0.6 m block (top 1.05) is still too high
  const r = moveCircle({ x: 3.5, z: -1 }, { x: 0, z: 2 }, 0.3, STAIR, 0.45, 0.3);
  assert.ok(Math.abs(r.z - 0.7) < 1e-9);
});
test("walks down off the platform to the ground", () => {
  const p = moveCircle({ x: 4, z: 0 }, { x: -6, z: 0 }, 0.3, STAIR, 0.45, 0.3);
  assert.ok(Math.abs(p.x + 2) < 1e-9);
  assert.equal(p.floor, 0);
});
test("floorUnder: the highest top within reach the circle overlaps, else the ground", () => {
  assert.equal(floorUnder(2.5, 0, 0.3, STAIR, 0.3, 0.3), 0.45);
  assert.equal(floorUnder(1.5, 0, 0.3, STAIR, 0.15, 0.3), 0.3, "only the steps within reach count");
  assert.equal(floorUnder(-0.2, 0, 0.3, STAIR, 0, 0.3), 0.15, "the circle's edge on the first step");
  assert.equal(floorUnder(-0.3, 0, 0.3, STAIR, 0, 0.3), 0, "touching is not overlapping");
  assert.equal(floorUnder(-1, 0, 0.3, STAIR, 0.45, 0.3), 0);
  assert.equal(floorUnder(5.5, 0, 0.3, [STAIR[3]], 0.45, 0.3), 0, "a box without a top is never a floor");
});
test("treads as deep as the radius are climbed without catching", () => {
  const shallow = [0.15, 0.3, 0.45, 0.6].map((top, k) => ({ x0: 0.3 * k, x1: 10, z0: -2, z1: 2, top }));
  let p = { x: -1, z: 0, floor: 0 };
  for (let i = 0; i < 100; i++) p = moveCircle(p, { x: 0.05, z: 0 }, 0.3, shallow, p.floor, 0.25);
  assert.equal(p.floor, 0.6);
  assert.ok(p.x > 2.5);
});
test("multi-level: walks under an elevated loft and parapet, and walks on top of the loft stopped by its parapet", () => {
  const loft = [
    { x0: 0, x1: 3, z0: -4, z1: 4, top: 5.0, bottom: 4.6 },      // loft floor slab over a doorway
    { x0: 0, x1: 0.2, z0: -4, z1: 4, top: 6.1, bottom: 5.0 },    // west parapet on the loft
    { x0: 2.8, x1: 3, z0: -4, z1: 4, top: 6.1, bottom: 5.0 },    // east parapet on the loft
  ];
  // On the ground (floor 0), walk freely underneath both parapets and the loft slab
  const under = moveCircle({ x: -2, z: 0 }, { x: 7, z: 0 }, 0.3, loft, 0, 0.25, 1.8);
  assert.ok(Math.abs(under.x - 5) < 1e-9, "walks right under the loft");
  assert.equal(under.floor, 0);
  // Up on the loft (floor 5.0), walk across along z freely, and stay contained by the west parapet
  const along = moveCircle({ x: 1.5, z: -2 }, { x: 0, z: 4 }, 0.3, loft, 5.0, 0.25, 1.8);
  assert.ok(Math.abs(along.z - 2) < 1e-9);
  assert.equal(along.floor, 5.0);
  const stopped = moveCircle({ x: 1.5, z: 0 }, { x: -3, z: 0 }, 0.3, loft, 5.0, 0.25, 1.8);
  assert.ok(stopped.x >= 0.2 + 0.3 - 1e-9, "west parapet keeps walker on the loft");
  assert.equal(stopped.floor, 5.0);
});
