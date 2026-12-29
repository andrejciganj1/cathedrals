import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import { TUNING } from "../src/tuning.js";
import { personPlacement, personId } from "../src/sim/people.js";
import { boxToWorld } from "../src/sim/place.js";

const P = TUNING.people;

test("personPlacement: a standing person has a square round them, a kneeling one reaches back from the knees", () => {
  const at = { at: [3, 1], yaw: -Math.PI / 2 }; // facing east
  const placement = { pos: [10, -2] };
  const stand = personPlacement(at, placement, [], P);
  assert.deepEqual(stand.pos, [13, P.paving, -1]);
  assert.ok(Math.abs(stand.collider.x1 - stand.collider.x0 - 2 * P.radius) < 1e-9);
  const kneel = personPlacement({ ...at, kneels: true }, placement, [], P);
  assert.ok(Math.abs(kneel.collider.x0 - (13 - P.kneelBack - P.radius)) < 1e-9, "the feet are west of the knees");
  assert.ok(Math.abs(kneel.collider.x1 - (13 + P.radius)) < 1e-9);
  assert.ok(kneel.box.max[1] < stand.box.max[1]);
});

// Every person against the built church: on its floor, inside, clear of walls, furnishings and each other, with a
// built model, and the middle of the nave left open to walk.
for (const [church, spots] of Object.entries(P.spots)) {
  const m = JSON.parse(readFileSync(`models/${church}/manifest.json`, "utf8"));
  const layout = JSON.parse(readFileSync(`src/world/periods/${church}.json`, "utf8"));
  const placement = { pos: layout.churches.find((c) => c.id === church).pos };
  const walls = m.colliders.map((b) => boxToWorld(placement, b)).filter((b) => b.top === undefined || b.top > 0.05);
  const meets = (a, b) => a.x1 > b.x0 && a.x0 < b.x1 && a.z1 > b.z0 && a.z0 < b.z1;
  const placed = spots.map((s) => [s, personPlacement(s, placement, walls, P)]);
  for (const [spot, p] of placed) {
    test(`${personId(church, spot.id)} stands free inside the church`, () => {
      assert.ok(existsSync(`${P.folder}/${church}-${spot.id}.glb`), "no built model");
      const low = walls.filter((b) => !(b.bottom >= 2));
      assert.ok(!low.some((b) => meets(p.collider, b)), "overlaps a wall or furnishing");
      const [x, z] = [p.pos[0] - placement.pos[0], p.pos[2] - placement.pos[1]];
      assert.ok(m.interiors.some((b) => x >= b.min[0] && x <= b.max[0] && z >= b.min[2] && z <= b.max[2]), "not in an interior box");
      const mid = placement.pos[1];
      assert.ok(p.collider.z0 > mid + 0.9 || p.collider.z1 < mid - 0.9, "stands in the middle way");
      for (const [other, q] of placed) if (other !== spot) assert.ok(!meets(p.collider, q.collider), `overlaps ${other.id}`);
    });
  }
}
