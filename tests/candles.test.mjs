import test from "node:test";
import assert from "node:assert/strict";
import { groupPoints, centroid } from "../src/sim/candles.js";

test("an altar's pair shares a group, a stand across the church gets its own", () => {
  const pts = [[24.5, 1.51, -1.45], [24.5, 1.51, 1.45], [20.3, 1.12, -4.95], [20.3, 1.12, 4.95]];
  assert.deepEqual(groupPoints(pts, 3), [[0, 1], [2], [3]]);
  assert.deepEqual(groupPoints(pts, 1), [[0], [1], [2], [3]]);
  assert.deepEqual(groupPoints([], 3), []);
});

test("centroid is the group's mean point", () => {
  const pts = [[0, 1, -1], [2, 1, 1], [9, 9, 9]];
  assert.deepEqual(centroid(pts, [0, 1]), [1, 1, 0]);
});
