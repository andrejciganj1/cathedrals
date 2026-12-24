// Which target is the player looking at: within `range` metres and within the view cone
// (cosine of the angle between `dir`, a unit vector, and the direction to the target is at least
// `minCos`). The target nearest the view centre wins. Pure.
export function aimedAt(eye, dir, targets, range, minCos) {
  let best = null;
  let bestCos = minCos;
  for (const t of targets) {
    const dx = t.pos[0] - eye[0];
    const dy = t.pos[1] - eye[1];
    const dz = t.pos[2] - eye[2];
    const d = Math.hypot(dx, dy, dz);
    if (d > range || d === 0) continue;
    const c = (dx * dir[0] + dy * dir[1] + dz * dir[2]) / d;
    if (c >= bestCos) (bestCos = c), (best = t.id);
  }
  return best;
}
