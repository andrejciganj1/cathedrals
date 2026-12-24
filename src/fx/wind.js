// Wind shared by everything that sways (world/grass.js, world/trees.js): one clock and one
// direction, so grass and leaves move in the same gusts. TUNING.wind holds the numbers.
import * as THREE from "three";
import { dot, float, sin, uniform, vec2, vec3 } from "three/tsl";
import { TUNING } from "../tuning.js";

const W = TUNING.wind;
const dir = new THREE.Vector2(...W.direction).normalize();

// Seconds of wind; main.js advances it every frame (not while frozen, ?debug&freeze).
export const windTime = uniform(0);
export const windDirection = uniform(dir);

export function advanceWind(dt) {
  windTime.value += dt;
}

// Sway (about -1 to 1) at world (x, z) at the wind's time: waves `wavelength` metres long travel
// along the wind, with a faster, smaller ripple on top so neighbours do not move in lockstep.
// rate: how fast it sways against the grass (a tree, being heavier, sways slower).
export function sway(xz, rate = 1) {
  const k = float((2 * Math.PI) / W.wavelength);
  const along = dot(xz, windDirection).mul(k);
  const across = dot(xz, vec2(windDirection.y.negate(), windDirection.x)).mul(k.mul(0.37));
  const phase = along.sub(windTime.mul(W.speed * rate)).add(across);
  return sin(phase).mul(0.7).add(sin(phase.mul(2.7).add(1.3)).mul(0.3));
}

// A world-space offset along the wind of `amount` metres times the sway at xz.
export function windOffset(xz, amount, rate = 1) {
  return vec3(windDirection.x, 0, windDirection.y).mul(sway(xz, rate).mul(amount));
}
