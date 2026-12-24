import { test } from "node:test";
import assert from "node:assert/strict";
import { entries } from "../src/sim/timeline.js";
import { aimedAt } from "../src/sim/aim.js";

const t = { eras: { romanesque: { name: "Romanesque", dates: { text: "c. 1000 to 1200" } }, gothic: { name: "Gothic", dates: { text: "c. 1140 to 1500" } } } };

test("timeline lists churches in era order with approach points west of the door", () => {
  const cs = [
    { id: "gothic", era: 4, placement: { pos: [14, 235] }, manifest: { door: { x: 0, z: 0, width: 4 } } },
    { id: "romanesque", era: 3, placement: { pos: [14, 95] }, manifest: { door: { x: 0, z: 0, width: 3 } } },
  ];
  const e = entries(cs, t);
  assert.deepEqual(e.map((x) => x.id), ["romanesque", "gothic"]);
  assert.deepEqual(e[0].approach, { x: 2, z: 95, yaw: -Math.PI / 2 });
  assert.equal(e[0].name, "Romanesque");
  assert.equal(e[1].dates, "c. 1140 to 1500");
});

test("a church without a manifest still gets an approach point", () => {
  const cs = [{ id: "gothic", era: 4, placement: { pos: [14, 235] }, manifest: null }];
  assert.deepEqual(entries(cs, t)[0].approach, { x: 2, z: 235, yaw: -Math.PI / 2 });
});

test("a door offset moves the approach point", () => {
  const cs = [{ id: "gothic", era: 4, placement: { pos: [14, 235] }, manifest: { door: { x: 1, z: 2, width: 4 } } }];
  assert.deepEqual(entries(cs, t)[0].approach, { x: 3, z: 237, yaw: -Math.PI / 2 });
});

test("aimedAt: in range and in the view cone only", () => {
  const targets = [{ id: "a", pos: [0, 1, -3] }];
  const eye = [0, 1.65, 0];
  assert.equal(aimedAt(eye, [0, 0, -1], targets, 4, 0.9), "a");
  assert.equal(aimedAt(eye, [1, 0, 0], targets, 4, 0.9), null, "looking away");
  assert.equal(aimedAt([0, 1.65, 6], [0, 0, -1], targets, 4, 0.9), null, "too far");
});

test("aimedAt picks the target nearest the view centre", () => {
  const targets = [{ id: "side", pos: [1, 1, -3] }, { id: "mid", pos: [0, 1, -3.5] }];
  assert.equal(aimedAt([0, 1.65, 0], [0, 0, -1], targets, 4, 0.9), "mid");
});
