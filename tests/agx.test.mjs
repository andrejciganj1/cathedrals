import { test } from "node:test";
import assert from "node:assert/strict";
import { agx, agxInverse } from "../src/sim/agx.js";

test("agx: black stays near black, mid grey lands near three's AgX value, output in 0..1", () => {
  assert.ok(agx([0, 0, 0]).every((v) => v < 0.001));
  // three.js r187 AgX of linear 0.18 (exposure 1) is about 0.2145 per channel
  for (const v of agx([0.18, 0.18, 0.18])) assert.ok(Math.abs(v - 0.2145) < 0.001, v);
  for (const v of agx([50, 20, 5])) assert.ok(v >= 0 && v <= 1);
});

test("agxInverse: agx of the inverse gives back the target (the fog colours of every period)", () => {
  const srgbToLinear = (c) => (c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));
  const fogs = [[0.68, 0.72, 0.76], [0.64, 0.70, 0.76], [0.72, 0.74, 0.77], [0.70, 0.74, 0.79]];
  for (const fog of fogs) {
    const target = fog.map(srgbToLinear);
    const back = agx(agxInverse(target));
    back.forEach((v, i) => assert.ok(Math.abs(v - target[i]) < 1e-3, `${fog}: ${back} vs ${target}`));
  }
  const dark = agx(agxInverse([0.05, 0.08, 0.2]));
  [0.05, 0.08, 0.2].forEach((t, i) => assert.ok(Math.abs(dark[i] - t) < 1e-3));
});
