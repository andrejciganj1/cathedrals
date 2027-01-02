import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { TUNING } from "../src/tuning.js";
import { pickLight, nightState, nightMismatch, withLight, nightExposure, applyNight, lightSearch } from "../src/sim/light.js";
import { insideExposure } from "../src/sim/exposure.js";

const N = TUNING.night;
const CD = TUNING.candles.intensity;
const luma = ([r, g, b]) => 0.2126 * r + 0.7152 * g + 0.0722 * b;

test("pickLight: day unless the period has a night and the address asks for it", () => {
  assert.deepEqual(pickLight({}, N, true), { id: "day" });
  assert.deepEqual(pickLight({ url: "night" }, N, false), { id: "day" });
  assert.deepEqual(pickLight({ url: "dusk" }, N, true), { id: "day" });
  assert.deepEqual(pickLight({ url: "Night" }, N, true), { id: "night", look: N.look, set: `night_${N.look}` });
  assert.deepEqual(pickLight({ url: "night", look: "MOONLIT" }, N, true), { id: "night", look: "moonlit", set: "night_moonlit" });
  assert.deepEqual(pickLight({ url: "night", look: "nope" }, N, true).look, N.look);
});

test("the default look is one of the looks, and each look has what the page reads", () => {
  assert.ok(N.looks[N.look]);
  for (const [k, L] of Object.entries(N.looks)) {
    for (const key of ["moonLux", "outside", "inside", "refAmbient", "insideMin", "insideMax", "flame", "windows"]) assert.ok(L[key] > 0, `${k}.${key}`);
    assert.equal(L.fog.length, 3);
  }
});

test("nightState: one lux is one candela at a metre; the sky is its share of the level moonlight", () => {
  const s = nightState(N, CD, "moonlit");
  assert.equal(s.moon, N.looks.moonlit.moonLux * CD);
  const level = s.moon * Math.sin((N.moon.elevationDeg * Math.PI) / 180);
  assert.ok(Math.abs(luma(s.sky) / (level * luma(N.moon.color)) - N.skyShare) < 1e-9);
  s.open.forEach((v, i) => assert.ok(Math.abs(v - (s.sky[i] + level * N.moon.color[i])) < 1e-12));
  assert.ok(Math.abs(Math.hypot(...s.direction) - 1) < 1e-9);
  assert.ok(s.direction[1] > 0, "the moon is above the horizon");
  assert.equal(s.fire.lantern, N.lantern * CD);
});

const NIGHT_AMBIENT = { moonlit: 1.18914e-5 }; // the Romanesque's interiorAmbient per look

test("the Romanesque's baked night is the page's night", () => {
  const m = JSON.parse(readFileSync(new URL("../models/romanesque/manifest.json", import.meta.url), "utf8"));
  assert.ok(m.night, "the Romanesque has a night");
  for (const look of Object.keys(N.looks)) {
    assert.deepEqual(nightMismatch(m.night, nightState(N, CD, look)), []);
    const shown = withLight(m, pickLight({ url: "night", look }, N, true));
    assert.equal(shown.lightSet, `night_${look}`);
    assert.equal(shown.apron.mesh, "romanesque_apron_night");
    assert.deepEqual(shown.otherAprons, ["romanesque_apron"]);
    for (const v of Object.values(shown.lightmaps)) assert.match(v.file, new RegExp(`^lightmaps/night_${look}/`));
    // the Romanesque's night brightness inside stays what was last looked at (the bake of 2026-12-23:
    // 1.35 x refAmbient, with the painted cross in place of the veiled one beside the beam's lamps).
    // refAmbient itself is a fixed constant: moving it shifts every other church's night exposure.
    assert.ok(Math.abs(shown.interiorAmbient / NIGHT_AMBIENT[look] - 1) < 0.15, `${look}: interior ambient ${shown.interiorAmbient}`);
    const e = insideExposure(shown.interiorAmbient, nightExposure(TUNING.exposure, N.looks[look]), true);
    assert.ok(e > N.looks[look].insideMin && e < N.looks[look].insideMax, `${look}: inside exposure ${e}`);
  }
  // by day nothing changes but the hidden night apron
  const day = withLight(m, { id: "day" });
  assert.equal(day.lightmaps, m.lightmaps);
  assert.equal(day.apron, m.apron);
  assert.deepEqual(day.otherAprons, ["romanesque_apron_night"]);
});

test("nightMismatch names what differs", () => {
  const s = nightState(N, CD, "moonlit");
  const baked = { moon: { direction: s.direction, color: s.color }, fire: { color: s.fire.color }, looks: { moonlit: { moon: s.moon * 2, sky: s.sky } } };
  assert.equal(nightMismatch(baked, s).length, 1);
  assert.match(nightMismatch({ looks: {} }, s)[0], /no night look/);
});

test("withLight: a church without the set keeps its day light", () => {
  const m = { lightmaps: { a: 1 }, apron: { mesh: "x_apron" }, interiorAmbient: 2 };
  assert.equal(withLight(m, { id: "night", look: "moonlit", set: "night_moonlit" }), m);
  assert.equal(withLight(m, { id: "day" }), m);
});

test("nightExposure leaves the day's exposure alone", () => {
  const before = JSON.stringify(TUNING.exposure);
  const E = nightExposure(TUNING.exposure, N.looks.moonlit);
  assert.equal(E.outside, N.looks.moonlit.outside);
  assert.equal(E.refAmbientFull, N.looks.moonlit.refAmbient);
  assert.equal(E.tau, TUNING.exposure.tau);
  assert.equal(JSON.stringify(TUNING.exposure), before);
});

test("applyNight: the open ground's constant sky light becomes the night sky's", () => {
  const T = structuredClone(TUNING);
  const s = nightState(N, CD, "moonlit");
  const glow = T.glass.paneGlow;
  applyNight(T, s);
  T.sky.groundTint.forEach((t, i) => assert.ok(Math.abs(t * T.sky.groundIrradiance - s.sky[i]) < 1e-12));
  assert.ok(Math.max(...T.sky.groundTint) <= 1);
  assert.ok(T.glass.paneGlow < glow * 0.01);
});

test("lightSearch sets or drops ?light, keeping flags bare", () => {
  assert.equal(lightSearch("?debug&period=romanesque", "night"), "?debug&period=romanesque&light=night");
  assert.equal(lightSearch("?debug&light=night&period=gothic", "day"), "?debug&period=gothic");
  assert.equal(lightSearch("?light=night", "night"), "?light=night");
  assert.equal(lightSearch("", "day"), "");
});

test("a room has its own ambient by night", () => {
  const m = { rooms: [{ id: "crypt", ambient: 1 }], apron: { mesh: "a" }, lightSets: { n: { apron: { mesh: "b" }, lightmaps: {}, interiorAmbient: 2, rooms: { crypt: 3 } } } };
  assert.equal(withLight(m, { id: "night", set: "n" }).rooms[0].ambient, 3);
  assert.equal(withLight(m, { id: "day" }).rooms[0].ambient, 1);
});
