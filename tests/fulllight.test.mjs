import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { TUNING } from "../src/tuning.js";
import { isFullLight, decodeLog, bakedSunMismatch, apronRect, groundHoles, apronOpen } from "../src/sim/fulllight.js";
import { sunAngles, sunStrength } from "../src/sim/sun.js";
import { shadowTargets } from "../src/sim/shadow.js";

const read = (id) => JSON.parse(readFileSync(new URL(`../models/${id}/manifest.json`, import.meta.url)));
const ROM = read("romanesque");
const GOT = read("gothic");

test("isFullLight reads manifest.lighting", () => {
  assert.equal(isFullLight({ lighting: "full" }), true);
  assert.equal(isFullLight({}), false);
  assert.equal(isFullLight(null), false);
});

test("log decode: 1 is the intensity, each step down is 2^-stops per unit", () => {
  assert.equal(decodeLog(1, 0.8, 12), 0.8);
  assert.ok(Math.abs(decodeLog(0, 0.8, 12) - 0.8 / 4096) < 1e-15);
  assert.ok(Math.abs(decodeLog(0.5, 1, 10) - 1 / 32) < 1e-15);
  // one 8-bit code is the same ratio everywhere: 2^(stops / 255)
  const r = decodeLog(201 / 255, 1, 12.75) / decodeLog(200 / 255, 1, 12.75);
  assert.ok(Math.abs(r - Math.pow(2, 12.75 / 255)) < 1e-12);
});

const sunAt = (hour) => {
  const a = sunAngles(hour);
  return { azimuthDeg: a.azimuthDeg, elevationDeg: a.elevationDeg, strength: sunStrength(a.elevationDeg), includesDirect: true };
};
test("the baked sun must stand where the page's sun stands", () => {
  assert.deepEqual(bakedSunMismatch(sunAt(TUNING.sun.hour), TUNING.sun.hour), []);
  assert.equal(bakedSunMismatch(sunAt(12), TUNING.sun.hour).length, 3); // azimuth, elevation, strength
  assert.deepEqual(bakedSunMismatch({ ...sunAt(14.5), includesDirect: false }, 14.5), ["bake does not include the direct sun"]);
  assert.deepEqual(bakedSunMismatch(null, 14.5), ["no bakeSun"]);
});

const placement = { pos: [10, -20] };
const manifest = { lighting: "full", apron: { min: [-28, -60], max: [80, 33], open: [0.6, 0.59, 0.57], shadowFloor: 0.12 } };
test("apron rectangle in world coordinates; none for a default church", () => {
  assert.deepEqual(apronRect(placement, manifest), { x0: -18, x1: 90, z0: -80, z1: 13 });
  assert.equal(apronRect(placement, { apron: manifest.apron }), null);
  assert.equal(apronRect(placement, { lighting: "full" }), null);
});

test("ground holes: loaded full-light churches only; the key follows the set", () => {
  const c = (status, m = manifest, id = "a") => ({ id, status, placement, manifest: m });
  assert.deepEqual(groundHoles([]), { key: "", rects: [] });
  assert.deepEqual(groundHoles([c("placeholder")]).rects, []);
  assert.deepEqual(groundHoles([c("loaded", { lighting: undefined })]).rects, []);
  const one = groundHoles([c("loaded"), c("loaded", { id: "g" }, "g")]);
  assert.equal(one.rects.length, 1);
  assert.notEqual(one.key, groundHoles([]).key);
  assert.equal(one.key, groundHoles([c("loaded")]).key);
});

test("apronOpen splits the open ground's luminance into sky and sun", () => {
  const [sky, sun] = apronOpen(manifest.apron);
  const all = 0.2126 * 0.6 + 0.7152 * 0.59 + 0.0722 * 0.57;
  assert.ok(Math.abs(sky - 0.12 * all) < 1e-12 && Math.abs(sky + sun - all) < 1e-12);
});

test("a full-light church is never in the shadow map", () => {
  const box = { min: [0, 0, 0], max: [20, 20, 20] };
  const full = { id: "f", bounds: box, manifest: { lighting: "full" } };
  const live = { id: "l", bounds: { min: [100, 0, 0], max: [120, 20, 20] }, manifest: {} };
  assert.deepEqual(shadowTargets({ x: 10, z: 10 }, [full, live], 250).map((c) => c.id), ["l"]);
  assert.deepEqual(shadowTargets({ x: 10, z: 10 }, [full], 250), []);
});

// The committed models: each full-light church's manifest agrees with the page (sun, open ground).
for (const m of [ROM, GOT].filter(isFullLight)) {
  test(`${m.id}: full-light manifest matches the page's sun, sky and ground`, () => {
    assert.deepEqual(bakedSunMismatch(m.bakeSun, TUNING.sun.hour), []);
    assert.deepEqual(m.bakeSun.color, [1.0, 0.97, 0.92]);
    // apron.open = the page's open ground: TUNING sky light on a level surface plus the live sun
    const a = sunAngles(TUNING.sun.hour);
    const s = TUNING.sun.strength * sunStrength(a.elevationDeg) * Math.sin((a.elevationDeg * Math.PI) / 180);
    const open = TUNING.sky.groundTint.map((t, k) => TUNING.sky.groundIrradiance * t + s * m.bakeSun.color[k]);
    open.forEach((v, k) => assert.ok(Math.abs(m.apron.open[k] - v) < 1e-5, `open[${k}] ${m.apron.open[k]} vs ${v}`));
    assert.equal(m.lightmapEncoding.transfer, "log2");
    for (const [name, lm] of Object.entries(m.lightmaps)) assert.ok(lm.stops > 0 && lm.intensity > 0, name);
    assert.equal(m.lightmaps[m.apron.mesh].part, "apron");
  });
}
