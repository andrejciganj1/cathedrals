import { test } from "node:test";
import assert from "node:assert/strict";
import { TUNING } from "../src/tuning.js";
import { stepPlayer, look, eyeHeight } from "../src/sim/player.js";

test("a given walking speed replaces player.walk, but not the run", () => {
  const s = stepPlayer({ x: 0, z: 0, yaw: 0, pitch: 0 }, new Set(["forward"]), 1, [], 2.5);
  assert.ok(Math.abs(s.z + 2.5) < 1e-9);
  const r = stepPlayer({ x: 0, z: 0, yaw: 0, pitch: 0 }, new Set(["forward", "run"]), 1, [], 2.5);
  assert.ok(Math.abs(r.z + 10) < 1e-9);
});

test("walks 1.4 m/s forward along -z at yaw 0; diagonal is not faster", () => {
  const s = stepPlayer({ x: 0, z: 0, yaw: 0, pitch: 0 }, new Set(["forward"]), 1, []);
  assert.ok(Math.abs(s.z + 1.4) < 1e-9);
  const d = stepPlayer({ x: 0, z: 0, yaw: 0, pitch: 0 }, new Set(["forward", "left"]), 1, []);
  assert.ok(Math.abs(Math.hypot(d.x, d.z) - 1.4) < 1e-9);
  assert.ok(d.x < 0, "left at yaw 0 is -x");
});
test("run is faster; yaw turns the walking direction", () => {
  const r = stepPlayer({ x: 0, z: 0, yaw: 0, pitch: 0 }, new Set(["forward", "run"]), 1, []);
  assert.ok(Math.abs(r.z + TUNING.player.run) < 1e-9);
  assert.ok(TUNING.player.run > TUNING.player.walk);
  const y = stepPlayer({ x: 0, z: 0, yaw: Math.PI / 2, pitch: 0 }, new Set(["forward"]), 1, []);
  assert.ok(Math.abs(y.x + 1.4) < 1e-9 && Math.abs(y.z) < 1e-9, "positive yaw turns left: faces -x");
});
test("opposite keys cancel; walls stop the player", () => {
  const s = stepPlayer({ x: 0, z: 0, yaw: 0, pitch: 0 }, new Set(["forward", "back"]), 1, []);
  assert.equal(s.x, 0); assert.equal(s.z, 0);
  const w = stepPlayer({ x: 0, z: 0, yaw: 0, pitch: 0 }, new Set(["forward"]), 1, [{ x0: -5, x1: 5, z0: -3, z1: -1 }]);
  assert.ok(w.z >= -0.7 - 1e-9);
});
test("look: mouse right turns right, pitch clamps", () => {
  const a = look({ x: 0, z: 0, yaw: 0, pitch: 0 }, 100, 0, 0.01);
  assert.ok(a.yaw < 0);
  const b = look({ x: 0, z: 0, yaw: 0, pitch: 0 }, 0, -1e6, 0.01);
  assert.equal(b.pitch, 1.45);
  const c = look({ x: 0, z: 0, yaw: 0, pitch: 0 }, 0, 1e6, 0.01);
  assert.equal(c.pitch, -1.45);
});
test("steps up onto a raised floor; the eye eases up after it", () => {
  const steps = [{ x0: -2, x1: 2, z0: -10, z1: -1, top: 0.2 }];
  let s = { x: 0, z: 0, yaw: 0, pitch: 0 };
  assert.equal(eyeHeight(s), TUNING.player.eye, "no floor: the ground");
  s = stepPlayer(s, new Set(["forward"]), 1, steps);
  assert.equal(s.floor, 0.2);
  assert.ok(s.y > 0 && s.y <= 0.2);
  for (let i = 0; i < 60; i++) s = stepPlayer(s, new Set(), 1 / 60, steps);
  assert.equal(s.y, 0.2, "settles on the floor while standing still");
  assert.equal(eyeHeight(s), 0.2 + TUNING.player.eye);
});
test("a rise above stepUp stops the player", () => {
  const w = stepPlayer({ x: 0, z: 0, yaw: 0, pitch: 0 }, new Set(["forward"]), 1,
    [{ x0: -5, x1: 5, z0: -3, z1: -1, top: TUNING.player.stepUp + 0.01 }]);
  assert.ok(w.z >= -0.7 - 1e-9);
  assert.equal(w.floor, 0);
});
test("jump launches upward, arcs under gravity, and lands cleanly on the floor", () => {
  let s = { x: 0, z: 0, yaw: 0, pitch: 0 };
  s = stepPlayer(s, new Set(["jump"]), 1 / 60, []);
  assert.ok(s.airborne && s.y > 0 && s.vy > 0, "rises on jump");
  let peak = s.y;
  let landed = false;
  for (let i = 0; i < 120; i++) {
    s = stepPlayer(s, new Set(), 1 / 60, []);
    if (s.y > peak) peak = s.y;
    if (s.landed) { landed = true; break; }
  }
  assert.ok(peak > 0.6 && peak < 0.85, `reasonable jump peak (${peak})`);
  assert.ok(landed, "lands back on floor");
  assert.equal(s.y, 0);
  assert.equal(s.vy, 0);
  assert.equal(s.airborne, false);
});
test("jumping can hop onto a low bench (0.45 m) but cannot clear a 1.1 m parapet", () => {
  const bench = [{ x0: -2, x1: 2, z0: -3, z1: -0.6, top: 0.45 }];
  let s = { x: 0, z: 0, yaw: 0, pitch: 0 };
  s = stepPlayer(s, new Set(["jump", "forward"]), 1 / 60, bench);
  for (let i = 0; i < 40; i++) s = stepPlayer(s, new Set(["forward"]), 1 / 60, bench);
  assert.equal(s.floor, 0.45, "lands on the bench");

  const parapet = [{ x0: -2, x1: 2, z0: -3, z1: -0.6, top: 1.1 }];
  let p = { x: 0, z: 0, yaw: 0, pitch: 0 };
  p = stepPlayer(p, new Set(["jump", "forward"]), 1 / 60, parapet);
  for (let i = 0; i < 40; i++) p = stepPlayer(p, new Set(["forward"]), 1 / 60, parapet);
  assert.ok(p.z >= -0.6 + TUNING.player.radius - 1e-6, "blocked by 1.1 m parapet");
  assert.equal(p.floor, 0);
});

test("walking down a stair eases from tread to tread: never airborne, no landing", () => {
  // five treads of 0.2 m rise, 0.3 m going, descending toward -z
  const stair = [0, 1, 2, 3, 4].map((i) => ({ x0: -1, x1: 1, z0: -0.3 * (i + 1), z1: -0.3 * i, top: 1.0 - 0.2 * i }));
  let s = { x: 0, z: -0.15, yaw: 0, pitch: 0, floor: 1.0, y: 1.0 };
  let airborne = 0;
  let landings = 0;
  for (let i = 0; i < 120; i++) {
    s = stepPlayer(s, new Set(["forward"]), 1 / 60, stair);
    if (s.airborne) airborne++;
    if (s.landed) landings++;
  }
  assert.ok(s.z < -1.6, "walked off the stair");
  assert.equal(s.floor, 0);
  assert.equal(airborne, 0);
  assert.equal(landings, 0);
});

test("a jump does not land on a 12 cm handrail beside the player", () => {
  const rail = [{ x0: -2, x1: 2, z0: -0.55, z1: -0.43, top: 0.85 }];
  let s = { x: 0, z: 0, yaw: 0, pitch: 0 };
  s = stepPlayer(s, new Set(["jump", "forward"]), 1 / 60, rail);
  for (let i = 0; i < 10; i++) s = stepPlayer(s, new Set(["forward"]), 1 / 60, rail);
  for (let i = 0; i < 90; i++) s = stepPlayer(s, new Set(), 1 / 60, rail);
  assert.equal(s.floor, 0, "not standing on the rail");
  assert.equal(s.airborne, false);
});

test("a jump stops under a slab above: the head stays below its underside", () => {
  const slab = [{ x0: -2, x1: 2, z0: -2, z1: 2, bottom: 2.1, top: 2.3 }];
  let s = { x: 0, z: 0, yaw: 0, pitch: 0 };
  s = stepPlayer(s, new Set(["jump"]), 1 / 60, slab);
  let peak = 0;
  for (let i = 0; i < 90; i++) {
    s = stepPlayer(s, new Set(), 1 / 60, slab);
    peak = Math.max(peak, s.y);
  }
  assert.ok(peak <= 2.1 - TUNING.player.headroom + 1e-9, `peak ${peak}`);
  assert.equal(s.y, 0);
});

test("a jump lands with its impact speed", () => {
  let s = stepPlayer({ x: 0, z: 0, yaw: 0, pitch: 0 }, new Set(["jump"]), 1 / 60, []);
  while (!s.landed) s = stepPlayer(s, new Set(), 1 / 60, []);
  assert.ok(s.impact > 3.5 && s.impact < 4.6, `impact ${s.impact}`);
});

test("an analog axis (the touch stick) walks in its direction at its own speed", () => {
  const s = stepPlayer({ x: 0, z: 0, yaw: 0, pitch: 0 }, new Set(), 1, [], 1.4, { f: 0.5, l: 0, speed: 2 });
  assert.ok(Math.abs(s.z + 2) < 1e-9 && Math.abs(s.x) < 1e-9, "forward along -z at 2 m/s");
  const r = stepPlayer({ x: 0, z: 0, yaw: 0, pitch: 0 }, new Set(), 1, [], 1.4, { f: 0, l: -1, speed: 3 });
  assert.ok(Math.abs(r.x - 3) < 1e-9 && Math.abs(r.z) < 1e-9, "to the right along +x");
  const n = stepPlayer({ x: 0, z: 0, yaw: 0, pitch: 0 }, new Set(), 1, [], 1.4, null);
  assert.deepEqual([n.x, n.z], [0, 0]);
});
