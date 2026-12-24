import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import { TUNING } from "../src/tuning.js";
import { turnFootprint, lecternPlacement } from "../src/sim/lectern.js";
import { blocked } from "../src/sim/clergy.js";
import { boxToWorld } from "../src/sim/place.js";

const L = TUNING.lectern;

test("turnFootprint turns a footprint by quarter turns", () => {
  const f = { x0: -0.6, x1: 0.4, z0: -0.2, z1: 0.3 };
  assert.deepEqual(turnFootprint(f, 0), f);
  // half a turn mirrors both axes
  assert.deepEqual(turnFootprint(f, Math.PI), { x0: -0.4, x1: 0.6, z0: -0.3, z1: 0.2 });
  // a quarter turn left: +x goes to -z, +z to +x
  assert.deepEqual(turnFootprint(f, Math.PI / 2), { x0: -0.2, x1: 0.3, z0: -0.4, z1: 0.6 });
});

test("lecternPlacement stands on the floor under the spot", () => {
  const placement = { pos: [100, 50] };
  const floors = [{ x0: 130, x1: 140, z0: 45, z1: 55, top: 0.4 }];
  const p = lecternPlacement({ at: [35, 2] }, placement, floors, { x0: -0.3, x1: 0.3, z0: -0.2, z1: 0.2 }, 0.8);
  assert.deepEqual(p.pos, [135, 0.4, 52]);
  assert.equal(p.yaw, 0);
  assert.deepEqual(p.collider, { x0: 134.7, x1: 135.3, z0: 51.8, z1: 52.2 });
});

const built = JSON.parse(readFileSync("src/world/periods.json", "utf8"));
const periods = (built.periods ?? Object.values(built).flat()).filter((p) => p && p.id && p.layout);

test("every built period's church has a lectern spot", () => {
  assert.ok(periods.length >= 8);
  for (const p of periods) assert.ok(L.spots[p.id], `${p.id}: no TUNING.lectern.spots entry`);
});

// Every spot against its church's built manifest and its lectern's footprint: inside the church,
// clear of walls and furnishings, and with room for the player to pass on one side.
for (const [id, spot] of Object.entries(L.spots)) {
  const path = `models/${id}/manifest.json`;
  const info = `models/lecterns/${id}.json`;
  test(`lectern spot of ${id} stands free inside the church`, { skip: !existsSync(path) || !existsSync(info) }, () => {
    const m = JSON.parse(readFileSync(path, "utf8"));
    const { footprint } = JSON.parse(readFileSync(info, "utf8"));
    const layout = JSON.parse(readFileSync(`src/world/periods/${id}.json`, "utf8"));
    const placement = { pos: layout.churches.find((c) => c.id === id).pos };
    // boxes that start overhead (a gallery floor) are not in the way
    const colliders = m.colliders.filter((b) => !(b.bottom > 2.2)).map((b) => boxToWorld(placement, b));
    const p = lecternPlacement(spot, placement, colliders, footprint, L.maxFloor);
    const [x, y, z] = p.pos;
    const c = p.collider;
    const hit = colliders.find((b) => (b.top === undefined || b.top > L.maxFloor) &&
      c.x1 > b.x0 && c.x0 < b.x1 && c.z1 > b.z0 && c.z0 < b.z1);
    assert.ok(!hit, `${id}: the lectern overlaps a wall or furnishing ${JSON.stringify(hit)}`);
    const inside = m.interiors.some((b) => x - placement.pos[0] >= b.min[0] && x - placement.pos[0] <= b.max[0] &&
      z - placement.pos[1] >= b.min[2] && z - placement.pos[1] <= b.max[2]);
    assert.ok(inside, `${id}: the spot is not in an interior box`);
    assert.ok(y >= 0 && y <= L.maxFloor);
    // the player fits past it on the north or the south
    const r = TUNING.player.radius;
    const north = !blocked(x, c.z0 - r - 0.05, r, colliders, L.maxFloor);
    const south = !blocked(x, c.z1 + r + 0.05, r, colliders, L.maxFloor);
    assert.ok(north || south, `${id}: no way past the lectern`);
    // and the reader's place (west of the desk for yaw 0) is free
    const reader = [x - Math.cos(p.yaw) * 0.75, z + Math.sin(p.yaw) * 0.75];
    assert.ok(!blocked(reader[0], reader[1], r, colliders, L.maxFloor), `${id}: no room for the reader`);
  });
}
