// createOverlay with a minimal fake DOM: every way of closing it gives the controls back.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createOverlay } from "../src/ui/overlay.js";

function setup(onChange = () => {}) {
  const element = () => Object.assign(new EventTarget(), {
    dataset: {}, style: { setProperty() {}, removeProperty() {} }, classList: { toggle() {} },
    appendChild() {}, replaceChildren() {}, contains: () => false, closest: () => null,
  });
  globalThis.window = new EventTarget();
  globalThis.document = { createElement: element };
  const root = element();
  let resumed = 0;
  const overlay = createOverlay(root, { inputActive: () => false, resume: () => { resumed++; }, onChange: () => onChange(overlay) });
  const key = (code) => window.dispatchEvent(Object.assign(new Event("keydown"), { code }));
  return { root, overlay, key, resumed: () => resumed };
}

for (const code of ["KeyE", "KeyT", "Escape"]) {
  test(`${code} closes the overlay and walking resumes`, () => {
    const s = setup();
    s.overlay.show("panel", {});
    s.key(code);
    assert.equal(s.overlay.isOpen(), false);
    assert.equal(s.resumed(), 1);
  });
}

test("a click outside the card closes it and walking resumes", () => {
  const s = setup();
  s.overlay.show("menu", {});
  s.root.dispatchEvent(new Event("click"));
  assert.equal(s.overlay.isOpen(), false);
  assert.equal(s.resumed(), 1);
});

test("close() from code resumes once", () => {
  const s = setup();
  s.overlay.show("menu", {});
  s.overlay.close();
  s.overlay.close();
  assert.equal(s.resumed(), 1);
});

test("a modal overlay ignores the keys, and an overlay opened by the close keeps the controls paused", () => {
  const s = setup((o) => { if (!o.isOpen()) o.show("start", {}, { modal: true }); });
  s.overlay.show("settings", {});
  s.key("Escape");
  assert.equal(s.overlay.kind(), "start");
  s.key("Escape");
  assert.equal(s.overlay.kind(), "start");
  assert.equal(s.resumed(), 0);
});
