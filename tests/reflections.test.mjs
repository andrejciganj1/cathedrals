import test from "node:test";
import assert from "node:assert/strict";
import { polishOf, reflectionRoom } from "../src/sim/reflections.js";
import { TUNING } from "../src/tuning.js";

test("the capture stands in the largest room; the box holds every room in plan", () => {
  const nave = { min: [0, 0, -5], max: [40, 18, 5] }, aisle = { min: [0, 0, 5], max: [40, 8, 10] };
  const r = reflectionRoom([aisle, nave], 2);
  assert.deepEqual(r.at, [20, 2, 0]);
  assert.deepEqual(r.min, [0, 0, -5]);
  assert.deepEqual(r.max, [40, 18, 10]);
  assert.equal(reflectionRoom([], 2), null);
});

test("polish goes by material: marble yes, with its dim part; stone and paintings no", () => {
  const M = TUNING.reflections.materials;
  assert.ok(polishOf("baroque_floor_marble_dim", M));
  assert.ok(polishOf("byzantine_mosaic_gold", M));
  for (const n of ["gothic_stone_gothic", "gothic_altarpieces", "russian_orthodox_icons", "romanesque_plaster_romanesque"]) assert.equal(polishOf(n, M), null, n);
});
