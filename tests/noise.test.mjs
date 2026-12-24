import test from "node:test";
import assert from "node:assert/strict";
import { tileNoise } from "../src/sim/noise.js";

const N = 64;
const a = tileNoise(N, { seed: 3, cells: 4, octaves: 4 });

test("noise keeps a mean of about half, so a factor built on it keeps the baked brightness", () => {
  const mean = a.reduce((s, v) => s + v, 0) / a.length;
  assert.ok(Math.abs(mean - 127.5) < 3, `mean ${mean}`);
  const sd = Math.sqrt(a.reduce((s, v) => s + (v - mean) ** 2, 0) / a.length) / 255;
  assert.ok(sd > 0.17 && sd < 0.21, `sd ${sd}`);
});

test("noise tiles: the step across the seam is no larger than inside", () => {
  let inside = 0, seam = 0;
  for (let y = 0; y < N; y++) {
    seam = Math.max(seam, Math.abs(a[y * N] - a[y * N + N - 1]), Math.abs(a[y] - a[(N - 1) * N + y]));
    for (let x = 1; x < N; x++) inside = Math.max(inside, Math.abs(a[y * N + x] - a[y * N + x - 1]));
  }
  assert.ok(seam <= inside * 1.2, `${seam} against ${inside}`);
});

test("noise is deterministic and differs by seed", () => {
  assert.deepEqual(a, tileNoise(N, { seed: 3, cells: 4, octaves: 4 }));
  assert.notDeepEqual(a, tileNoise(N, { seed: 4, cells: 4, octaves: 4 }));
});
