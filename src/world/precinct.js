// The larger and smaller pieces that stand among the houses of world/houses.js, drawn with the same
// finishes into the same meshes: wall towers, gatehouses, apses, the open cloister walks and yard
// pieces (well, washing basin, cellar door, market stall, the stair of a log house). Their places and
// colliders come from sim/surroundings.js, the evidence for them from
// research/topics/houses-and-surroundings.md. `kit`: the triangle bins of world/houses.js.

import { TUNING } from "../tuning.js";

const DARK = 0x1b1713, WOOD = 0x5a4632, TRIM = 0xc9bea5, WATER = 0x2c4a52;
const UNIT = [[0, 0], [1, 0], [1, 1], [0, 1]];

// A round-headed or flat window set on a wall: a stone surround and a dark pane, both just proud of
// it. p(u, y, out): the wall's frame.
function plate(kit, p, u, y, w, h, color, arch = true) {
  const face = (hw, y0, top, out, c) => {
    kit.quad("plain", p(u - hw, y0, out), p(u + hw, y0, out), p(u + hw, top, out), p(u - hw, top, out), c, UNIT);
    if (!arch) return;
    for (let i = 0; i < 8; i++) {
      const [a, b] = [Math.PI - (i / 8) * Math.PI, Math.PI - ((i + 1) / 8) * Math.PI];
      kit.quad("plain", p(u + Math.cos(a) * hw, top, out), p(u + Math.cos(b) * hw, top, out), p(u + Math.cos(b) * hw, top + Math.sin(b) * hw, out), p(u + Math.cos(a) * hw, top + Math.sin(a) * hw, out), c, UNIT);
    }
  };
  face(w / 2 + 0.12, y - 0.1, y + h + (arch ? 0 : 0.12), 0.035, color);
  face(w / 2, y, y + h, 0.055, DARK);
}

// The frame of one side of a prism: u along it, 0 in its middle.
function sideFrame(x, z, r, n, a0, i) {
  const a = a0 + ((i + 0.5) / n) * Math.PI * 2, d = r * Math.cos(Math.PI / n), c = Math.cos(a), s = Math.sin(a);
  return (u, y, out = 0) => [x + c * (d + out) + s * u, y, z + s * (d + out) - c * u];
}

// t: { x, z, r (to its corners), sides, h, roofH, roof (finish), trim }
export function buildTower(kit, t, [finish, tint]) {
  const { x, z, r, sides: n, h } = t, a0 = Math.PI / n, a1 = a0 + Math.PI * 2, trim = t.trim ?? TRIM;
  const drum = (name, r0, r1, y0, y1, color) => kit.drum(name, x, z, r0, r1, y0, y1, n, color, a0, a1);
  drum(finish, r + 0.18, r + 0.18, 0, 0.6, tint);
  drum("plain", r + 0.18, r, 0.6, 0.75, trim);
  drum(finish, r, r, 0.6, h, tint);
  drum("plain", r, r + 0.22, h - 0.5, h - 0.3, trim);
  drum("plain", r + 0.22, r + 0.22, h - 0.3, h, trim);
  drum("plain", r + 0.22, r + 0.55, h - 0.02, h, 0x5a4734);
  drum(t.roof ?? "tile_flat", r + 0.55, 0, h, h + t.roofH, 0xffffff);
  const step = n > 8 ? 3 : n > 4 ? 2 : 1;
  for (let i = 0; i < n; i += step) {
    const p = sideFrame(x, z, r, n, a0, i);
    plate(kit, p, 0, h * 0.42, 0.2, 0.8, trim, false);
    plate(kit, p, 0, h - 2, 0.5, 0.7, trim);
  }
}

// A kit that draws everything a quarter turn round (cx, cz): east becomes north.
function quarterTurn(kit, cx, cz) {
  const turn = ([x, y, z]) => [cx + (z - cz), y, cz - (x - cx)];
  return {
    quad: (name, a, b, c, d, ...more) => kit.quad(name, turn(a), turn(b), turn(c), turn(d), ...more),
    box: (name, x0, x1, y0, y1, z0, z1, color) => kit.box(name, cx + z0 - cz, cx + z1 - cz, y0, y1, cz - x1 + cx, cz - x0 + cx, color),
  };
}

// g: { x0, x1, z0, z1, h, roofH, open (half the passage's width), spring, roof, trim }: a gatehouse
// across a wall that runs north-south, with an arched passage along x and a room above.
// rows: the sills of its windows, where there are more rows than one; string: the height of a string course;
// ridge, lift: the way its roof's ridge runs and how far it is raised, for a gatehouse that is a bay of a longer house.
// turned: across a wall that runs east-west instead, drawn a quarter turn round its middle.
export function buildGate(kit, g, [finish, tint], buildRoof) {
  if (g.turned) {
    const cx = (g.x0 + g.x1) / 2, cz = (g.z0 + g.z1) / 2, hx = (g.z1 - g.z0) / 2, hz = (g.x1 - g.x0) / 2;
    return buildGate(quarterTurn(kit, cx, cz), { ...g, turned: false, x0: cx - hx, x1: cx + hx, z0: cz - hz, z1: cz + hz }, [finish, tint], buildRoof);
  }
  const { x0, x1, z0, z1, h, open: a, spring } = g, zc = (z0 + z1) / 2, W = (z1 - z0) / 2, deep = x1 - x0, trim = g.trim ?? TRIM, n = 14;
  const arc = Array.from({ length: n + 1 }, (_, i) => { const t = Math.PI * (1 - i / n); return [Math.cos(t), Math.sin(t)]; });
  for (const east of [true, false]) {
    const p = (u, y, out = 0) => (east ? [x1 + out, y, zc - u] : [x0 - out, y, zc + u]);
    const flat = (u0, u1, y0, y1) => kit.quad(finish, p(u0, y0), p(u1, y0), p(u1, y1), p(u0, y1), tint, [[u0, y0], [u1, y0], [u1, y1], [u0, y1]]);
    flat(-W, -a, 0, h);
    flat(a, W, 0, h);
    for (let i = 0; i < n; i++) {
      const [A, B] = [arc[i], arc[i + 1]], q = [[A[0] * a, spring + A[1] * a], [B[0] * a, spring + B[1] * a], [B[0] * a, h], [A[0] * a, h]];
      kit.quad(finish, ...q.map(([u, y]) => p(u, y)), tint, q);
      // the arch stones, and their outer edge
      const o = a + 0.45, e = 0.08;
      kit.quad("plain", p(A[0] * a, spring + A[1] * a, e), p(B[0] * a, spring + B[1] * a, e), p(B[0] * o, spring + B[1] * o, e), p(A[0] * o, spring + A[1] * o, e), trim, UNIT);
      kit.quad("plain", p(A[0] * o, spring + A[1] * o, e), p(B[0] * o, spring + B[1] * o, e), p(B[0] * o, spring + B[1] * o, 0), p(A[0] * o, spring + A[1] * o, 0), trim, UNIT);
      kit.quad("plain", p(A[0] * a, spring + A[1] * a, 0), p(B[0] * a, spring + B[1] * a, 0), p(B[0] * a, spring + B[1] * a, e), p(A[0] * a, spring + A[1] * a, e), trim, UNIT);
    }
    if (g.rows) {
      const bar = (u0, u1, y0, y1, out, color) => { const A = p(u0, 0, 0), B = p(u1, 0, out); kit.box("plain", Math.min(A[0], B[0]), Math.max(A[0], B[0]), y0, y1, Math.min(A[2], B[2]), Math.max(A[2], B[2]), color); };
      g.rows.forEach((y, i) => { // windows like those of the house on either side: a frame, a sill, glazing bars
        const w = i ? 0.6 : 0.45, t = i ? 2.1 : 0.9, f = i ? 0.2 : 0.14;
        kit.quad("plain", p(-w, y, 0.012), p(w, y, 0.012), p(w, y + t, 0.012), p(-w, y + t, 0.012), DARK, UNIT);
        for (const s of [-1, 1]) bar(s * w, s * (w + f), y, y + t, 0.06, trim);
        bar(-w - f, w + f, y + t, y + t + f, 0.06, trim);
        bar(-w - f - 0.06, w + f + 0.06, y - 0.12, y, 0.12, trim);
        bar(-0.03, 0.03, y, y + t, 0.03, 0x4a4038);
        for (const k of i ? [1 / 3, 2 / 3] : [0.5]) bar(-w, w, y + t * k - 0.025, y + t * k + 0.025, 0.03, 0x4a4038);
      });
      for (const s of [-1, 1]) bar(s * a, s * W, 0, 0.7, 0.14, trim); // the plinth
    }
    else for (const u of [-W * 0.55, 0, W * 0.55]) plate(kit, p, u, spring + a + 0.95, 0.55, 0.8, trim);
  }
  // the passage: its walls and vault
  const line = [[-a, 0], ...arc.map(([c, s]) => [c * a, spring + s * a]), [a, 0]];
  for (let i = 0; i + 1 < line.length; i++) {
    const [A, B] = [line[i], line[i + 1]], p = (u, y, x) => [x, y, zc - u];
    kit.quad(finish, p(A[0], A[1], x0), p(B[0], B[1], x0), p(B[0], B[1], x1), p(A[0], A[1], x1), 0xb9ad9c, [[0, A[1]], [0, B[1]], [deep, B[1]], [deep, A[1]]]);
  }
  // the outer walls to north and south
  kit.quad(finish, [x0, 0, z1], [x1, 0, z1], [x1, h, z1], [x0, h, z1], tint, [[0, 0], [deep, 0], [deep, h], [0, h]]);
  kit.quad(finish, [x1, 0, z0], [x0, 0, z0], [x0, h, z0], [x1, h, z0], tint, [[0, 0], [deep, 0], [deep, h], [0, h]]);
  // the two leaves of the gate stand open against the passage walls
  for (const s of [-1, 1]) kit.box("boards", x0 + 0.7, x0 + 0.7 + Math.min(a, deep - 1), 0.06, spring + 0.2, zc + s * (a - 0.07) - 0.05, zc + s * (a - 0.07) + 0.05, 0x7a6248);
  if (g.ridge) for (const [y, e, o] of [[h - 0.5, 0.25, 0.225], [h - 0.25, 0.25, 0.45], [g.string - 0.1, 0.2, 0.13]]) for (const [a0, a1] of [[x0 - o, x0], [x1, x1 + o]]) kit.box("plain", a0, a1, y, y + e, z0, z1, trim);
  else kit.box("plain", x0 - 0.16, x1 + 0.16, h - 0.3, h, z0 - 0.16, z1 + 0.16, trim);
  buildRoof(kit, { x0, x1, z0, z1, x: (x0 + x1) / 2, z: zc, h }, { roof: g.ridge ? { kind: "gable", finish: g.roof, over: 0.65, along: g.ridge, lift: g.lift } : { kind: "hip", finish: g.roof ?? "tile_flat", over: 0.5 }, roofH: g.roofH, ends: g.ridge && [0, 0], chimneys: 0, finish, tint });
}

// The half-round apse at one end of a hall: b.apse = { face, w, h, roofH }.
export function buildApse(kit, b, plan) {
  const { face, w, h, roofH } = b.apse, r = w / 2, n = 12;
  const x = [b.x, b.x1, b.x, b.x0][face], z = [b.z1, b.z, b.z0, b.z][face], a0 = [0, -Math.PI / 2, Math.PI, Math.PI / 2][face], a1 = a0 + Math.PI;
  const drum = (name, r0, r1, y0, y1, color) => kit.drum(name, x, z, r0, r1, y0, y1, n, color, a0, a1);
  const trim = plan.cornice?.color ?? TRIM;
  drum(plan.finish, r, r, 0, h, plan.tint);
  if (plan.plinth) drum("plain", r + plan.plinth.out, r + plan.plinth.out, 0, plan.plinth.h, plan.plinth.color);
  if (plan.plinth) drum("plain", r + plan.plinth.out, r, plan.plinth.h, plan.plinth.h + 0.06, plan.plinth.color);
  drum("plain", r, r + 0.18, h - 0.35, h - 0.2, trim);
  drum("plain", r + 0.18, r + 0.4, h - 0.2, h, trim);
  drum(plan.roof.finish, r + 0.4, 0, h, h + roofH, 0xffffff);
  for (const i of [2, 5, 6, 9]) {
    const p = sideFrame(x, z, r, n * 2, a0, i), k = Math.min(1, r / 5);
    if (n < 6) continue;
    plate(kit, p, 0, h * 0.42, 0.5 + 0.7 * k, h * 0.26, trim);
  }
}

// The wall over a row of round arches, A = { alongX, fixed, spring, top, t, supports, half, end }; half: half
// the pier of wall over a support; end: how far it runs past its first and last support (their radius).
function arcade(kit, A, finish, stone, trim) {
  const { alongX, fixed, spring, top, t } = A, flip = !alongX;
  const P = (u, y, d) => (alongX ? [u, y, fixed + d] : [fixed + d, y, u]);
  const quad = (name, pts, color, uvs, back) => (back ? kit.quad(name, ...pts.slice().reverse(), color, uvs.slice().reverse()) : kit.quad(name, ...pts, color, uvs));
  const wall = (u0, u1, a0, a1) => { // both faces of the strip from the line a0..a1 up to the top
    for (const s of [1, -1]) quad(finish, [P(u0, a0, (s * t) / 2), P(u1, a1, (s * t) / 2), P(u1, top, (s * t) / 2), P(u0, top, (s * t) / 2)], stone, [[u0, a0], [u1, a1], [u1, top], [u0, top]], (s < 0) !== flip);
  };
  const half = (c) => A.half ?? (c.pier ? c.r : 0.18), S = A.supports, m = 10;
  S.forEach((c, i) => {
    const u = alongX ? c.x : c.z, u0 = i ? u - half(c) : u - (A.end ?? c.r), u1 = i + 1 < S.length ? u + half(c) : u + (A.end ?? c.r);
    wall(u0, u1, spring, spring);
    if (i + 1 === S.length) return;
    const v = alongX ? S[i + 1].x : S[i + 1].z, L = u + half(c), R = v - half(S[i + 1]), rad = (R - L) / 2, mid = (L + R) / 2;
    for (let k = 0; k < m; k++) {
      const a = Math.PI * (1 - k / m), b = Math.PI * (1 - (k + 1) / m);
      const [p0, p1] = [[mid + Math.cos(a) * rad, spring + Math.sin(a) * rad], [mid + Math.cos(b) * rad, spring + Math.sin(b) * rad]];
      wall(p0[0], p1[0], p0[1], p1[1]);
      quad("plain", [P(p0[0], p0[1], -t / 2), P(p1[0], p1[1], -t / 2), P(p1[0], p1[1], t / 2), P(p0[0], p0[1], t / 2)], trim, UNIT, flip);
    }
  });
}

// A walk's lean-to roof with its boards.
function leanTo(kit, roof, finish) {
  // the roof slopes from its high edge (against a building or on the outer arcade) down to the garth
  const { low, high, y0, y1 } = roof, L = low.map(([x, z]) => [x, y0, z]), H = high.map(([x, z]) => [x, y1, z]);
  const len = Math.hypot(L[1][0] - L[0][0], L[1][2] - L[0][2]), run = Math.hypot(H[0][0] - L[0][0], H[0][2] - L[0][2], y1 - y0), inset = Math.abs(len - Math.hypot(H[1][0] - H[0][0], H[1][2] - H[0][2])) / 2;
  kit.quad(finish, L[0], L[1], H[1], H[0], 0xffffff, [[0, 0], [len, 0], [len + inset, run], [-inset, run]]);
  const down = (p) => [p[0], p[1] - 0.12, p[2]];
  kit.quad("boards", down(L[1]), down(L[0]), down(H[0]), down(H[1]), 0x9a8263, [[0, 0], [len, 0], [len, run], [0, run]]);
  kit.quad("plain", down(L[0]), down(L[1]), L[1], L[0], WOOD, UNIT);
  kit.quad("plain", down(H[1]), down(H[0]), H[0], H[1], WOOD, UNIT);
}

// An open cloister walk (cloisterParts in sim/surroundings.js): parapet, arcades of round arches on
// colonnettes, some of them in pairs, piers at the corners (H#F25, F26), and a lean-to roof.
export function buildCloister(kit, w) {
  const STONE = 0xe8dcc2, CAP = 0xd8cbb0;
  const q = w.parapet;
  kit.box("ashlar", q.x0, q.x1, 0, q.h - 0.12, q.z0, q.z1, STONE);
  kit.box("plain", q.x0 - 0.04, q.x1 + 0.04, q.h - 0.12, q.h, q.z0 - 0.04, q.z1 + 0.04, CAP);
  for (const A of w.arcades) arcade(kit, A, "ashlar", STONE, CAP);
  for (const c of w.columns) {
    if (c.pier) { kit.box("ashlar", c.x - c.r, c.x + c.r, c.base, c.h, c.z - c.r, c.z + c.r, STONE); continue; }
    const pair = c.pair ? [-0.12, 0.12] : [0], r = c.pair ? 0.075 : 0.1;
    for (const d of pair) {
      const x = c.x + (c.alongX ? 0 : d), z = c.z + (c.alongX ? d : 0);
      kit.box("plain", x - r - 0.05, x + r + 0.05, c.base, c.base + 0.1, z - r - 0.05, z + r + 0.05, CAP);
      kit.drum("plain", x, z, r + 0.03, r, c.base + 0.1, c.base + 0.2, 10, CAP);
      kit.drum("plain", x, z, r, r * 0.92, c.base + 0.2, c.h - 0.3, 10, STONE);
      kit.drum("plain", x, z, r * 0.92, r + 0.08, c.h - 0.3, c.h - 0.07, 10, CAP);
    }
    kit.box("plain", c.x - 0.19, c.x + 0.19, c.h - 0.07, c.h, c.z - 0.19, c.z + 0.19, CAP);
  }
  leanTo(kit, w.roof, "tile_flat");
  const f = w.floor;
  kit.quad("smooth", [f.x0, 0.02, f.z1], [f.x1, 0.02, f.z1], [f.x1, 0.02, f.z0], [f.x0, 0.02, f.z0], 0xc9bda6, [[f.x0, -f.z1], [f.x1, -f.z1], [f.x1, -f.z0], [f.x0, -f.z0]]);
}

// One walk of the canons' cloister (loggiaParts in sim/surroundings.js): grey stone columns and plaster arches
// on a low wall, an upper loggia with a level beam, and a tiled lean-to roof.
export function buildLoggia(kit, w) {
  const C = TUNING.surroundings.canonsCloister, GREY = 0x98958c, PALE = 0xf3ead6, A = w.arcades[0], { alongX, fixed } = A;
  const S = A.supports.map((c) => (alongX ? c.x : c.z)), first = w.columns[0], e = alongX ? 1 : -1; // the walks along x own the corners
  // a bar along the whole walk, `half` deep on both sides of its line; at a corner the walk along z stops
  // at the face of the other's
  const bar = (name, y0, y1, half, color, u0 = S[0] - e * half, u1 = S.at(-1) + e * half) => (alongX ? kit.box(name, u0, u1, y0, y1, fixed - half, fixed + half, color) : kit.box(name, fixed - half, fixed + half, y0, y1, u0, u1, color));
  for (const q of w.low) {
    kit.box("plaster", q.x0, q.x1, 0, q.h - 0.12, q.z0, q.z1, PALE);
    kit.box("plain", q.x0 - 0.03, q.x1 + 0.03, q.h - 0.12, q.h, q.z0 - 0.03, q.z1 + 0.03, GREY);
  }
  arcade(kit, A, "plaster", PALE, GREY);
  const column = (c, y0, y1, r) => {
    const { x, z } = c, p = r + 0.07;
    kit.box("plain", x - p, x + p, y0, y0 + 0.1, z - p, z + p, GREY);
    kit.drum("plain", x, z, p, r, y0 + 0.1, y0 + 0.22, 14, GREY);
    kit.drum("plain", x, z, r, r * 0.86, y0 + 0.22, y1 - 0.32, 14, GREY);
    kit.drum("plain", x, z, r * 0.86, r + 0.06, y1 - 0.32, y1 - 0.12, 14, GREY);
    // the capital's two rolls and its slab
    for (const s of [-1, 1]) alongX ? kit.box("plain", x + s * (r + 0.02) - 0.05, x + s * (r + 0.02) + 0.05, y1 - 0.26, y1 - 0.1, z - r, z + r, GREY) : kit.box("plain", x - r, x + r, y1 - 0.26, y1 - 0.1, z + s * (r + 0.02) - 0.05, z + s * (r + 0.02) + 0.05, GREY);
    kit.box("plain", x - p, x + p, y1 - 0.1, y1, z - p, z + p, GREY);
  };
  const rail = C.floor + 0.2 + 0.85;
  for (const c of w.columns) {
    column(c, C.parapet, C.spring, first.r);
    column(c, rail, C.eaves - 0.4, first.r * 0.8);
  }
  bar("plain", C.floor, C.floor + 0.2, C.wall / 2 + 0.06, GREY); // the string at the upper floor
  bar("plaster", C.floor + 0.2, rail - 0.1, 0.16, PALE);
  bar("plain", rail - 0.1, rail, 0.2, GREY);
  bar("plain", C.eaves - 0.4, C.eaves - 0.12, 0.2, 0x7a6248); // the beam under the rafters
  // the upper floor between the arcade and the house: its boards above, plaster below
  const f = w.floor, y = C.floor;
  kit.quad("plaster", [f.x0, y - 0.02, f.z0], [f.x1, y - 0.02, f.z0], [f.x1, y - 0.02, f.z1], [f.x0, y - 0.02, f.z1], PALE, [[f.x0, f.z0], [f.x1, f.z0], [f.x1, f.z1], [f.x0, f.z1]]);
  for (const [name, v, c] of [["smooth", 0.02, 0xb9a78c], ["brick", y + 0.1, 0xc09078]]) kit.quad(name, [f.x0, v, f.z1], [f.x1, v, f.z1], [f.x1, v, f.z0], [f.x0, v, f.z0], c, [[f.x0, -f.z1], [f.x1, -f.z1], [f.x1, -f.z0], [f.x0, -f.z0]]);
  leanTo(kit, w.roof, "tile");
  if (w.doorway) {
    // the round-headed way in, through the wall toward the church, and the wall's coping over it
    const { x, z0, z1, w: dw, h, top } = w.doorway, R = dw / 2, n = 14, o = R + 0.32;
    kit.box("tile_flat", x - R + 0.12, x + R - 0.12, top, top + 0.2, z0 - 0.12, z1 + 0.12, 0xffffff);
    const at = (k, r) => { const t = Math.PI * (1 - k / n); return [x + Math.cos(t) * r, h + Math.sin(t) * r]; };
    for (const [z, s] of [[z0, -1], [z1, 1]]) {
      const face = (name, q, color, off = 0) => kit.quad(name, ...(s > 0 ? q : q.slice().reverse()).map(([u, v]) => [u, v, z + s * off]), color, s > 0 ? q : q.slice().reverse());
      for (let k = 0; k < n; k++) {
        const [p, q, P, Q] = [at(k, R), at(k + 1, R), at(k, o), at(k + 1, o)];
        face("plaster", [p, q, [q[0], top], [p[0], top]], PALE);
        face("plain", [p, q, Q, P], GREY, 0.05);
        const edge = [[...P, z + s * 0.05], [...Q, z + s * 0.05], [...Q, z], [...P, z]]; // back to the wall
        kit.quad("plain", ...(s > 0 ? edge : edge.reverse()), GREY, UNIT);
      }
      for (const d of [-1, 1]) kit.box("plain", Math.min(x + d * R, x + d * o), Math.max(x + d * R, x + d * o), 0, h, Math.min(z, z + s * 0.05), Math.max(z, z + s * 0.05), GREY);
    }
    for (let k = 0; k < n; k++) { const [p, q] = [at(k, R), at(k + 1, R)]; kit.quad("plain", [p[0], p[1], z0 - 0.05], [q[0], q[1], z0 - 0.05], [q[0], q[1], z1 + 0.05], [p[0], p[1], z1 + 0.05], GREY, UNIT); }
  }
}

const PIECES = {
  // The baptistery (baptistery() in sim/surroundings.js; H#F72, F73): eight brick sides, on the four
  // slanting ones a low apse; above, flat strips at the corners carry two small blind arches a side over a
  // round-headed window; a low tiled roof.
  baptistery(kit, { x, z, r, apse, h, roofH }) {
    const n = 8, a0 = -Math.PI / n, a1 = a0 + Math.PI * 2, BRICK = 0xa9614a, WALL = 0xfff0e2, PALE = 0xcfc3aa, side = r * Math.sin(Math.PI / n);
    const drum = (name, r0, r1, y0, y1, color) => kit.drum(name, x, z, r0, r1, y0, y1, n, color, a0, a1);
    drum("brick", r, r, 0, h, WALL);
    drum("plain", r + 0.12, r + 0.12, 0, 0.35, PALE);
    drum("plain", r + 0.12, r, 0.35, 0.42, PALE);
    drum("plain", r, r + 0.2, h - 0.3, h - 0.15, BRICK);
    drum("plain", r + 0.2, r + 0.2, h - 0.15, h, BRICK);
    drum("plain", r + 0.2, r + 0.5, h - 0.01, h, 0x6b4a38);
    drum("tile", r + 0.5, 0, h, h + roofH, 0xffffff);
    const low = 4.4, sill = 5.5, spring = h - 1.75, out = 0.14, strip = 0.42, m = 8;
    for (let i = 0; i < n; i++) {
      const p = sideFrame(x, z, r, n, a0, i);
      // a flat piece standing `out` in front of the wall: its face, its sides and its foot
      const slab = (u0, u1, y0, y1) => {
        kit.quad("brick", p(u0, y0, out), p(u1, y0, out), p(u1, y1, out), p(u0, y1, out), WALL, [[u0, y0], [u1, y0], [u1, y1], [u0, y1]]);
        kit.quad("plain", p(u0, y0, 0), p(u0, y0, out), p(u0, y1, out), p(u0, y1, 0), BRICK, UNIT);
        kit.quad("plain", p(u1, y0, out), p(u1, y0, 0), p(u1, y1, 0), p(u1, y1, out), BRICK, UNIT);
        kit.quad("plain", p(u0, y0, 0), p(u1, y0, 0), p(u1, y0, out), p(u0, y0, out), BRICK, UNIT);
      };
      const edge = side + out * Math.tan(Math.PI / n); // where the strips of two sides meet
      slab(-edge, -side + strip, low, spring);
      slab(side - strip, edge, low, spring);
      slab(-0.13, 0.13, spring - 0.3, spring); // the bracket between the two arches
      const top = h - 0.3;
      const face = (u0, y0, u1, y1) => kit.quad("brick", p(u0, y0, out), p(u1, y1, out), p(u1, top, out), p(u0, top, out), WALL, [[u0, y0], [u1, y1], [u1, top], [u0, top]]);
      face(-edge, spring, -side + strip, spring);
      face(-0.13, spring, 0.13, spring);
      face(side - strip, spring, edge, spring);
      const rad = (side - strip - 0.13) / 2;
      for (const mid of [-0.13 - rad, 0.13 + rad]) for (let k = 0; k < m; k++) {
        const [[u0, y0], [u1, y1]] = [k, k + 1].map((j) => { const t = Math.PI * (1 - j / m); return [mid + Math.cos(t) * rad, spring + Math.sin(t) * rad]; });
        face(u0, y0, u1, y1);
        kit.quad("plain", p(u0, y0, 0), p(u1, y1, 0), p(u1, y1, out), p(u0, y0, out), BRICK, UNIT);
      }
      plate(kit, p, 0, sill, 1.15, 1.15, BRICK);
      if (i % 2) { // the apse
        const c = p(0, 0), t = (i / n) * Math.PI * 2, part = (name, r0, r1, y0, y1, color) => kit.drum(name, c[0], c[2], r0, r1, y0, y1, 10, color, t - Math.PI / 2, t + Math.PI / 2);
        part("brick", apse, apse, 0, 3.2, WALL);
        part("plain", apse, apse + 0.14, 2.95, 3.2, BRICK);
        part("tile", apse + 0.28, 0, 3.2, 4.2, 0xffffff);
        part("plain", apse, apse + 0.28, 3.18, 3.2, 0x6b4a38);
      } else if (i === 6) { // the door, toward the atrium
        plate(kit, p, 0, 0.1, 1.5, 2.2, PALE);
        kit.quad("boards", p(-0.72, 0.1, 0.07), p(0.72, 0.1, 0.07), p(0.72, 2.28, 0.07), p(-0.72, 2.28, 0.07), 0x75634e, [[0, 0], [1.44, 0], [1.44, 2.18], [0, 2.18]]);
      }
    }
  },
  // A stone well head under a small frame with its roller.
  well(kit, { x, z, r }) {
    kit.drum("rubble", x, z, r, r, 0, 0.8, 12, 0xf0e4d0);
    kit.ring("plain", x, z, r - 0.24, r + 0.05, 0.86, 12, 0xcfc3aa);
    kit.drum("plain", x, z, r + 0.05, r + 0.05, 0.78, 0.86, 12, 0xcfc3aa);
    kit.ring("plain", x, z, 0, r - 0.24, 0.45, 12, DARK);
    for (let i = 0; i < 12; i++) { // the inside of the shaft
      const [a, b] = [i, i + 1].map((k) => (k / 12) * Math.PI * 2), q = r - 0.24;
      kit.quad("plain", [x + Math.cos(a) * q, 0.45, z + Math.sin(a) * q], [x + Math.cos(b) * q, 0.45, z + Math.sin(b) * q], [x + Math.cos(b) * q, 0.86, z + Math.sin(b) * q], [x + Math.cos(a) * q, 0.86, z + Math.sin(a) * q], 0x8a7f6c, UNIT);
    }
    for (const s of [-1, 1]) kit.beam([x + s * (r - 0.1), 0.8, z], [x + s * (r - 0.1), 2.2, z], 0.07, WOOD);
    kit.beam([x - r, 2.15, z], [x + r, 2.15, z], 0.08, WOOD);
    kit.beam([x - r + 0.2, 1.6, z], [x + r - 0.2, 1.6, z], 0.09, 0x7a6248);
    kit.beam([x, 1.52, z], [x, 0.7, z], 0.012, 0xb09a70);
  },
  // The monks' washing basin in the garth (H#F28): a round basin with a smaller bowl on a shaft.
  basin(kit, { x, z, r }) {
    kit.drum("plain", x, z, r + 0.3, r + 0.3, 0, 0.16, 16, 0xc4b89e);
    kit.ring("plain", x, z, 0, r + 0.3, 0.16, 16, 0xc4b89e);
    kit.drum("ashlar", x, z, r, r, 0.16, 0.82, 16, 0xe8dcc2);
    kit.drum("plain", x, z, r + 0.06, r + 0.06, 0.8, 0.92, 16, 0xd8cbb0);
    kit.ring("plain", x, z, r - 0.2, r + 0.06, 0.92, 16, 0xd8cbb0);
    kit.ring("plain", x, z, 0, r - 0.2, 0.8, 16, WATER);
    kit.drum("plain", x, z, 0.18, 0.13, 0.8, 1.45, 10, 0xd8cbb0);
    kit.drum("plain", x, z, 0.13, 0.6, 1.45, 1.75, 14, 0xd8cbb0);
    kit.ring("plain", x, z, 0.5, 0.6, 1.75, 14, 0xd8cbb0);
    kit.ring("plain", x, z, 0, 0.5, 1.74, 14, WATER);
  },
  // A cellar door at the foot of a street front (H#F36): two leaves on a sloping stone frame.
  // s: the way the wall faces along z.
  cellar(kit, { x, x0, x1, z0, z1, s, h }) {
    const wall = s > 0 ? z0 : z1, out = s > 0 ? z1 : z0, at = (u, y, k) => [x + u * s, y, wall + (out - wall) * k], W = (x1 - x0) / 2, y = (k) => h - (h - 0.18) * k;
    kit.quad("plain", at(-W, 0, 1), at(W, 0, 1), at(W, y(1), 1), at(-W, y(1), 1), 0xbcb098, UNIT);
    kit.quad("plain", at(-W, y(1), 1), at(W, y(1), 1), at(W, h, 0), at(-W, h, 0), 0xbcb098, UNIT);
    for (const e of [-1, 1]) {
      const q = [at(e * W, 0, 1), at(e * W, 0, 0), at(e * W, h, 0), at(e * W, y(1), 1)];
      kit.quad("plain", ...(e > 0 ? q : q.reverse()), 0xb0a48b, UNIT);
    }
    for (const [a, b] of [[-W + 0.14, -0.02], [0.02, W - 0.14]]) kit.quad("boards", at(a, y(0.92) + 0.03, 0.92), at(b, y(0.92) + 0.03, 0.92), at(b, y(0.06) + 0.03, 0.06), at(a, y(0.06) + 0.03, 0.06), 0x84694c, [[a, 0], [b, 0], [b, 1], [a, 1]]);
  },
  // A market stall: a board on trestles under a cloth (H#F54).
  stall(kit, { x, z, w, d, s, cloth, goods }) {
    const X = w / 2, Z = d / 2;
    kit.box("boards", x - X + 0.1, x + X - 0.1, 0.76, 0.83, z - Z + 0.25, z + Z - 0.25, 0xa08560);
    kit.box("plain", x - X + 0.14, x + X - 0.14, 0.3, 0.76, z - Z + 0.3, z + Z - 0.3, 0xb8ab90);
    for (const a of [-1, 1]) for (const b of [-1, 1]) kit.beam([x + a * (X - 0.05), 0, z + b * (Z - 0.05)], [x + a * (X - 0.05), b * s > 0 ? 2.1 : 2.55, z + b * (Z - 0.05)], 0.035, WOOD);
    const lo = z + s * (Z + 0.3), hi = z - s * (Z + 0.1), n = 8;
    for (let i = 0; i < n; i++) {
      const [a, b] = [i, i + 1].map((k) => x - s * (X + 0.15) + ((s * k) / n) * (w + 0.3)), c = i % 2 ? 0xe4dac4 : cloth;
      const q = [[a, 2.04, lo], [b, 2.04, lo], [b, 2.6, hi], [a, 2.6, hi]];
      kit.quad("plain", ...q, c, UNIT);
      kit.quad("plain", ...q.map(([X2, Y, Z2]) => [X2, Y - 0.02, Z2]).reverse(), c, UNIT);
      kit.quad("plain", [a, 1.86, lo], [b, 1.86, lo], [b, 2.04, lo], [a, 2.04, lo], c, UNIT);
    }
    goods.forEach((c, i) => {
      const u = x - X + 0.3 + (i / goods.length) * (w - 0.6), g = (w - 0.7) / goods.length;
      kit.box("plain", u, u + g * 0.82, 0.83, 0.95 + (i % 3) * 0.05, z - Z + 0.36, z + Z - 0.36, c);
    });
  },
  // The covered stair of a log house (H#F64): a landing at the door and steps toward the street.
  // sx: the way the end wall faces; dz: the way the steps lead down.
  stair(kit, { x0, x1, z0, z1, h, sx, dz }) {
    const n = Math.max(2, Math.round(h / 0.21)), land = 1.3, from = dz > 0 ? z0 : z1, run = z1 - z0 - land;
    const span = (a, b) => [from + dz * a, from + dz * b].sort((p, q) => p - q);
    kit.box("boards", x0, x1, 0, h, ...span(0, land), 0xa58c68);
    for (let i = 1; i < n; i++) kit.box("boards", x0 + 0.04, x1 - 0.04, 0, h * (1 - i / n), ...span(land + ((i - 1) / (n - 1)) * run, land + (i / (n - 1)) * run), 0x9a8260);
    const wall = sx > 0 ? x0 : x1, out = sx > 0 ? x1 : x0, top = h + 2.5, a = out - sx * 0.07;
    for (const k of [0.08, land - 0.08]) kit.beam([a, h, from + dz * k], [a, top - 0.45, from + dz * k], 0.06, 0x86694a);
    kit.beam([a, h + 0.85, from + dz * 0.08], [a, h + 0.85, from + dz * (land - 0.08)], 0.045, 0x86694a);
    kit.beam([a, h + 0.85, from + dz * land], [a, 0.85, from + dz * (land + run)], 0.045, 0x86694a);
    kit.beam([a, 0, from + dz * (land + run - 0.05)], [a, 0.9, from + dz * (land + run - 0.05)], 0.05, 0x86694a);
    const [e0, e1] = span(-0.25, land + 0.35), o = out + sx * 0.25;
    const q = [[o, top - 0.5, sx > 0 ? e1 : e0], [o, top - 0.5, sx > 0 ? e0 : e1], [wall, top, sx > 0 ? e0 : e1], [wall, top, sx > 0 ? e1 : e0]];
    kit.quad("boards_roof", ...q, 0xffffff, [[0, 0], [1.9, 0], [1.9, 1.6], [0, 1.6]]);
    kit.quad("plain", ...q.map(([x, y, z]) => [x, y - 0.07, z]).reverse(), WOOD, UNIT);
    kit.quad("plain", ...[q[0], q[1]].map(([x, y, z]) => [x, y - 0.07, z]), q[1], q[0], WOOD, UNIT);
  },
  // One stretch of a canal (Protestant town): brick quay walls with a stone edge, mooring posts and a low rail
  // that keeps the walker out of it, and the brick side of the bridge at the end toward the road (s: -1, the
  // north stretch; 1, the south). The water itself is world/surroundings.js's.
  canal(kit, { x0, x1, z0, z1, s }) {
    const deep = -1.9, near = s < 0 ? z1 : z0;
    kit.quad("brick", [x0, deep, z1], [x0, deep, z0], [x0, 0, z0], [x0, 0, z1], 0x8a6458, [[-z1, deep], [-z0, deep], [-z0, 0], [-z1, 0]]);
    kit.quad("brick", [x1, deep, z0], [x1, deep, z1], [x1, 0, z1], [x1, 0, z0], 0x8a6458, [[z0, deep], [z1, deep], [z1, 0], [z0, 0]]);
    for (const [a, b] of [[x0 - 0.42, x0 + 0.06], [x1 - 0.06, x1 + 0.42]]) kit.box("smooth", a, b, -0.18, 0.1, z0, z1, 0xc9c2b0);
    // the bridge's side: brick over a low arch, dark under it
    const n = 14, w = (x1 - x0) / 2, xm = (x0 + x1) / 2, R = w - 0.7, crown = -0.32, y = (u) => -1.9 + (1.9 + crown) * Math.sqrt(Math.max(0, 1 - (u / R) ** 2));
    const side = (name, u0, u1, a0, a1, b, z, color, b1 = b) => {
      const q = [[xm + u0, a0, z], [xm + u1, a1, z], [xm + u1, b1, z], [xm + u0, b, z]];
      kit.quad(name, ...(s > 0 ? q : [q[1], q[0], q[3], q[2]]), color, s > 0 ? [[u0, a0], [u1, a1], [u1, b1], [u0, b]] : [[u1, a1], [u0, a0], [u0, b], [u1, b1]]);
    };
    side("brick", -w, -R, deep, deep, 0, near, 0x9a7062);
    side("brick", R, w, deep, deep, 0, near, 0x9a7062);
    for (let k = 0; k < n; k++) {
      const u0 = -R + (2 * R * k) / n, u1 = u0 + (2 * R) / n;
      side("brick", u0, u1, y(u0), y(u1), 0, near, 0x9a7062);
      side("plain", u0, u1, y(u0) - 0.02, y(u1) - 0.02, y(u0) + 0.2, near + s * 0.02, 0xc9c2b0, y(u1) + 0.2);
      side("plain", u0, u1, deep, deep, y(u0), near - s * 0.02, 0x14120f, y(u1));
    }
    // parapet of the bridge
    const [a, b] = s < 0 ? [near - 0.02, near + 0.32] : [near - 0.32, near + 0.02];
    kit.box("brick", x0 - 0.5, x1 + 0.5, 0, 0.85, a, b, 0xa57a6a);
    kit.box("smooth", x0 - 0.6, x1 + 0.6, 0.85, 0.99, a - 0.06, b + 0.06, 0xd2cab8);
    // posts and rail along both edges, as far as one sees
    for (const x of [x0 - 0.18, x1 + 0.18]) {
      const far = s < 0 ? Math.max(z0, near - 110) : Math.min(z1, near + 110), m = Math.round(Math.abs(far - near) / 3.6);
      for (let k = 1; k <= m; k++) {
        const z = near + (far - near) * (k / m);
        kit.box("plain", x - 0.07, x + 0.07, 0.08, 0.98, z - 0.07, z + 0.07, 0x4c4034);
      }
      kit.beam([x, 0.86, near], [x, 0.86, far], 0.035, 0x4c4034);
      kit.beam([x, 0.48, near], [x, 0.48, far], 0.028, 0x4c4034);
    }
  },
};

export function buildPiece(kit, p) {
  PIECES[p.kind](kit, p);
}
