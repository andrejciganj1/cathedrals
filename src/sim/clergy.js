// One standing cleric per church (TUNING.clergy, world/clergy.js): where he stands and how he
// breathes and shifts his weight. Pure: no three.js, no DOM.
import { toWorld } from "./place.js";

// Quiz / label id of a church's cleric (TEXT.quiz["<church>.cleric"]).
export const clericId = (churchId) => `${churchId}.cleric`;

// The floor a cleric stands on at world (x, z): the highest collider top at most `maxFloor` among the
// boxes whose footprint holds the point (a raised sanctuary, a step), else 0 (the church floor).
export function floorAt(x, z, colliders, maxFloor) {
  let h = 0;
  for (const b of colliders) {
    const t = b.top;
    if (t === undefined || t > maxFloor || t <= h) continue;
    if (x >= b.x0 && x <= b.x1 && z >= b.z0 && z <= b.z1) h = t;
  }
  return h;
}

// Whether a circle of radius r at (x, z) overlaps a box that is not a floor (top above maxFloor, or a
// wall without a top): such a spot would put the cleric inside an altar, a screen or a wall. A box whose
// bottom is at least `headroom` above maxFloor hangs overhead (a gallery's floor) and is not in the way.
export function blocked(x, z, r, colliders, maxFloor, headroom = Infinity) {
  return colliders.some((b) => (b.top === undefined || b.top > maxFloor) &&
    !(b.bottom !== undefined && b.bottom >= maxFloor + headroom) &&
    x + r > b.x0 && x - r < b.x1 && z + r > b.z0 && z - r < b.z1);
}

// The `top` and `bottom` of a thing `height` tall, its foot reaching `below` into the floor, standing at y on an upper floor (its spot
// names its own maxFloor), so that people can walk under that floor; none on the ground floor (a wall).
export function onUpperFloor(y, spot, { height, below }) {
  return spot.maxFloor === undefined ? {} : { top: y + height, bottom: y - below };
}

// World placement of a church's cleric from its spot {at: [x, z] church-local, yaw, maxFloor?
// (instead of C.maxFloor, for a high choir over a crypt)}: position on the
// floor under it, yaw (0 faces -z, positive turns left, as the player's), walking collider (a square
// of half-width C.radius, no top: a wall) and the aim box for labels and the quiz.
export function clericPlacement(spot, placement, colliders, C) {
  const [x, , z] = toWorld(placement, [spot.at[0], 0, spot.at[1]]);
  const y = floorAt(x, z, colliders, spot.maxFloor ?? C.maxFloor);
  const r = C.radius;
  const a = C.aimHalfWidth;
  return {
    pos: [x, y, z],
    yaw: spot.yaw,
    collider: { x0: x - r, x1: x + r, z0: z - r, z1: z + r, ...onUpperFloor(y, spot, { height: C.aimHeight, below: C.floorDepth }) },
    box: { min: [x - a, y, z - a], max: [x + a, y + C.aimHeight, z + a] },
  };
}

// A smooth wave in [-1, 1] that lingers at its ends: weight rests on one leg, then moves over.
// k > 0 sharpens the change (k -> 0 is a plain sine).
export function settle(phase, k) {
  const s = Math.sin(phase);
  return k > 0 ? Math.tanh(k * s) / Math.tanh(k) : s;
}

// Idle pose at time t (seconds) for a cleric with his own phase offset (so two never move in step):
//   breath: 0..1, the chest's inhalation (eased sine);
//   lean: radians about the forward axis, the weight shift (positive leans to the figure's left);
//   shift: metres the hips move sideways with it;
//   headYaw, headPitch: radians of a slow look around (two incommensurate sines, so it never loops
//   visibly).
export function idlePose(t, offset, I) {
  const TAU = 2 * Math.PI;
  const breath = 0.5 - 0.5 * Math.cos(TAU * (t / I.breathPeriod) + offset);
  const w = settle(TAU * (t / I.swayPeriod) + offset * 1.7, I.swaySettle);
  const h1 = Math.sin(TAU * (t / I.headPeriods[0]) + offset * 2.3);
  const h2 = Math.sin(TAU * (t / I.headPeriods[1]) + offset * 0.6);
  return {
    breath,
    lean: I.swayAngle * w,
    shift: I.swayShift * w,
    headYaw: I.headYaw * (0.65 * h1 + 0.35 * h2),
    headPitch: I.headPitch * Math.sin(TAU * (t / I.headPeriods[1]) * 0.5 + offset),
  };
}
