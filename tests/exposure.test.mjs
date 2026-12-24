import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { exposureTarget, adapt, doorway, exposureZones, zonesKey, insideExposure, zonesTarget, approachWeight } from "../src/sim/exposure.js";
import { aabbToWorld } from "../src/sim/place.js";
import { TUNING } from "../src/tuning.js";

// Brief test, with a 40x ratio and log-space blending: the relative step per 0.1 m is constant.
test("exposure blends across a doorway and stays in range (Review Focus 3)", () => {
  const I = [{ min: [0, 0, -5], max: [40, 18, 5] }];
  const out = 1, inn = 40, blend = 4;
  assert.equal(exposureTarget([-10, 1.6, 0], I, out, inn, blend), out);
  assert.equal(exposureTarget([10, 1.6, 0], I, out, inn, blend), inn);
  const maxStep = Math.log(inn / out) * 0.1 / blend + 1e-9;
  let prev = exposureTarget([-6, 1.6, 0], I, out, inn, blend);
  for (let x = -6; x <= 6; x += 0.1) {
    const v = exposureTarget([x, 1.6, 0], I, out, inn, blend);
    assert.ok(v >= out && v <= inn && v >= prev - 1e-12 && Math.abs(Math.log(v / prev)) <= maxStep);
    prev = v;
  }
  // halfway in is the geometric mean
  assert.ok(Math.abs(exposureTarget([2, 1.6, 0], I, out, inn, blend) - Math.sqrt(out * inn)) < 1e-9);
});
test("adaptation moves toward the target without overshoot", () => {
  const v = adapt(1, 2.6, 0.5, 1.2);
  assert.ok(v > 1 && v < 2.6);
  assert.ok(adapt(40, 1, 0.5, 1.2) < 40 && adapt(40, 1, 0.5, 1.2) > 1);
  assert.equal(adapt(3, 3, 0.5, 1.2), 3);
  assert.equal(adapt(1, 5, 0, 1.2), 1);
});

test("outside every box is the outside value; the floor is not a boundary", () => {
  const I = [{ min: [0, 0, -5], max: [40, 18, 5] }];
  assert.equal(exposureTarget([20, 1.6, 7], I, 2, 50, 4), 2);
  assert.equal(exposureTarget([20, 19, 0], I, 2, 50, 4), 2);
  assert.equal(exposureTarget([20, 0.2, 0], I, 2, 50, 4), 50);
});

// Real church: the blend is by distance from the doorway, so walls and the seams between
// abutting interior boxes (nave, crossing, apse) never pull the exposure toward outside.
const manifest = JSON.parse(readFileSync(new URL("../models/romanesque/manifest.json", import.meta.url)));
const placement = { pos: [14, 95] };
const door = doorway(manifest.door, manifest.interiors);
const interiors = [...manifest.interiors, door.passage].map((b) => aabbToWorld(placement, b));
const openings = [aabbToWorld(placement, door.threshold)];
const { outside, inside, blendDistance, approachDistance: approach } = TUNING.exposure;
// The ramp's shape as main.js passes it (sim/exposure.js ramp).
const shape = { hold: TUNING.exposure.holdDistance, ease: TUNING.exposure.approachEase, lead: TUNING.exposure.approachLead };
// Steepest log step per 0.1 m of the shaped ramp, for an approach of a metres and blend b: the start
// of the eased approach or the last straight run (from `lead` before the threshold to b inside).
const maxStepOf = (ratio, a, b) => {
  const t0 = a / (a + shape.hold);
  const lead = Math.min(shape.lead, a / 2);
  return Math.log(ratio) * 0.1 * Math.max((1 - t0) / (b + lead), t0 * shape.ease / (a - lead)) + 1e-9;
};
const eye = TUNING.player.eye;

test("doorway passage spans the west wall at the door; the threshold is its outer face", () => {
  const { passage, threshold } = doorway(manifest.door, manifest.interiors);
  const half = manifest.door.width / 2;
  assert.deepEqual([passage.min[0], passage.max[0]], [manifest.door.x, 0.9]);
  assert.deepEqual([passage.min[2], passage.max[2]], [manifest.door.z - half, manifest.door.z + half]);
  assert.equal(passage.max[1], 8.4, "as high as the lowest interior box it opens into");
  assert.deepEqual([threshold.min[0], threshold.max[0]], [manifest.door.x, manifest.door.x]);
});

test("walking through the Romanesque west door and out again: smooth, monotone, in range (Review Focus 3)", () => {
  assert.ok(inside / outside >= 20 && inside / outside <= 60, "calibrated ratio");
  const maxStep = maxStepOf(inside / outside, approach, blendDistance);
  // The steepest part of the shaped ramp sets the step: the straight run from the threshold to
  // blendDistance (2.5 m) inside, so the first bay of the nave is fully exposed; that gives under 8%
  // per 0.1 m, and eye adaptation keeps each frame's change far smaller (next test).
  assert.ok(Math.exp(maxStep) < 1.08, "under 8% per 0.1 m");
  for (const z of [94, 95, 96]) {
    const xs = [];
    for (let i = 0; i <= 300; i++) xs.push(0 + i * 0.1);
    let prev = null;
    for (const dir of [1, -1]) {
      for (const x of dir > 0 ? xs : [...xs].reverse()) {
        const v = exposureTarget([x, eye, z], interiors, outside, inside, blendDistance, openings, approach, shape);
        assert.ok(v >= outside && v <= inside, `in range at x=${x}`);
        if (prev !== null) {
          assert.ok(Math.abs(Math.log(v / prev)) <= maxStep, `smooth at x=${x.toFixed(1)}`);
          assert.ok(dir > 0 ? v >= prev - 1e-12 : v <= prev + 1e-12, `monotone at x=${x.toFixed(1)}`);
        }
        prev = v;
      }
      if (dir > 0) assert.equal(prev, inside, "deep in the nave is the inside value");
    }
    assert.equal(prev, outside, "back outside is the outside value");
  }
});

test("aisles, wall sides, crossing and apse read as fully inside", () => {
  const at = (x, z) => exposureTarget([x + 14, eye, z + 95], interiors, outside, inside, blendDistance, openings, approach, shape);
  for (const [x, z] of [[20, 11.4], [20, -11.4], [30, 4.8], [41.5, 0], [43, 0], [44.5, 0.5], [47.3, 0], [40.95, 4.9]]) {
    assert.equal(at(x, z), inside, `local ${x},${z}`);
  }
  assert.equal(at(-approach - 1, 0), outside, "in front of the door, beyond the approach");
  const passage = at(0.5, 0);
  assert.ok(passage > outside && passage < inside, "under the door arch, part way");
  assert.equal(at(blendDistance, 0), inside, "the nave camera (local x 5) is fully inside");
});

// Ruling R22: the blend starts approachDistance metres outside the door threshold, so a player
// standing in the doorway is already partly adapted (the static doorway frames were 60 to 81%
// near-black when the blend started at the threshold; Task 14 look check for the values).
test("the blend starts outside the door; the doorway is more than half adapted (R22)", () => {
  const at = (x, z) => exposureTarget([x + 14, eye, z + 95], interiors, outside, inside, blendDistance, openings, approach, shape);
  assert.ok(approach >= 2, "starts at least 2 m outside the threshold");
  assert.equal(at(-approach - 0.01, 0), outside, "beyond the approach is outside");
  assert.ok(at(-1, 0) > outside && at(-1, 0) < at(0, 0), "1 m outside, part way");
  assert.ok(at(-approach + 0.5, 0) > outside, "the approach reaches its full length");
  // continuous across the threshold (outside approach -> door passage)
  assert.ok(Math.abs(Math.log(at(-1e-6, 0) / at(1e-6, 0))) < 1e-5);
  const frac = (v) => Math.log(v / outside) / Math.log(inside / outside);
  assert.ok(Math.abs(frac(at(-shape.lead, 0)) - approach / (approach + shape.hold)) < 1e-9, "where the last run starts");
  assert.ok(frac(at(0.45, 0)) > 0.5, "in the middle of the door passage, more than half adapted (log)");
  // beside the door, outside the façade, the approach falls off with the distance to the doorway
  assert.equal(at(-0.5, 1.5 + approach + 0.1), outside);
  assert.ok(at(-0.5, 2.5) < at(-0.5, 0));
  // without an approach the old behaviour holds: outside the boxes is outside
  assert.equal(exposureTarget([14 - 1, eye, 95], interiors, outside, inside, blendDistance, openings), outside);
});

// The shaped approach (2026-12-06 look check): with a dark interior (inside about 125) the straight
// ramp put 30 on the sunlit door frame 1 m out (whitewash and limestone frames blown) and 9 at 4 m
// out (the Romanesque portal crushed black). The eased approach rises early and levels off before
// the door; the default shape is still the one straight ramp.
test("the approach rises early and levels off before the door; the default shape is straight", () => {
  const I = [{ min: [0, 0, -5], max: [30, 10, 5] }];
  const O = [{ min: [0, 0, -1.3], max: [0, 10, 1.3] }];
  const at = (x, inn, sh = shape) => exposureTarget([x, eye, 0], I, outside, inn, blendDistance, O, approach, sh);
  for (const inn of [inside, 125]) {
    assert.ok(at(-4, inn) >= 12, `4 m out: ${at(-4, inn).toFixed(1)}`);
    assert.ok(at(-1, inn) <= 22, `1 m out: ${at(-1, inn).toFixed(1)}`);
    assert.ok(at(-1, inn) - at(-4, inn) < at(-4, inn) - at(-approach, inn), "levels off toward the door");
    assert.equal(at(blendDistance, inn), inn, "fully inside at blendDistance");
  }
  // the default shape: one straight log ramp from `approach` out to blendDistance in
  const frac = (v) => Math.log(v / outside) / Math.log(inside / outside);
  for (const x of [-3, -1, 0, 1]) {
    const straight = (x + approach) / (approach + blendDistance);
    assert.ok(Math.abs(frac(at(x, inside, null)) - straight) < 1e-9, `straight at x=${x}`);
  }
});

// What the player sees: running (TUNING.player.run) in and out at 60 frames per second with eye
// adaptation (applied to log exposure, as in main.js), the exposure never changes by more than a
// few percent from one frame to the next, and coming out it is back near the outside value fast.
test("running through the door and out again: no frame-to-frame jump (Review Focus 3)", () => {
  const dt = 1 / 60;
  const speed = TUNING.player.run;
  let x = 0;
  let e = exposureTarget([x, eye, 95], interiors, outside, inside, blendDistance, openings, approach, shape);
  let worst = 0;
  const step = (dir) => {
    x += dir * speed * dt;
    const t = exposureTarget([x, eye, 95], interiors, outside, inside, blendDistance, openings, approach, shape);
    const next = Math.exp(adapt(Math.log(e), Math.log(t), dt, TUNING.exposure.tau)); // as main.js
    assert.ok(next >= outside - 1e-9 && next <= inside + 1e-9);
    worst = Math.max(worst, Math.abs(Math.log(next / e)));
    e = next;
  };
  while (x < 30) step(1);
  while (x > 0) step(-1);
  for (let i = 0; i < 2 * 60; i++) step(0);
  assert.ok(e < outside * 1.5, `2 s after stepping out the exposure is ${e.toFixed(2)}`);
  assert.ok(Math.exp(worst) < 1.04, `worst frame change ${(Math.exp(worst) * 100 - 100).toFixed(2)}%`);
});

// A church whose model failed shows a placeholder block; walking into it must not raise the
// exposure (there is no interior light in a placeholder).
test("only loaded churches drive exposure; a status change changes the key", () => {
  const state = (status) => ({
    id: "romanesque", status, manifest, placement,
    interiors: manifest.interiors.map((b) => aabbToWorld(placement, b)),
  });
  const failed = exposureZones([state("failed"), { id: "gothic", status: "failed", manifest: null }]);
  assert.deepEqual([failed.interiors.length, failed.openings.length], [0, 0]);
  assert.equal(exposureTarget([33, eye, 95], failed.interiors, outside, inside, blendDistance, failed.openings), outside);
  const placeholder = exposureZones([state("placeholder")]);
  assert.equal(placeholder.interiors.length, 0);
  const loaded = exposureZones([state("loaded")]);
  assert.equal(loaded.interiors.length, manifest.interiors.length + 1, "interiors plus the door passage");
  assert.equal(loaded.openings.length, 1);
  assert.equal(exposureTarget([33, eye, 95], loaded.interiors, outside, inside, blendDistance, loaded.openings), inside);
  assert.notEqual(zonesKey([state("placeholder")]), zonesKey([state("loaded")]));
  assert.equal(zonesKey([{ id: "gothic", status: "failed", manifest: null }]), "");
});

// Ruling R18: the inside exposure per church, from its interior ambient level L (the median of its
// visible interior faces, manifest.interiorAmbient written by the build): inside * (refAmbient / L)^k, clamped.
// The Romanesque is the reference (130); the Gothic, lit by far more glass, gets less exposure, but
// by less than the full ratio, so its interior still reads brighter ("walls turned to glass").
// L values: each church's manifest.interiorAmbient (R18b, written by the build).
const gothic = JSON.parse(readFileSync(new URL("../models/gothic/manifest.json", import.meta.url)));
// Each lighting mode has its own reference (sim/exposure.js insideExposure): refAmbient is the
// Romanesque's L when baked the default way (live sun); refAmbientFull is the reference for churches
// baked with all light (manifest lighting "full"), a fixed constant since 2026-12-07 (the full-light
// Romanesque's L before its blind triforium), so rebuilding one church does not move the others.
const ROM_FULL = manifest.lighting === "full";
const L_ROMANESQUE = manifest.interiorAmbient;
const L_GOTHIC = gothic.interiorAmbient;
const GOT_FULL = gothic.lighting === "full";
// the default-baked Romanesque's L (its manifest before the full-light build, 2026-11-30)
const L_ROMANESQUE_DEFAULT = 0.00102568;
const L_FULL_REFERENCE = 0.00171279;
test("TUNING.exposure references are fixed; the committed Romanesque stays near `inside`", () => {
  assert.ok(L_ROMANESQUE > 0 && L_GOTHIC > 0);
  assert.equal(TUNING.exposure.refAmbientFull, L_FULL_REFERENCE);
  const rom = insideExposure(L_ROMANESQUE, TUNING.exposure, ROM_FULL);
  // 25%: furnishings darken the measured interior a little each time (apse painting 142, painted walls 153)
  assert.ok(Math.abs(rom - TUNING.exposure.inside) < 0.25 * TUNING.exposure.inside, `Romanesque inside exposure ${rom.toFixed(1)}`);
  assert.ok(Math.abs(TUNING.exposure.refAmbient - L_ROMANESQUE_DEFAULT) / L_ROMANESQUE_DEFAULT < 0.005);
});
test("a full-light church is compared with refAmbientFull, a default one with refAmbient", () => {
  const E = TUNING.exposure;
  assert.ok(Math.abs(insideExposure(E.refAmbientFull, E, true) - E.inside) < 1e-9);
  assert.ok(Math.abs(insideExposure(E.refAmbient, E, false) - E.inside) < 1e-9);
  assert.ok(Math.abs(insideExposure(E.refAmbient, E) - E.inside) < 1e-9, "default: not full");
  const L = 0.002;
  assert.ok(Math.abs(insideExposure(L, E, true) - E.inside * Math.pow(E.refAmbientFull / L, E.ambientK)) < 1e-9);
  const z = exposureZones([rState("loaded", L_ROMANESQUE)], E);
  assert.ok(Math.abs(z.zones[0].inside - insideExposure(L_ROMANESQUE, E, ROM_FULL)) < 1e-9);
});
test("inside exposure per church (R18): reference unchanged, brighter church brighter but not blown out", () => {
  const E = TUNING.exposure;
  assert.ok(Math.abs(insideExposure(E.refAmbient, E) - E.inside) < 1e-9, "the reference church keeps TUNING.exposure.inside");
  assert.equal(insideExposure(null, E), E.inside);
  assert.equal(insideExposure(NaN, E), E.inside);
  assert.equal(insideExposure(0, E), E.inside);
  assert.ok(E.ambientK > 0 && E.ambientK < 1);
  const g = insideExposure(L_GOTHIC, E, GOT_FULL);
  assert.ok(g < E.inside && g >= E.insideMin && g <= E.insideMax);
  // exposed interior level (before tone mapping; about 1.5x in mean screen brightness, Task 10
  // screenshots): clearly brighter, but well under the raw ratio of the two levels (compared with
  // the Romanesque in the Gothic's own lighting mode)
  const L_REF = GOT_FULL ? E.refAmbientFull : E.refAmbient;
  const romanesque = insideExposure(L_REF, E, GOT_FULL) * L_REF;
  const ratio = (g * L_GOTHIC) / romanesque;
  assert.ok(ratio > 1.0 && ratio <= 3 && ratio < L_GOTHIC / L_REF, `Gothic interior ${ratio.toFixed(2)}x the Romanesque, exposed`);
  assert.ok(g / E.outside >= 4, "still well above outside");
  // clamped at both ends
  assert.equal(insideExposure(1e6, E), E.insideMin);
  assert.equal(insideExposure(1e-12, E), E.insideMax);
});

const gPlacement = { pos: [14, 235] };
const gState = (status, ambient) => ({
  id: "gothic", status, manifest: gothic, placement: gPlacement, ambient,
  interiors: gothic.interiors.map((b) => aabbToWorld(gPlacement, b)),
});
const rState = (status, ambient) => ({
  id: "romanesque", status, manifest, placement, ambient,
  interiors: manifest.interiors.map((b) => aabbToWorld(placement, b)),
});

test("each loaded church's zone carries its own inside exposure; the key follows the ambient", () => {
  const E = TUNING.exposure;
  const z = exposureZones([rState("loaded", L_ROMANESQUE), gState("loaded", L_GOTHIC)], E);
  assert.equal(z.zones.length, 2);
  assert.ok(Math.abs(z.zones[0].inside - insideExposure(L_ROMANESQUE, E, ROM_FULL)) < 1e-9);
  assert.ok(Math.abs(z.zones[1].inside - insideExposure(L_GOTHIC, E, GOT_FULL)) < 1e-9);
  const rom = zonesTarget([33 + 14, eye, 95], z.zones, E.outside, E.blendDistance, E.approachDistance, shape);
  const got = zonesTarget([40 + 14, eye, 235], z.zones, E.outside, E.blendDistance, E.approachDistance, shape);
  assert.ok(Math.abs(rom - insideExposure(L_ROMANESQUE, E, ROM_FULL)) < 1e-9, "deep in the Romanesque nave");
  assert.ok(Math.abs(got - insideExposure(L_GOTHIC, E, GOT_FULL)) < 1e-9, "deep in the Gothic nave");
  assert.equal(zonesTarget([-30, eye, 235], z.zones, E.outside, E.blendDistance, E.approachDistance, shape), E.outside);
  assert.notEqual(zonesKey([gState("loaded", null)]), zonesKey([gState("loaded", L_GOTHIC)]));
  const none = exposureZones([gState("placeholder", L_GOTHIC)], E);
  assert.deepEqual(none.zones, []);
});

test("walking through the Gothic west door and out again: smooth, monotone, in range (Review Focus 3)", () => {
  const E = TUNING.exposure;
  const { zones } = exposureZones([gState("loaded", L_GOTHIC)], E);
  const inG = zones[0].inside;
  const maxStep = maxStepOf(inG / E.outside, E.approachDistance, E.blendDistance);
  for (const z of [233.5, 235, 236.5]) {
    let prev = null;
    const xs = [];
    for (let i = 0; i <= 400; i++) xs.push(-6 + i * 0.1); // world x: road side to deep in the nave
    for (const dir of [1, -1]) {
      for (const x of dir > 0 ? xs : [...xs].reverse()) {
        const v = zonesTarget([x, eye, z], zones, E.outside, E.blendDistance, E.approachDistance, shape);
        assert.ok(v >= E.outside - 1e-9 && v <= inG + 1e-9, `in range at x=${x}`);
        if (prev !== null) {
          assert.ok(Math.abs(Math.log(v / prev)) <= maxStep, `smooth at x=${x.toFixed(1)}`);
          assert.ok(dir > 0 ? v >= prev - 1e-12 : v <= prev + 1e-12, `monotone at x=${x.toFixed(1)}`);
        }
        prev = v;
      }
      if (dir > 0) assert.ok(Math.abs(prev - inG) < 1e-9, "deep in the nave is the Gothic inside value");
    }
    assert.equal(prev, E.outside);
  }
  // aisles, the tower bay and the apse read as fully inside
  for (const [x, zl] of [[6, 0], [30, 11.4], [30, -11.4], [70, 0], [74, 1.5], [68, 6.5]]) {
    const v = zonesTarget([x + 14, eye, 235 - zl], zones, E.outside, E.blendDistance, E.approachDistance, shape);
    assert.ok(Math.abs(v - inG) < 1e-9, `local ${x},${zl}`);
  }
});

// Task 14 fix 1: the approach boost counts only while looking into the church (east, +x), so looking
// out of the doorway at the sunlit road stays near the outside exposure.
test("approach weight follows the view direction: full looking in, none looking out", () => {
  const F = TUNING.exposure.approachFacing;
  assert.equal(approachWeight(1, 0, F), 1, "east, into the church");
  assert.equal(approachWeight(-1, 0, F), 0, "west, out of the door");
  assert.equal(approachWeight(0, 1, F), 0, "sideways");
  assert.equal(approachWeight(0, 0, F), 1, "no direction");
  const mid = approachWeight(Math.cos(1.2), Math.sin(1.2), F);
  assert.ok(mid > 0 && mid < 1, "smooth in between");
  let prev = -1;
  for (let a = Math.PI; a >= 0; a -= 0.01) {
    const w = approachWeight(Math.cos(a), Math.sin(a), F);
    assert.ok(w >= prev - 1e-12 && w - Math.max(prev, 0) < 0.05, "monotone and smooth while turning toward the nave");
    prev = w;
  }
});

test("looking out of the Romanesque doorway: no approach boost, near the outside exposure", () => {
  const out = (x) => exposureTarget([x + 14, eye, 95], interiors, outside, inside, blendDistance, openings,
    approach * approachWeight(-1, 0, TUNING.exposure.approachFacing), shape);
  assert.equal(out(-2), outside, "in the porch looking out");
  const frac = (v) => Math.log(v / outside) / Math.log(inside / outside);
  assert.ok(frac(out(0.45)) < 0.25, "in the door passage looking out, under a quarter adapted (log)");
});

test("running out of the church facing the door: no frame-to-frame jump (Review Focus 3)", () => {
  const dt = 1 / 60;
  const a = approach * approachWeight(-1, 0, TUNING.exposure.approachFacing);
  let x = 30;
  let e = inside;
  let worst = 0;
  while (x > 0) {
    x -= TUNING.player.run * dt;
    const t = exposureTarget([x, eye, 95], interiors, outside, inside, blendDistance, openings, a, shape);
    const next = Math.exp(adapt(Math.log(e), Math.log(t), dt, TUNING.exposure.tau));
    worst = Math.max(worst, Math.abs(Math.log(next / e)));
    e = next;
  }
  assert.ok(Math.exp(worst) < 1.05, `worst frame change ${(Math.exp(worst) * 100 - 100).toFixed(2)}%`);
});

// Item 6: the exposure snaps only when the status of the church that contains or is nearest to the
// eye changes, not when a far church loads.
import { eyeZoneKey } from "../src/sim/exposure.js";
test("eyeZoneKey: a far church changing status does not change the key; the nearest one does", () => {
  const eyeR = [14 + 40, eye, 95]; // inside the Romanesque
  const before = eyeZoneKey(eyeR, [rState("loaded", 0.001), gState("placeholder", null)]);
  const farChanged = eyeZoneKey(eyeR, [rState("loaded", 0.001), gState("loaded", L_GOTHIC)]);
  assert.equal(farChanged, before);
  const ownChanged = eyeZoneKey(eyeR, [rState("placeholder", null), gState("placeholder", null)]);
  assert.notEqual(ownChanged, before);
  const ownAmbient = eyeZoneKey(eyeR, [rState("loaded", 0.002), gState("placeholder", null)]);
  assert.notEqual(ownAmbient, before);
});
test("eyeZoneKey: follows the eye to the other church, and is empty without churches", () => {
  const list = [rState("loaded", 0.001), gState("loaded", L_GOTHIC)];
  assert.notEqual(eyeZoneKey([14 + 40, eye, 95], list), eyeZoneKey([14 + 40, eye, 235], list));
  assert.equal(eyeZoneKey([0, eye, 0], []), "");
  assert.equal(eyeZoneKey([0, eye, 0], [{ id: "x", manifest: null, status: "failed", placement }]), "");
});

// Doorways other than the west door (manifest.sideDoors): each has its own threshold and inward
// direction, so walking in through any of them blends the exposure as the west door does (R22).
test("doorway: the passage runs from the threshold along the door's inward direction", () => {
  const I = [{ min: [2, 0, -10], max: [30, 12, 10] }, { min: [-30, 0, -10], max: [-2, 9, 10] }];
  const west = doorway({ x: 0, z: 0, width: 4 }, I);
  assert.deepEqual(west.passage, { min: [0, 0, -2], max: [2, 12, 2] });
  assert.deepEqual(west.threshold.inward, [1, 0, 0], "the west door's way in is +x");
  const east = doorway({ x: 0, z: 0, width: 4, inward: [-1, 0, 0] }, I);
  assert.deepEqual(east.passage, { min: [-2, 0, -2], max: [0, 9, 2] });
  assert.deepEqual([east.threshold.min[0], east.threshold.max[0]], [0, 0]);
  assert.deepEqual(east.threshold.inward, [-1, 0, 0]);
  const J = [{ min: [-10, 0, 3], max: [10, 8, 20] }];
  const north = doorway({ x: 1, z: 1, width: 2, inward: [0, 0, 1] }, J);
  assert.deepEqual(north.passage, { min: [0, 0, 1], max: [2, 8, 3] });
  assert.deepEqual([north.threshold.min[2], north.threshold.max[2]], [1, 1]);
});

test("approach weight is measured against each doorway's inward direction", () => {
  const F = TUNING.exposure.approachFacing;
  assert.equal(approachWeight(1, 0, F), approachWeight(1, 0, F, [1, 0, 0]), "default: the west door's +x");
  assert.equal(approachWeight(0, 1, F, [0, 0, 1]), 1, "looking in through a door facing -z");
  assert.equal(approachWeight(0, -1, F, [0, 0, 1]), 0, "looking out of it");
  assert.equal(approachWeight(1, 0, F, [0, 0, 1]), 0, "sideways to it");
  for (let a = 0; a < 6.3; a += 0.3) {
    const [dx, dz] = [Math.cos(a), Math.sin(a)];
    assert.ok(Math.abs(approachWeight(dx, dz, F, [-1, 0, 0]) - approachWeight(-dx, -dz, F)) < 1e-12);
  }
});

test("per-opening approach: each doorway gets the approach of its own view weight", () => {
  const I = [{ min: [0, 0, -20], max: [40, 18, 20] }];
  const ops = [
    { min: [0, 0, -2], max: [0, 18, 2], inward: [1, 0, 0] },
    { min: [40, 0, -2], max: [40, 18, 2], inward: [-1, 0, 0] },
  ];
  const out = 2, inn = 50, blend = 2.5, A = 5;
  const F = TUNING.exposure.approachFacing;
  const look = (dx) => (o) => A * approachWeight(dx, 0, F, o.inward);
  // looking east: the west door's approach applies, the east door's does not
  assert.ok(exposureTarget([-2, 1.6, 0], I, out, inn, blend, ops, look(1)) > out);
  assert.equal(exposureTarget([42, 1.6, 0], I, out, inn, blend, ops, look(1)), out);
  // looking west: the other way round
  assert.equal(exposureTarget([-2, 1.6, 0], I, out, inn, blend, ops, look(-1)), out);
  assert.ok(exposureTarget([42, 1.6, 0], I, out, inn, blend, ops, look(-1)) > out);
  // a function returning the same number as a plain approach gives the same targets
  for (const x of [-6, -3, -0.5, 0, 0.5, 1.5, 3, 20, 39, 41, 44]) {
    const p = [x, 1.6, 0.7];
    assert.equal(exposureTarget(p, I, out, inn, blend, ops, () => A), exposureTarget(p, I, out, inn, blend, ops, A));
  }
});

test("the Gothic manifest lists its two side portals, into the tower halls", () => {
  assert.equal(gothic.sideDoors.length, 2);
  for (const d of gothic.sideDoors) {
    assert.deepEqual(d.inward, [1, 0, 0], "west portals: the way in is east");
    assert.equal(d.x, gothic.door.x);
    assert.ok(Math.abs(Math.abs(d.z) - 12) < 1e-9 && d.width === 3);
  }
  const { zones } = exposureZones([gState("loaded", L_GOTHIC)], TUNING.exposure);
  assert.equal(zones[0].openings.length, 3, "the west door and the two side portals");
  assert.equal(zones[0].interiors.length, gothic.interiors.length + 3, "interiors plus three door passages");
  for (const d of gothic.sideDoors) {
    const { passage } = doorway(d, gothic.interiors);
    assert.deepEqual([passage.min[0], passage.max[0]], [0, 1], "through the 2 m west wall into the hall");
    assert.deepEqual([passage.min[2], passage.max[2]], [d.z - 1.5, d.z + 1.5]);
  }
});

// The exposure along a side portal's axis, looking in (east) or out (west), world coordinates.
function sideWalk(zl, lookDx) {
  const E = TUNING.exposure;
  const { zones } = exposureZones([gState("loaded", L_GOTHIC)], E);
  const approach = (o) => E.approachDistance * approachWeight(lookDx, 0, E.approachFacing, o.inward);
  return { zones, at: (xl, z = zl) => zonesTarget([xl + 14, eye, 235 + z], zones, E.outside, E.blendDistance, approach, shape) };
}

test("walking in through each Gothic side portal and out again: smooth, monotone, as through the west door (R22)", () => {
  const E = TUNING.exposure;
  for (const zc of [-12, 12]) {
    const { zones, at } = sideWalk(zc, 1);
    const inG = zones[0].inside;
    const maxStep = maxStepOf(inG / E.outside, E.approachDistance, E.blendDistance);
    const main = sideWalk(0, 1).at;
    for (const dz of [-1.2, 0, 1.2]) {
      const z = zc + dz;
      let prev = null;
      const xs = [];
      for (let i = 0; i <= 400; i++) xs.push(-20 + i * 0.1); // local x: the road to deep in the aisle
      for (const dir of [1, -1]) {
        for (const x of dir > 0 ? xs : [...xs].reverse()) {
          const v = at(x, z);
          assert.ok(v >= E.outside - 1e-9 && v <= inG + 1e-9, `in range at x=${x}`);
          if (prev !== null) {
            assert.ok(Math.abs(Math.log(v / prev)) <= maxStep, `smooth at x=${x.toFixed(1)}, z=${z}`);
            assert.ok(dir > 0 ? v >= prev - 1e-12 : v <= prev + 1e-12, `monotone at x=${x.toFixed(1)}, z=${z}`);
          }
          prev = v;
        }
        if (dir > 0) assert.ok(Math.abs(prev - inG) < 1e-9, "deep in the aisle is the Gothic inside value");
      }
      assert.equal(prev, E.outside);
    }
    // the same profile as through the west door, from the road to the end of the passage
    for (let x = -8; x <= 2.5; x += 0.25) assert.ok(Math.abs(at(x, zc) - main(x, 0)) < 1e-9, `x=${x}`);
    // the tower hall and the arch into the aisle read as fully inside
    const s = Math.sign(zc);
    for (const [x, z] of [[4, zc], [6.5, zc + s * 3], [8.2, s * 11.7], [12, s * 11.4]]) {
      assert.ok(Math.abs(at(x, z) - inG) < 1e-9, `local ${x},${z}`);
    }
  }
});

test("looking out of a Gothic side portal: no approach boost, near the outside exposure", () => {
  const E = TUNING.exposure;
  for (const zc of [-12, 12]) {
    const { zones, at } = sideWalk(zc, -1);
    const frac = (v) => Math.log(v / E.outside) / Math.log(zones[0].inside / E.outside);
    assert.equal(at(-2), E.outside, "in front of the portal looking out");
    assert.ok(frac(at(0.45)) < 0.25, "in the portal looking out, under a quarter adapted (log)");
  }
});

test("running in through a Gothic side portal and out facing the door: no frame-to-frame jump", () => {
  const E = TUNING.exposure;
  const dt = 1 / 60;
  for (const zc of [-12, 12]) {
    for (const [from, to, lookDx] of [[-20, 30, 1], [30, -20, -1]]) {
      const { zones, at } = sideWalk(zc, lookDx);
      let x = from;
      let e = at(x);
      let worst = 0;
      while (lookDx > 0 ? x < to : x > to) {
        x += lookDx * TUNING.player.run * dt;
        const next = Math.exp(adapt(Math.log(e), Math.log(at(x)), dt, E.tau));
        assert.ok(next >= E.outside - 1e-9 && next <= zones[0].inside + 1e-9);
        worst = Math.max(worst, Math.abs(Math.log(next / e)));
        e = next;
      }
      assert.ok(Math.exp(worst) < 1.05, `worst frame change ${(Math.exp(worst) * 100 - 100).toFixed(2)}%`);
    }
  }
});
