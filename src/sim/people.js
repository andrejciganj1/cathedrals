// Lay people in a church (TUNING.people, world/clergy.js createPerson): who stands or kneels where. Pure: no
// three.js, no DOM.
import { toWorld } from "./place.js";
import { floorAt } from "./clergy.js";

// Label id of a person (TEXT.labels["<church>.<person>"]).
export const personId = (churchId, person) => `${churchId}.${person}`;

// World placement of one person from their spot {id, at: [x, z] church-local, yaw, kneels}: position on the floor,
// a walking collider, the aim box for the label and the size of the soft shadow at their feet. Someone kneeling is
// lower, and their feet lie behind them, so the collider and box reach back from the knees.
export function personPlacement(spot, placement, colliders, P) {
  const [x, , z] = toWorld(placement, [spot.at[0], 0, spot.at[1]]);
  const y = floorAt(x, z, colliders, P.maxFloor) + P.paving;
  const back = spot.kneels ? P.kneelBack : 0;
  // yaw 0 faces -z and turns left, so behind is (sin yaw, cos yaw)
  const bx = Math.sin(spot.yaw) * back;
  const bz = Math.cos(spot.yaw) * back;
  const around = (r) => ({ x0: Math.min(x, x + bx) - r, x1: Math.max(x, x + bx) + r, z0: Math.min(z, z + bz) - r, z1: Math.max(z, z + bz) + r });
  const a = around(P.aimHalfWidth);
  return {
    pos: [x, y, z],
    yaw: spot.yaw,
    collider: around(P.radius),
    box: { min: [a.x0, y, a.z0], max: [a.x1, y + (spot.kneels ? P.kneelHeight : P.aimHeight), a.z1] },
    shadow: { size: [P.shadowWidth, P.shadowWidth + back], z: back / 2 },
  };
}
