import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { median, interiorLightmaps, texelIrradiance, srgbToLinear } from "../src/sim/ambient.js";

test("median of odd and even lists; empty is NaN", () => {
  assert.equal(median([3, 1, 2]), 2);
  assert.equal(median([4, 1, 3, 2]), 2.5);
  assert.ok(Number.isNaN(median([])));
});

test("interior lightmaps of the Romanesque church exclude sky-lit stone and roof", () => {
  const m = JSON.parse(readFileSync(new URL("../models/romanesque/manifest.json", import.meta.url)));
  const names = interiorLightmaps(m.lightmaps);
  assert.ok(names.includes("romanesque_altar_dim") && names.includes("romanesque_plaster_romanesque_dim"));
  assert.ok(!names.includes("romanesque_stone_romanesque") && !names.includes("romanesque_roof_tile"));
});

test("texel decode: black is background, white is the intensity", () => {
  assert.equal(texelIrradiance(0, 0, 0, 0.01), null);
  assert.ok(Math.abs(texelIrradiance(255, 255, 255, 0.01) - 0.01) < 1e-12);
  assert.ok(Math.abs(srgbToLinear(0.5) - 0.214041) < 1e-6);
});
