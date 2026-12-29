import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { surroundingsFor } from "../src/sim/surroundings.js";
import { moveCircle } from "../src/sim/collide.js";
import { TUNING } from "../src/tuning.js";

const PERIODS = JSON.parse(readFileSync(new URL("../src/world/periods.json", import.meta.url), "utf8")).periods.filter((p) => !p.planned);

function overlaps(a, b) {
  return a.x0 < b.x1 && b.x0 < a.x1 && a.z0 < b.z1 && b.z0 < a.z1;
}

test("every period produces deterministic surroundings with buildings, trees, hills and colliders", () => {
  for (const p of PERIODS) {
    const layout = JSON.parse(readFileSync(new URL(`../src/world/${p.layout}`, import.meta.url), "utf8"));
    const a = surroundingsFor(p.id, layout);
    const b = surroundingsFor(p.id, layout);
    assert.ok(a, p.id);
    assert.deepEqual(a, b, `${p.id} must be deterministic`);
    assert.ok(a.buildings.length >= 6, `${p.id} buildings`);
    assert.ok(a.trees.length >= 30, `${p.id} trees`);
    assert.ok(a.hills.length >= 12, `${p.id} hills`);
    const columns = a.buildings.reduce((n, b) => n + (b.columns?.length ?? 0), 0);
    // A cloister walk collides as its parapet (counted with the walls) plus its colonnettes
    // (the Renaissance one has its low wall in two stretches, with the way into the garth between them)
    const cloister = a.walls.reduce((n, w) => n + (w.parapet ? w.columns.length : w.low ? w.low.length - 1 + w.columns.length : 0), 0);
    assert.equal(a.colliders.length, a.buildings.length + columns + a.walls.length + cloister + (a.props?.length ?? 0) + a.trees.length + a.solids.length);
  }
});

test("surroundings colliders never block the start pose or the approach road corridor", () => {
  for (const p of PERIODS) {
    const layout = JSON.parse(readFileSync(new URL(`../src/world/${p.layout}`, import.meta.url), "utf8"));
    const s = surroundingsFor(p.id, layout);
    const [sx, sz] = layout.start.pos;
    const startBox = { x0: sx - 2, x1: sx + 2, z0: sz - 2, z1: sz + 2 };
    for (const c of s.colliders) {
      assert.equal(overlaps(c, startBox), false, `${p.id} collider blocks start`);
    }
    for (const [rx, rz] of layout.road.points) {
      const roadBox = { x0: rx - 2.2, x1: rx + 2.2, z0: rz - 2.2, z1: rz + 2.2 };
      for (const c of s.colliders) {
        assert.equal(overlaps(c, roadBox), false, `${p.id} collider blocks road at (${rx}, ${rz})`);
      }
    }
  }
});

function load(p) {
  const layout = JSON.parse(readFileSync(new URL(`../src/world/${p.layout}`, import.meta.url), "utf8"));
  return { layout, s: surroundingsFor(p.id, layout) };
}

const contains = (c, x, z) => x >= c.x0 && x <= c.x1 && z >= c.z0 && z <= c.z1;

test("no building footprint overlaps a wall in any period", () => {
  for (const p of PERIODS) {
    const { s } = load(p);
    for (const b of s.buildings) {
      for (const w of s.walls) {
        assert.equal(overlaps(b, w), false, `${p.id}: building at (${b.x.toFixed(1)}, ${b.z.toFixed(1)}) overlaps a ${w.style} wall at (${w.x}, ${w.z})`);
      }
    }
  }
});

test("every tree has a trunk collider centred on it", () => {
  for (const p of PERIODS) {
    const { s } = load(p);
    for (const t of s.trees) {
      const r = TUNING.surroundings.trunkRadius[t.kind] * t.scale;
      const c = s.colliders.find((k) => Math.abs((k.x0 + k.x1) / 2 - t.x) < 1e-9 && Math.abs((k.z0 + k.z1) / 2 - t.z) < 1e-9);
      assert.ok(c, `${p.id} ${t.kind} at (${t.x.toFixed(1)}, ${t.z.toFixed(1)}) has no collider`);
      assert.ok(Math.abs(c.x1 - c.x0 - 2 * r) < 1e-9 && r > 0.12 && r < 0.7, `${p.id} trunk collider size`);
    }
  }
});

test("portico columns stand in colliders, with walkable space between them", () => {
  const counts = {};
  for (const p of PERIODS) {
    const { s } = load(p);
    for (const b of s.buildings) {
      for (const c of b.columns ?? []) {
        counts[p.id] = (counts[p.id] ?? 0) + 1;
        assert.ok(s.colliders.some((k) => contains(k, c.x, c.z) && k.x1 - k.x0 < 1), `${p.id} column at (${c.x}, ${c.z}) has no collider`);
      }
      const cols = b.columns ?? [];
      for (let i = 1; i < cols.length; i++) {
        // A point midway between two neighbouring columns is free for the player
        const mx = (cols[i - 1].x + cols[i].x) / 2;
        assert.ok(cols[i].x - cols[i - 1].x - 2 * cols[i].r > 2 * TUNING.player.radius + 0.2, `${p.id} columns too close`);
        assert.equal(s.colliders.some((k) => contains(k, mx, cols[i].z)), false, `${p.id} gap between columns blocked`);
      }
    }
  }
  assert.ok(counts.early_christian >= 8, "Early Christian portico columns");
});

test("the Romanesque cloister walks are open: the player walks along them, the garth parapet blocks", () => {
  const p = PERIODS.find((q) => q.id === "romanesque");
  const { s } = load(p);
  const r = TUNING.player.radius;
  const walls = s.walls.filter((w) => w.style === "cloister");
  assert.equal(walls.length, 4);
  for (const w of walls) {
    // No collider covers the whole walk
    assert.equal(s.colliders.some((k) => k.x0 <= w.x0 && k.x1 >= w.x1 && k.z0 <= w.z0 && k.z1 >= w.z1), false);
  }
  const walk = (from, to) => moveCircle({ x: from[0], z: from[1] }, { x: to[0] - from[0], z: to[1] - from[1] }, r, s.colliders, 0, TUNING.player.stepUp);
  // In from the north, then along the north and west walks
  let q = walk([23, 18], [23, 23.2]);
  assert.ok(Math.hypot(q.x - 23, q.z - 23.2) < 1e-6, `enter north walk: ${q.x}, ${q.z}`);
  q = walk([23, 23.2], [10, 23.2]);
  assert.ok(Math.hypot(q.x - 10, q.z - 23.2) < 1e-6, `along north walk: ${q.x}, ${q.z}`);
  q = walk([9.7, 23.2], [9.7, 42]);
  assert.ok(Math.hypot(q.x - 9.7, q.z - 42) < 1e-6, `along west walk: ${q.x}, ${q.z}`);
  q = walk([9.7, 42], [35.8, 42]);
  assert.ok(Math.hypot(q.x - 35.8, q.z - 42) < 1e-6, `along south walk: ${q.x}, ${q.z}`);
  q = walk([35.8, 42], [35.8, 23.2]);
  assert.ok(Math.hypot(q.x - 35.8, q.z - 23.2) < 1e-6, `along east walk: ${q.x}, ${q.z}`);
  // The garth parapet stops the player stepping from the walk into the garth
  q = walk([23, 23.2], [23, 30]);
  assert.ok(q.z < 24.5, `parapet must block: ${q.z}`);
});

test("towers, gates, apses and yard pieces are solid, and each gate's passage is open", () => {
  for (const p of PERIODS) {
    const { s } = load(p);
    const apses = s.buildings.filter((b) => b.apse).length;
    assert.equal(s.solids.length, (s.towers?.length ?? 0) + 2 * (s.gates?.length ?? 0) + 2 * apses + (s.pieces ?? []).reduce((n, q) => n + (q.boxes?.length ?? 1), 0), p.id);
    for (const g of s.gates ?? []) {
      // through the passage: along x, or along z for a turned gate
      const [lo, hi, side, along] = g.turned ? [g.z0, g.z1, "x", "z"] : [g.x0, g.x1, "z", "x"], mid = (g[`${side}0`] + g[`${side}1`]) / 2;
      const q = moveCircle({ [along]: lo - 3, [side]: mid }, { [along]: hi - lo + 6, [side]: 0 }, TUNING.player.radius, s.colliders, 0, TUNING.player.stepUp);
      assert.ok(Math.abs(q[along] - hi - 3) < 1e-6, `${p.id}: the gate stops the player at ${q[along]}`);
      // and no way round it: the walls reach the gatehouse
      for (const v of [g[`${side}0`], g[`${side}1`]]) assert.ok([...s.walls, ...s.buildings].some((w) => w[`${along}0`] < hi && w[`${along}1`] > lo && w[`${side}0`] <= v + 1e-6 && w[`${side}1`] >= v - 1e-6), `${p.id}: a gap beside the gate at ${v}`);
    }
    for (const q of s.pieces ?? []) for (const b of s.buildings) {
      assert.equal(overlaps({ x0: q.x0 + 0.01, x1: q.x1 - 0.01, z0: q.z0 + 0.01, z1: q.z1 - 0.01 }, b), false, `${p.id}: a ${q.kind} at ${q.x0.toFixed(1)}, ${q.z0.toFixed(1)} stands in a house`);
    }
  }
});

test("the cloister's arches spring from supports on both sides and stay under the roof", () => {
  const { s } = load(PERIODS.find((q) => q.id === "romanesque"));
  for (const w of s.walls.filter((v) => v.style === "cloister")) for (const a of w.arcades) {
    for (let i = 1; i < a.supports.length; i++) {
      const [c, d] = [a.supports[i - 1], a.supports[i]], span = Math.hypot(d.x - c.x, d.z - c.z);
      assert.ok(span > 1.6 && span < 2.6 && a.spring + (span - 0.36) / 2 < a.top, `span ${span}`);
    }
  }
});

test("the canons' close of the Gothic town is shut but for its gate, and holds three houses round a court", () => {
  const { s } = load(PERIODS.find((q) => q.id === "gothic")), r = TUNING.player.radius, step = TUNING.player.stepUp;
  const canon = s.buildings.filter((b) => b.style === "canon"), court = s.paved[0];
  assert.deepEqual(canon.map((b) => b.kind).sort(), ["hall", "house", "stable"]);
  // from the court, straight out in every direction but the gate's, something stops the player
  const cx = (court.x0 + court.x1) / 2, cz = court.z0 + 4;
  for (const [x, z] of [[cx - 40, cz], [cx + 40, cz], [cx, cz + 40]]) {
    const q = moveCircle({ x: cx, z: cz }, { x: x - cx, z: z - cz }, r, s.colliders, 0, step);
    assert.ok(Math.hypot(q.x - cx, q.z - cz) < 30, `left the close at ${q.x}, ${q.z}`);
  }
  for (const a of s.buildings) for (const b of canon) assert.ok(a === b || !overlaps(a, b), `a house at ${a.x}, ${a.z} stands in the close`);
});

test("the Renaissance canons' cloister: in by its doorway, round the walks and into the garth", () => {
  const { s } = load(PERIODS.find((q) => q.id === "renaissance")), r = TUNING.player.radius;
  const walks = s.walls.filter((w) => w.style === "cloister"), door = walks.find((w) => w.doorway).doorway;
  assert.equal(walks.length, 4);
  const [n, so, w, e] = walks, mid = (q, k) => (q[`${k}0`] + q[`${k}1`]) / 2;
  let at = [door.x, door.z0 - 1.5];
  for (const to of [[door.x, mid(n, "z")], [mid(w, "x"), mid(n, "z")], [mid(w, "x"), mid(so, "z")], [mid(e, "x"), mid(so, "z")], [mid(e, "x"), mid(n, "z")], [door.x, mid(n, "z")], [door.x, n.z1 + 2]]) {
    const q = moveCircle({ x: at[0], z: at[1] }, { x: to[0] - at[0], z: to[1] - at[1] }, r, s.colliders, 0, TUNING.player.stepUp);
    assert.ok(Math.hypot(q.x - to[0], q.z - to[1]) < 1e-6, `stopped at ${q.x}, ${q.z} on the way to ${to}`);
    at = to;
  }
  // away from the opening the low wall keeps the player in the walk
  const q = moveCircle({ x: door.x + 4.5, z: mid(n, "z") }, { x: 0, z: 5 }, r, s.colliders, 0, TUNING.player.stepUp);
  assert.ok(q.z < n.z1, `through the low wall: ${q.z}`);
  for (const k of walks) for (const a of k.arcades) for (let i = 1; i < a.supports.length; i++) {
    const [c, d] = [a.supports[i - 1], a.supports[i]], span = Math.hypot(d.x - c.x, d.z - c.z);
    assert.ok(a.spring + span / 2 - a.half < a.top - 0.2, `an arch of ${span} m breaks through the upper floor`);
  }
});

test("the Early Christian baptistery stands free in its corner of the precinct: a way round it, none out", () => {
  const { s } = load(PERIODS.find((q) => q.id === "early_christian")), r = TUNING.player.radius, step = TUNING.player.stepUp;
  const b = s.pieces.find((q) => q.kind === "baptistery"), d = b.x1 - b.x + 1.2;
  let at = [b.x, b.z - d - 1];
  for (const [sx, sz] of [[-1, -1], [-1, 1], [1, 1], [1, -1]]) {
    const to = [b.x + sx * d, b.z + sz * d], q = moveCircle({ x: at[0], z: at[1] }, { x: to[0] - at[0], z: to[1] - at[1] }, r, s.colliders, 0, step);
    assert.ok(Math.hypot(q.x - to[0], q.z - to[1]) < 1e-6, `stopped at ${q.x}, ${q.z} on the way to ${to}`);
    at = to;
  }
  for (const [x, z] of [[-20, 0], [20, 0], [0, 20]]) {
    const q = moveCircle({ x: b.x + Math.sign(x) * d, z: b.z + d }, { x, z }, r, s.colliders, 0, step);
    assert.ok(Math.hypot(q.x - b.x, q.z - b.z) < 16, `out of the precinct at ${q.x}, ${q.z}`);
  }
  // what stands solid follows the drawn walls to half a metre, on the plain sides and at the apses
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2, wall = b.r * Math.cos(Math.PI / 8) + (i % 2 ? b.apse : 0);
    let d = 12;
    while (!s.solids.some((k) => contains(k, b.x + Math.cos(a) * d, b.z + Math.sin(a) * d))) d -= 0.05;
    assert.ok(Math.abs(d - wall) < 0.5, `side ${i}: solid at ${d.toFixed(2)} m, drawn at ${wall.toFixed(2)} m`);
  }
});

test("the bishop's house and the order's house: solid blocks that touch without a gap, the court open by its gate", () => {
  const ec = load(PERIODS.find((q) => q.id === "early_christian")).s, r = TUNING.player.radius, step = TUNING.player.stepUp;
  const house = ec.buildings.filter((b) => b.style === "episcopium");
  assert.equal(house.length, 3);
  for (const b of ec.buildings) for (const h of house) assert.ok(b === h || !overlaps(b, { x0: h.x0 + 1e-6, x1: h.x1 - 1e-6, z0: h.z0, z1: h.z1 }), `a house at ${b.x}, ${b.z} stands in the bishop's`);
  const { s } = load(PERIODS.find((q) => q.id === "baroque")), order = s.buildings.filter((b) => b.style === "order_house"), [court] = s.paved;
  assert.equal(order.length, 5);
  const c = { x: court.x0 + 3, z: (court.z0 + court.z1) / 2 };
  for (const [x, z] of [[60, 0], [0, 40], [0, -40], [-20, 6], [-20, -6]]) {
    const from = z && x ? { x: c.x, z: c.z + z } : c, q = moveCircle(from, { x, z: z && x ? 0 : z }, r, s.colliders, 0, step);
    assert.ok(q.x > court.x0 && q.x < court.x1 && q.z > court.z0 && q.z < court.z1, `left the court at ${q.x}, ${q.z}`);
  }
  const out = moveCircle(c, { x: -20, z: 0 }, r, s.colliders, 0, step);
  assert.ok(out.x < s.gates[0].x0, `the gate's passage stops the player at ${out.x}`);
});
