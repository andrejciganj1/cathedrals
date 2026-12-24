// Pure part of the interior reflections (world/reflections.js).

const volume = (b) => b.min.reduce((v, lo, i) => v * (b.max[i] - lo), 1);

// interiors: a church's interior boxes in world coordinates ({min, max}); height: metres above its
// floor. The capture point (middle of the largest box) and the box reflected rays are corrected to:
// every interior in plan, the largest one's height. null without interiors.
export function reflectionRoom(interiors, height) {
  if (!interiors.length) return null;
  const main = interiors.reduce((a, b) => (volume(b) > volume(a) ? b : a));
  const min = [0, 1, 2].map((i) => Math.min(...interiors.map((b) => b.min[i])));
  const max = [0, 1, 2].map((i) => Math.max(...interiors.map((b) => b.max[i])));
  return {
    at: [(main.min[0] + main.max[0]) / 2, main.min[1] + height, (main.min[2] + main.max[2]) / 2],
    min: [min[0], main.min[1], min[2]],
    max: [max[0], main.max[1], max[2]],
  };
}

// The polish of a church mesh by the material in its name (<church>_<material>[_dim]), or null.
export function polishOf(meshName, materials) {
  const key = Object.keys(materials).find((k) => meshName.includes(`_${k}`));
  return key ? materials[key] : null;
}
