import { test } from "node:test";
import assert from "node:assert/strict";
import { coordsText } from "../src/sim/coords.js";

test("the view readout names the period and light and gives a ?view= value", () => {
  const t = coordsText({ period: "gothic", light: "night", eye: [-45, 1.65, 0.004], dir: [1, 0, 0] });
  assert.equal(t, "gothic night\nview=-45.00,1.65,0.00,-35.00,1.65,0.00");
  const v = coordsText({ period: "baroque", light: "day", eye: [0, 1.65, 0], dir: [0, 0.6, -0.8] }).split("view=")[1].split(",").map(Number);
  assert.deepEqual(v, [0, 1.65, 0, 0, 7.65, -8]);
  assert.ok(!coordsText({ period: "x", light: "day", eye: [-0.001, 0, 0], dir: [0, 0, -1] }).includes("-0.00"));
});
