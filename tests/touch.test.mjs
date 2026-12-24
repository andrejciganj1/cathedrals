import { test } from "node:test";
import assert from "node:assert/strict";
import { touchState, touchDown, touchMove, touchUp, touchStick, touchAxis, stickSpeed, fitFov } from "../src/sim/touch.js";

const T = { stickShare: 0.45, stickRadius: 50, stickDead: 0.05, runFrom: 0.75, tapTime: 0.25, slop: 10, walk: 2.5 };
const W = 800;

test("a finger on the left of the screen is the stick: up walks forward, sideways strafes, clamped at the rim", () => {
  const s = touchState();
  assert.equal(touchDown(s, 1, 100, 300, 0, W, T), "stick");
  assert.equal(touchAxis(s, T), null, "nothing until it is pushed");
  assert.deepEqual(touchMove(s, 1, 100, 275, T), { dx: 0, dy: 0 }, "the stick finger does not look");
  assert.deepEqual(touchAxis(s, T), { f: 0.5, l: -0, mag: 0.5 });
  touchMove(s, 1, 300, 300, T); // far to the right: clamped to the radius
  const a = touchAxis(s, T);
  assert.ok(Math.abs(a.l + 1) < 1e-9 && Math.abs(a.f) < 1e-9 && a.mag === 1);
  assert.deepEqual(touchStick(s), { x: 100, y: 300, dx: 50, dy: 0 });
  touchMove(s, 1, 101, 301, T);
  assert.equal(touchAxis(s, T), null, "within the dead zone");
  touchUp(s, 1, 2, T);
  assert.equal(touchStick(s), null);
  assert.equal(touchAxis(s, T), null);
});

test("a finger on the right looks; stick and look work together, a third finger does nothing", () => {
  const s = touchState();
  assert.equal(touchDown(s, 1, 600, 200, 0, W, T), "look");
  assert.deepEqual(touchMove(s, 1, 630, 190, T), { dx: 30, dy: -10 });
  assert.equal(touchDown(s, 2, 100, 300, 0.1, W, T), "stick");
  touchMove(s, 2, 100, 250, T);
  assert.equal(touchAxis(s, T).f, 1);
  assert.deepEqual(touchMove(s, 1, 640, 190, T), { dx: 10, dy: 0 });
  assert.equal(touchDown(s, 3, 700, 100, 0.2, W, T), null);
  assert.deepEqual(touchMove(s, 3, 750, 100, T), { dx: 0, dy: 0 });
  assert.deepEqual(touchUp(s, 3, 0.3, T), { tap: false });
  touchUp(s, 1, 1, T);
  assert.equal(touchAxis(s, T).f, 1, "lifting the look finger keeps walking");
  assert.equal(touchDown(s, 4, 50, 50, 1.1, W, T), "look", "a second finger on the left looks while the stick is held");
});

test("a short touch that barely moved is a tap, on either side; a long, moved or cancelled one is not", () => {
  for (const x of [100, 600]) {
    let s = touchState();
    touchDown(s, 1, x, 100, 0, W, T);
    touchMove(s, 1, x + 4, 103, T);
    assert.deepEqual(touchUp(s, 1, 0.15, T), { tap: true });
    s = touchState();
    touchDown(s, 1, x, 100, 0, W, T);
    assert.deepEqual(touchUp(s, 1, 0.4, T), { tap: false });
    s = touchState();
    touchDown(s, 1, x, 100, 0, W, T);
    touchMove(s, 1, x + 30, 100, T);
    touchMove(s, 1, x, 100, T);
    assert.deepEqual(touchUp(s, 1, 0.1, T), { tap: false });
    s = touchState();
    touchDown(s, 1, x, 100, 0, W, T);
    assert.deepEqual(touchUp(s, 1, 0.1, T, true), { tap: false });
  }
});

test("the stick's speed rises to the walking speed at runFrom and to the running speed at the rim", () => {
  assert.equal(stickSpeed(0, T, 10), 0);
  assert.equal(stickSpeed(0.75, T, 10), 2.5);
  assert.equal(stickSpeed(1, T, 10), 10);
  assert.ok(stickSpeed(0.4, T, 10) < 2.5 && stickSpeed(0.9, T, 10) > 2.5);
});

test("fitFov keeps the tuned fov on a landscape screen and widens it in portrait", () => {
  assert.equal(fitFov(70, 16 / 9, 60, 100), 70);
  const portrait = fitFov(70, 0.5, 60, 100);
  assert.ok(portrait > 70 && portrait <= 100);
  const h = (2 * Math.atan(Math.tan((portrait * Math.PI) / 360) * 0.5) * 180) / Math.PI;
  assert.ok(Math.abs(h - 60) < 1e-9 || portrait === 100);
  assert.equal(fitFov(70, 0.2, 60, 100), 100);
});
