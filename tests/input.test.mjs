// createInput with a minimal fake DOM (EventTargets): drag mode, the pointer lock on a double click,
// overlays and touch.
import { test, mock } from "node:test";
import assert from "node:assert/strict";
import { createInput } from "../src/client/input.js";

const ev = (type, props = {}) => Object.assign(new Event(type), props);

// Fresh window/document/canvas. policy: "allow" (the browser knows "pointer-lock" and allows it),
// "forbid" (knows it and forbids it) or "unknown" (stable Chrome: not listed, allowsFeature false).
// lockResult: what canvas.requestPointerLock() does: "grant", "reject", "hang" (never answers) or
// "none" (no method).
function setup({ policy = "unknown", lockResult = "grant" } = {}) {
  globalThis.window = new EventTarget();
  const doc = new EventTarget();
  doc.pointerLockElement = null;
  doc.featurePolicy = {
    features: () => (policy === "unknown" ? ["fullscreen"] : ["fullscreen", "pointer-lock"]),
    allowsFeature: (f) => (f === "pointer-lock" ? policy === "allow" : true),
  };
  doc.exitPointerLock = () => { doc.pointerLockElement = null; doc.dispatchEvent(ev("pointerlockchange")); };
  globalThis.document = doc;
  const canvas = new EventTarget();
  canvas.style = {};
  let requests = 0;
  if (lockResult !== "none") {
    canvas.requestPointerLock = () => {
      requests++;
      const r = typeof lockResult === "function" ? lockResult() : lockResult;
      if (r === "grant") {
        doc.pointerLockElement = canvas;
        doc.dispatchEvent(ev("pointerlockchange"));
        return Promise.resolve();
      }
      if (r === "hang") return new Promise(() => {});
      return Promise.reject(new Error("refused"));
    };
  }
  return { doc, canvas, requests: () => requests };
}
const tick = () => new Promise((r) => setTimeout(r, 0));

const key = (type, code) => ev(type, { code });
const mouse = (type, props = {}) => ev(type, { button: 0, buttons: 1, movementX: 0, movementY: 0, ...props });

test("walking needs no click: the keys walk at once and the held left button looks (drag mode)", () => {
  const { canvas, requests } = setup();
  const input = createInput(canvas);
  assert.equal(input.mode(), "drag");
  assert.equal(input.locked(), true);
  assert.equal(canvas.style.cursor ?? "", "");
  window.dispatchEvent(key("keydown", "KeyW"));
  assert.equal(input.held.has("forward"), true);
  document.dispatchEvent(mouse("mousemove", { buttons: 0, movementX: 30, movementY: 5 }));
  assert.deepEqual([input.consume().dx, 0], [0, 0], "no look without the button");
  canvas.dispatchEvent(mouse("mousedown"));
  assert.equal(canvas.style.cursor, "grabbing");
  document.dispatchEvent(mouse("mousemove", { movementX: 30, movementY: 5 }));
  const r = input.consume();
  assert.deepEqual([r.dx, r.dy], [30, 5]);
  window.dispatchEvent(mouse("mouseup"));
  document.dispatchEvent(mouse("mousemove", { buttons: 0, movementX: 30 }));
  assert.equal(input.consume().dx, 0);
  assert.equal(requests(), 0, "a click asks for no lock");
  canvas.dispatchEvent(ev("click"));
  assert.equal(requests(), 0);
});

test("drag-look stops when the button was released outside the window", () => {
  const { canvas } = setup();
  const input = createInput(canvas);
  canvas.dispatchEvent(mouse("mousedown"));
  document.dispatchEvent(mouse("mousemove", { buttons: 0, movementX: 40 }));
  assert.equal(input.consume().dx, 0);
  document.dispatchEvent(mouse("mousemove", { movementX: 40 }));
  assert.equal(input.consume().dx, 0, "the button has to go down again");
});

test("a double click locks the pointer (plain mouse look); leaving the lock returns to drag mode", async () => {
  const { canvas, doc, requests } = setup();
  const input = createInput(canvas);
  let changes = 0;
  input.onChange(() => changes++);
  canvas.dispatchEvent(ev("dblclick"));
  await tick();
  assert.equal(requests(), 1);
  assert.equal(input.mode(), "lock");
  assert.ok(changes >= 1);
  document.dispatchEvent(mouse("mousemove", { buttons: 0, movementX: 12, movementY: -3 }));
  const r = input.consume();
  assert.deepEqual([r.dx, r.dy], [12, -3]);
  window.dispatchEvent(key("keydown", "KeyW"));
  doc.exitPointerLock(); // Escape
  assert.equal(input.mode(), "drag");
  assert.equal(input.held.size, 0, "held keys are cleared");
  canvas.dispatchEvent(ev("dblclick"));
  await tick();
  assert.equal(input.mode(), "lock");
});

test("where the lock is forbidden, refused, missing or never answered, drag mode stays", async () => {
  for (const [opts, asked] of [[{ policy: "forbid" }, 0], [{ lockResult: "reject" }, 1], [{ lockResult: "none" }, 0], [{ lockResult: "hang" }, 1]]) {
    const { canvas, requests } = setup(opts);
    const input = createInput(canvas);
    canvas.dispatchEvent(ev("dblclick"));
    await tick();
    assert.equal(requests(), asked, JSON.stringify(opts));
    assert.equal(input.mode(), "drag", JSON.stringify(opts));
    window.dispatchEvent(key("keydown", "KeyW"));
    assert.equal(input.held.has("forward"), true);
  }
});

test("stable Chrome: an unrecognised policy feature does not stop the lock being asked for and used", async () => {
  const { canvas, requests } = setup({ policy: "unknown" });
  const input = createInput(canvas);
  canvas.dispatchEvent(ev("dblclick"));
  await tick();
  assert.equal(requests(), 1);
  assert.equal(input.mode(), "lock");
});

test("unlock() (an overlay opened) stops everything until lock(), also from the pointer lock", async () => {
  const { canvas, requests } = setup();
  const input = createInput(canvas);
  window.dispatchEvent(key("keydown", "KeyW"));
  input.unlock();
  assert.equal(input.mode(), "none");
  assert.equal(input.locked(), false);
  assert.equal(input.held.size, 0);
  window.dispatchEvent(key("keydown", "KeyW"));
  assert.equal(input.held.size, 0, "keys do nothing under an overlay");
  canvas.dispatchEvent(ev("dblclick"));
  await tick();
  assert.equal(requests(), 0, "no lock under an overlay");
  input.lock(); // the overlay closed
  assert.equal(input.mode(), "drag");
  assert.equal(requests(), 0, "lock() asks for no pointer lock");
  canvas.dispatchEvent(ev("dblclick"));
  await tick();
  assert.equal(input.mode(), "lock");
  input.unlock();
  assert.equal(input.mode(), "none", "the overlay took the pointer: not back to drag");
  input.lock();
  assert.equal(input.mode(), "drag");
});

test("no walking on a fixed view or the start screen (lockOnClick: false), and free mode for the page check", () => {
  const a = setup();
  const still = createInput(a.canvas, { lockOnClick: false });
  assert.equal(still.mode(), "none");
  still.lock();
  assert.equal(still.mode(), "none");
  const b = setup();
  const free = createInput(b.canvas, { free: true });
  assert.equal(free.mode(), "free");
  window.dispatchEvent(key("keydown", "KeyW"));
  assert.equal(free.held.has("forward"), true);
});

// Touch mode: performance.now() is stubbed so the hold delay can be stepped.
function clock() {
  let ms = 0;
  mock.method(performance, "now", () => ms);
  return (s) => { ms = s * 1000; };
}
const finger = (type, id, x, y, extra = {}) => ev(type, { pointerType: "touch", pointerId: id, clientX: x, clientY: y, ...extra });

test("touch: the left thumb's stick gives a walking axis, the right thumb looks, lifting stops", () => {
  const at = clock();
  try {
    const { canvas } = setup();
    window.innerWidth = 800;
    const input = createInput(canvas);
    let changes = 0;
    input.onChange(() => changes++);
    at(1);
    canvas.dispatchEvent(finger("pointerdown", 1, 100, 300));
    assert.equal(input.mode(), "touch");
    assert.equal(input.locked(), true);
    assert.equal(changes, 1);
    assert.equal(input.consume().axis, null);
    at(1.4);
    canvas.dispatchEvent(finger("pointermove", 1, 100, 250));
    let r = input.consume();
    assert.deepEqual([r.dx, r.dy], [0, 0]);
    assert.deepEqual([r.axis.f, r.axis.speed], [1, 10]);
    assert.deepEqual(input.stick(), { x: 100, y: 300, dx: 0, dy: -50 });
    assert.equal(input.held.has("forward"), false);
    canvas.dispatchEvent(finger("pointerdown", 2, 600, 200));
    canvas.dispatchEvent(finger("pointermove", 2, 640, 190));
    r = input.consume();
    assert.deepEqual([r.dx, r.dy], [40 * 2.5, -10 * 2.5]);
    assert.equal(r.axis.f, 1);
    canvas.dispatchEvent(finger("pointerup", 1, 100, 250));
    r = input.consume();
    assert.deepEqual([r.pressed, r.axis, input.stick()], [[], null, null]);
  } finally {
    mock.restoreAll();
  }
});

test("touch: a tap is the interact action; a cancelled touch is not and drops the stick", () => {
  const at = clock();
  try {
    const { canvas } = setup();
    window.innerWidth = 800;
    const input = createInput(canvas, { touch: true });
    assert.equal(input.mode(), "touch");
    at(0);
    canvas.dispatchEvent(finger("pointerdown", 1, 600, 50));
    at(0.1);
    canvas.dispatchEvent(finger("pointerup", 1, 600, 50));
    assert.deepEqual(input.consume().pressed, ["interact"]);
    at(1);
    canvas.dispatchEvent(finger("pointerdown", 2, 50, 300));
    canvas.dispatchEvent(finger("pointermove", 2, 50, 260));
    assert.ok(input.consume().axis);
    canvas.dispatchEvent(finger("pointercancel", 2, 50, 260));
    const r = input.consume();
    assert.deepEqual([r.pressed, r.axis], [[], null]);
    assert.equal(input.held.size, 0);
  } finally {
    mock.restoreAll();
  }
});

test("touch: lock() asks for nothing, a mouse press leaves touch mode, no walking without a layout", async () => {
  const { canvas, requests } = setup();
  const input = createInput(canvas, { touch: true });
  input.unlock();
  input.lock();
  assert.equal(requests(), 0);
  assert.equal(input.mode(), "touch");
  canvas.dispatchEvent(ev("pointerdown", { pointerType: "mouse", pointerId: 9 }));
  assert.equal(input.mode(), "drag");
  canvas.dispatchEvent(ev("dblclick"));
  await tick();
  assert.equal(input.mode(), "lock");
  const s = setup();
  const still = createInput(s.canvas, { touch: true, lockOnClick: false });
  s.canvas.dispatchEvent(finger("pointerdown", 1, 10, 10));
  assert.equal(still.mode(), "none");
});
