import test from "node:test";
import assert from "node:assert/strict";
import { interiorMix, surfaceFor, reverbDecay, audioMix, createStepTracker, advanceSteps } from "../src/sim/audio.js";
import { TUNING } from "../src/tuning.js";

const A = TUNING.audio;

const church = {
  id: "test",
  status: "loaded",
  bounds: { min: [-2, 0, -10], max: [40, 20, 10] },
  interiors: [{ min: [0, 0, -8], max: [36, 16, 8] }],
};

test("interiorMix is 0 far outside, 0.5 at the doorway boundary, and 1 deep inside", () => {
  assert.equal(interiorMix([-10, 1.65, 0], [church], 3, 1.5), 0);
  assert.ok(Math.abs(interiorMix([-0.75, 1.65, 0], [church], 3, 1.5) - 0.25) < 1e-6);
  assert.ok(Math.abs(interiorMix([0, 1.65, 0], [church], 3, 1.5) - 0.5) < 1e-6);
  assert.ok(Math.abs(interiorMix([1.5, 1.65, 0], [church], 3, 1.5) - 0.75) < 1e-6);
  assert.equal(interiorMix([10, 1.65, 0], [church], 3, 1.5), 1);
});

test("interiorMix ignores unloaded or placeholder churches", () => {
  const pending = { ...church, status: "pending" };
  assert.equal(interiorMix([10, 1.65, 0], [pending], 3, 1.5), 0);
});

test("surfaceFor returns stone inside church bounds and gravel outside", () => {
  assert.equal(surfaceFor([-10, 1.65, 0], [church]), "gravel");
  assert.equal(surfaceFor([-1, 1.65, 0], [church]), "stone");
  assert.equal(surfaceFor([10, 1.65, 0], [church]), "stone");
});

test("reverbDecay scales with interior volume and clamps to [reverbMin, reverbMax]", () => {
  const small = [{ min: [0, 0, 0], max: [4, 4, 4] }];
  const medium = [{ min: [0, 0, 0], max: [30, 15, 20] }];
  const huge = [{ min: [0, 0, 0], max: [100, 40, 50] }];
  assert.equal(reverbDecay([], A), A.reverbMin);
  assert.equal(reverbDecay(small, A), A.reverbMin);
  const mid = reverbDecay(medium, A);
  assert.ok(mid > A.reverbMin && mid < A.reverbMax);
  assert.equal(reverbDecay(huge, A), A.reverbMax);
});

test("audioMix crossfades wind out and room tone, reverb and music in", () => {
  const out = audioMix(0, A);
  const inn = audioMix(1, A);
  assert.equal(out.windGain, A.windGain);
  assert.equal(out.roomGain, 0);
  assert.equal(out.reverbWet, A.reverbWetOutside);
  assert.equal(out.musicGain, A.musicGainOutside);
  assert.ok(Math.abs(out.musicCutoff - A.musicFilterOutside) < 1e-6);
  assert.equal(inn.windGain, 0);
  assert.equal(inn.roomGain, A.roomGain);
  assert.equal(inn.reverbWet, A.reverbWetInside);
  assert.equal(inn.musicGain, A.musicGainInside);
  assert.ok(Math.abs(inn.musicCutoff - A.musicFilterInside) < 1e-6);
});

test("advanceSteps triggers footsteps at stride intervals and resets cleanly when stopped", () => {
  let t = createStepTracker();
  let r = advanceSteps(t, 0.4, 0.3, false, A);
  assert.equal(r.stepped, false);
  t = r.tracker;
  r = advanceSteps(t, 0.4, 0.3, false, A);
  assert.equal(r.stepped, true);
  assert.equal(r.index, 1);
  t = r.tracker;
  // Standing still does not step.
  r = advanceSteps(t, 0, 0.5, false, A);
  assert.equal(r.stepped, false);
});
