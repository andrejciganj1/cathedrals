// three.js's AgX tone mapping (r187, nodes/display/ToneMappingFunctions.js) in plain numbers, and its
// inverse. The page renders in linear light and tone-maps at the end; colours that WebGL mixed in
// after tone mapping (the fog) are mapped back through agxInverse so the screen shows the same colour.
//
// Colours are [r, g, b] in linear sRGB; agx returns the display-linear colour (before the sRGB curve).

// three's mat3(a, b, c) takes columns: M * v = a * v[0] + b * v[1] + c * v[2].
const mul = (cols, v) => [0, 1, 2].map((i) => cols[0][i] * v[0] + cols[1][i] * v[1] + cols[2][i] * v[2]);

const SRGB_TO_REC2020 = [[0.6274, 0.0691, 0.0164], [0.3293, 0.9195, 0.0880], [0.0433, 0.0113, 0.8956]];
const REC2020_TO_SRGB = [[1.6605, -0.1246, -0.0182], [-0.5876, 1.1329, -0.1006], [-0.0728, -0.0083, 1.1187]];
const INSET = [
  [0.856627153315983, 0.137318972929847, 0.11189821299995],
  [0.0951212405381588, 0.761241990602591, 0.0767994186031903],
  [0.0482516061458583, 0.101439036467562, 0.811302368396859],
];
const OUTSET = [
  [1.1271005818144368, -0.1413297634984383, -0.14132976349843826],
  [-0.11060664309660323, 1.157823702216272, -0.11060664309660294],
  [-0.016493938717834573, -0.016493938717834257, 1.2519364065950405],
];
const MIN_EV = -12.47393;
const MAX_EV = 4.026069;
const clamp01 = (x) => Math.min(1, Math.max(0, x));

function contrast(x) {
  const x2 = x * x;
  const x4 = x2 * x2;
  return 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232;
}

export function agx(rgb) {
  let c = mul(INSET, mul(SRGB_TO_REC2020, rgb));
  c = c.map((v) => contrast(clamp01((Math.log2(Math.max(v, 1e-10)) - MIN_EV) / (MAX_EV - MIN_EV))));
  c = mul(OUTSET, c).map((v) => Math.max(0, v) ** 2.2);
  return mul(REC2020_TO_SRGB, c).map(clamp01);
}

// The linear colour that agx maps to `target` (display-linear, each channel in (0, 1)): multiplicative
// fixed-point iteration, per channel, from the target itself.
export function agxInverse(target, iterations = 60) {
  const t = target.map((v) => Math.min(0.999, Math.max(1e-4, v)));
  let x = t.slice();
  for (let i = 0; i < iterations; i++) {
    const y = agx(x);
    x = x.map((v, k) => v * (t[k] / Math.max(y[k], 1e-6)) ** 0.7);
  }
  return x;
}
