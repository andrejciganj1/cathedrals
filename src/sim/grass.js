// Grass: where tufts grow and how they are scattered. Pure: no three.js, no DOM.
//
// A period's open ground is covered by a grid of `cell`-metre cells over the middle of its map
// (`half` metres each way from the origin). Cells are blocked where nothing can grow: roads,
// paved piazzas, buildings, walls and cloister walks, props, tree trunks, and wherever a church
// has anything above ground level (the page marks those by casting rays down onto the loaded
// model, so porches, paved atria and the ground under eaves stay bare). A distance field (metres
// to the nearest blocked cell) lets grass thin out toward what blocks it instead of stopping at a
// hard line, as it does where people walk. Beyond the grid nothing is blocked.
//
// Tufts are scattered per square tile of `tile` metres, deterministically from the tile's
// coordinates, so a tile left behind and met again is the same; they come shuffled, so the first
// n of a tile are a fair sample of all of it (a far tile draws only its first few).

export function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function smoothstep(e0, e1, x) {
  const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0)));
  return t * t * (3 - 2 * t);
}

// half: metres from the origin to the grid's edge; cell: metres per cell.
export function createGrid(half, cell) {
  const n = Math.ceil((2 * half) / cell);
  return { half, cell, n, blocked: new Uint8Array(n * n), dist: null };
}

const index = (g, x) => Math.floor((x + g.half) / g.cell);
const centre = (g, i) => (i + 0.5) * g.cell - g.half;

// Calls fn(i, j, x, z) for every cell whose centre lies in the world rectangle (clipped to the grid).
function eachCell(g, x0, x1, z0, z1, fn) {
  const i0 = Math.max(0, Math.ceil((x0 + g.half) / g.cell - 0.5));
  const i1 = Math.min(g.n - 1, Math.floor((x1 + g.half) / g.cell - 0.5));
  const j0 = Math.max(0, Math.ceil((z0 + g.half) / g.cell - 0.5));
  const j1 = Math.min(g.n - 1, Math.floor((z1 + g.half) / g.cell - 0.5));
  for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) fn(i, j, centre(g, i), centre(g, j));
}

// Blocks the cells of a rectangle ({x0, x1, z0, z1}, world), grown by `margin` metres.
export function blockRect(g, r, margin = 0) {
  eachCell(g, r.x0 - margin, r.x1 + margin, r.z0 - margin, r.z1 + margin, (i, j) => { g.blocked[j * g.n + i] = 1; });
  g.dist = null;
}

function distToSegment(px, pz, ax, az, bx, bz) {
  const dx = bx - ax;
  const dz = bz - az;
  const len2 = dx * dx + dz * dz;
  const t = len2 > 0 ? Math.max(0, Math.min(1, ((px - ax) * dx + (pz - az) * dz) / len2)) : 0;
  return Math.hypot(px - (ax + t * dx), pz - (az + t * dz));
}

// Blocks a road ({width, points: [[x, z], ...]}, the layout's polyline) widened by `margin` metres.
export function blockRoad(g, road, margin = 0) {
  if (!road?.points || road.points.length < 2) return;
  const r = (road.width || 4) / 2 + margin;
  for (let k = 0; k < road.points.length - 1; k++) {
    const [ax, az] = road.points[k];
    const [bx, bz] = road.points[k + 1];
    eachCell(g, Math.min(ax, bx) - r, Math.max(ax, bx) + r, Math.min(az, bz) - r, Math.max(az, bz) + r, (i, j, x, z) => {
      if (distToSegment(x, z, ax, az, bx, bz) <= r) g.blocked[j * g.n + i] = 1;
    });
  }
  g.dist = null;
}

// Blocks the cells of a world rectangle for which test(x, z) is true (the page's church rays).
export function blockWhere(g, r, test) {
  eachCell(g, r.x0, r.x1, r.z0, r.z1, (i, j, x, z) => {
    const k = j * g.n + i;
    if (!g.blocked[k] && test(x, z)) g.blocked[k] = 1;
  });
  g.dist = null;
}

// Every blocked area of a period's surroundings (sim/surroundings.js surroundingsFor): buildings,
// walls (a cloister wall is its whole walk: the walk is roofed, only the garth is open), props, towers and
// other solids, the trunks (from the colliders), the paved piazza and the road.
export function blockSurroundings(g, spec, layout, margin = 0) {
  for (const b of spec.buildings) blockRect(g, b, margin);
  for (const w of spec.walls) blockRect(g, w, margin);
  for (const p of spec.props || []) blockRect(g, p, margin);
  for (const q of spec.solids || []) blockRect(g, q, margin); // towers, gates, apses, yard pieces
  for (const c of spec.colliders) if (c.top === undefined) blockRect(g, c); // tree trunks
  if (spec.piazza) blockRect(g, spec.piazza, margin);
  for (const r of spec.paved ?? []) blockRect(g, r, margin);
  blockRoad(g, layout?.road, margin);
}

// Metres from each cell to the nearest blocked cell (0 in one), by a two-pass chamfer transform
// (steps 1 and sqrt 2 cells; within 8% of the true distance). Cached on the grid until it changes.
export function distanceField(g) {
  if (g.dist) return g.dist;
  const { n, cell } = g;
  const d = new Float32Array(n * n);
  const far = 1e9;
  for (let k = 0; k < d.length; k++) d[k] = g.blocked[k] ? 0 : far;
  const a = cell, b = cell * Math.SQRT2;
  for (let j = 0; j < n; j++) {
    for (let i = 0; i < n; i++) {
      const k = j * n + i;
      let v = d[k];
      if (i > 0) v = Math.min(v, d[k - 1] + a);
      if (j > 0) {
        v = Math.min(v, d[k - n] + a);
        if (i > 0) v = Math.min(v, d[k - n - 1] + b);
        if (i < n - 1) v = Math.min(v, d[k - n + 1] + b);
      }
      d[k] = v;
    }
  }
  for (let j = n - 1; j >= 0; j--) {
    for (let i = n - 1; i >= 0; i--) {
      const k = j * n + i;
      let v = d[k];
      if (i < n - 1) v = Math.min(v, d[k + 1] + a);
      if (j < n - 1) {
        v = Math.min(v, d[k + n] + a);
        if (i < n - 1) v = Math.min(v, d[k + n + 1] + b);
        if (i > 0) v = Math.min(v, d[k + n - 1] + b);
      }
      d[k] = v;
    }
  }
  g.dist = d;
  return d;
}

// Metres from (x, z) to the nearest blocked cell; Infinity beyond the grid or with none blocked.
export function clearance(g, x, z) {
  const i = index(g, x);
  const j = index(g, z);
  if (i < 0 || j < 0 || i >= g.n || j >= g.n) return Infinity;
  const v = distanceField(g)[j * g.n + i];
  return v >= 1e9 ? Infinity : v;
}

// Patchiness, 0 to 1, slowly varying over the ground (clearings, denser and taller grass); seed
// shifts the pattern per period.
export function patch(x, z, seed = 0) {
  const sx = x + seed * 37.1;
  const sz = z - seed * 23.7;
  return 0.5
    + 0.32 * Math.sin(sx * 0.19 + sz * 0.11) * Math.sin(sx * 0.07 - sz * 0.23 + 1.7)
    + 0.18 * Math.sin(sx * 0.61 + sz * 0.47 + 0.4);
}

// Chance (0 to 1) that a tuft grows at (x, z). theme: {cover, clearing: [lo, hi], seed};
// clear: [near, full] metres from what blocks it (none within `near`, all from `full` on).
export function density(g, x, z, theme, clear) {
  const c = clearance(g, x, z);
  if (c <= clear[0]) return 0;
  return theme.cover * smoothstep(theme.clearing[0], theme.clearing[1], patch(x, z, theme.seed)) * smoothstep(clear[0], clear[1], c);
}

// Per tuft in tileTufts' data: x, z (root, world), height (metres), width (scale of the tuft's
// spread), rot (radians about y), dry (0 green to 1 straw), shade (brightness factor).
export const TUFT_STRIDE = 7;

// The tufts of tile (tx, tz) (world x from tx * tile to (tx + 1) * tile, likewise z), on a
// jittered grid `spacing` metres apart, each kept with its density's chance; shuffled.
// Returns {count, data: Float32Array(count * TUFT_STRIDE)}.
export function tileTufts(g, tx, tz, { tile, spacing, theme, clear }) {
  const rand = mulberry32(Math.imul(tx, 73856093) ^ Math.imul(tz, 19349663) ^ Math.imul(theme.seed + 1, 83492791));
  const out = [];
  const x0 = tx * tile;
  const z0 = tz * tile;
  const steps = Math.round(tile / spacing);
  for (let a = 0; a < steps; a++) {
    for (let b = 0; b < steps; b++) {
      const x = x0 + (a + rand()) * spacing;
      const z = z0 + (b + rand()) * spacing;
      const keep = rand();
      const r1 = rand(), r2 = rand(), r3 = rand(), r4 = rand();
      if (keep >= density(g, x, z, theme, clear)) continue;
      const p = patch(x, z, theme.seed);
      const dryPatch = smoothstep(0.35, 0.8, patch(x * 1.7 + 40, z * 1.7 - 25, theme.seed));
      out.push([
        x, z,
        theme.height * (0.6 + 0.8 * p) * (0.65 + 0.7 * r1),
        0.8 + 0.6 * r2,
        r3 * Math.PI * 2,
        Math.min(1, theme.dry * (0.4 + 1.2 * dryPatch)),
        0.8 + 0.4 * r4,
      ]);
    }
  }
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  const data = new Float32Array(out.length * TUFT_STRIDE);
  out.forEach((t, i) => data.set(t, i * TUFT_STRIDE));
  return { count: out.length, data };
}

// How many of a tile's tufts to draw at `d` metres from the eye (its centre): all within `near`,
// then falling as (near / d)^2, never below `min` of them.
export function tileShare(d, near, min) {
  return d <= near ? 1 : Math.max(min, (near / d) ** 2);
}

// How grassy each cell is, 0 to 255 (its density over the theme's cover), row by row from the
// grid's -z edge: the ground's turf tint (world/grass.js) reads it as a texture.
export function coverGrid(g, theme, clear) {
  const out = new Uint8Array(g.n * g.n);
  const dist = distanceField(g);
  for (let j = 0; j < g.n; j++) {
    const z = centre(g, j);
    for (let i = 0; i < g.n; i++) {
      const k = j * g.n + i;
      if (dist[k] <= clear[0]) continue;
      const x = centre(g, i);
      const v = smoothstep(theme.clearing[0], theme.clearing[1], patch(x, z, theme.seed)) * smoothstep(clear[0], clear[1], dist[k]);
      out[k] = Math.round(255 * v);
    }
  }
  return out;
}
