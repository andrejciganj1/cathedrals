// Where each church's lectern stands (TUNING.lectern.spots, world/lectern.js): inside the church, as
// every historical model did (research/topics/lecterns.md; owner, 2026-12-17). Pure: no three.js, no DOM.
import { toWorld } from "./place.js";
import { floorAt, onUpperFloor } from "./clergy.js";

// A model-frame footprint {x0, x1, z0, z1} turned by yaw (radians about +y, as three.js turns a
// group: +x goes toward -z for a positive yaw): the bounds of its turned corners, exact for quarter
// turns.
export function turnFootprint(f, yaw) {
  const c = Math.cos(yaw);
  const s = Math.sin(yaw);
  const xs = [];
  const zs = [];
  for (const x of [f.x0, f.x1]) {
    for (const z of [f.z0, f.z1]) {
      xs.push(x * c + z * s);
      zs.push(-x * s + z * c);
    }
  }
  const r = (v) => Math.round(v * 1e6) / 1e6;
  return { x0: r(Math.min(...xs)), x1: r(Math.max(...xs)), z0: r(Math.min(...zs)), z1: r(Math.max(...zs)) };
}

// World placement of a church's lectern from its spot {at: [x, z] church-local, yaw} and the model's
// footprint: on the floor under it (a raised choir or sanctuary up to maxFloor), the yaw, and the
// walking collider (the turned footprint, no top: the player walks round it, never onto it).
export function lecternPlacement(spot, placement, colliders, footprint, maxFloor) {
  const [x, , z] = toWorld(placement, [spot.at[0], 0, spot.at[1]]);
  const y = floorAt(x, z, colliders, spot.maxFloor ?? maxFloor);
  const yaw = spot.yaw ?? 0;
  const f = turnFootprint(footprint, yaw);
  return { pos: [x, y, z], yaw, collider: { x0: x + f.x0, x1: x + f.x1, z0: z + f.z0, z1: z + f.z1, ...onUpperFloor(y, spot, 1.8) } };
}
