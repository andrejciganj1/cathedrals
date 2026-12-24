// Church entries of the loaded period, for the period menu (sim/period.js menuEntries): one per
// church, in era order, with the point to walk to (west of the door, facing east toward it).
// Pure: no three.js, no DOM.
import { toWorld } from "./place.js";
import { TUNING } from "../tuning.js";

const FACE_EAST = -Math.PI / 2; // yaw 0 faces -z; positive yaw turns left, so -pi/2 faces +x

export function entries(churches, text) {
  return [...churches]
    .sort((a, b) => a.era - b.era)
    .map((c) => {
      const era = text.eras[c.id] || {};
      const door = c.manifest?.door || { x: 0, z: 0 };
      const [x, , z] = toWorld(c.placement, [door.x - TUNING.timeline.approach, 0, door.z]);
      return {
        id: c.id,
        era: c.era,
        name: era.name ?? c.id,
        dates: era.dates?.text ?? "",
        approach: { x, z, yaw: FACE_EAST },
      };
    });
}
