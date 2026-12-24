import { test } from "node:test";
import assert from "node:assert/strict";
import {
  createGrid, blockRect, blockRoad, blockWhere, blockSurroundings, distanceField, clearance,
  density, tileTufts, tileShare, TUFT_STRIDE,
} from "../src/sim/grass.js";
import { surroundingsFor } from "../src/sim/surroundings.js";
import { TUNING } from "../src/tuning.js";
import fs from "node:fs";

const theme = { cover: 1, clearing: [0, 0.01], seed: 3, height: 0.4, dry: 0.2 };
const clear = [0.5, 1.5];

test("an empty grid blocks nothing and clears everywhere", () => {
  const g = createGrid(20, 0.5);
  assert.equal(g.n, 80);
  assert.equal(clearance(g, 3, -4), Infinity);
  assert.equal(clearance(g, 500, 0), Infinity); // beyond the grid
});

test("a blocked rectangle: zero inside, distance outside within the chamfer error", () => {
  const g = createGrid(20, 0.5);
  blockRect(g, { x0: -1, x1: 1, z0: -1, z1: 1 });
  assert.equal(clearance(g, 0, 0), 0);
  // a cell centre 4.25 m east of the box's last blocked cell centre (0.75): 3.5 m
  const d = clearance(g, 4.3, 0);
  assert.ok(Math.abs(d - 3.5) < 0.01, `straight: ${d}`);
  const diag = clearance(g, 4.3, 4.3);
  const exact = Math.hypot(3.5, 3.5);
  assert.ok(Math.abs(diag - exact) / exact < 0.08, `diagonal: ${diag} vs ${exact}`);
});

test("margin grows a rectangle; the field is cached until the grid changes", () => {
  const g = createGrid(10, 0.5);
  blockRect(g, { x0: 0, x1: 1, z0: 0, z1: 1 }, 1);
  assert.equal(clearance(g, -0.7, 0.5), 0);
  const d = distanceField(g);
  assert.equal(distanceField(g), d);
  blockRect(g, { x0: 5, x1: 6, z0: 5, z1: 6 });
  assert.notEqual(distanceField(g), d);
});

test("a road blocks its width plus the margin, not beyond", () => {
  const g = createGrid(30, 0.25);
  blockRoad(g, { width: 4, points: [[-20, 0], [20, 0]] }, 1);
  assert.equal(clearance(g, 0, 2.9), 0);
  assert.ok(clearance(g, 0, 3.4) > 0);
});

test("blockWhere asks only within its rectangle and skips blocked cells", () => {
  const g = createGrid(10, 1);
  blockRect(g, { x0: 0, x1: 1, z0: 0, z1: 1 });
  const asked = [];
  blockWhere(g, { x0: -2, x1: 2, z0: -2, z1: 2 }, (x, z) => { asked.push([x, z]); return x < 0; });
  assert.ok(asked.every(([x, z]) => x >= -2 && x <= 2 && z >= -2 && z <= 2));
  assert.ok(!asked.some(([x, z]) => x === 0.5 && z === 0.5));
  assert.equal(clearance(g, -1.5, 1.5), 0);
  assert.ok(clearance(g, 1.5, -1.5) > 0);
});

test("density: none near what blocks it, rising to the cover", () => {
  const g = createGrid(20, 0.25);
  blockRect(g, { x0: -1, x1: 1, z0: -1, z1: 1 });
  assert.equal(density(g, 1.3, 0, theme, clear), 0);
  assert.equal(density(g, 10, 0, theme, clear), 1);
  const mid = density(g, 2.1, 0, theme, clear);
  assert.ok(mid > 0 && mid < 1, `${mid}`);
});

test("tiles are deterministic, inside their square, and keep off blocked ground", () => {
  const g = createGrid(40, 0.5);
  blockRect(g, { x0: 0, x1: 8, z0: 0, z1: 8 });
  const opts = { tile: 16, spacing: 0.5, theme, clear };
  const a = tileTufts(g, 0, 0, opts);
  const b = tileTufts(g, 0, 0, opts);
  assert.deepEqual(a.data, b.data);
  assert.ok(a.count > 100);
  for (let i = 0; i < a.count; i++) {
    const x = a.data[i * TUFT_STRIDE], z = a.data[i * TUFT_STRIDE + 1];
    assert.ok(x >= 0 && x < 16 && z >= 0 && z < 16);
    assert.ok(clearance(g, x, z) > clear[0], `tuft at ${x}, ${z}`);
    const h = a.data[i * TUFT_STRIDE + 2];
    assert.ok(h > 0 && h < 1);
  }
  const other = tileTufts(g, 1, 0, opts);
  assert.notDeepEqual(other.data.slice(0, 7), a.data.slice(0, 7));
});

test("tileShare: all near, falling with distance, never below the floor", () => {
  assert.equal(tileShare(10, 16, 0.08), 1);
  assert.equal(tileShare(32, 16, 0.08), 0.25);
  assert.equal(tileShare(500, 16, 0.08), 0.08);
});

test("every period's surroundings leave grass room and keep it off roads and buildings", () => {
  const periods = JSON.parse(fs.readFileSync(new URL("../src/world/periods.json", import.meta.url))).periods.filter((p) => !p.planned);
  for (const p of periods) {
    const layout = JSON.parse(fs.readFileSync(new URL(`../src/world/${p.layout}`, import.meta.url)));
    const spec = surroundingsFor(p.id, layout);
    const g = createGrid(TUNING.grass.half, TUNING.grass.cell);
    blockSurroundings(g, spec, layout, TUNING.grass.margin);
    for (const b of spec.buildings) assert.equal(clearance(g, (b.x0 + b.x1) / 2, (b.z0 + b.z1) / 2), 0, `${p.id} building`);
    const [rx, rz] = layout.road.points[1];
    assert.equal(clearance(g, rx, rz), 0, `${p.id} road`);
    const free = g.blocked.reduce((s, v) => s + (v ? 0 : 1), 0) / g.blocked.length;
    assert.ok(free > 0.5, `${p.id}: ${free}`);
    assert.ok(TUNING.grass.themes[spec.theme], `${p.id}: theme ${spec.theme}`);
  }
});

test("coverGrid: zero on blocked ground, full on open ground in a dense patch", async () => {
  const { coverGrid } = await import("../src/sim/grass.js");
  const g = createGrid(10, 0.5);
  blockRect(g, { x0: -1, x1: 1, z0: -1, z1: 1 });
  const c = coverGrid(g, theme, clear);
  const at = (x, z) => c[Math.floor((z + 10) / 0.5) * g.n + Math.floor((x + 10) / 0.5)];
  assert.equal(at(0, 0), 0);
  assert.equal(at(8, 8), 255);
});
