// Ray against axis-aligned boxes (slab method). Pure: no three.js, no DOM.
// Returns the nearest target the ray enters within maxDist as {id, dist, min, max} (its box), or null. A ray that starts
// inside a box hits it at distance 0. Boxes may be flat (min equal to max on one axis).
export function pickTarget(origin, dir, targets, maxDist) {
  let best = null;
  for (const t of targets) {
    let near = 0;
    let far = maxDist;
    let hit = true;
    for (let a = 0; a < 3; a++) {
      const o = origin[a];
      const lo = t.min[a];
      const hi = t.max[a];
      if (dir[a] === 0) {
        if (o < lo || o > hi) { hit = false; break; }
        continue;
      }
      let t0 = (lo - o) / dir[a];
      let t1 = (hi - o) / dir[a];
      if (t0 > t1) [t0, t1] = [t1, t0];
      if (t0 > near) near = t0;
      if (t1 < far) far = t1;
      if (near > far) { hit = false; break; }
    }
    if (hit && (!best || near < best.dist)) best = { id: t.id, dist: near, min: t.min, max: t.max };
  }
  return best;
}

// Triangle BVH for the occlusion ray: the distance to the first church surface along the view.
// `tris` holds 9 floats per triangle (world positions, counter-clockwise front faces as in three.js);
// `flags[i]` is a bit set: TRI_DOUBLE when triangle i is seen from both sides (back faces of the
// others do not block, as they are not drawn), TRI_PANE when it belongs to a glass pane. Built once
// per loaded church model.
export const TRI_DOUBLE = 1;
export const TRI_PANE = 2;
const LEAF = 8;

export function buildTriangleBVH(tris, flags) {
  const n = Math.floor(tris.length / 9);
  const cen = new Float64Array(n * 3);
  const lo = new Float64Array(n * 3);
  const hi = new Float64Array(n * 3);
  for (let i = 0; i < n; i++) {
    for (let a = 0; a < 3; a++) {
      const v0 = tris[i * 9 + a], v1 = tris[i * 9 + 3 + a], v2 = tris[i * 9 + 6 + a];
      lo[i * 3 + a] = Math.min(v0, v1, v2);
      hi[i * 3 + a] = Math.max(v0, v1, v2);
      cen[i * 3 + a] = (lo[i * 3 + a] + hi[i * 3 + a]) / 2;
    }
  }
  const order = new Uint32Array(n);
  for (let i = 0; i < n; i++) order[i] = i;
  const maxNodes = Math.max(1, 2 * n);
  const box = new Float32Array(maxNodes * 6);
  const meta = new Int32Array(maxNodes * 3); // [first child | first tri, second child | count, leaf]
  let count = 1;
  const stack = [[0, 0, n]];
  while (stack.length) {
    const [node, s, e] = stack.pop();
    const b = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity];
    const c = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity];
    for (let k = s; k < e; k++) {
      const i = order[k];
      for (let a = 0; a < 3; a++) {
        b[a] = Math.min(b[a], lo[i * 3 + a]); b[a + 3] = Math.max(b[a + 3], hi[i * 3 + a]);
        c[a] = Math.min(c[a], cen[i * 3 + a]); c[a + 3] = Math.max(c[a + 3], cen[i * 3 + a]);
      }
    }
    box.set(b, node * 6);
    if (e - s <= LEAF) {
      meta[node * 3] = s; meta[node * 3 + 1] = e - s; meta[node * 3 + 2] = 1;
      continue;
    }
    let axis = 0;
    for (let a = 1; a < 3; a++) if (c[a + 3] - c[a] > c[axis + 3] - c[axis]) axis = a;
    const mid = (c[axis] + c[axis + 3]) / 2;
    let m = s;
    for (let k = s; k < e; k++) {
      if (cen[order[k] * 3 + axis] < mid) { const t = order[k]; order[k] = order[m]; order[m] = t; m++; }
    }
    if (m === s || m === e) m = (s + e) >> 1; // all centroids on one side: split the list in half
    const left = count++;
    const right = count++;
    meta[node * 3] = left; meta[node * 3 + 1] = right; meta[node * 3 + 2] = 0;
    stack.push([left, s, m], [right, m, e]);
  }
  const t = new Float32Array(n * 9);
  const f = new Uint8Array(n);
  for (let k = 0; k < n; k++) {
    t.set(tris.subarray(order[k] * 9, order[k] * 9 + 9), k * 9);
    f[k] = flags[order[k]];
  }
  return { box: box.subarray(0, count * 6), meta: meta.subarray(0, count * 3), tris: t, flags: f, empty: n === 0 };
}

// Entry distance of the ray into box `node`, or Infinity if it misses within [0, maxDist].
function enterBox(box, node, o, d, inv, maxDist) {
  let near = 0;
  let far = maxDist;
  for (let a = 0; a < 3; a++) {
    const lo = box[node * 6 + a];
    const hi = box[node * 6 + 3 + a];
    if (d[a] === 0) {
      if (o[a] < lo || o[a] > hi) return Infinity;
      continue;
    }
    let t0 = (lo - o[a]) * inv[a];
    let t1 = (hi - o[a]) * inv[a];
    if (t0 > t1) { const t = t0; t0 = t1; t1 = t; }
    if (t0 > near) near = t0;
    if (t1 < far) far = t1;
    if (near > far) return Infinity;
  }
  return near;
}

// The nearest blocking triangle along the ray (dir a unit vector) within maxDist, as
// { dist, flags }, or null when there is none (Moller-Trumbore).
export function raycastBVH(bvh, o, d, maxDist) {
  if (bvh.empty) return null;
  const { box, meta, tris, flags } = bvh;
  const inv = [1 / d[0], 1 / d[1], 1 / d[2]];
  let best = maxDist;
  let found = -1;
  const stack = [0];
  while (stack.length) {
    const node = stack.pop();
    if (enterBox(box, node, o, d, inv, best) === Infinity) continue;
    if (!meta[node * 3 + 2]) {
      const l = meta[node * 3];
      const r = meta[node * 3 + 1];
      const tl = enterBox(box, l, o, d, inv, best);
      const tr = enterBox(box, r, o, d, inv, best);
      // nearer child on top of the stack
      if (tl <= tr) { if (tr !== Infinity) stack.push(r); if (tl !== Infinity) stack.push(l); }
      else { if (tl !== Infinity) stack.push(l); stack.push(r); }
      continue;
    }
    const first = meta[node * 3];
    const end = first + meta[node * 3 + 1];
    for (let k = first; k < end; k++) {
      const j = k * 9;
      const ax = tris[j], ay = tris[j + 1], az = tris[j + 2];
      const e1x = tris[j + 3] - ax, e1y = tris[j + 4] - ay, e1z = tris[j + 5] - az;
      const e2x = tris[j + 6] - ax, e2y = tris[j + 7] - ay, e2z = tris[j + 8] - az;
      const px = d[1] * e2z - d[2] * e2y, py = d[2] * e2x - d[0] * e2z, pz = d[0] * e2y - d[1] * e2x;
      const det = e1x * px + e1y * py + e1z * pz;
      if (det === 0 || (det < 0 && !(flags[k] & TRI_DOUBLE))) continue; // det > 0: front face
      const sx = o[0] - ax, sy = o[1] - ay, sz = o[2] - az;
      const u = (sx * px + sy * py + sz * pz) / det;
      if (u < 0 || u > 1) continue;
      const qx = sy * e1z - sz * e1y, qy = sz * e1x - sx * e1z, qz = sx * e1y - sy * e1x;
      const v = (d[0] * qx + d[1] * qy + d[2] * qz) / det;
      if (v < 0 || u + v > 1) continue;
      const t = (e2x * qx + e2y * qy + e2z * qz) / det;
      if (t >= 0 && t <= best) { best = t; found = k; }
    }
  }
  return found < 0 ? null : { dist: best, flags: flags[found] };
}
