import { test } from "node:test";
import assert from "node:assert/strict";
import { actionFor } from "../src/sim/keys.js";

test("AZERTY: physical W position reports code KeyW and walks forward", () => {
  assert.equal(actionFor("KeyW"), "forward"); // AZERTY key "z" sends code "KeyW"
  assert.equal(actionFor("KeyZ"), null); // AZERTY key "w" must not walk
  assert.equal(actionFor("KeyA"), "left"); // AZERTY key "q"
});
test("all mapped codes", () => {
  const m = { KeyS: "back", KeyD: "right", ArrowUp: "forward", ArrowDown: "back", ArrowLeft: "left", ArrowRight: "right",
    ShiftLeft: "run", ShiftRight: "run", KeyE: "interact", KeyT: "timeline" };
  for (const [c, a] of Object.entries(m)) assert.equal(actionFor(c), a);
  assert.equal(actionFor(undefined), null);
  assert.equal(actionFor("toString"), null);
});
test("the sun does not move: the bracket keys do nothing", () => {
  assert.equal(actionFor("BracketLeft"), null);
  assert.equal(actionFor("BracketRight"), null);
});
