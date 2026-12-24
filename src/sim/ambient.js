// Ambient (non-directional) light for things that have no baked lightmap. Pure: no three.js, no DOM.
// Lightmap decode is manifest lightmapEncoding: linear = srgbToLinear(texel) * intensity, in units of
// the bake sun's perpendicular irradiance.

export function srgbToLinear(c) {
  return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
}

export function median(values) {
  if (!values.length) return NaN;
  const v = [...values].sort((a, b) => a - b);
  const m = v.length >> 1;
  return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2;
}

// The lightmaps of interior-only materials: those whose brightest texels (p99, intensity * 0.9)
// stay below `fraction` of the brightest lightmap in the church. Sky-lit materials (outside stone,
// roof) are about 20 to 400 times brighter than interior ones, so 0.1 separates them cleanly.
export function interiorLightmaps(lightmaps, fraction = 0.1) {
  const entries = Object.entries(lightmaps || {});
  const top = Math.max(0, ...entries.map(([, lm]) => lm.intensity));
  return entries.filter(([, lm]) => lm.intensity < top * fraction).map(([name]) => name);
}

// Irradiance of one texel (8-bit sRGB rgb) as luminance; null for empty (black) background.
export function texelIrradiance(r, g, b, intensity) {
  if (r === 0 && g === 0 && b === 0) return null;
  const [lr, lg, lb] = [r, g, b].map((c) => srgbToLinear(c / 255));
  return (0.2126 * lr + 0.7152 * lg + 0.0722 * lb) * intensity;
}
