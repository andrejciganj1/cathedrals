// Church-local <-> world coordinates. A placement is a translation only (churches face east):
// world = local + (pos[0], 0, pos[1]). Pure: no three.js, no DOM.

export function toWorld(placement, [x, y, z]) {
  return [x + placement.pos[0], y, z + placement.pos[1]];
}

export function toLocal(placement, [x, y, z]) {
  return [x - placement.pos[0], y, z - placement.pos[1]];
}

// Floor-plan box {x0, x1, z0, z1}; other fields (an id, say) are kept.
export function boxToWorld(placement, box) {
  const [dx, dz] = placement.pos;
  return { ...box, x0: box.x0 + dx, x1: box.x1 + dx, z0: box.z0 + dz, z1: box.z1 + dz };
}

// Axis-aligned box {min: [x,y,z], max: [x,y,z]}; other fields are kept.
export function aabbToWorld(placement, box) {
  return { ...box, min: toWorld(placement, box.min), max: toWorld(placement, box.max) };
}
