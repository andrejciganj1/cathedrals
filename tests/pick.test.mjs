import { test } from "node:test";
import assert from "node:assert/strict";
import { pickTarget } from "../src/sim/pick.js";

const T = [{ id: "near", min: [-1, 9, 4], max: [1, 11, 6] }, { id: "far", min: [-1, 9, 19], max: [1, 11, 21] }];

test("picks the nearest target along the ray within range", () => {
  assert.equal(pickTarget([0, 10, 0], [0, 0, 1], T, 45).id, "near");
  assert.equal(pickTarget([0, 10, 0], [0, 0, 1], T, 3), null);
  assert.equal(pickTarget([0, 10, 0], [0, 0, -1], T, 45), null);
});

test("reports the entry distance and ignores target order", () => {
  const r = pickTarget([0, 10, 0], [0, 0, 1], [...T].reverse(), 45);
  assert.deepEqual({ id: r.id, dist: r.dist }, { id: "near", dist: 4 });
  assert.deepEqual([r.min, r.max], [T[0].min, T[0].max]); // the box comes back, for the highlight
});

test("a ray that passes beside a box misses it", () => {
  assert.equal(pickTarget([0, 10, 0], [0, 1, 0], T, 45), null);
  assert.equal(pickTarget([5, 10, 0], [0, 0, 1], T, 45), null);
});

test("an axis-parallel ray inside a slab and a flat (zero-thickness) box", () => {
  const flat = [{ id: "flat", min: [0, 8.8, -1], max: [10, 8.8, 1] }];
  const d = Math.SQRT1_2;
  const r = pickTarget([0, 7.8, 0], [d, d, 0], flat, 45);
  assert.equal(r.id, "flat");
  assert.ok(Math.abs(r.dist - Math.SQRT2) < 1e-9);
  assert.equal(pickTarget([0, 7.8, 0], [1, 0, 0], flat, 45), null);
});

test("from inside a box the box is hit at distance 0", () => {
  const inside = pickTarget([0, 10, 5], [0, 0, 1], T, 45);
  assert.deepEqual({ id: inside.id, dist: inside.dist }, { id: "near", dist: 0 });
});

test("a target behind the occluder distance is not picked", () => {
  // the page passes maxDist = first church-mesh hit + 0.5
  assert.equal(pickTarget([0, 10, 0], [0, 0, 1], T.slice(1), 4.5), null);
  assert.equal(pickTarget([0, 10, 0], [0, 0, 1], T.slice(1), 19.2).id, "far");
});

import { buildTriangleBVH, raycastBVH, TRI_DOUBLE, TRI_PANE } from "../src/sim/pick.js";

const dist = (h) => (h ? h.dist : Infinity);

// Triangle soup: 9 floats per triangle (world positions), counter-clockwise front faces as in three.js.
function quad(x0, y0, z, size) { // facing +z (front seen from +z looking toward -z)
  return [x0, y0, z, x0 + size, y0, z, x0 + size, y0 + size, z, x0, y0, z, x0 + size, y0 + size, z, x0, y0 + size, z];
}

test("BVH ray: nearest front face within maxDist, back faces culled unless double-sided", () => {
  const tris = new Float32Array([...quad(-1, -1, -5, 2), ...quad(-1, -1, -9, 2)]);
  const bvh = buildTriangleBVH(tris, new Uint8Array(4));
  assert.ok(Math.abs(dist(raycastBVH(bvh, [0, 0, 0], [0, 0, -1], 45)) - 5) < 1e-6);
  assert.equal(raycastBVH(bvh, [0, 0, 0], [0, 0, -1], 4), null);
  assert.equal(raycastBVH(bvh, [0, 0, 0], [0, 0, 1], 45), null);
  assert.equal(raycastBVH(bvh, [3, 0, 0], [0, 0, -1], 45), null);
  // from behind (-z side, looking +z) the faces are back faces
  assert.equal(raycastBVH(bvh, [0, 0, -20], [0, 0, 1], 45), null);
  const two = buildTriangleBVH(tris, new Uint8Array([TRI_DOUBLE, TRI_DOUBLE, 0, 0]));
  assert.ok(Math.abs(dist(raycastBVH(two, [0, 0, -20], [0, 0, 1], 45)) - 15) < 1e-6);
});

test("BVH ray reports the flags of the triangle it hits (a glass pane, say)", () => {
  const tris = new Float32Array([...quad(-1, -1, -5, 2), ...quad(-1, -1, -9, 2)]);
  const bvh = buildTriangleBVH(tris, new Uint8Array([TRI_PANE | TRI_DOUBLE, TRI_PANE | TRI_DOUBLE, 0, 0]));
  assert.deepEqual(raycastBVH(bvh, [0, 0, 0], [0, 0, -1], 45).flags, TRI_PANE | TRI_DOUBLE);
  assert.equal(raycastBVH(bvh, [0, 0, -6], [0, 0, -1], 45).flags, 0);
});

test("BVH ray agrees with brute force on many random triangles", () => {
  let seed = 12345;
  const rnd = () => ((seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648);
  const n = 3000;
  const tris = new Float32Array(n * 9);
  for (let i = 0; i < n; i++) {
    const c = [rnd() * 80 - 40, rnd() * 30, rnd() * 80 - 40];
    for (let k = 0; k < 3; k++) for (let a = 0; a < 3; a++) tris[i * 9 + k * 3 + a] = c[a] + (rnd() - 0.5) * 6;
  }
  const flags = new Uint8Array(n).map(() => (rnd() < 0.3 ? TRI_DOUBLE : 0));
  const bvh = buildTriangleBVH(tris, flags);
  const brute = (o, d, max) => {
    let best = Infinity;
    for (let i = 0; i < n; i++) {
      const t = tris.subarray(i * 9, i * 9 + 9);
      const e1 = [t[3] - t[0], t[4] - t[1], t[5] - t[2]], e2 = [t[6] - t[0], t[7] - t[1], t[8] - t[2]];
      const p = [d[1] * e2[2] - d[2] * e2[1], d[2] * e2[0] - d[0] * e2[2], d[0] * e2[1] - d[1] * e2[0]];
      const det = e1[0] * p[0] + e1[1] * p[1] + e1[2] * p[2];
      if (det === 0 || (det < 0 && !flags[i])) continue; // det > 0: front face for direction d
      const s = [o[0] - t[0], o[1] - t[1], o[2] - t[2]];
      const u = (s[0] * p[0] + s[1] * p[1] + s[2] * p[2]) / det;
      if (u < 0 || u > 1) continue;
      const q = [s[1] * e1[2] - s[2] * e1[1], s[2] * e1[0] - s[0] * e1[2], s[0] * e1[1] - s[1] * e1[0]];
      const v = (d[0] * q[0] + d[1] * q[1] + d[2] * q[2]) / det;
      if (v < 0 || u + v > 1) continue;
      const tt = (e2[0] * q[0] + e2[1] * q[1] + e2[2] * q[2]) / det;
      if (tt >= 0 && tt <= max && tt < best) best = tt;
    }
    return best;
  };
  for (let r = 0; r < 300; r++) {
    const o = [rnd() * 100 - 50, rnd() * 30, rnd() * 100 - 50];
    let d = [rnd() - 0.5, rnd() - 0.5, rnd() - 0.5];
    const l = Math.hypot(...d);
    d = d.map((x) => x / l);
    const a = dist(raycastBVH(bvh, o, d, 45));
    const b = brute(o, d, 45);
    assert.ok(a === b || Math.abs(a - b) < 1e-4, `ray ${r}: ${a} vs ${b}`);
  }
});
