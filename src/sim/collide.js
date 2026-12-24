// Circle mover against axis-aligned boxes {x0, x1, z0, z1, top?}. Slides along walls.
// A box's `top` is the height of its upper face; a box without one is a wall of any height. The
// mover stands on a floor height: a box whose top is at most `stepUp` above it does not block and
// can be stepped onto (stairs, a raised floor); higher boxes block. The floor is the highest top
// among the boxes the circle overlaps, or 0 (the ground) where it overlaps none: a step is climbed
// as soon as the circle reaches it (even a tread shallower than the radius), and left once the
// circle is clear of it.
function pushOut(p, r, b) {
  const cx = Math.min(Math.max(p.x, b.x0), b.x1);
  const cz = Math.min(Math.max(p.z, b.z0), b.z1);
  const dx = p.x - cx;
  const dz = p.z - cz;
  const d2 = dx * dx + dz * dz;
  if (d2 >= r * r) return;
  if (d2 > 1e-18) {
    const d = Math.sqrt(d2);
    p.x = cx + (dx / d) * r;
    p.z = cz + (dz / d) * r;
    return;
  }
  // Centre inside the box: leave along the shortest axis.
  const opts = [
    [p.x - b.x0 + r, -1, 0], [b.x1 - p.x + r, 1, 0],
    [p.z - b.z0 + r, 0, -1], [b.z1 - p.z + r, 0, 1],
  ];
  let best = opts[0];
  for (const o of opts) if (o[0] < best[0]) best = o;
  p.x += best[1] * best[0];
  p.z += best[2] * best[0];
}

const topOf = (b) => b.top ?? Infinity;
const bottomOf = (b) => b.bottom ?? 0;
const EPS = 1e-6; // a rise of exactly stepUp is a step, despite rounding
const DEFAULT_HEADROOM = 1.8; // TUNING.player.headroom; src/sim/collide.js is called with it

function overlaps(x, z, r, b) {
  const dx = x - Math.min(Math.max(x, b.x0), b.x1);
  const dz = z - Math.min(Math.max(z, b.z0), b.z1);
  return dx * dx + dz * dz < r * r;
}

// The floor height for a circle of radius r at (x, z) standing at `floor`: the highest top within
// `stepUp` of it among the boxes the circle overlaps, else 0. With `centre` (landing from a jump)
// a box carries the circle only when the centre is over it, so a jump cannot land on a handrail
// or parapet a few centimetres wide.
export function floorUnder(x, z, r, boxes, floor = 0, stepUp = 0, centre = false) {
  let h = 0;
  for (const b of boxes) {
    const t = topOf(b);
    if (t > h && t <= floor + stepUp + EPS && (centre ? x >= b.x0 && x <= b.x1 && z >= b.z0 && z <= b.z1 : overlaps(x, z, r, b))) h = t;
  }
  return h;
}

// The lowest underside above `above` among the boxes with a `bottom` that the circle overlaps
// (the slab over a loft stair, a stair turret's next flight), else Infinity: a jump stops there.
export function ceilingOver(x, z, r, boxes, above) {
  let c = Infinity;
  for (const b of boxes) {
    if (b.bottom === undefined || b.bottom <= above + EPS || b.bottom >= c) continue;
    if (overlaps(x, z, r, b)) c = b.bottom;
  }
  return c;
}

// Moves the circle by delta in steps no longer than its radius. Returns {x, z, floor}.
// Boxes may carry an optional `bottom` (default 0): a box whose bottom is at or above
// `floor + headroom` can be walked under (lofts, galleries, stair undersides).
// `centre`: floors as in floorUnder's landing mode (airborne).
export function moveCircle(pos, delta, radius, boxes, floor = 0, stepUp = 0, headroom = DEFAULT_HEADROOM, centre = false) {
  const steps = Math.max(1, Math.ceil(Math.hypot(delta.x, delta.z) / radius));
  const p = { x: pos.x, z: pos.z };
  let f = floor;
  for (let i = 0; i < steps; i++) {
    p.x += delta.x / steps;
    p.z += delta.z / steps;
    const walls = boxes.filter((b) => topOf(b) > f + stepUp + EPS && bottomOf(b) < f + headroom - EPS);
    for (let pass = 0; pass < 2; pass++) for (const b of walls) pushOut(p, radius, b);
    f = floorUnder(p.x, p.z, radius, boxes, f, stepUp, centre);
  }
  return { x: p.x, z: p.z, floor: f };
}
