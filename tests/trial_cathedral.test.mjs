// The 134 m Romanesque cathedral on trial: what the page needs for a crypt under a high choir.
import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { stepPlayer } from "../src/sim/player.js";
import { clericPlacement } from "../src/sim/clergy.js";
import { lecternPlacement } from "../src/sim/lectern.js";
import { exposureZones, zonesTarget } from "../src/sim/exposure.js";
import { boxToWorld } from "../src/sim/place.js";
import { surroundingsFor } from "../src/sim/surroundings.js";
import { readFileSync } from "node:fs";
import { TUNING } from "../src/tuning.js";

const manifest = JSON.parse(execFileSync("python3", ["-I", "-c", `
import sys, json
sys.path.insert(0, "tools/blender")
import church
from churches import romanesque_cathedral as r
print(json.dumps(church.manifest(r.compose())))`], { cwd: new URL("..", import.meta.url), maxBuffer: 1 << 26 }));
const layout = JSON.parse(readFileSync(new URL("../src/world/trials/romanesque_cathedral.json", import.meta.url)));
const placement = { pos: [0, 0] };
const colliders = manifest.colliders.map((b) => boxToWorld(placement, b));
const cleric = clericPlacement(layout.spots.clergy, placement, colliders, TUNING.clergy);
const lectern = lecternPlacement(layout.spots.lectern, placement, colliders, { x0: -0.4, x1: 0.4, z0: -0.4, z1: 0.4 }, TUNING.lectern.maxFloor);
const boxes = [...colliders, cleric.collider, lectern.collider];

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

const IN = [[-90, 0], [-6, 0], [10, 0], [77.75, 0]];
const NAVE = 1.98, CHOIR = 5.72;

test("cathedral: from the road down the north crypt stair, under the choir and up the south one", () => {
  const down = [[77.75, -13], [89, -13], [96.5, -13], [97, -16], [105.8, -8.2], [105.8, 0], [111, 0], [114, 2.2]];
  const up = [[111, 0], [105.8, 0], [105.8, 8.2], [97, 16], [96.5, 13], [89, 13], [77.75, 13], [77.75, 0]];
  assert.deepEqual(walk([...IN, ...down, ...up]), [0, NAVE, NAVE, NAVE, NAVE, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, NAVE, NAVE, NAVE]);
});

test("cathedral: up the choir stair to both transept arms, the altar and the throne", () => {
  const route = [[80, 3], [87, 3], [96, 3], [106.3, 3.2], [106.3, 12], [106.3, -12], [106.3, 3], [112, 4.5], [119, 4.5], [122, 3], [124, 2.6]];
  assert.deepEqual(walk([...IN, ...route]).slice(5), Array(9).fill(CHOIR));
});

test("cathedral: the cleric and the lectern stand in the choir and leave the crypt under them free", () => {
  for (const p of [cleric, lectern]) {
    assert.equal(p.pos[1], 5.72);
    assert.ok(p.collider.bottom > 5 && p.collider.top > 7);
  }
});

test("cathedral: the eye adapts to the crypt below its ceiling only", () => {
  const rooms = manifest.rooms.map((r) => ({ ...r, ambient: 0.004 }));
  const c = { id: "x", status: "loaded", placement, ambient: 0.04, interiors: manifest.interiors, manifest: { ...manifest, rooms, lighting: "full" } };
  const { zones } = exposureZones([c], TUNING.exposure);
  const [z] = zones;
  assert.ok(z.rooms[0].inside > z.inside);
  const at = (p) => zonesTarget(p, zones, TUNING.exposure.outside, TUNING.exposure.blendDistance);
  assert.equal(at([112, 1.65, 0]), z.rooms[0].inside);
  assert.equal(at([112, 7.4, 0]), z.inside);
  assert.equal(at([50, 3.6, 0]), z.inside);
  assert.equal(at([1, 3.6, 0]) > TUNING.exposure.outside, true, "the raised west door leads inside");
});

test("cathedral: nothing of the precinct stands in the church", () => {
  const s = surroundingsFor("romanesque_cathedral", layout);
  const b = manifest.bounds;
  const hit = [...s.buildings, ...s.walls].filter((o) => o.x0 < b.max[0] && o.x1 > b.min[0] && o.z0 < b.max[2] && o.z1 > b.min[2]);
  assert.deepEqual(hit.filter((o) => !(o.x1 < 50 && o.z0 >= 18)), []);
});
