// The Romanesque church's crypt under its raised choir: walking, the priest above it, the eye's adaptation.
// From the church script's own manifest, so it holds before the next bake too.
import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { stepPlayer } from "../src/sim/player.js";
import { clericPlacement } from "../src/sim/clergy.js";
import { lecternPlacement } from "../src/sim/lectern.js";
import { exposureZones, zonesTarget } from "../src/sim/exposure.js";
import { boxToWorld } from "../src/sim/place.js";
import { surroundingsFor } from "../src/sim/surroundings.js";
import { LABEL_BOXES } from "../src/sim/labels.js";
import { TUNING } from "../src/tuning.js";
import { readFileSync } from "node:fs";

const built = (id) => JSON.parse(execFileSync("python3", ["-I", "-c", `
import sys, json
sys.path.insert(0, "tools/blender")
import church
from churches import ${id} as r
print(json.dumps(church.manifest(r.compose())))`], { cwd: new URL("..", import.meta.url), maxBuffer: 1 << 26 }));
const manifest = built("romanesque");
const placement = { pos: [0, 0] };
const colliders = manifest.colliders.map((b) => boxToWorld(placement, b));
const { clergy, lectern: L } = TUNING;
const cleric = clericPlacement(clergy.spots.romanesque, placement, colliders, clergy);
const lectern = lecternPlacement(L.spots.romanesque, placement, colliders, { x0: -0.4, x1: 0.4, z0: -0.4, z1: 0.4 }, L.maxFloor);
const boxes = [...colliders, cleric.collider, lectern.collider];
const CHOIR = 3.3;

// Walks the page's own player through plan points [x, z]; returns the floor height at each.
function walk(points) {
  let p = { x: points[0][0], z: points[0][1], yaw: 0, pitch: 0 };
  const floors = [];
  for (const [x, z] of points.slice(1)) {
    for (let n = 0; Math.hypot(x - p.x, z - p.z) > 0.15; n++) {
      assert.ok(n < 6000, `stuck at ${p.x.toFixed(2)}, ${p.z.toFixed(2)} (floor ${p.floor}) on the way to ${x}, ${z}`);
      p = stepPlayer({ ...p, yaw: Math.atan2(-(x - p.x), -(z - p.z)) }, new Set(["forward"]), 1 / 60, boxes);
    }
    floors.push(+p.floor.toFixed(2));
  }
  return floors;
}

test("from the west door through the south aisle down to the crypt's altar and out by the north way", () => {
  const route = [[-8, 0], [3, 0], [3.4, 8.8], [38, 8.8], [46, 8.8], [50.5, 4.1], [55.5, 4.1], [56, 0], [64.2, 0], [56, 0], [55.5, -4.1], [50.5, -4.1], [47.5, -14]];
  assert.deepEqual(walk(route), Array(12).fill(0));
});

test("up the stair to the high altar", () => {
  const route = [[-8, 0], [36, 0], [37, 2], [41, 2], [47.5, 1], [53.5, 0], [60, 0], [64.5, 0]];
  assert.deepEqual(walk(route).slice(-3), [CHOIR, CHOIR, CHOIR]);
});

test("no running jump clears the parapets of the choir and its stair", () => {
  for (const [x, z, yaw, floor] of [[55, 4, Math.PI / 2, CHOIR], [55, -4, Math.PI / 2, CHOIR], [51, 1.5, Math.PI, null], [51, -1.5, 0, null]]) {
    let p = { x, z, yaw, pitch: 0, floor: floor ?? 2 };
    for (let n = 0; n < 240; n++) {
      p = stepPlayer(p, new Set(["forward", "jump", "run"]), 1 / 60, boxes);
      assert.ok(p.floor > 0.5, `fell to ${p.floor} at ${p.x.toFixed(2)}, ${p.z.toFixed(2)} from ${x}, ${z}`);
    }
  }
});

test("the priest stands in the choir and leaves the crypt under him free; the lectern stands between the stalls", () => {
  assert.equal(cleric.pos[1], CHOIR);
  assert.ok(cleric.collider.bottom > 3 && cleric.collider.top > 5);
  assert.equal(lectern.pos[1], 0);
  assert.equal(lectern.collider.bottom, undefined);
});

test("the eye adapts to the crypt below its ceiling only", () => {
  const rooms = manifest.rooms.map((r) => ({ ...r, ambient: 0.004 }));
  const c = { id: "romanesque", status: "loaded", placement, ambient: 0.04, interiors: manifest.interiors, manifest: { ...manifest, rooms, lighting: "full" } };
  const { zones } = exposureZones([c], TUNING.exposure);
  const [z] = zones;
  assert.ok(z.rooms[0].inside > z.inside);
  const at = (p) => zonesTarget(p, zones, TUNING.exposure.outside, TUNING.exposure.blendDistance);
  assert.equal(at([60, 1.65, 0]), z.rooms[0].inside);
  assert.equal(at([60, CHOIR + 1.65, 0]), z.inside);
  assert.equal(at([30, 1.65, 0]), z.inside);
  // climbing the choir stair, looking east past the ways into the crypt: no change on the way up
  const E = TUNING.exposure;
  for (let x = 40; x <= 52.6; x += 0.5) {
    assert.equal(zonesTarget([x, 1.65 + Math.max(0, x - 48.2) * 0.73, 0], zones, E.outside, E.blendDistance, E.approachDistance), z.inside, `x ${x}`);
  }
});

test("nothing round either church stands in it", () => {
  for (const [id, m] of [["romanesque", manifest], ["gothic", built("gothic")]]) {
    const layout = JSON.parse(readFileSync(new URL(`../src/world/periods/${id}.json`, import.meta.url)));
    const s = surroundingsFor(id, layout);
    const [ox, oz] = layout.churches[0].pos;
    const b = m.bounds;
    const hit = [...s.buildings, ...s.walls].filter((o) => o.x0 - ox < b.max[0] && o.x1 - ox > b.min[0] && o.z0 - oz < b.max[2] && o.z1 - oz > b.min[2]);
    assert.deepEqual(hit, [], id);
  }
});

test("the label boxes lie inside the church they belong to", () => {
  for (const [id, { bounds: b }] of [["romanesque", manifest], ["gothic", built("gothic")]]) for (const q of LABEL_BOXES[id]) for (const k of [0, 1, 2]) assert.ok(q.min[k] >= b.min[k] && q.max[k] <= b.max[k], q.id);
});
