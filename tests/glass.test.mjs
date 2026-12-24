import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  projectWindow, clipToRect, clipToConvex, polygonArea, disjointRects, windowUV, backProject,
  windowPatch, patchPieces, shaftRays,
} from "../src/sim/glass.js";
import { sunDirection } from "../src/sim/sun.js";
import { toWorld } from "../src/sim/place.js";
import { TUNING } from "../src/tuning.js";

const S = Math.SQRT1_2;
const WIN = [[0, 10, 5], [4, 10, 5], [4, 14, 5], [0, 14, 5]];   // south wall, glass at z=5, inward is -z

// --- the brief's tests ---
test("projects a south window onto the floor toward the north", () => {
  const q = projectWindow(WIN, [0, 0, -1], [0, S, S], 0, 0.05);
  assert.deepEqual(q.map(([x, z]) => [x, Math.round(z * 1e6) / 1e6]), [[0, -5], [4, -5], [4, -9], [0, -9]]);
});
test("no patch when the sun is behind the window (Review Focus 2)", () => {
  assert.equal(projectWindow(WIN, [0, 0, -1], [0, S, -S], 0, 0.05), null);
});
test("no patch when the sun is too low", () => {
  assert.equal(projectWindow(WIN, [0, 0, -1], [0, 0.01, 0.9999], 0, 0.05), null);
});
test("clips a patch to the interior floor", () => {
  const c = clipToRect([[0, -5], [4, -5], [4, -9], [0, -9]], { x0: 1, x1: 3, z0: -7, z1: 0 });
  assert.equal(c.length, 4);
  for (const [x, z] of c) assert.ok(x >= 1 && x <= 3 && z >= -7 && z <= 0);
  assert.deepEqual(clipToRect([[10, 10], [11, 10], [11, 11]], { x0: 0, x1: 1, z0: 0, z1: 1 }), []);
});

// --- more ---
const close = (a, b, eps = 1e-9) => Math.abs(a - b) < eps;

test("projectWindow: no patch for a sun in the wall plane or on the horizon", () => {
  assert.equal(projectWindow(WIN, [0, 0, -1], [0, 1, 0], 0, 0.05), null, "dot(sun, inward) = 0 does not enter");
  assert.equal(projectWindow(WIN, [0, 0, -1], [0, 0, 1], 0, 0.05), null);
});

test("clipToRect keeps a polygon inside the rect and returns pieces of the right area", () => {
  const sq = [[0, 0], [2, 0], [2, 2], [0, 2]];
  assert.ok(close(Math.abs(polygonArea(clipToRect(sq, { x0: -1, x1: 3, z0: -1, z1: 3 }))), 4));
  assert.ok(close(Math.abs(polygonArea(clipToRect(sq, { x0: 1, x1: 3, z0: 1, z1: 3 }))), 1));
  // either winding
  assert.ok(close(Math.abs(polygonArea(clipToRect([...sq].reverse(), { x0: 1, x1: 3, z0: 1, z1: 3 }))), 1));
});

test("clipToConvex: intersection of two squares, either winding", () => {
  const a = [[0, 0], [2, 0], [2, 2], [0, 2]];
  const b = [[1, 1], [3, 1], [3, 3], [1, 3]];
  assert.ok(close(Math.abs(polygonArea(clipToConvex(a, b))), 1));
  assert.ok(close(Math.abs(polygonArea(clipToConvex(a, [...b].reverse()))), 1));
  assert.ok(close(Math.abs(polygonArea(clipToConvex([...a].reverse(), b))), 1));
  assert.deepEqual(clipToConvex(a, [[5, 5], [6, 5], [6, 6]]), []);
});

test("disjointRects covers the union exactly once", () => {
  const rects = [{ x0: 0, x1: 10, z0: -2, z1: 2 }, { x0: 3, x1: 10, z0: -5, z1: 5 }, { x0: 10, x1: 12, z0: -1, z1: 1 }];
  const cells = disjointRects(rects);
  for (let x = -0.95; x < 13; x += 0.1) {
    for (let z = -5.95; z < 6; z += 0.1) {
      const inUnion = rects.some((r) => x > r.x0 && x < r.x1 && z > r.z0 && z < r.z1);
      const n = cells.filter((r) => x > r.x0 && x < r.x1 && z > r.z0 && z < r.z1).length;
      assert.equal(n, inUnion ? 1 : 0, `point ${x}, ${z}`);
    }
  }
  const area = cells.reduce((s, r) => s + (r.x1 - r.x0) * (r.z1 - r.z0), 0);
  assert.ok(close(area, 40 + 7 * 6 + 4));
});

test("windowUV follows glassTextureEncoding: (0,0) at corner 3, u to corner 2, v to corner 0", () => {
  assert.deepEqual(windowUV(WIN, WIN[3]), [0, 0]);
  assert.deepEqual(windowUV(WIN, WIN[2]), [1, 0]);
  assert.deepEqual(windowUV(WIN, WIN[0]), [0, 1]);
  assert.deepEqual(windowUV(WIN, WIN[1]), [1, 1]);
  // depth along the normal does not change the uv (the pane is mid-wall)
  assert.deepEqual(windowUV(WIN, [2, 12, 5.45]), [0.5, 0.5]);
});

test("backProject inverts the projection: the floor image of a corner maps back to its uv", () => {
  const sun = [0.3, 0.6, 0.74];
  const n = Math.hypot(...sun);
  const d = sun.map((v) => v / n);
  const q = projectWindow(WIN, [0, 0, -1], d, 0, 0.05);
  for (let i = 0; i < 4; i++) {
    const p = backProject(q[i], 0, d, WIN, [0, 0, -1], 0.45);
    assert.ok(close(p[2], 5 + 0.45, 1e-9), "on the glass plane, 0.45 m outward of the inner face");
    const uv = windowUV(WIN, p);
    const want = windowUV(WIN, WIN[i]);
    // a point on the glass plane, not the inner face, so the uv shifts by the depth along the sun
    const shift = windowUV(WIN, [WIN[i][0] + (d[0] / d[2]) * 0.45, WIN[i][1] + (d[1] / d[2]) * 0.45, 5]);
    assert.ok(close(uv[0], shift[0], 1e-9) && close(uv[1], shift[1], 1e-9), `corner ${i}: ${uv} vs ${shift} (${want})`);
  }
});

test("windowPatch: zero thickness is the projection; a thick wall's reveal narrows an oblique patch", () => {
  const d = [0, S, S];
  const thin = windowPatch(WIN, [0, 0, -1], d, 0, 0.05, 0);
  assert.ok(close(Math.abs(polygonArea(thin)), 16));
  // straight-on in plan: the reveal cuts the top by thickness * tan(el) = 1 m of the 4 m height
  assert.ok(close(Math.abs(polygonArea(windowPatch(WIN, [0, 0, -1], d, 0, 0.05, 1))), 12, 1e-9));
  // 45 degrees in plan: the 1 m reveal trims 1 * dx/dz = 1 m of the 4 m width and 1 * dy/dz = 1.414 m
  // of the 4 m height
  const e = [0.5, S, 0.5];
  const a = Math.abs(polygonArea(windowPatch(WIN, [0, 0, -1], e, 0, 0.05, 1)));
  const full = Math.abs(polygonArea(windowPatch(WIN, [0, 0, -1], e, 0, 0.05, 0)));
  assert.ok(close(a / full, (3 / 4) * ((4 - S / 0.5) / 4), 1e-9), `${a / full}`);
  // so thick that nothing passes
  assert.equal(windowPatch(WIN, [0, 0, -1], [0.69, 0.2, 0.69], 0, 0.05, 20), null);
  assert.equal(windowPatch(WIN, [0, 0, -1], [0, S, -S], 0, 0.05, 1), null);
});

test("shaftRays: from each corner down along the sun to the floor, capped in length", () => {
  const r = shaftRays(WIN, [0, S, S], 0, 100);
  assert.ok(close(r[0].length, 10 / S, 1e-9) && close(r[0].end[1], 0, 1e-9));
  const capped = shaftRays(WIN, [0, 0.06, Math.sqrt(1 - 0.0036)], 0, 50);
  for (const k of capped) assert.ok(k.length <= 50 + 1e-9 && k.end[1] > 0);
});

// --- Review Focus 2 on the real Gothic manifest ---
const manifest = JSON.parse(readFileSync(new URL("../models/gothic/manifest.json", import.meta.url)));
const placement = { pos: [14, 235] };
const windows = manifest.windows.map((w) => ({ ...w, corners: w.corners.map((c) => toWorld(placement, c)) }));
const interiors = manifest.interiors.map((b) => ({ min: toWorld(placement, b.min), max: toWorld(placement, b.max) }));
const cells = disjointRects(interiors.map((b) => ({ x0: b.min[0], x1: b.max[0], z0: b.min[2], z1: b.max[2] })));
const MIN_Y = TUNING.glass.minSunY;
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

test("Review Focus 2: every Gothic window and hour gives no patch, or a bounded patch in front of the glass on the floor", () => {
  let lit = 0;
  const north = new Set();
  for (let h = 8; h <= 18.0001; h += 0.05) {
    const sun = sunDirection(h);
    for (const w of windows) {
      const pieces = patchPieces(w.corners, w.inward, sun, 0, MIN_Y, 0.9, cells);
      if (dot(sun, w.inward) >= 0 || sun[1] < MIN_Y) {
        assert.deepEqual(pieces, [], `${w.id} at ${h.toFixed(2)}: the sun is behind it or too low`);
        continue;
      }
      for (const poly of pieces) {
        assert.ok(poly.length >= 3);
        lit++;
        if (w.inward[2] > 0.5) north.add(w.id);
        for (const [x, z, u, v, d] of poly) {
          // the beam length back to the glass: its drop d * sun.y is the height where it crossed the pane
          const ys = w.corners.map((c) => c[1]);
          assert.ok(d * sun[1] >= Math.min(...ys) - 1e-6 && d * sun[1] <= Math.max(...ys) + 1e-6, `${w.id} beam length ${d}`);
          // on the floor of the church, never behind the glass (backwards); uv within the pane (the manifest's
          // corners are rounded to 0.1 mm, so the apse rectangles are square only to about 1e-5)
          assert.ok(cells.some((r) => x >= r.x0 - 1e-6 && x <= r.x1 + 1e-6 && z >= r.z0 - 1e-6 && z <= r.z1 + 1e-6), `${w.id} ${h}`);
          assert.ok(dot([x - w.corners[0][0], -w.corners[0][1], z - w.corners[0][2]], w.inward) > 0, `${w.id} at ${h}: behind the glass`);
          assert.ok(Number.isFinite(u) && Number.isFinite(v) && u >= -1e-4 && u <= 1 + 1e-4 && v >= -1e-4 && v <= 1 + 1e-4, `${w.id} uv ${u},${v}`);
        }
      }
    }
  }
  assert.ok(lit > 0, "some windows do light the floor");
  assert.deepEqual([...north], [], "north windows never get a patch (the sun is always south of east-west)");
});

test("Review Focus 2: patches at noon come from south-facing windows only, and none when the sun is low", () => {
  const noon = sunDirection(12);
  for (const w of windows) {
    const pieces = patchPieces(w.corners, w.inward, noon, 0, MIN_Y, 0.9, cells);
    if (w.id.includes("-n-")) assert.deepEqual(pieces, [], w.id);
  }
  const low = [0.9995, 0.03, 0.01];
  for (const w of windows) assert.deepEqual(patchPieces(w.corners, w.inward, low, 0, MIN_Y, 0.9, cells), [], w.id);
});
