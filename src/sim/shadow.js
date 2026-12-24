// Which churches the sun's shadow map covers. Pure: no three.js, no DOM.
// The sun stands still, so the shadow map is rendered only when this set changes: covering more
// churches costs sharpness, not frame time. Inside a church's bounds only that church is covered
// (sharp window and pier shadows); outside, every church within `range` metres, so a church seen
// from afar still casts its shadow on the ground.

// Horizontal distance from (x, z) to a world AABB ({min, max}); 0 inside it.
export function distanceToBounds(x, z, b) {
  const dx = Math.max(b.min[0] - x, 0, x - b.max[0]);
  const dz = Math.max(b.min[2] - z, 0, z - b.max[2]);
  return Math.hypot(dx, dz);
}

// churches: ChurchStates ({id, bounds, manifest}); returns the covered ones, nearest first. The nearest
// church is always covered, even beyond `range`. A full-light church (manifest lighting "full",
// sim/fulllight.js) is never covered: its lightmaps hold the sun's light and shadows, it casts no
// live shadow, and its baked ground apron already holds its shadow on the ground.
export function shadowTargets(eye, churches, range) {
  const list = churches
    .filter((c) => c.bounds && !(c.manifest && c.manifest.lighting === "full"))
    .map((c) => ({ c, d: distanceToBounds(eye.x, eye.z, c.bounds) }))
    .sort((a, b) => a.d - b.d);
  if (!list.length) return [];
  if (list[0].d === 0) return [list[0].c];
  return list.filter((e, i) => i === 0 || e.d <= range).map((e) => e.c);
}

// The union of the covered churches' bounds, or null for none.
export function unionBounds(churches) {
  if (!churches.length) return null;
  const min = [Infinity, Infinity, Infinity];
  const max = [-Infinity, -Infinity, -Infinity];
  for (const c of churches) {
    for (let k = 0; k < 3; k++) {
      min[k] = Math.min(min[k], c.bounds.min[k]);
      max[k] = Math.max(max[k], c.bounds.max[k]);
    }
  }
  return { min, max };
}
