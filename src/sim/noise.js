// Tileable fractal noise as bytes, for the page's weathering, ground and cloud textures
// (world/ageing.js, world/daysky.js). Deterministic: the same seed gives the same bytes.

function hash(x, y, seed) {
  let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(seed, 1442695041);
  n = Math.imul(n ^ (n >>> 13), 1274126177);
  return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
}

// size: side in pixels; cells: lattice cells across the tile in the first octave (each octave
// doubles them, so size should be at least cells * 2^octaves). Returns size * size bytes whose mean
// is about 128 and whose standard deviation is `spread` (of 255), clipped.
export function tileNoise(size, { seed = 1, cells = 4, octaves = 5, spread = 0.2 } = {}) {
  const sum = new Float32Array(size * size);
  let amp = 1;
  for (let o = 0, n = cells; o < octaves; o++, n *= 2, amp *= 0.5) {
    const lattice = new Float32Array(n * n);
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) lattice[y * n + x] = hash(x, y, seed + o * 57);
    for (let y = 0; y < size; y++) {
      const fy = (y / size) * n, y0 = Math.floor(fy), ty = fy - y0, sy = ty * ty * (3 - 2 * ty);
      const r0 = y0 * n, r1 = ((y0 + 1) % n) * n;
      for (let x = 0; x < size; x++) {
        const fx = (x / size) * n, x0 = Math.floor(fx), tx = fx - x0, sx = tx * tx * (3 - 2 * tx), x1 = (x0 + 1) % n;
        const a = lattice[r0 + x0] + (lattice[r0 + x1] - lattice[r0 + x0]) * sx;
        const b = lattice[r1 + x0] + (lattice[r1 + x1] - lattice[r1 + x0]) * sx;
        sum[y * size + x] += amp * (a + (b - a) * sy);
      }
    }
  }
  let mean = 0, sq = 0;
  for (const v of sum) mean += v;
  mean /= sum.length;
  for (const v of sum) sq += (v - mean) ** 2;
  const k = spread / Math.sqrt(sq / sum.length);
  return Uint8Array.from(sum, (v) => Math.round(255 * Math.min(1, Math.max(0, 0.5 + (v - mean) * k))));
}
