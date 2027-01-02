// Deterministic procedural surroundings layout for each period (pure: no three.js, no DOM).
// World axes: three.js (x east, y up, z south). Churches sit at (0, 0) facing east (+x).
// Every building, wall and tree strictly clears the church footprint, the approach road and the
// player's start pose. What is attested and what is a guess: research/topics/houses-and-surroundings.md
// (fact ids below as H#F...).
import { TUNING } from "../tuning.js";

function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function distToSegment(px, pz, ax, az, bx, bz) {
  const dx = bx - ax;
  const dz = bz - az;
  const len2 = dx * dx + dz * dz;
  const t = len2 > 0 ? Math.max(0, Math.min(1, ((px - ax) * dx + (pz - az) * dz) / len2)) : 0;
  return Math.hypot(px - (ax + t * dx), pz - (az + t * dz));
}

function nearRoad(x, z, road, margin) {
  if (!road?.points || road.points.length < 2) return false;
  const r = (road.width || 4) / 2 + margin;
  for (let i = 0; i < road.points.length - 1; i++) {
    const [ax, az] = road.points[i];
    const [bx, bz] = road.points[i + 1];
    if (distToSegment(x, z, ax, az, bx, bz) < r) return true;
  }
  return false;
}

function overlapsBox(ax0, ax1, az0, az1, bx0, bx1, bz0, bz1) {
  return ax0 < bx1 && bx0 < ax1 && az0 < bz1 && bz0 < az1;
}

// Keep-out rectangles per period: [x0, x1, z0, z1] covering the church + generous apron margin,
// west forecourt/parvis and start pose (sized when the lectern stood outside).
const KEEP_OUT = {
  early_christian: [-36, 62, -20, 20],
  pre_romanesque: [-16, 52, -19, 19],
  byzantine: [-14, 38, -17, 17],
  romanesque: [-16, 80, -23, 22],
  gothic: [-28, 124, -27, 27],
  renaissance: [-18, 62, -22, 22],
  baroque: [-18, 64, -22, 22],
  protestant: [-12, 44, -20, 20],
  neoclassical: [-20, 54, -22, 22],
  russian_orthodox: [-16, 42, -24, 16], // the bell tower stands north-west of the church (z -21 .. -14)
  modern: [-24, 40, -20, 16], // with the free-standing bell tower on the forecourt
};

function makeHills(seed, rMin, rMax, count, hMin, hMax) {
  const rand = mulberry32(seed);
  const hills = [];
  for (let i = 0; i < count; i++) {
    const a = (2 * Math.PI * i) / count + (rand() - 0.5) * 0.22;
    const dist = rMin + rand() * (rMax - rMin);
    const radius = 140 + rand() * 190;
    const height = hMin + rand() * (hMax - hMin);
    hills.push({ x: Math.cos(a) * dist, z: Math.sin(a) * dist, radius, height });
  }
  return hills;
}

// Places trees deterministically in an annulus around the precinct, avoiding keep-out boxes,
// buildings, walls and the road corridor.
function scatterTrees({ seed, count, rMin, rMax, kinds, keepOut, road, obstacles, start }) {
  const rand = mulberry32(seed);
  const trees = [];
  let tries = 0;
  while (trees.length < count && tries < count * 12) {
    tries++;
    const a = rand() * Math.PI * 2;
    const r = rMin + Math.sqrt(rand()) * (rMax - rMin);
    const x = Math.cos(a) * r;
    const z = Math.sin(a) * r;
    if (overlapsBox(x - 3, x + 3, z - 3, z + 3, ...keepOut)) continue;
    if (nearRoad(x, z, road, 4.5)) continue;
    if (start && Math.hypot(x - start[0], z - start[1]) < 8) continue;
    if (obstacles.some((b) => overlapsBox(x - 3.5, x + 3.5, z - 3.5, z + 3.5, b.x0, b.x1, b.z0, b.z1))) continue;
    if (trees.some((t) => Math.hypot(t.x - x, t.z - z) < 5.5)) continue;
    const kind = kinds[Math.floor(rand() * kinds.length)];
    const scale = 0.8 + rand() * 0.55;
    trees.push({ x, z, kind, scale, rot: rand() * Math.PI * 2 });
  }
  return trees;
}

function addBuilding(list, { x, z, w, d, h, roofH, style, rot = 0, tint = 0.5, kind = null, ...more }) {
  // Axis-aligned footprint for collider & obstacle checks (rot is 0 or pi/2)
  const swap = Math.abs(Math.sin(rot)) > 0.7;
  const hw = (swap ? d : w) / 2;
  const hd = (swap ? w : d) / 2;
  list.push({ x, z, w, d, h, roofH, style, rot, tint, kind, x0: x - hw, x1: x + hw, z0: z - hd, z1: z + hd, ...more });
}

function addWall(list, x0, x1, z0, z1, h, style) {
  list.push({
    x: (x0 + x1) / 2, z: (z0 + z1) / 2,
    w: Math.abs(x1 - x0), d: Math.abs(z1 - z0), h, style,
    x0: Math.min(x0, x1), x1: Math.max(x0, x1), z0: Math.min(z0, z1), z1: Math.max(z0, z1),
  });
}

// A tower's square on the ground.
const towerBox = ({ x, z, r }) => ({ x0: x - r * 0.9, x1: x + r * 0.9, z0: z - r * 0.9, z1: z + r * 0.9 });

// What else stands solid on the ground besides houses, walls and columns: towers, the two sides of a
// gatehouse, apses (two boxes, narrower outward) and the yard pieces.
function solidsOf(spec) {
  const apse = (b) => {
    const { face, w, h } = b.apse, r = w / 2, x = [b.x, b.x1, b.x, b.x0][face], z = [b.z1, b.z, b.z0, b.z][face];
    const [nx, nz] = [[0, 1], [1, 0], [0, -1], [-1, 0]][face];
    return [[0, 0.62, 1], [0.62, 1, 0.76]].map(([a, e, k]) => {
      const ends = nx ? [x + nx * r * a, x + nx * r * e, z - r * k, z + r * k] : [x - r * k, x + r * k, z + nz * r * a, z + nz * r * e];
      return { x0: Math.min(ends[0], ends[1]), x1: Math.max(ends[0], ends[1]), z0: Math.min(ends[2], ends[3]), z1: Math.max(ends[2], ends[3]), top: h };
    });
  };
  return [
    ...(spec.towers ?? []).map((t) => ({ ...towerBox(t), top: t.h })),
    ...(spec.gates ?? []).flatMap((g) => {
      const c = g.turned ? (g.x0 + g.x1) / 2 : (g.z0 + g.z1) / 2; // the middle of the passage
      return g.turned
        ? [[g.x0, c - g.open], [c + g.open, g.x1]].map(([x0, x1]) => ({ x0, x1, z0: g.z0, z1: g.z1, top: g.h }))
        : [[g.z0, c - g.open], [c + g.open, g.z1]].map(([z0, z1]) => ({ x0: g.x0, x1: g.x1, z0, z1, top: g.h }));
    }),
    ...spec.buildings.filter((b) => b.apse).flatMap(apse),
    ...(spec.pieces ?? []).flatMap(({ boxes, ...p }) => (boxes ?? [p]).map(({ x0, x1, z0, z1 }) => ({ x0, x1, z0, z1, top: p.h }))),
  ];
}

// The rectangle of an enclosure's walls (x0..x1, z0..z1: its inner faces), `t` thick, with towers at
// its corners and at the places in `at` (n, s: x; e, w: z), standing out from the wall, and a
// gatehouse across the road in the west wall. tower: { r, sides, h, roofH, roof, trim, out }; gate:
// { half, deep, open, spring, h, roofH }.
function addEnclosure({ walls, towers, gates }, { x0, x1, z0, z1, t, h, style, tower, gate, at = {} }) {
  const m = t / 2, out = tower?.out ?? 0, end = tower ? tower.r * 0.6 : -t;
  const put = (x, z) => tower && towers.push({ x, z, style, ...tower });
  const line = (a0, a1, places, wall, at2) => {
    const stops = [a0, ...places, a1];
    for (const u of places) at2(u);
    for (let i = 0; i + 1 < stops.length; i++) wall(stops[i] + end, stops[i + 1] - end);
  };
  for (const [z, dir, places] of [[z0 - m, -1, at.n ?? []], [z1 + m, 1, at.s ?? []]]) {
    put(x0 - m, z);
    put(x1 + m, z);
    line(x0 - m, x1 + m, places, (a, b) => addWall(walls, a, b, z - m, z + m, h, style), (x) => put(x, z + dir * out));
  }
  line(z0 - m, z1 + m, at.e ?? [], (a, b) => addWall(walls, x1, x1 + t, a, b, h, style), (z) => put(x1 + m + out, z));
  const g = gate.half;
  addWall(walls, x0 - t, x0, z0 - m + end, -g, h, style);
  addWall(walls, x0 - t, x0, g, z1 + m - end, h, style);
  gates.push({ x0: x0 - m - gate.deep / 2, x1: x0 - m + gate.deep / 2, z0: -g, z1: g, style, ...gate });
}

// Evenly spaced column centres along a building face: n columns from x0 + 0.6 to x1 - 0.6.
function columnRow(b, n, z, h) {
  const r = TUNING.surroundings.columnRadius;
  const cols = [];
  for (let k = 0; k < n; k++) cols.push({ x: b.x0 + 0.6 + (k / (n - 1)) * (b.w - 1.2), z, r, h });
  return cols;
}

// Street portico of a late Roman house: columns 1.3 m in front of the street face.
function porticoColumns(b) {
  return columnRow(b, Math.max(3, Math.floor(b.w / 2.8)), b.z > 0 ? b.z0 - 1.3 : b.z1 + 1.3, 3.1);
}

// Open cloister walk (a wall of style "cloister" around the garth rectangle; H#F25, F26): a low parapet
// along the garth's edge, an arcade of round arches standing on it, every other support a pair of
// colonnettes, a pier at each corner of the garth, and a lean-to roof that slopes down to the garth.
// The walk's floor is open. Parapets and arcades of the walks along x run past the garth's corners by
// the parapet's thickness, so the four meet and the corner piers belong to them. A walk that no
// building closes on its outer side gets a taller arcade there, standing on the ground (the way in).
function cloisterParts(w, garth, court, buildings) {
  const { cloisterParapet: { height: ph, thickness: t }, cloisterArch: arch, colonnetteRadius: r } = TUNING.surroundings;
  const alongX = w.w >= w.d;
  const first = alongX ? w.z1 <= garth.z0 + 1e-6 : w.x1 <= garth.x0 + 1e-6; // the north or west walk
  let parapet;
  if (alongX) {
    const z0 = first ? garth.z0 - t : garth.z1;
    parapet = { x0: garth.x0 - t, x1: garth.x1 + t, z0, z1: z0 + t };
  } else {
    const x0 = first ? garth.x0 - t : garth.x1;
    parapet = { x0, x1: x0 + t, z0: garth.z0, z1: garth.z1 };
  }
  const columns = [], arcades = [];
  const arcade = (a0, a1, fixed, { base, spring, top, pairs, ends }) => {
    const n = Math.max(2, Math.round((a1 - a0) / arch.span)), supports = [];
    for (let i = 0; i <= n; i++) {
      const u = a0 + (i / n) * (a1 - a0), pier = i === 0 || i === n;
      supports.push({ x: alongX ? u : fixed, z: alongX ? fixed : u, r: pier ? t / 2 : r, base: pier ? 0 : base, h: spring, pier, pair: !pier && pairs && i % 2 === 1, alongX });
    }
    arcades.push({ alongX, fixed, spring, top, t: arch.thickness, supports });
    columns.push(...(ends ? supports : supports.slice(1, -1)));
  };
  const inner = { base: ph, spring: arch.spring, top: arch.eaves - 0.02, pairs: true, ends: alongX };
  if (alongX) arcade(parapet.x0 + t / 2, parapet.x1 - t / 2, (parapet.z0 + parapet.z1) / 2, inner);
  else arcade(garth.z0 - t / 2, garth.z1 + t / 2, (parapet.x0 + parapet.x1) / 2, inner);
  // Outer edge (away from the garth): open unless a building stands against it.
  const edge = alongX ? (first ? w.z0 : w.z1) : first ? w.x0 : w.x1;
  const outer = alongX ? { x0: w.x0, x1: w.x1, z0: edge, z1: edge } : { x0: edge, x1: edge, z0: w.z0, z1: w.z1 };
  const closed = buildings.some((b) => overlapsBox(outer.x0 - 0.6, outer.x1 + 0.6, outer.z0 - 0.6, outer.z1 + 0.6, b.x0, b.x1, b.z0, b.z1));
  if (!closed) {
    const fixed = edge + (first ? t / 2 : -t / 2), [a0, a1] = alongX ? [court.x0, court.x1] : [court.z0, court.z1];
    arcade(a0 + t / 2, a1 - t / 2, fixed, { base: 0, spring: arch.outerSpring, top: w.h - 0.14, pairs: false, ends: true });
  }
  // The roof's eaves (low) and its upper edge (high), each from left to right as seen from the garth.
  const e = 0.15, G = { x0: garth.x0 + e, x1: garth.x1 - e, z0: garth.z0 + e, z1: garth.z1 - e };
  const row = (q) => walkEdge(q, alongX, first);
  return {
    parapet: { ...parapet, h: ph }, columns, arcades,
    roof: { low: row(G), high: row(court), y0: arch.eaves, y1: w.h },
    floor: { x0: w.x0, x1: w.x1, z0: w.z0, z1: w.z1 },
  };
}

// Takes out the houses that stand in the rectangle q, or within 1.5 m of it: something else goes there.
function clearHouses(buildings, q) {
  for (let i = buildings.length - 1; i >= 0; i--) if (overlapsBox(buildings[i].x0 - 1.5, buildings[i].x1 + 1.5, buildings[i].z0 - 1.5, buildings[i].z1 + 1.5, ...q)) buildings.splice(i, 1);
}

// The baptistery beside the atrium (01-early-christian.md F180, F182), after that of Neon at Ravenna: eight
// brick sides, plain and with a small apse by turns (H#F72, F73). r: to its corners. Its size, height and the
// door toward the atrium are ours. boxes: what stands solid, close to the eight sides and the four apses.
function baptistery(x, z) {
  const r = 6.2, a = r * Math.cos(Math.PI / 8), t = r * Math.sin(Math.PI / 8), apse = 2, k = a * Math.SQRT1_2;
  const box = (X0, X1, Z0, Z1) => ({ x0: x + X0, x1: x + X1, z0: z + Z0, z1: z + Z1 }), m = (a + t) / 2;
  const boxes = [box(-a, a, -t, t), box(-t, t, -a, a), box(-m, m, -m, m)];
  for (const [sx, sz] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) {
    const span = (s) => [s * (k - 0.6), s * (k + apse * 0.85)].sort((p, q) => p - q);
    boxes.push(box(...span(sx), ...span(sz)));
  }
  const e = k + apse;
  return { kind: "baptistery", x, z, r, apse, h: 9.6, roofH: 2.7, boxes, ...box(-e, e, -e, e) };
}

// The bishop's house on the other side of the atrium, as at Poreč (H#F74, F75): a tall middle block with the
// hall upstairs and an apse to the north, and a lower wing with a smaller apse on either side. It closes
// the precinct there. The sizes, the brick and the wings' rooms are ours.
const EPISCOPIUM = [-32.5, -1.5, -40, -22.2];
function bishopsHouse() {
  const [x0, x1, , z1] = EPISCOPIUM, mid = (x0 + x1) / 2, hall = 13, wing = (x1 - x0 - hall) / 2, list = [];
  const block = (x, w, d, h, kind, apse) => addBuilding(list, { x, z: z1 - d / 2, w, d, h, roofH: kind === "hall" ? 2.6 : 2.1, style: "episcopium", kind, front: 0, apse: { face: 2, ...apse } });
  block(mid, hall, 12, 10.2, "hall", { w: 7, h: 8.4, roofH: 1.6 });
  block(x0 + wing / 2, wing, 10, 7.4, "wing", { w: 4.2, h: 6, roofH: 1.1 });
  block(x1 - wing / 2, wing, 10, 7.4, "wing", { w: 4.2, h: 6, roofH: 1.1 });
  return list;
}

// Early Christian: late Roman Mediterranean town (Ravenna / Rome), terracotta roofs, cypresses & stone pines.
function earlyChristian(layout) {
  const rand = mulberry32(101);
  const keepOut = KEEP_OUT.early_christian;
  const buildings = [];
  const walls = [];

  // Late Roman insulae & courtyard houses flanking the approach road, west of the precinct walls
  // (which start at x = -36; the widest insula reaches 6.75 + 1.25 m east of its centre)
  for (const side of [-1, 1]) {
    for (let i = 0; i < 4; i++) {
      const x = -45 - i * 16 + (rand() - 0.5) * 2.5;
      const w = 10 + rand() * 3.5;
      const d = 8 + rand() * 3;
      const z = side * (14.5 + d / 2 + rand() * 2.5);
      addBuilding(buildings, { x, z, w, d, h: 6.2 + rand() * 2.4, roofH: 1.9, style: "roman", tint: rand() });
      const b = buildings[buildings.length - 1];
      if (Math.abs(b.z) < 24) b.columns = porticoColumns(b);
    }
    // Larger Roman villas/warehouses set further north and south of the basilica
    for (let i = 0; i < 4; i++) {
      const x = -18 + i * 24 + (rand() - 0.5) * 4;
      const w = 12 + rand() * 5;
      const d = 9 + rand() * 4;
      const z = side * (28 + d / 2 + rand() * 6);
      addBuilding(buildings, { x, z, w, d, h: 5.5 + rand() * 3.0, roofH: 2.1, style: "roman", tint: rand() });
    }
  }
  // The bishop's house north of the atrium and the baptistery south of it take the place of houses
  const bay = [-22, -2, 22.2, 37.4]; // the precinct reaches out round the baptistery
  clearHouses(buildings, EPISCOPIUM);
  clearHouses(buildings, bay);
  buildings.push(...bishopsHouse());
  const pieces = [baptistery(-12, 28)];
  // Low precinct walls framing the approach to the atrium
  const t = 0.8, wall = (x0, x1, z0, z1) => addWall(walls, x0, x1, z0, z1, 2.2, "brick");
  wall(-36, EPISCOPIUM[0], -23, -22.2);
  wall(EPISCOPIUM[1], 62, -23, -22.2);
  wall(-36, bay[0], bay[2], bay[2] + t);
  wall(bay[1], 62, bay[2], bay[2] + t);
  wall(bay[0] - t, bay[0], bay[2] + t, bay[3]);
  wall(bay[1], bay[1] + t, bay[2] + t, bay[3]);
  wall(bay[0] - t, bay[1] + t, bay[3], bay[3] + t);

  const obstacles = [...buildings, ...walls, ...pieces, { x0: bay[0], x1: bay[1], z0: bay[2], z1: bay[3] }, { x0: EPISCOPIUM[0], x1: EPISCOPIUM[1], z0: EPISCOPIUM[2], z1: EPISCOPIUM[3] }];
  const trees = [];
  trees.push(...scatterTrees({
    seed: 102, count: 70, rMin: 28, rMax: 160, kinds: ["cypress", "pine", "olive"],
    keepOut, road: layout.road, obstacles, start: layout.start?.pos,
  }));

  return {
    theme: "mediterranean",
    groundTint: [0.22, 0.19, 0.12],
    roadTint: [0.30, 0.25, 0.17],
    fogColor: [0.68, 0.72, 0.76],
    fogDensity: 0.0011,
    buildings, walls, pieces, trees,
    hills: makeHills(103, 550, 820, 18, 22, 55),
    horizon: {
      seed: 103,
      near: { rIn: 360, rOut: 700, height: 62, ridge: 0.44, freq: 0.0040 },
      far: { rIn: 620, rOut: 1100, height: 145, ridge: 0.78, freq: 0.0031 },
      palette: {
        forest: [0.048, 0.078, 0.038],
        grass: [0.145, 0.138, 0.082],
        rock: [0.21, 0.19, 0.155],
        farBase: [0.055, 0.072, 0.068],
        farPeak: [0.135, 0.140, 0.145],
      },
    },
  };
}

// Byzantine: Eastern Mediterranean walled monastery precinct with brick wings, cypresses & olives.
function byzantine(layout) {
  const rand = mulberry32(201);
  const keepOut = KEEP_OUT.byzantine;
  const buildings = [];
  const walls = [];

  // Rows of cells against the inside of the enclosure (H#F11, the present state of Hosios Loukas)
  addBuilding(buildings, { x: 14, z: -29.5, w: 44, d: 7, h: 6.4, roofH: 2.0, style: "byzantine", kind: "cells" });
  addBuilding(buildings, { x: 41.5, z: -5, w: 34, d: 7, h: 6.4, roofH: 2.0, style: "byzantine", kind: "cells", rot: Math.PI / 2, front: 3 });
  // The refectory south of the church and parallel to it, with an apse (H#F10, F12)
  addBuilding(buildings, { x: 12, z: 25.6, w: 22.6, d: 7.2, h: 7.0, roofH: 2.4, style: "byzantine", kind: "refectory", apse: { face: 1, w: 5.4, h: 5.2, roofH: 1.6 } });
  // Guest wing & cistern house to the west
  addBuilding(buildings, { x: -23, z: -20, w: 12, d: 7.5, h: 5.5, roofH: 1.9, style: "byzantine", tint: 0.5 });
  addBuilding(buildings, { x: -23, z: 20, w: 12, d: 7.5, h: 5.5, roofH: 1.9, style: "byzantine", tint: 0.25 });
  const pieces = [{ kind: "well", x: -9, z: 21, r: 0.9, h: 0.86, x0: -9.95, x1: -8.05, z0: 20.05, z1: 21.95 }];
  // Outer hillside houses scattered beyond the precinct
  for (const side of [-1, 1]) {
    for (let i = 0; i < 4; i++) {
      const x = -50 + i * 28 + (rand() - 0.5) * 6;
      const z = side * (46 + rand() * 18);
      addBuilding(buildings, { x, z, w: 9 + rand() * 4, d: 7 + rand() * 3, h: 5.0 + rand() * 2.5, roofH: 1.9, style: "byzantine", tint: rand() });
    }
  }
  // The enclosure: a wall with towers (H#F7, F8) and a gatehouse on the approach road
  const towers = [], gates = [];
  addEnclosure({ walls, towers, gates }, {
    x0: -31, x1: 45, z0: -33, z1: 33, t: 1, h: 5.4, style: "rubble", at: { n: [6], s: [8], e: [4] },
    tower: { r: 3.2, sides: 4, h: 9, roofH: 2.0, roof: "tile", trim: 0xa9614a, out: 1.4 },
    gate: { half: 5.4, deep: 4, open: 2.6, spring: 2.7, h: 8.6, roofH: 2.2, roof: "tile", trim: 0xa9614a },
  });

  const obstacles = [...buildings, ...walls, ...towers.map(towerBox), ...gates, ...pieces];
  const trees = scatterTrees({
    seed: 202, count: 80, rMin: 20, rMax: 170, kinds: ["cypress", "olive", "pine"],
    keepOut, road: layout.road, obstacles, start: layout.start?.pos,
  });

  return {
    theme: "mediterranean",
    groundTint: [0.21, 0.19, 0.12],
    roadTint: [0.29, 0.24, 0.16],
    fogColor: [0.68, 0.72, 0.77],
    fogDensity: 0.0011,
    buildings, walls, towers, gates, pieces, trees,
    hills: makeHills(203, 520, 800, 20, 28, 70),
    horizon: {
      seed: 203,
      near: { rIn: 340, rOut: 690, height: 78, ridge: 0.56, freq: 0.0042 },
      far: { rIn: 600, rOut: 1100, height: 195, ridge: 0.88, freq: 0.0033 },
      palette: {
        forest: [0.044, 0.074, 0.038],
        grass: [0.138, 0.128, 0.082],
        rock: [0.215, 0.198, 0.168],
        farBase: [0.052, 0.068, 0.072],
        farPeak: [0.145, 0.148, 0.155],
      },
    },
  };
}

// Pre-Romanesque: a Carolingian palace (Aachen type): the chapel's walled atrium on the west, the
// great hall (aula regia) to the north joined to the chapel by a long covered passage, stone and
// timber service buildings, an orchard east of the chancel, the palace enclosure wall, oak and lime
// countryside.
function preRomanesque(layout) {
  const rand = mulberry32(601);
  const keepOut = KEEP_OUT.pre_romanesque;
  const buildings = [];
  const walls = [];

  // Great hall to the north, 47 by 21 m and 21 m high to the ridge, with an apse (H#F14)
  addBuilding(buildings, { x: 22, z: -53.2, w: 47.4, d: 20.8, h: 15.4, roofH: 5.6, style: "abbey", kind: "hall", tint: 0.3, apse: { face: 3, w: 17.2, h: 11, roofH: 4.2 } });
  // The two-storey gallery from it towards the chapel, with a porch in the middle (H#F16; Aachen's was
  // about 100 m long, for which this map has no room)
  addBuilding(buildings, { x: 20, z: -32.2, w: 21, d: 7, h: 7.4, roofH: 2.6, style: "abbey", kind: "gallery", rot: Math.PI / 2 });
  addBuilding(buildings, { x: 13.7, z: -32.2, w: 5.4, d: 6.4, h: 8.8, roofH: 2.6, style: "abbey", kind: "porch", front: 3 });
  // Gate towers in the atrium's west wall, either side of the road
  addBuilding(buildings, { x: -31.6, z: -7, w: 4, d: 4, h: 6.4, roofH: 2.4, style: "abbey", kind: "gate", tint: 0.4 });
  addBuilding(buildings, { x: -31.6, z: 7, w: 4, d: 4, h: 6.4, roofH: 2.4, style: "abbey", kind: "gate", tint: 0.4 });
  // Clergy house and school south of the chapel, guest house and stables to the north-west and east:
  // timber, as most houses of a royal estate were (H#F19)
  addBuilding(buildings, { x: 20, z: 33, w: 30, d: 10, h: 6.4, roofH: 4.6, style: "abbey", kind: "service" });
  addBuilding(buildings, { x: -20, z: 31, w: 14, d: 9, h: 5.6, roofH: 4.2, style: "abbey", kind: "service" });
  addBuilding(buildings, { x: -22, z: -32, w: 16, d: 9, h: 5.8, roofH: 4.2, style: "abbey", kind: "service" });
  addBuilding(buildings, { x: 66, z: -12, w: 18, d: 10, h: 5.2, roofH: 4.4, style: "abbey", kind: "service", rot: Math.PI / 2, front: 3 });
  addBuilding(buildings, { x: 54, z: 32, w: 16, d: 9, h: 5.6, roofH: 4.2, style: "abbey", kind: "service" });
  // Farmsteads beyond the enclosure
  for (const side of [-1, 1]) {
    for (let i = 0; i < 3; i++) {
      const x = -48 + i * 44 + (rand() - 0.5) * 8;
      const z = side * (78 + rand() * 16);
      addBuilding(buildings, { x, z, w: 11 + rand() * 4, d: 7 + rand() * 2, h: 2.9 + rand() * 0.7, roofH: 2.6, style: "abbey", kind: "farm", tint: rand() });
    }
  }

  // Atrium before the chapel: low walls north, south and west, the west wall open between the gate towers
  addWall(walls, -32, -6, -16, -15.2, 3.0, "stone");
  addWall(walls, -32, -6, 15.2, 16, 3.0, "stone");
  addWall(walls, -32, -31.2, -15.2, -9, 3.0, "stone");
  addWall(walls, -32, -31.2, 9, 15.2, 3.0, "stone");
  // Palace enclosure, open on the west where the road comes in
  addWall(walls, -62, 84, -66, -65, 3.4, "stone");
  addWall(walls, -62, 84, 50, 51, 3.4, "stone");
  addWall(walls, 83, 84, -65, 50, 3.4, "stone");
  addWall(walls, -62, -61, -65, -6, 3.4, "stone");
  addWall(walls, -62, -61, 6, 50, 3.4, "stone");

  const obstacles = [...buildings, ...walls];
  const trees = [];
  // Orchard east of the chancel: fruit trees of the kinds listed at Asnapium (H#F21, F22)
  const fruit = ["apple", "pear", "quince", "apple", "pear", "medlar"];
  let n = 0;
  for (let x = 56; x <= 76; x += 6.5) {
    for (let z = -44; z <= -24; z += 6.5, n++) {
      trees.push({ x: x + (rand() - 0.5) * 1.2, z: z + (rand() - 0.5) * 1.2, kind: n === 15 ? "walnut" : fruit[(n * 5 + (n >> 2)) % 6], scale: 0.85 + rand() * 0.3, rot: rand() * 6.28 });
    }
  }
  trees.push(...scatterTrees({
    seed: 602, count: 90, rMin: 30, rMax: 195, kinds: ["oak", "lime", "oak"],
    keepOut, road: layout.road, obstacles: [...obstacles, { x0: 52, x1: 80, z0: -48, z1: -20 }], start: layout.start?.pos,
  }));

  return {
    theme: "temperate",
    groundTint: [0.14, 0.165, 0.09],
    roadTint: [0.25, 0.22, 0.16],
    fogColor: [0.64, 0.70, 0.76],
    fogDensity: 0.0012,
    buildings, walls, trees,
    hills: makeHills(603, 560, 860, 20, 24, 62),
    horizon: {
      seed: 603,
      near: { rIn: 370, rOut: 720, height: 64, ridge: 0.40, freq: 0.0038 },
      far: { rIn: 630, rOut: 1120, height: 150, ridge: 0.74, freq: 0.0030 },
      palette: {
        forest: [0.036, 0.070, 0.032],
        grass: [0.095, 0.122, 0.060],
        rock: [0.155, 0.156, 0.146],
        farBase: [0.046, 0.068, 0.064],
        farPeak: [0.126, 0.138, 0.148],
      },
    },
  };
}

// Romanesque: Benedictine abbey monastery complex (cloister to the south, chapter house, refectory,
// dormitory, gatehouse, green countryside & oak trees).
function romanesque(layout) {
  const rand = mulberry32(301);
  const keepOut = KEEP_OUT.romanesque;
  const buildings = [];
  const walls = [];

  // Classic Benedictine cloister courtyard to the south of the abbey church (z = 22..52)
  // East range (chapter house & monks' dormitory)
  addBuilding(buildings, { x: 42, z: 36, w: 10, d: 28, h: 8.5, roofH: 3.6, style: "abbey" });
  // South range (refectory)
  addBuilding(buildings, { x: 22, z: 48, w: 30, d: 9.5, h: 7.8, roofH: 3.4, style: "abbey" });
  // West range (cellarer's building & lay brothers' quarters)
  addBuilding(buildings, { x: 4, z: 36, w: 9, d: 26, h: 7.5, roofH: 3.2, style: "abbey" });
  // Open Romanesque cloister arcade walks framing the inner garth (x 11..34.5, z 24.5..40.75); the
  // west, south and east walks run along the ranges, the north walk is open toward the church.
  const garth = { x0: 11, x1: 34.5, z0: 24.5, z1: 40.75 };
  const court = { x0: 8.5, x1: 37, z0: 22, z1: 43.25 }; // the walks' outer edge
  addWall(walls, 8.5, 37, 22, 24.5, 4.6, "cloister");
  addWall(walls, 8.5, 37, 40.75, 43.25, 4.6, "cloister");
  addWall(walls, 8.5, 11, 22, 43.25, 4.6, "cloister");
  addWall(walls, 34.5, 37, 22, 43.25, 4.6, "cloister");

  // Guest house, abbey barn, infirmary & west gatehouse towers
  addBuilding(buildings, { x: -24, z: -26, w: 16, d: 8.5, h: 6.8, roofH: 3.2, style: "abbey" });
  addBuilding(buildings, { x: 16, z: -32, w: 18, d: 9.0, h: 6.5, roofH: 3.4, style: "abbey", kind: "barn" });
  addBuilding(buildings, { x: 58, z: 34, w: 14, d: 8.5, h: 6.5, roofH: 3.0, style: "abbey" });
  addBuilding(buildings, { x: -57, z: -11, w: 7, d: 7, h: 7.2, roofH: 3.0, style: "abbey", kind: "gate" });
  addBuilding(buildings, { x: -57, z: 11, w: 7, d: 7, h: 7.2, roofH: 3.0, style: "abbey", kind: "gate" });

  // Abbey precinct boundary wall; the west wall stops at the gatehouse towers (z +-7.5..14.5)
  addWall(walls, -58, 97, -46, -45, 2.8, "stone");
  addWall(walls, -58, 97, 62, 63, 2.8, "stone");
  addWall(walls, 96, 97, -46, 63, 2.8, "stone");
  addWall(walls, -58, -57, -46, -14.5, 2.8, "stone");
  addWall(walls, -58, -57, 14.5, 63, 2.8, "stone");
  // The washing basin in the garth's grass (H#F28)
  const pieces = [{ kind: "basin", x: 22.75, z: 32.6, r: 1.5, h: 0.92, x0: 20.95, x1: 24.55, z0: 30.8, z1: 34.4 }];
  for (const w of walls) {
    if (w.style === "cloister") Object.assign(w, cloisterParts(w, garth, court, buildings));
  }

  const obstacles = [...buildings, ...walls, ...pieces];
  const trees = [
    ...scatterTrees({
      seed: 302, count: 95, rMin: 24, rMax: 190, kinds: ["oak", "lime"],
      keepOut, road: layout.road, obstacles, start: layout.start?.pos,
    }),
  ];

  return {
    theme: "temperate",
    groundTint: [0.14, 0.17, 0.09],
    roadTint: [0.24, 0.21, 0.15],
    fogColor: [0.64, 0.70, 0.76],
    fogDensity: 0.0012,
    buildings, walls, pieces, trees,
    hills: makeHills(303, 560, 860, 20, 26, 65),
    horizon: {
      seed: 303,
      near: { rIn: 370, rOut: 720, height: 68, ridge: 0.42, freq: 0.0038 },
      far: { rIn: 630, rOut: 1120, height: 158, ridge: 0.78, freq: 0.0030 },
      palette: {
        forest: [0.035, 0.070, 0.032],
        grass: [0.092, 0.122, 0.058],
        rock: [0.155, 0.158, 0.148],
        farBase: [0.045, 0.068, 0.062],
        farPeak: [0.125, 0.138, 0.148],
      },
    },
  };
}

// The canons' close of the Gothic town, [x0, x1, z0, z1]: the houses of the cathedral's clergy round a paved
// court with a stable range, behind a wall with a gate toward the cathedral. After the canons' houses at
// 2 to 6, rue du Cloitre-Notre-Dame at Chartres (H#F66 to F68); the sizes, the stone walls and the place of
// each range are ours, and Chartres walled its close only in 1327 (F68).
const CLOSE = [15.4, 46, 28.2, 64];
function canonsClose() {
  const [x0, x1, , z1] = CLOSE, zw = 29.6, t = 0.7, gx = (x0 + x1) / 2;
  const buildings = [], walls = [];
  // the great house with its hall, at the far end of the court; a second house east; the stables west
  addBuilding(buildings, { x: gx, z: z1 - 4.8, w: 23, d: 9.6, h: 8.4, roofH: 5.6, style: "canon", kind: "hall", front: 2 });
  addBuilding(buildings, { x: x1 - 4.4, z: 42.5, w: 17, d: 8.8, h: 7.6, roofH: 5, style: "canon", kind: "house", rot: Math.PI / 2, front: 3 });
  addBuilding(buildings, { x: x0 + 3.7, z: 42, w: 16, d: 7.4, h: 5.2, roofH: 4.2, style: "canon", kind: "stable", rot: Math.PI / 2, front: 1 });
  const [hall, house, stable] = buildings, h = 3.2, half = 3.1;
  addWall(walls, x0, gx - half, zw, zw + t, h, "stone");
  addWall(walls, gx + half, x1, zw, zw + t, h, "stone");
  for (const [a, b, r] of [[x0, x0 + t, stable], [x1 - t, x1, house]]) {
    addWall(walls, a, b, zw + t, r.z0, h, "stone");
    addWall(walls, a, b, r.z1, hall.z0 + t, h, "stone");
  }
  addWall(walls, x0 + t, hall.x0, hall.z0, hall.z0 + t, h, "stone");
  addWall(walls, hall.x1, x1 - t, hall.z0, hall.z0 + t, h, "stone");
  const gate = { x0: gx - half, x1: gx + half, z0: zw - 1.4, z1: zw + 2.6, turned: true, open: 1.7, spring: 2.1, h: 6.4, roofH: 3.4, style: "stone" };
  // paved from wall to wall (the houses stand on it), and through the gate's passage
  const court = { x0: x0 + t, x1: x1 - t, z0: zw + t, z1: hall.z0, paving: "rome" }, passage = { x0: gx - gate.open, x1: gx + gate.open, z0: gate.z0, z1: zw + t, paving: "rome" };
  const wx = gx + 4, wz = 47;
  const pieces = [{ kind: "well", x: wx, z: wz, r: 0.9, h: 0.86, x0: wx - 0.95, x1: wx + 0.95, z0: wz - 0.95, z1: wz + 0.95 }];
  return { buildings, walls, gate, paved: [court, passage], pieces };
}

// Gothic: dense medieval cathedral town (Chartres / Reims) with an open parvis in front of the
// sculpted west front, surrounded by steep-roofed half-timbered houses.
function gothic(layout) {
  const rand = mulberry32(401);
  const keepOut = KEEP_OUT.gothic;
  const buildings = [];
  const walls = [];

  // A cellar door before the west half of a street front (H#F36)
  const pieces = [];
  const cellar = (b) => {
    const s = b.z > 0 ? -1 : 1, x = b.x0 + (b.x1 - b.x0) * 0.2, z = s < 0 ? b.z0 : b.z1;
    pieces.push({ kind: "cellar", x, s, h: 0.75, x0: x - 0.8, x1: x + 0.8, z0: Math.min(z, z + s * 1.3), z1: Math.max(z, z + s * 1.3) });
  };

  // Dense half-timbered medieval houses lining both sides of the approach street & parvis
  // Alternating gable-facing (rot=pi/2) and eaves-facing (rot=0) roofs for authentic medieval roofline
  for (const side of [-1, 1]) {
    // Street houses west of the parvis (x = -76 .. -30)
    let idx = 0;
    for (let x = -74; x <= -32; x += 9.5, idx++) {
      const gableFront = idx % 2 === 0;
      const w = gableFront ? 9.2 + rand() * 2.5 : 7.4 + rand() * 1.8;
      const d = gableFront ? 7.0 + rand() * 1.6 : 9.0 + rand() * 2.4;
      const z = side * (12.5 + (gableFront ? w : d) / 2 + rand() * 1.8);
      addBuilding(buildings, {
        x, z, w, d, h: 7.4 + rand() * 3.8, roofH: 4.4 + rand() * 1.6,
        style: "timber", rot: gableFront ? Math.PI / 2 : 0, tint: rand(), shop: idx % 4 !== 3,
      });
      if (idx % 4 === 3) cellar(buildings[buildings.length - 1]);
    }
    // Town blocks flanking the north and south sides of the cathedral
    for (let x = -22; x <= 119; x += 10.5, idx++) {
      const gableFront = idx % 2 === 1;
      const w = gableFront ? 10.0 + rand() * 2.5 : 8.2 + rand() * 2.0;
      const d = gableFront ? 7.8 + rand() * 1.8 : 9.8 + rand() * 2.8;
      const z = side * (29.5 + (gableFront ? w : d) / 2 + rand() * 2.2);
      addBuilding(buildings, {
        x, z, w, d, h: 7.8 + rand() * 4.2, roofH: 4.5 + rand() * 1.8,
        style: "timber", rot: gableFront ? Math.PI / 2 : 0, tint: rand(), shop: idx % 3 !== 1,
      });
      if (idx % 6 === 1) cellar(buildings[buildings.length - 1]);
    }
    // Second outer ring of medieval town houses behind the first row
    for (let x = -56; x <= 118; x += 14, idx++) {
      const w = 9.5 + rand() * 3.0;
      const d = 10.5 + rand() * 3.5;
      const z = side * (48 + d / 2 + rand() * 5.0);
      addBuilding(buildings, { x, z, w, d, h: 7.0 + rand() * 4.0, roofH: 4.2 + rand() * 1.5, style: "timber", tint: rand() });
    }
  }
  // Houses east of the cathedral apse
  for (let z = -34; z <= 34; z += 11) {
    if (Math.abs(z) < 7) continue;
    addBuilding(buildings, { x: 132 + rand() * 4, z, w: 9.5, d: 8.5, h: 7.5 + rand() * 3.5, roofH: 4.4, style: "timber", front: 3 });
  }

  // The canons' close south of the cathedral takes the place of the houses that stood there
  const close = canonsClose();
  for (let i = buildings.length - 1; i >= 0; i--) if (overlapsBox(buildings[i].x0 - 1, buildings[i].x1 + 1, buildings[i].z0 - 1, buildings[i].z1 + 1, ...CLOSE)) buildings.splice(i, 1);

  // A few of the largest houses are built of stone throughout, with chimneys on the side walls, as at
  // Vitteaux (H#F42). How common chimneys were in the 13th century is not settled.
  const bySize = buildings.map((b, i) => [b.w * b.d, i]).sort((a, b) => b[0] - a[0] || a[1] - b[1]);
  for (const [, i] of bySize.slice(0, 6)) buildings[i].stone = true;
  buildings.push(...close.buildings);
  walls.push(...close.walls);
  for (let i = pieces.length - 1; i >= 0; i--) if (overlapsBox(pieces[i].x0, pieces[i].x1, pieces[i].z0, pieces[i].z1, ...CLOSE)) pieces.splice(i, 1);
  pieces.push(...close.pieces);

  // Town wall with round towers (H#F37) and a gate where the road comes in
  const towers = [], gates = [];
  addEnclosure({ walls, towers, gates }, {
    x0: -90, x1: 147, z0: -66.5, z1: 66.5, t: 1.5, h: 6, style: "stone", at: { n: [-40, 10, 60, 105], s: [-40, 10, 60, 105], e: [0] },
    tower: { r: 4, sides: 14, h: 10, roofH: 5, out: 1 },
    gate: { half: 6.5, deep: 6, open: 2.8, spring: 2.8, h: 10, roofH: 4 },
  });
  gates.push(close.gate);

  const obstacles = [...buildings, ...walls, ...towers.map(towerBox), ...gates, ...pieces, ...close.paved];
  const trees = scatterTrees({
    seed: 402, count: 65, rMin: 36, rMax: 210, kinds: ["oak", "lime"],
    keepOut, road: layout.road, obstacles, start: layout.start?.pos,
  });

  return {
    theme: "temperate",
    groundTint: [0.15, 0.16, 0.11],
    roadTint: [0.22, 0.21, 0.19],
    fogColor: [0.65, 0.70, 0.76],
    fogDensity: 0.0012,
    buildings, walls, towers, gates, pieces, paved: close.paved, trees,
    hills: makeHills(403, 580, 880, 18, 20, 52),
    horizon: {
      seed: 403,
      near: { rIn: 390, rOut: 740, height: 52, ridge: 0.32, freq: 0.0036 },
      far: { rIn: 660, rOut: 1140, height: 112, ridge: 0.64, freq: 0.0028 },
      palette: {
        forest: [0.038, 0.070, 0.036],
        grass: [0.092, 0.115, 0.062],
        rock: [0.145, 0.148, 0.142],
        farBase: [0.048, 0.066, 0.068],
        farPeak: [0.125, 0.136, 0.148],
      },
    },
  };
}

// The canons' house of the Renaissance church, [x0, x1, z0, z1]: a square garth with a walk of arches on
// columns and an open loggia over it, three plain ranges of rooms round it, and on the church's side a wall
// with the way in. After San Lorenzo in Florence, about 1457 to 1461 (H#F69 to F71);
// the plan, the sizes, the low wall and the rooms are ours.
const CANONS = [4, 44.4, 24, 58];
function canonsCloister() {
  const [x0, x1, z0, z1] = CANONS, C = TUNING.surroundings.canonsCloister, d = 7, t = 0.6;
  const court = { x0: x0 + d, x1: x1 - d, z0: z0 + t, z1: z1 - d };
  const garth = { x0: court.x0 + C.walk, x1: court.x1 - C.walk, z0: court.z0 + C.walk, z1: court.z1 - C.walk };
  const buildings = [], walls = [];
  const range = (x, z, w, dd, more) => addBuilding(buildings, { x, z, w, d: dd, h: C.rangeH, roofH: 1.9, style: "canonica", ...more });
  range((x0 + x1) / 2, z1 - d / 2, x1 - x0, d, { front: 2 });
  range(x0 + d / 2, (z0 + z1 - d) / 2, z1 - d - z0, d, { rot: Math.PI / 2, front: 1 });
  range(x1 - d / 2, (z0 + z1 - d) / 2, z1 - d - z0, d, { rot: Math.PI / 2, front: 3 });
  // the wall toward the church, either side of its doorway (drawn over the opening by the north walk)
  const mid = (court.x0 + court.x1) / 2, half = C.door.w / 2;
  addWall(walls, court.x0, mid - half, z0, court.z0, C.rangeH, "canons");
  addWall(walls, mid + half, court.x1, z0, court.z0, C.rangeH, "canons");
  for (const [a, b, c, e] of [[court.x0, court.x1, court.z0, garth.z0], [court.x0, court.x1, garth.z1, court.z1], [court.x0, garth.x0, court.z0, court.z1], [garth.x1, court.x1, court.z0, court.z1]]) addWall(walls, a, b, c, e, C.eaves, "cloister");
  walls.slice(-4).forEach((w, i) => Object.assign(w, loggiaParts(w, garth, court, i)));
  walls.at(-4).doorway = { x: mid, z0, z1: court.z0, ...C.door, h: C.door.h, top: C.rangeH };
  const wx = mid, wz = (garth.z0 + garth.z1) / 2;
  const pieces = [{ kind: "well", x: wx, z: wz, r: 0.9, h: 0.86, x0: wx - 0.95, x1: wx + 0.95, z0: wz - 0.95, z1: wz + 0.95 }];
  return { buildings, walls, pieces };
}

// One walk of the canons' cloister (side 0 north, 1 south, 2 west, 3 east): a low wall with an opening into
// the garth in its middle bay, round arches on columns, the floor of the upper walk, a parapet with
// columns under a level beam, and a lean-to roof. The arcades of the walks along x own the corner columns.
function loggiaParts(w, garth, court, side) {
  const C = TUNING.surroundings.canonsCloister, t = C.wall, alongX = side < 2, first = side % 2 === 0;
  const fixed = alongX ? (first ? garth.z0 - t / 2 : garth.z1 + t / 2) : first ? garth.x0 - t / 2 : garth.x1 + t / 2;
  const [a0, a1] = alongX ? [garth.x0 - t / 2, garth.x1 + t / 2] : [garth.z0 - t / 2, garth.z1 + t / 2];
  const n = Math.round((a1 - a0) / C.span) | 1, step = (a1 - a0) / n; // an odd number of bays
  const supports = Array.from({ length: n + 1 }, (_, i) => {
    const u = a0 + i * step;
    return { x: alongX ? u : fixed, z: alongX ? fixed : u, r: C.columnRadius, base: C.parapet, h: C.spring, alongX };
  });
  // the low wall's two stretches, clear of the opening
  const lo = (n >> 1), end = alongX ? t / 2 : -t / 2;
  const low = [[a0 - end, a0 + lo * step + C.columnRadius + 0.08], [a0 + (lo + 1) * step - C.columnRadius - 0.08, a1 + end]]
    .map(([u0, u1]) => (alongX ? { x0: u0, x1: u1, z0: fixed - t / 2, z1: fixed + t / 2, h: C.parapet } : { x0: fixed - t / 2, x1: fixed + t / 2, z0: u0, z1: u1, h: C.parapet }));
  const e = 0.35, G = { x0: garth.x0 + e, x1: garth.x1 - e, z0: garth.z0 + e, z1: garth.z1 - e };
  return {
    storeys: 2, low, columns: alongX ? supports : supports.slice(1, -1),
    arcades: [{ alongX, fixed, spring: C.spring, top: C.floor, t: C.arch, supports, half: C.columnRadius + 0.03, end: C.arch / 2 }],
    roof: { low: walkEdge(G, alongX, first), high: walkEdge(court, alongX, first), y0: C.eaves, y1: C.rangeH - 0.35 },
    floor: { x0: w.x0, x1: w.x1, z0: w.z0, z1: w.z1 },
  };
}

// The edge of the rectangle q where one walk's roof lies, from left to right as seen from the garth.
function walkEdge(q, alongX, first) {
  if (alongX) return first ? [[q.x0, q.z0], [q.x1, q.z0]] : [[q.x1, q.z1], [q.x0, q.z1]];
  return first ? [[q.x0, q.z1], [q.x0, q.z0]] : [[q.x1, q.z0], [q.x1, q.z1]];
}

// Renaissance: a Florentine piazza before the church, closed by palaces of brown stone with shops and
// an open corner loggia, paved in stone with brick along its sides, and Tuscan hills beyond.
function renaissance(layout) {
  const rand = mulberry32(501);
  const keepOut = KEEP_OUT.renaissance;
  const buildings = [];
  const walls = [];

  // Palaces framing the west piazza (north & south sides); one front in sgraffito (H#F45 to F50)
  for (const side of [-1, 1]) {
    addBuilding(buildings, {
      x: -36, z: side * 26.5, w: 22, d: 11, h: 13.2, roofH: 2.4,
      style: "palazzo", kind: "grand", look: 0, corner: side < 0 ? "last" : null, tint: 0.15,
    });
    addBuilding(buildings, {
      x: -11, z: side * 27.5, w: 20, d: 10.5, h: 11.8, roofH: 2.3,
      style: "palazzo", kind: "grand", look: side < 0 ? 2 : 1, tint: 0.55,
    });
    addBuilding(buildings, {
      x: 24, z: side * 34.5, w: 22, d: 11, h: 10.6, roofH: 2.3,
      style: "palazzo", look: side < 0 ? 0 : 2, tint: 0.38,
    });
    // Outer Florentine town blocks
    for (let i = 0; i < 4; i++) {
      const x = -56 + i * 32 + (rand() - 0.5) * 6;
      const z = side * (50 + rand() * 18);
      addBuilding(buildings, {
        x, z, w: 12 + rand() * 6, d: 9 + rand() * 4, h: 9.0 + rand() * 3.5, roofH: 2.1,
        style: "palazzo", look: i % 2, tint: rand(),
      });
    }
  }
  // The canons' cloister beside the church's south side takes the place of the houses that stood there
  const canons = canonsCloister();
  clearHouses(buildings, CANONS);
  buildings.push(...canons.buildings);
  walls.push(...canons.walls);
  // Low stone garden walls flanking the eastern apse
  addWall(walls, 52, 66, -24, -23.2, 2.2, "stone");
  addWall(walls, 52, 66, 23.2, 24, 2.2, "stone");

  // The paved piazza meeting the west parvis cleanly at x = -5.0
  const piazza = { x0: -54, x1: -5.0, z0: -21.5, z1: 21.5, paving: "florence" };

  const obstacles = [...buildings, ...walls, ...canons.pieces];
  const trees = [];
  trees.push(...scatterTrees({
    seed: 502, count: 75, rMin: 34, rMax: 185, kinds: ["cypress", "pine", "olive"],
    keepOut, road: layout.road, obstacles, start: layout.start?.pos,
  }));

  return {
    theme: "mediterranean",
    groundTint: [0.22, 0.20, 0.14],
    roadTint: [0.34, 0.31, 0.25],
    fogColor: [0.70, 0.74, 0.78],
    fogDensity: 0.0010,
    buildings, walls, pieces: canons.pieces, piazza, trees,
    hills: makeHills(503, 540, 840, 20, 28, 68),
    horizon: {
      seed: 503,
      near: { rIn: 360, rOut: 720, height: 68, ridge: 0.42, freq: 0.0038 },
      far: { rIn: 640, rOut: 1120, height: 155, ridge: 0.72, freq: 0.0030 },
      palette: {
        forest: [0.044, 0.076, 0.038],
        grass: [0.135, 0.134, 0.078],
        rock: [0.20, 0.185, 0.155],
        farBase: [0.056, 0.074, 0.076],
        farPeak: [0.138, 0.144, 0.152],
      },
    },
  };
}

// The house of the religious order that serves the Baroque church, [x0, x1, z0, z1]: one large plain block
// of brick south of the church round a paved court with arches on its south side, after the Jesuits' Casa
// Professa beside Il Gesù, 1599 to 1623 (H#F76 to F78). The way in from the west, the
// sizes and what the ranges hold are ours.
const ORDER = [3, 57, 25, 60];
function orderHouse() {
  const [x0, x1, z0, z1] = ORDER, d = 9, e = 10.8, h = 13.4, half = 2.7, join = d / 2 - 0.6, list = [], zm = (z0 + z1) / 2;
  // e: the depth of the side ranges, three whole bays of the long ones, so that no opening meets a corner;
  // ends: how far their roofs run on into those of the long ranges
  const block = (X0, X1, Z0, Z1, more) => {
    const rot = more.front % 2 ? Math.PI / 2 : 0, w = X1 - X0, dd = Z1 - Z0;
    addBuilding(list, { x: (X0 + X1) / 2, z: (Z0 + Z1) / 2, w: rot ? dd : w, d: rot ? w : dd, h, roofH: X1 - X0 > 20 ? 2.2 : 1.9, style: "order_house", rot, ...more });
  };
  block(x0, x1, z0, z0 + d, { front: 2, quoins: [0, 1] });
  block(x0, x1, z1 - d, z1, { front: 0, quoins: [2, 3], kind: "arches" });
  block(x1 - e, x1, z0 + d, z1 - d, { front: 1, quoins: [], ends: [join, join] });
  block(x0, x0 + e, z0 + d, zm - half, { front: 3, quoins: [], ends: [join, 0] });
  block(x0, x0 + e, zm + half, z1 - d, { front: 3, quoins: [], ends: [0, join] });
  // the bay with the way in, as high as the rest
  const gate = { x0, x1: x0 + e, z0: zm - half, z1: zm + half, open: 1.6, spring: 2.6, h, roofH: 1.9, lift: 0.25, rows: [5.9, 9], ridge: "z", string: 5, roof: "tile", trim: 0xd8cfbd, style: "order" };
  const court = { x0: x0 + e, x1: x1 - e, z0: z0 + d, z1: z1 - d, paving: "rome" }, passage = { x0, x1: x0 + e, z0: zm - gate.open, z1: zm + gate.open, paving: "rome" };
  const wx = (court.x0 + court.x1) / 2, wz = zm;
  const pieces = [{ kind: "well", x: wx, z: wz, r: 0.9, h: 0.86, x0: wx - 0.95, x1: wx + 0.95, z0: wz - 0.95, z1: wz + 0.95 }];
  return { buildings: list, gate, paved: [court, passage], pieces };
}

// Baroque: a Roman piazza before the church, paved in small setts and closed by tall stuccoed palazzi,
// with a fountain on one side and an obelisk on the other, a few market stalls, and the Campagna's
// low hills with umbrella pines and cypresses beyond.
function baroque(layout) {
  const rand = mulberry32(601);
  const keepOut = KEEP_OUT.baroque;
  const buildings = [];
  const walls = [];
  const props = [];

  for (const side of [-1, 1]) {
    // Palazzi framing the piazza: a long one at its west end, two along each side
    addBuilding(buildings, {
      x: -40, z: side * 27, w: 24, d: 12, h: 16.5, roofH: 2.6,
      style: "palazzo_roman", tint: side > 0 ? 0.1 : 0.6,
    });
    addBuilding(buildings, {
      x: -14, z: side * 28, w: 20, d: 11, h: 15.0, roofH: 2.4,
      style: "palazzo_roman", tint: side > 0 ? 0.35 : 0.85,
    });
    // Along the church's flanks, set back behind a street
    addBuilding(buildings, {
      x: 16, z: side * 33, w: 26, d: 11, h: 14.0, roofH: 2.4,
      style: "palazzo_roman", tint: rand(),
    });
    addBuilding(buildings, {
      x: 46, z: side * 33, w: 22, d: 11, h: 13.0, roofH: 2.3,
      style: "palazzo_roman", tint: rand(),
    });
    // Outer town blocks
    for (let i = 0; i < 4; i++) {
      const x = -60 + i * 34 + (rand() - 0.5) * 6;
      const z = side * (52 + rand() * 16);
      addBuilding(buildings, {
        x, z, w: 13 + rand() * 7, d: 10 + rand() * 4, h: 11 + rand() * 4, roofH: 2.2,
        style: "palazzo_roman", tint: rand(),
      });
    }
  }
  // The order's house takes the place of the palazzi south of the church
  const order = orderHouse();
  clearHouses(buildings, ORDER);
  buildings.push(...order.buildings);
  // Garden walls behind the apse
  addWall(walls, 60, 72, -24, -23.2, 2.6, "stone");
  addWall(walls, 60, 72, 23.2, 24, 2.6, "stone");

  // A fountain on the north side of the piazza and an obelisk on the south side (three.js z > 0 is south)
  props.push({ kind: "fountain", x: -26, z: -12.5, r: 2.8, h: 3.1, x0: -28.8, x1: -23.2, z0: -15.3, z1: -9.7 });
  props.push({ kind: "obelisk", x: -26, z: 12.5, r: 1.6, h: 19.0, x0: -27.6, x1: -24.4, z0: 10.9, z1: 14.1 });

  const piazza = { x0: -52, x1: -6.0, z0: -21.5, z1: 21.5, paving: "rome" };

  // Market stalls, as at Piazza Navona (H#F54)
  const pieces = [...order.pieces];
  [[-43.5, -16.8], [-39.6, -17.2], [-35.7, -16.6], [-40.5, 17], [-36.4, 16.7], [-17.5, -16.4], [-16.5, 16.9]].forEach(([x, z], i) => {
    const goods = [[0xc8743a, 0xd9b04a, 0x7d8f45, 0xb8452f], [0x8a5a3a, 0xc9b48a, 0xa9823f], [0x6f8a4a, 0x9aa85a, 0xd0c06a, 0x8d3b45], [0xcfc6b0, 0x9c6b45, 0xb59a6a]][i % 4];
    pieces.push({ kind: "stall", x, z, w: 2.6, d: 1.5, s: z > 0 ? -1 : 1, h: 2.1, cloth: [0xa2503f, 0x6d7f86, 0xb78b42][i % 3], goods, x0: x - 1.3, x1: x + 1.3, z0: z - 0.75, z1: z + 0.75 });
  });

  const obstacles = [...buildings, ...walls, ...props, ...pieces, order.gate, ...order.paved];
  const trees = [];
  trees.push(...scatterTrees({
    seed: 602, count: 80, rMin: 36, rMax: 190, kinds: ["pine", "pine", "cypress", "olive"],
    keepOut, road: layout.road, obstacles, start: layout.start?.pos,
  }));

  return {
    theme: "mediterranean",
    groundTint: [0.21, 0.19, 0.13],
    roadTint: [0.36, 0.33, 0.27],
    fogColor: [0.72, 0.74, 0.77],
    fogDensity: 0.0010,
    buildings, walls, gates: [order.gate], paved: order.paved, pieces, props, piazza, trees,
    hills: makeHills(603, 560, 860, 18, 22, 58),
    horizon: {
      seed: 603,
      near: { rIn: 380, rOut: 740, height: 58, ridge: 0.38, freq: 0.0036 },
      far: { rIn: 660, rOut: 1140, height: 140, ridge: 0.66, freq: 0.0029 },
      palette: {
        forest: [0.046, 0.074, 0.036],
        grass: [0.142, 0.136, 0.078],
        rock: [0.21, 0.19, 0.16],
        farBase: [0.058, 0.074, 0.078],
        farPeak: [0.140, 0.146, 0.156],
      },
    },
  };
}

// Neoclassical: the church closes the east side of a planned square with one repeated facade on its other
// sides (neoclassical.md F41, F44, F45), rows of clipped limes and paving; streets with the same houses
// run past the church. The square's size and the limes are guesses.
function neoclassical(layout) {
  const keepOut = KEEP_OUT.neoclassical;
  const buildings = [];
  const block = (x, z, w, d = 13, h = 15.5) => addBuilding(buildings, { x, z, w, d, h, roofH: 3.4, style: "uniform_square" });
  for (const side of [-1, 1]) {
    block(-42, side * 30.5, 46.2);                       // the square's long sides
    addBuilding(buildings, { x: -73, z: side * 21, w: 32, d: 13, h: 15.5, roofH: 3.4, style: "uniform_square", rot: Math.PI / 2, front: 1 }); // its west side
    block(8, side * 34.5, 33);                           // along the church's flanks
    block(46, side * 34.5, 33);
    block(-42, side * 58, 46.2, 12, 14);                 // the next streets
    block(8, side * 62, 33, 12, 14);
    block(-96, side * 21, 20, 13, 13.5);
  }
  const piazza = { x0: -66, x1: -11.4, z0: -24, z1: 24, paving: "rome" };
  // the streets along the church's flanks; a strip of grass is left at the foot of its walls
  const paved = [-1, 1].map((s) => ({ x0: -11.4, x1: 62.5, z0: s < 0 ? -28 : 18.6, z1: s < 0 ? -18.6 : 28, paving: "rome" }));
  const trees = [];
  for (const side of [-1, 1]) {
    for (let i = 0; i < 6; i++) trees.push({ x: -58 + i * 7, z: side * 15.5, kind: "lime", scale: 0.72, rot: i * 1.3 + side });
  }
  trees.push(...scatterTrees({
    seed: 1002, count: 85, rMin: 60, rMax: 200, kinds: ["lime", "oak", "lime"],
    keepOut, road: layout.road, obstacles: [...buildings, ...paved], start: layout.start?.pos,
  }));
  return {
    theme: "temperate",
    groundTint: [0.17, 0.18, 0.11],
    roadTint: [0.36, 0.34, 0.29],
    fogColor: [0.72, 0.75, 0.79],
    fogDensity: 0.0010,
    buildings, walls: [], pieces: [], props: [], piazza, paved, trees,
    hills: makeHills(1003, 580, 880, 18, 18, 48),
    horizon: {
      seed: 1003,
      near: { rIn: 380, rOut: 740, height: 46, ridge: 0.3, freq: 0.0034 },
      far: { rIn: 660, rOut: 1140, height: 105, ridge: 0.5, freq: 0.0027 },
      palette: {
        forest: [0.040, 0.072, 0.032],
        grass: [0.120, 0.150, 0.066],
        rock: [0.20, 0.19, 0.17],
        farBase: [0.056, 0.074, 0.078],
        farPeak: [0.138, 0.146, 0.156],
      },
    },
  };
}

// Rus' and Muscovy: a monastery inside a whitewashed brick wall with a west gate (stone refectory,
// cells and the abbot's house within), log houses of the settlement outside, birch and spruce on a
// low rolling plain.
function russianOrthodox(layout) {
  const rand = mulberry32(801);
  const keepOut = KEEP_OUT.russian_orthodox;
  const buildings = [];
  const walls = [];

  // A log house of either floor height with its covered stair at the end wall (H#F64)
  const pieces = [];
  let logs = 0;
  const logHouse = (o) => {
    const raise = 0.84 + (logs++ % 2) * 0.28;
    addBuilding(buildings, { ...o, h: o.h + raise, style: "log", raise });
    const b = buildings[buildings.length - 1], front = b.z > 0 ? -1 : 1, sx = b.z > 0 ? 1 : -1; // the way the front and the stair's end wall face
    const bay = (b.z1 - b.z0) / Math.max(1, Math.round((b.z1 - b.z0) / 2.6)), zc = (front > 0 ? b.z1 : b.z0) - (front * bay) / 2;
    const x = sx > 0 ? b.x1 : b.x0, a = zc - front * 0.65, e = zc + front * (0.65 + raise * 1.3);
    pieces.push({ kind: "stair", sx, dz: front, h: raise, x0: Math.min(x, x + sx * 1.25), x1: Math.max(x, x + sx * 1.25), z0: Math.min(a, e), z1: Math.max(a, e) });
  };
  // Inside the wall: refectory to the south, two ranges of cells against the wall (H#F59), the abbot's
  // house and a guest house by the gate
  addBuilding(buildings, { x: 22, z: 29, w: 24, d: 9, h: 6.6, roofH: 3.0, style: "rus_stone", tint: 0.2 });
  addBuilding(buildings, { x: 12, z: -36.2, w: 40, d: 7.4, h: 6.2, roofH: 2.8, style: "rus_stone", kind: "cells" });
  addBuilding(buildings, { x: 50.7, z: 2, w: 36, d: 7.4, h: 6.2, roofH: 2.8, style: "rus_stone", kind: "cells", rot: Math.PI / 2, front: 3 });
  addBuilding(buildings, { x: -20, z: 26, w: 11, d: 8, h: 5.6, roofH: 2.6, style: "rus_stone", tint: 0.45 });
  logHouse({ x: -20, z: -28, w: 11, d: 8, h: 4.6, roofH: 3.2, tint: 0.6 });
  // The settlement: log houses (izby) along the road west of the gate and in rows to north and south
  for (const side of [-1, 1]) {
    for (let i = 0; i < 3; i++) {
      const x = -60 - i * 13 + (rand() - 0.5) * 3;
      logHouse({ x, z: side * (12 + rand() * 3), w: 7 + rand() * 2, d: 6 + rand() * 1.5, h: 3.2 + rand() * 0.6, roofH: 3.0, rot: Math.PI / 2, tint: rand() });
    }
    for (let i = 0; i < 6; i++) {
      const x = -40 + i * 18 + (rand() - 0.5) * 6;
      const z = side * (52 + rand() * 16);
      logHouse({ x, z, w: 7 + rand() * 3, d: 6 + rand() * 2, h: 3.2 + rand() * 0.8, roofH: 3.0, tint: rand() });
    }
  }
  // Whitewashed brick wall with towers under tent roofs (H#F58, F60) and a gatehouse on the road
  const towers = [], gates = [];
  addEnclosure({ walls, towers, gates }, {
    x0: -32.5, x1: 54.5, z0: -40, z1: 40, t: 1.5, h: 5, style: "kremlin", at: { n: [11], s: [11], e: [22] },
    tower: { r: 4, sides: 8, h: 8.6, roofH: 7, roof: "boards_roof", trim: 0xe9e3d6, out: 1.2 },
    gate: { half: 6.2, deep: 5.6, open: 2.7, spring: 2.7, h: 9, roofH: 4.6, roof: "boards_roof", trim: 0xe9e3d6 },
  });

  const obstacles = [...buildings, ...walls, ...towers.map(towerBox), ...gates, ...pieces];
  const trees = scatterTrees({
    seed: 802, count: 95, rMin: 22, rMax: 175, kinds: ["birch", "spruce", "birch", "spruce", "lime"],
    keepOut, road: layout.road, obstacles, start: layout.start?.pos,
  });

  return {
    theme: "northern",
    groundTint: [0.17, 0.20, 0.11],
    roadTint: [0.26, 0.22, 0.16],
    fogColor: [0.70, 0.74, 0.79],
    fogDensity: 0.0012,
    buildings, walls, towers, gates, pieces, trees,
    hills: makeHills(803, 560, 840, 18, 14, 34),
    horizon: {
      seed: 803,
      near: { rIn: 360, rOut: 720, height: 42, ridge: 0.3, freq: 0.0036 },
      far: { rIn: 640, rOut: 1150, height: 90, ridge: 0.45, freq: 0.0028 },
      palette: {
        forest: [0.030, 0.058, 0.032],
        grass: [0.110, 0.130, 0.070],
        rock: [0.150, 0.150, 0.120],
        farBase: [0.050, 0.066, 0.070],
        farPeak: [0.110, 0.122, 0.130],
      },
    },
  };
}

// Modern (about 1965): a rebuilt housing district (H#F32, F37, F38): a paved forecourt with the bell
// tower, the parish hall beside the church, blocks of flats of four and eight storeys and two towers set
// loosely in lawns with trees, small houses at the edge.
function modern(layout) {
  const keepOut = KEEP_OUT.modern;
  const buildings = [], walls = [];
  const block = (x, z, w, d, h, more = {}) => addBuilding(buildings, { x, z, w, d, h, roofH: 0.3, style: "flats", ...more });
  const turned = { rot: Math.PI / 2 };
  block(15, 25, 24, 9, 3.6, { kind: "hall" });
  // four storeys, rows toward the road and across it
  block(-30, -36, 46, 10, 11.4);
  block(-34, 36, 40, 10, 11.4);
  block(62, -14, 44, 10, 11.4, { ...turned, front: 3 });
  block(34, 52, 50, 10, 11.4);
  block(-84, 34, 40, 10, 11.4, { ...turned, front: 1 });
  // slabs of eight storeys and two towers
  block(26, -58, 62, 11, 22.8);
  block(-86, -44, 48, 11, 22.8, { ...turned, front: 1 });
  block(98, 40, 21, 18, 45.6, { kind: "tower" });
  block(-24, 92, 21, 18, 45.6, { kind: "tower" });
  // small houses along the approach
  [[-68, -16, 11], [-84, -14, 10], [-70, 15, 10], [-100, 14, 11], [-104, -15, 10]].forEach(([x, z, w], i) => block(x, z, w, 8, i % 2 ? 3 : 5.7, { kind: "house" }));
  // the priest's house beside the parish hall (H#F79, F80), and the wall that joins them
  block(37, 25.5, 11, 9.4, 5.9, { kind: "priest" });
  addWall(walls, 27, 31.5, 28.9, 29.2, 1.9, "concrete");
  // low walls of the forecourt
  addWall(walls, -44, -20, -19.2, -18.8, 0.55, "concrete");
  addWall(walls, -44, -4, 16.4, 16.8, 0.55, "concrete");

  const trees = [];
  for (let i = 0; i < 5; i++) trees.push({ x: -40 + i * 8, z: 19.5, kind: "lime", scale: 0.72 + 0.05 * (i % 3), rot: i * 1.7 });
  for (let i = 0; i < 3; i++) trees.push({ x: -40 + i * 8, z: -22.5, kind: i % 2 ? "birch" : "lime", scale: 0.8, rot: i * 2.1 });
  const obstacles = [...buildings, ...walls, ...trees.map((t) => ({ x0: t.x - 2, x1: t.x + 2, z0: t.z - 2, z1: t.z + 2 }))];
  trees.push(...scatterTrees({
    seed: 1102, count: 85, rMin: 24, rMax: 180, kinds: ["birch", "lime", "oak", "birch", "pine"],
    keepOut, road: layout.road, obstacles, start: layout.start?.pos,
  }));

  return {
    theme: "northern",
    groundTint: [0.16, 0.20, 0.10],
    roadTint: [0.30, 0.30, 0.29],
    fogColor: [0.72, 0.76, 0.80],
    fogDensity: 0.0011,
    buildings, walls, trees,
    piazza: { x0: -44, x1: -0.2, z0: -18.8, z1: 16.4, paving: "concrete" },
    hills: makeHills(1103, 580, 860, 16, 12, 34),
    horizon: {
      seed: 1103,
      near: { rIn: 380, rOut: 740, height: 44, ridge: 0.3, freq: 0.0034 },
      far: { rIn: 660, rOut: 1150, height: 96, ridge: 0.45, freq: 0.0028 },
      palette: {
        forest: [0.034, 0.062, 0.032],
        grass: [0.116, 0.136, 0.070],
        rock: [0.160, 0.158, 0.140],
        farBase: [0.052, 0.068, 0.074],
        farPeak: [0.120, 0.130, 0.140],
      },
    },
  };
}

// Protestant: a square beside a canal in a Dutch town of about 1670 (protestant.md F43 to F46): the church
// stands free on it, rows of narrow brick houses with gabled fronts close it, a flat bridge carries the way
// in over the canal, and limes line both quays. The canal's holes in the ground are the layout's.
function protestant(layout) {
  const rand = mulberry32(901);
  const keepOut = KEEP_OUT.protestant;
  const buildings = [], walls = [];
  // a row of houses side by side: along x (their fronts at z = `at`) or along z (at x = `at`), from a to b,
  // facing `front` (0 south, 1 east, 2 north, 3 west)
  const row = (a, b, at, front) => {
    let u = a, prev = -1;
    while (b - u > 5) {
      let w = 5.1 + rand() * 2.7; // plots of 18 to 26 Amsterdam feet (F45)
      if (b - u - w < 5) w = Math.min(b - u, 8.4);
      const d = 11 + rand() * 2, h = 8.6 + rand() * 3.2, away = front === 0 || front === 3 ? 1 : -1;
      let gable = Math.floor(rand() * 4);
      if (gable === prev) gable = (gable + 1) % 4;
      prev = gable;
      const c = u + w / 2, back = at + (front === 0 ? -d / 2 : front === 2 ? d / 2 : front === 1 ? -d / 2 : d / 2);
      addBuilding(buildings, {
        x: front % 2 ? back : c, z: front % 2 ? c : back, w: front % 2 ? d : w - 0.02, d: front % 2 ? w - 0.02 : d,
        h, roofH: w * 0.62 + rand() * 0.6, style: "canal", front, gable, tint: rand(), away,
      });
      u += w;
    }
  };
  for (const s of [-1, 1]) {
    row(-29.5, 47, s * 25, s < 0 ? 0 : 2); // the square's north and south sides
    if (s < 0) row(-60, -4.6, -54.5, 1); else row(4.6, 60, -54.5, 1); // the west quay
    if (s < 0) row(-96, -39, -28.6, 3); else row(39, 96, -28.6, 3); // the east quay beyond the square
    row(-20, 60, s * 58, s < 0 ? 0 : 2); // the streets behind
    if (s < 0) row(-112, -66, -54.5, 1); else row(66, 112, -54.5, 1);
  }
  row(-22, 22, 60, 3); // behind the church
  const canal = { x0: -41, x1: -33 }, gap = 3.8;
  const pieces = [];
  for (const s of [-1, 1]) {
    const [z0, z1] = s < 0 ? [-640, -gap] : [gap, 640]; // on past the horizon's first hills, which hide its end
    pieces.push({ kind: "canal", ...canal, z0, z1, s, h: 1.05, x: -37, z: (z0 + z1) / 2 });
  }
  const paved = [
    { x0: canal.x0 - 0.4, x1: -32, z0: -gap, z1: gap, paving: "brick" }, // the bridge
    { x0: -54.5, x1: canal.x0 - 0.4, z0: -112, z1: 112, paving: "brick" },
    { x0: canal.x1 + 0.4, x1: -28.6, z0: -112, z1: -25, paving: "brick" }, { x0: canal.x1 + 0.4, x1: -28.6, z0: 25, z1: 112, paving: "brick" },
  ];
  const piazza = { x0: -32, x1: -1.15, z0: -25, z1: 25, paving: "brick" }; // up to the church's plinth
  const obstacles = [...buildings, ...walls, ...pieces];
  const trees = [];
  for (const s of [-1, 1]) {
    for (let i = 0; i < 9; i++) {
      for (const x of [-43.6, -30.6]) {
        const z = s * (12 + i * 11 + (x > -40 ? 4 : 0));
        trees.push({ x, z, kind: "lime", scale: 0.72 + rand() * 0.16, rot: rand() * 6.28 });
      }
    }
    for (const x of [-20, -9.5]) trees.push({ x, z: s * 19.5, kind: "lime", scale: 0.7 + rand() * 0.12, rot: rand() * 6.28 });
  }
  trees.push(...scatterTrees({
    seed: 902, count: 60, rMin: 85, rMax: 200, kinds: ["lime", "oak", "lime", "birch"],
    keepOut, road: layout.road, obstacles: [...obstacles, ...paved], start: layout.start?.pos,
  }));
  return {
    theme: "northern",
    groundTint: [0.15, 0.175, 0.10],
    roadTint: [0.27, 0.23, 0.19],
    fogColor: [0.70, 0.75, 0.80],
    fogDensity: 0.0014,
    buildings, walls, pieces, piazza, paved, trees,
    hills: makeHills(903, 700, 950, 14, 3, 7),
    horizon: {
      seed: 903,
      near: { rIn: 420, rOut: 760, height: 7, ridge: 0.12, freq: 0.0036 },
      far: { rIn: 700, rOut: 1150, height: 12, ridge: 0.15, freq: 0.0028 },
      palette: {
        forest: [0.036, 0.062, 0.036], grass: [0.110, 0.140, 0.072], rock: [0.130, 0.140, 0.100],
        farBase: [0.056, 0.074, 0.078], farPeak: [0.100, 0.120, 0.128],
      },
    },
  };
}

const BUILDERS = { early_christian: earlyChristian, byzantine, pre_romanesque: preRomanesque, romanesque, gothic, renaissance, baroque, russian_orthodox: russianOrthodox, protestant, neoclassical, modern };

export function surroundingsFor(periodId, layout) {
  const fn = BUILDERS[periodId];
  if (!fn) return null;
  const spec = fn(layout || {});
  // Floor-plan colliders for every building, wall and solid prop (with top = height); a column per
  // portico and cloister column; the cloister's parapet (not the whole walk, which is open);
  // and a trunk square per tree (no top: it blocks at any height).
  const col = (c) => ({ x0: c.x - c.r, x1: c.x + c.r, z0: c.z - c.r, z1: c.z + c.r, top: c.h });
  const trunk = TUNING.surroundings.trunkRadius;
  const solids = solidsOf(spec);
  const colliders = [
    ...solids,
    ...spec.buildings.map((b) => ({ x0: b.x0, x1: b.x1, z0: b.z0, z1: b.z1, top: b.h })),
    ...spec.buildings.flatMap((b) => (b.columns || []).map(col)),
    ...spec.walls.filter((w) => !w.parapet && !w.low).map((w) => ({ x0: w.x0, x1: w.x1, z0: w.z0, z1: w.z1, top: w.h })),
    ...spec.walls.filter((w) => w.parapet).flatMap((w) => [
      { x0: w.parapet.x0, x1: w.parapet.x1, z0: w.parapet.z0, z1: w.parapet.z1, top: w.parapet.h },
      ...w.columns.map(col),
    ]),
    ...spec.walls.filter((w) => w.low).flatMap((w) => [...w.low.map(({ h, ...q }) => ({ ...q, top: h })), ...w.columns.map(col)]),
    ...(spec.props || []).map((p) => ({ x0: p.x0, x1: p.x1, z0: p.z0, z1: p.z1, top: p.h })),
    ...spec.trees.map((t) => {
      const r = (trunk[t.kind] ?? 0.3) * t.scale;
      return { x0: t.x - r, x1: t.x + r, z0: t.z - r, z1: t.z + r };
    }),
  ];
  return { ...spec, solids, colliders };
}
