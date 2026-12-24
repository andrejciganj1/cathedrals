// Full-light churches (build_church.py --full-light, manifest `lighting: "full"`): their lightmaps hold
// all light, the sun's direct light included, for the sun standing at TUNING.sun.hour. The page adds no
// live sun to them (world/churches.js bakedSunMaterial), draws no live glass floor patches for them
// (fx/glasslight.js), leaves them out of the shadow map (sim/shadow.js) and cuts their baked ground
// apron out of its ground plane (world/ground.js). Pure: no three.js, no DOM.
import { sunAngles, sunStrength } from "./sun.js";
import { aabbToWorld } from "./place.js";

export const isFullLight = (manifest) => !!manifest && manifest.lighting === "full";

// Log-encoded lightmap texel (0..1, per channel) -> irradiance, as the shader decodes it
// (manifest lightmapEncoding.transfer "log2"): intensity * 2^((t - 1) * stops).
export function decodeLog(t, intensity, stops) {
  return intensity * Math.pow(2, (t - 1) * stops);
}

// Does the full-light bake's sun stand where the page's sun stands (sunAngles(hour), sunStrength)?
// Returns a list of mismatches (empty when it agrees).
export function bakedSunMismatch(bakeSun, hour, tol = 1e-3) {
  if (!bakeSun) return ["no bakeSun"];
  const a = sunAngles(hour);
  const want = { azimuthDeg: a.azimuthDeg, elevationDeg: a.elevationDeg, strength: sunStrength(a.elevationDeg) };
  const out = [];
  for (const [k, v] of Object.entries(want)) {
    if (!(Math.abs(bakeSun[k] - v) <= tol)) out.push(`${k} ${bakeSun[k]} (page ${v.toFixed(4)})`);
  }
  if (!bakeSun.includesDirect) out.push("bake does not include the direct sun");
  return out;
}

// The apron rectangle in world x/z ({x0, x1, z0, z1}) of a placed full-light church, or null.
export function apronRect(placement, manifest) {
  if (!isFullLight(manifest) || !manifest.apron) return null;
  const { min, max } = manifest.apron;
  const b = aabbToWorld(placement, { min: [min[0], 0, min[1]], max: [max[0], 0, max[1]] });
  return { x0: b.min[0], x1: b.max[0], z0: b.min[2], z1: b.max[2] };
}

const luma = ([r, g, b]) => 0.2126 * r + 0.7152 * g + 0.0722 * b;

// [sky, sun] luminance of the page's open ground for a manifest apron (`open` irradiance and
// `shadowFloor`, the sky's share of it).
export function apronOpen(apron) {
  const all = luma(apron.open);
  return [all * apron.shadowFloor, all * (1 - apron.shadowFloor)];
}

// The ground's holes: the aprons of the loaded full-light churches (their baked ground replaces the
// page's there). `key` changes whenever the set changes, so the ground is rebuilt only then.
export function groundHoles(churches) {
  const rects = churches
    .filter((c) => c.status === "loaded" && isFullLight(c.manifest))
    .map((c) => apronRect(c.placement, c.manifest))
    .filter(Boolean);
  return { key: rects.map((r) => [r.x0, r.x1, r.z0, r.z1].join(",")).join(";"), rects };
}
