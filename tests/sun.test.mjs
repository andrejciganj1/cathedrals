import { test } from "node:test";
import assert from "node:assert/strict";
import { sunAngles, sunDirection, directionFromAngles, clampHour, sunStrength } from "../src/sim/sun.js";
import { TUNING } from "../src/tuning.js";

const MAX_EL = (TUNING.sun.maxElevationDeg * Math.PI) / 180;

test("noon is due south at max elevation; 6 h is due east on the horizon", () => {
  const n = sunDirection(12);
  assert.ok(Math.abs(n[0]) < 1e-9 && Math.abs(n[1] - Math.sin(MAX_EL)) < 1e-9 && Math.abs(n[2] - Math.cos(MAX_EL)) < 1e-9);
  const e = sunDirection(6);
  assert.ok(Math.abs(e[0] - 1) < 1e-9 && Math.abs(e[1]) < 1e-9);
});
test("the fixed play hour is a daytime hour with the sun in the south-west", () => {
  const h = TUNING.sun.hour;
  assert.equal(clampHour(h), h);
  const d = sunDirection(h);
  assert.ok(d[0] < 0 && d[1] > 0 && d[2] > 0, "afternoon: west (-x), up, south (+z)");
});

test("angles: east at 6, south at 12, west at 18; direction is a unit vector, north is -z", () => {
  assert.deepEqual(sunAngles(6), { azimuthDeg: 90, elevationDeg: 0 });
  assert.equal(sunAngles(12).azimuthDeg, 180);
  assert.ok(Math.abs(sunAngles(12).elevationDeg - TUNING.sun.maxElevationDeg) < 1e-9);
  assert.equal(sunAngles(18).azimuthDeg, 270);
  const w = sunDirection(18);
  assert.ok(Math.abs(w[0] + 1) < 1e-9 && Math.abs(w[1]) < 1e-9 && Math.abs(w[2]) < 1e-9, "west is -x");
  for (const h of [8, 9.5, 13, 17]) {
    const d = sunDirection(h);
    assert.ok(Math.abs(Math.hypot(...d) - 1) < 1e-12);
    assert.ok(d[1] > 0 && d[2] > 0, "daytime sun is up and in the south (+z)");
  }
  assert.ok(sunDirection(9)[0] > 0 && sunDirection(15)[0] < 0, "morning east, afternoon west");
});


test("clampHour keeps the hour within daytime and rejects nonsense", () => {
  assert.equal(clampHour(3), 8);
  assert.equal(clampHour(21), 18);
  assert.equal(clampHour(13.5), 13.5);
  assert.equal(clampHour(12, 9, 11), 11);
  assert.equal(clampHour(NaN), 8);
});

test("sun strength is 1 at the bake elevation, near 1 high up, fades toward the horizon", () => {
  assert.ok(Math.abs(sunStrength(50, 50) - 1) < 1e-12);
  assert.ok(sunStrength(60, 50) > 1 && sunStrength(60, 50) < 1.06);
  assert.ok(sunStrength(30, 50) < 1 && sunStrength(30, 50) > 0.8);
  let prev = Infinity;
  for (let el = 60; el >= 0; el -= 1) {
    const s = sunStrength(el, 50);
    assert.ok(s > 0 && s <= prev, `monotone at ${el}`);
    prev = s;
  }
  assert.ok(sunStrength(0, 50) < 0.05, "sun on the horizon is nearly extinguished");
});

test("directionFromAngles matches the bake sun (elevation 50, azimuth 180)", () => {
  const d = directionFromAngles(180, 50);
  const bake = [0, 0.766044, 0.642788]; // manifest bakeSun.direction
  for (let k = 0; k < 3; k++) assert.ok(Math.abs(d[k] - bake[k]) < 1e-6);
});

test("a spring or autumn day: noon is at most 45 degrees, below the 50 degree bake", () => {
  assert.equal(TUNING.sun.maxElevationDeg, 45);
  assert.ok(sunAngles(12).elevationDeg < TUNING.sun.bakeElevationDeg);
});
