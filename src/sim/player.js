import { TUNING } from "../tuning.js";
import { moveCircle, floorUnder, ceilingOver } from "./collide.js";

// Player state: x, z, yaw, pitch; floor (the height stood on, from the colliders' tops), y (the
// height the eye stands above, easing toward floor on steps or following a ballistic arc on jumps),
// vy (vertical velocity in m/s), airborne and landed flags, and impact (the downward speed in m/s at
// the landing, for the landing sound). Missing floor, y and vy count as 0. A drop of at most stepUp
// with no jump (walking down a stair) eases down like a step up; a deeper drop or a jump is a fall
// under gravity. A jump stops under the underside of a box above (ceilingOver) at headroom.
// Yaw 0 faces -z; positive yaw turns left. walk: the walking speed (touch mode walks faster).
export function stepPlayer(state, held, dt, boxes, walk = TUNING.player.walk, axis = null) {
  const P = TUNING.player;
  const floor0 = state.floor ?? 0;
  const y0 = state.y ?? floor0;
  let vy0 = state.vy ?? 0;
  const wasAirborne = vy0 !== 0 || y0 > floor0 + P.stepUp + 1e-4;
  if (held.has("jump") && !wasAirborne) vy0 = P.jumpSpeed;

  // axis: an analog direction on top of the keys (the touch stick, sim/touch.js): f forward and l
  // left, each -1 to 1, with its own speed in m/s.
  const f = (held.has("forward") ? 1 : 0) - (held.has("back") ? 1 : 0) + (axis ? axis.f : 0);
  const l = (held.has("left") ? 1 : 0) - (held.has("right") ? 1 : 0) + (axis ? axis.l : 0);
  // While airborne, vertical position lets the player hop onto low steps/benches while still
  // staying blocked by tall parapets (1.05 m+) and walls.
  const moveFloor = wasAirborne || vy0 > 0 ? Math.max(floor0, y0) : floor0;
  let next = { ...state, floor: floor0 };
  if (f !== 0 || l !== 0) {
    const len = Math.hypot(f, l);
    const speed = held.has("run") ? P.run : axis ? axis.speed : walk;
    const s = Math.sin(state.yaw);
    const c = Math.cos(state.yaw);
    // forward = (-sin, -cos); left = (-cos, sin)
    const vx = (-s * f - c * l) / len;
    const vz = (-c * f + s * l) / len;
    const p = moveCircle({ x: state.x, z: state.z }, { x: vx * speed * dt, z: vz * speed * dt }, P.radius, boxes, moveFloor, P.stepUp, P.headroom, wasAirborne || vy0 > 0);
    next = { ...next, x: p.x, z: p.z, floor: p.floor };
  } else if (wasAirborne || vy0 > 0) {
    next.floor = floorUnder(state.x, state.z, P.radius, boxes, moveFloor, P.stepUp, true);
  }

  let y = y0;
  let vy = vy0;
  let landed = false;
  let impact = 0;
  if (vy !== 0 || y0 > next.floor + P.stepUp + 1e-4) {
    const vy1 = vy - P.gravity * dt;
    y = y0 + 0.5 * (vy + vy1) * dt;
    vy = vy1;
    const ceiling = ceilingOver(next.x, next.z, P.radius, boxes, Math.max(next.floor, y0)) - P.headroom;
    if (y > ceiling) {
      y = Math.max(next.floor, ceiling);
      if (vy > 0) vy = 0;
    }
    if (y <= next.floor) {
      impact = -vy;
      y = next.floor;
      vy = 0;
      landed = true;
    }
  } else {
    const k = 1 - Math.exp(-dt / P.stepEase);
    y = y0 + (next.floor - y0) * k;
    if (Math.abs(y - next.floor) < 1e-4) y = next.floor;
  }
  next.y = y;
  next.vy = vy;
  next.airborne = vy !== 0 || y > next.floor + P.stepUp + 1e-4;
  next.landed = landed;
  next.impact = impact;
  return next;
}

// The camera height for a player state.
export function eyeHeight(state) {
  return (state.y ?? state.floor ?? 0) + TUNING.player.eye;
}

// dx, dy are mouse movement in pixels (right and down positive).
export function look(state, dx, dy, sensitivity) {
  const pitch = Math.min(TUNING.player.pitchMax, Math.max(-TUNING.player.pitchMax, state.pitch - dy * sensitivity));
  return { ...state, yaw: state.yaw - dx * sensitivity, pitch };
}
