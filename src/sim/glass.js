// Sunlight through a window onto the floor: projection, clipping and texture mapping.
// Pure: no three.js, no DOM. World (three.js) axes; floor points are [x, z].
// A window: 4 corners of the opening's bounding rectangle on the wall's inner face, counter-clockwise
// seen from inside, corner 0 bottom left, corner 3 top left; `inward` is the unit normal into the
// church. sunDir is the unit vector toward the sun; sunlight travels along -sunDir.

const dot3 = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const sub3 = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const EPS_AREA = 1e-6;

// The window's floor image, or null when the sun is below minSunY (the image would run off toward
// infinity) or behind the wall (dot(sunDir, inward) >= 0: the light would not move inward, so a
// projection would land behind the glass). Each corner c maps to c - sunDir * (c.y - floorY) / sunDir.y.
export function projectWindow(corners, inward, sunDir, floorY, minSunY) {
  if (!(sunDir[1] >= minSunY) || dot3(sunDir, inward) >= 0) return null;
  return corners.map((c) => {
    const s = (c[1] - floorY) / sunDir[1];
    return [c[0] - sunDir[0] * s, c[2] - sunDir[2] * s];
  });
}

// Signed area in the (x, z) plane (positive for x -> z turning, i.e. counter-clockwise in x/z axes).
export function polygonArea(poly) {
  let a = 0;
  for (let i = 0; i < poly.length; i++) {
    const [x0, z0] = poly[i];
    const [x1, z1] = poly[(i + 1) % poly.length];
    a += x0 * z1 - x1 * z0;
  }
  return a / 2;
}

// Sutherland-Hodgman against one half-plane: keep points with f(p) >= 0; f is affine.
function clipHalf(poly, f) {
  const out = [];
  for (let i = 0; i < poly.length; i++) {
    const a = poly[i];
    const b = poly[(i + 1) % poly.length];
    const fa = f(a);
    const fb = f(b);
    if (fa >= 0) out.push(a);
    if ((fa >= 0) !== (fb >= 0)) {
      const t = fa / (fa - fb);
      out.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]);
    }
  }
  return out;
}

const tidy = (poly) => (poly.length >= 3 && Math.abs(polygonArea(poly)) > EPS_AREA ? poly : []);

// Sutherland-Hodgman clip of a polygon ([x, z][], any winding) to an axis-aligned rect; [] when
// nothing is left.
export function clipToRect(poly, rect) {
  let p = poly;
  p = clipHalf(p, ([x]) => x - rect.x0);
  if (p.length) p = clipHalf(p, ([x]) => rect.x1 - x);
  if (p.length) p = clipHalf(p, ([, z]) => z - rect.z0);
  if (p.length) p = clipHalf(p, ([, z]) => rect.z1 - z);
  return tidy(p);
}

// Clip a polygon to a convex polygon (either winding); [] when they do not overlap.
export function clipToConvex(poly, clip) {
  const c = polygonArea(clip) >= 0 ? clip : [...clip].reverse();
  let p = poly;
  for (let i = 0; i < c.length && p.length; i++) {
    const [ax, az] = c[i];
    const [bx, bz] = c[(i + 1) % c.length];
    p = clipHalf(p, ([x, z]) => (bx - ax) * (z - az) - (bz - az) * (x - ax));
  }
  return tidy(p);
}

// Disjoint rects {x0, x1, z0, z1} covering the union of the given ones (which may overlap): a grid on
// all their edges, the covered cells merged along x within each z band. Additive patches clipped to
// each of these never overlap, so nothing is lit twice.
export function disjointRects(rects) {
  const xs = [...new Set(rects.flatMap((r) => [r.x0, r.x1]))].sort((a, b) => a - b);
  const zs = [...new Set(rects.flatMap((r) => [r.z0, r.z1]))].sort((a, b) => a - b);
  const out = [];
  for (let j = 0; j + 1 < zs.length; j++) {
    const zc = (zs[j] + zs[j + 1]) / 2;
    let open = null;
    for (let i = 0; i + 1 < xs.length; i++) {
      const xc = (xs[i] + xs[i + 1]) / 2;
      const covered = rects.some((r) => xc > r.x0 && xc < r.x1 && zc > r.z0 && zc < r.z1);
      if (covered && open) open.x1 = xs[i + 1];
      else if (covered) open = { x0: xs[i], x1: xs[i + 1], z0: zs[j], z1: zs[j + 1] };
      if (!covered && open) (out.push(open), (open = null));
    }
    if (open) out.push(open);
  }
  return out;
}

// Texture coordinate of point p (anywhere; its offset along the window normal is ignored) per the
// manifest's glassTextureEncoding: (0, 0) at corner 3 (top left seen from inside), u toward corner 2,
// v toward corner 0; with texture.flipY = false, image row 0 is the window top.
export function windowUV(corners, p) {
  const c3 = corners[3];
  const eu = sub3(corners[2], c3);
  const ev = sub3(corners[0], c3);
  const d = sub3(p, c3);
  return [dot3(d, eu) / dot3(eu, eu) + 0, dot3(d, ev) / dot3(ev, ev) + 0];
}

// The point where the sunbeam reaching floor point [x, z] crossed the glass plane, `depth` metres
// outward of the inner face (the pane sits in the middle of the wall).
export function backProject([x, z], floorY, sunDir, corners, inward, depth) {
  const p0 = corners[0].map((v, k) => v - inward[k] * depth);
  const f = [x, floorY, z];
  const s = dot3(sub3(p0, f), inward) / dot3(sunDir, inward);
  return [x + sunDir[0] * s, floorY + sunDir[1] * s, z + sunDir[2] * s];
}

// The lit floor area through a window in a wall `thickness` thick: the floor images of the opening's
// inner and outer faces overlap where a ray passes both, so the reveal trims oblique light. Convex,
// or null (sun behind the wall or too low, or the reveal blocks it all).
export function windowPatch(corners, inward, sunDir, floorY, minSunY, thickness) {
  const inner = projectWindow(corners, inward, sunDir, floorY, minSunY);
  if (!inner) return null;
  if (!(thickness > 0)) return tidy(inner).length ? inner : null;
  const outer = projectWindow(corners.map((c) => c.map((v, k) => v - inward[k] * thickness)), inward, sunDir, floorY, minSunY);
  const both = clipToConvex(inner, outer);
  return both.length ? both : null;
}

// The patch cut into disjoint floor cells (disjointRects), each piece a polygon of [x, z, u, v, d]:
// u, v sample the window's glass texture where the beam crossed the pane (mid-wall), and d is the
// beam's length from the pane to the floor point (the patch blurs with it). [] when unlit.
export function patchPieces(corners, inward, sunDir, floorY, minSunY, thickness, cells) {
  const poly = windowPatch(corners, inward, sunDir, floorY, minSunY, thickness);
  if (!poly) return [];
  const out = [];
  for (const cell of cells) {
    const piece = clipToRect(poly, cell);
    if (!piece.length) continue;
    out.push(piece.map((p) => {
      const g = backProject(p, floorY, sunDir, corners, inward, thickness / 2);
      return [p[0], p[1], ...windowUV(corners, g), Math.hypot(g[0] - p[0], g[1] - floorY, g[2] - p[1])];
    }));
  }
  return out;
}

// The four edges of a light shaft: from each window corner along -sunDir down to the floor, at most
// maxLength metres (a low sun's shaft would otherwise run on for hundreds of metres).
export function shaftRays(corners, sunDir, floorY, maxLength) {
  return corners.map((c) => {
    const toFloor = sunDir[1] > 0 ? (c[1] - floorY) / sunDir[1] : Infinity;
    const length = Math.min(toFloor, maxLength);
    return { start: c, end: c.map((v, k) => v - sunDir[k] * length), length };
  });
}
