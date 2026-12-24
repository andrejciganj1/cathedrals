import { test } from "node:test";
import assert from "node:assert/strict";
import { previewChanged } from "../src/sim/preview.js";

const m = (builtAt) => ({ builtAt });

test("same builds: no reload", () => {
  assert.equal(previewChanged([m(1), m(2)], [m(1), m(2)]), false);
});
test("a rebuilt church reloads", () => {
  assert.equal(previewChanged([m(1), m(2)], [m(1), m(3)]), true);
});
test("a church whose first build lands after page load reloads", () => {
  assert.equal(previewChanged([m(1), null], [m(1), m(5)]), true);
});
test("a manifest that cannot be read now (mid-write, removed) does not reload", () => {
  assert.equal(previewChanged([m(1), m(2)], [m(1), null]), false);
  assert.equal(previewChanged([null], [null]), false);
});
