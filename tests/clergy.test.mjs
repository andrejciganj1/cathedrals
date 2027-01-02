import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import { TUNING } from "../src/tuning.js";
import { floorAt, blocked, clericPlacement, settle, idlePose, clericId } from "../src/sim/clergy.js";
import { boxToWorld } from "../src/sim/place.js";

const C = TUNING.clergy;
const near = (a, b, eps = 1e-9) => Math.abs(a - b) <= eps;

test("floorAt takes the highest low top holding the point", () => {
  const boxes = [
    { x0: 0, x1: 10, z0: -5, z1: 5, top: 0.3 },
    { x0: 2, x1: 4, z0: -1, z1: 1, top: 0.45 },
    { x0: 2, x1: 4, z0: -1, z1: 1, top: 1.1 }, // an altar: too high to stand on
    { x0: 20, x1: 21, z0: 0, z1: 1 }, // a wall
  ];
  assert.equal(floorAt(3, 0, boxes, 0.8), 0.45);
  assert.equal(floorAt(8, 0, boxes, 0.8), 0.3);
  assert.equal(floorAt(30, 0, boxes, 0.8), 0);
});

test("blocked sees walls and tall boxes, not floors", () => {
  const boxes = [{ x0: 0, x1: 10, z0: -5, z1: 5, top: 0.3 }, { x0: 2, x1: 4, z0: -1, z1: 1, top: 1.1 }];
  assert.equal(blocked(5, 3, 0.3, boxes, 0.8), false);
  assert.equal(blocked(4.2, 0, 0.3, boxes, 0.8), true);
  assert.equal(blocked(20, 0, 0.3, [{ x0: 20.2, x1: 21, z0: -1, z1: 1 }], 0.8), true);
  // a gallery's floor overhead is no obstacle; the same box at head height is
  const slab = (bottom) => [{ x0: -1, x1: 1, z0: -1, z1: 1, top: bottom + 0.35, bottom }];
  assert.ok(!blocked(0, 0, 0.3, slab(7.65), 0.8, 1.9));
  assert.ok(blocked(0, 0, 0.3, slab(1.5), 0.8, 1.9));
});

test("clericPlacement puts him on the floor with a collider and an aim box", () => {
  const p = clericPlacement({ at: [3, 0.5], yaw: 1 }, { pos: [10, -2] }, [{ x0: 0, x1: 20, z0: -5, z1: 5, top: 0.4 }], C);
  assert.deepEqual(p.pos, [13, 0.4, -1.5]);
  assert.equal(p.yaw, 1);
  assert.ok(near(p.collider.x1 - p.collider.x0, 2 * C.radius));
  assert.equal(p.collider.top, undefined);
  assert.ok(near(p.box.min[1], 0.4) && near(p.box.max[1], 0.4 + C.aimHeight));
});

test("settle stays in [-1, 1] and lingers at its ends", () => {
  for (let i = 0; i <= 64; i++) {
    const v = settle((i / 64) * 2 * Math.PI, C.idle.swaySettle);
    assert.ok(v >= -1 - 1e-12 && v <= 1 + 1e-12);
  }
  assert.ok(near(settle(Math.PI / 2, 2.5), 1));
  // a quarter of the way from the peak the sharpened wave is still nearer its end than a sine
  assert.ok(settle(Math.PI / 4, 2.5) > Math.sin(Math.PI / 4));
  assert.ok(near(settle(1, 0), Math.sin(1)));
});

test("idlePose is subtle, bounded and continuous", () => {
  const I = C.idle;
  let prev = idlePose(0, 0.3, I);
  for (let t = 0; t < 60; t += 1 / 60) {
    const p = idlePose(t, 0.3, I);
    assert.ok(p.breath >= 0 && p.breath <= 1);
    assert.ok(Math.abs(p.lean) <= I.swayAngle + 1e-12 && Math.abs(p.shift) <= I.swayShift + 1e-12);
    assert.ok(Math.abs(p.headYaw) <= I.headYaw + 1e-12 && Math.abs(p.headPitch) <= I.headPitch + 1e-12);
    // no jumps from one frame to the next: well under a millimetre or a milliradian
    assert.ok(Math.abs(p.shift - prev.shift) < 1e-3 && Math.abs(p.lean - prev.lean) < 1e-3);
    prev = p;
  }
  // a statue it is not: over one sway period the weight does move from leg to leg
  const shifts = Array.from({ length: 100 }, (_, i) => idlePose((i / 100) * I.swayPeriod, 0, I).shift);
  assert.ok(Math.max(...shifts) - Math.min(...shifts) > I.swayShift);
  // and the motion stays subtle: under 1 degree of lean, 2 cm of shift
  assert.ok(I.swayAngle < Math.PI / 180 && I.swayShift <= 0.02 && I.breathDepth <= 0.02);
});

test("clericId", () => assert.equal(clericId("gothic"), "gothic.cleric"));

// Every spot in TUNING.clergy against its church's built manifest: on a sanctuary floor, inside the
// church, clear of altars, screens and walls, and with room for the player to pass on one side.
for (const [id, spot] of Object.entries(C.spots)) {
  const path = `models/${id}/manifest.json`;
  test(`cleric spot of ${id} stands free inside the church`, { skip: !existsSync(path) }, () => {
    const m = JSON.parse(readFileSync(path, "utf8"));
    const layout = JSON.parse(readFileSync(`src/world/periods/${id}.json`, "utf8"));
    const placement = { pos: layout.churches.find((c) => c.id === id).pos };
    const colliders = m.colliders.map((b) => boxToWorld(placement, b));
    const maxFloor = spot.maxFloor ?? C.maxFloor; // a high choir's spot names its own
    const p = clericPlacement(spot, placement, colliders, C);
    const [x, y, z] = p.pos;
    assert.ok(!blocked(x, z, C.radius, colliders, maxFloor, C.aimHeight), `${id}: the cleric overlaps a wall or furnishing`);
    const inside = m.interiors.some((b) => x - placement.pos[0] >= b.min[0] && x - placement.pos[0] <= b.max[0] &&
      z - placement.pos[1] >= b.min[2] && z - placement.pos[1] <= b.max[2]);
    assert.ok(inside, `${id}: the spot is not in an interior box`);
    assert.ok(y >= 0 && y <= maxFloor);
    // a player (radius TUNING.player.radius) fits past him on at least one side (north or south)
    const pass = C.radius + 2 * TUNING.player.radius + 0.05;
    assert.ok(!blocked(x, z - pass, TUNING.player.radius, colliders, maxFloor, C.aimHeight) ||
      !blocked(x, z + pass, TUNING.player.radius, colliders, maxFloor, C.aimHeight), `${id}: no way past the cleric`);
  });
}
