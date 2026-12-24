import { actionFor } from "../sim/keys.js";
import { TUNING } from "../tuning.js";
import { touchState, touchDown, touchMove, touchUp, touchStick, touchAxis, stickSpeed } from "../sim/touch.js";

const MAX_MOVE = TUNING.player.maxMouseStep;
const LOCK_WAIT_MS = TUNING.player.lockWait * 1000;
const TOUCH = TUNING.touch;
const now = () => performance.now() / 1000;

// Does the permissions policy forbid pointer lock? Only trusted for a feature the browser knows:
// Chrome answers allowsFeature() with false for any name it does not recognise, and stable Chrome
// (158) does not list "pointer-lock", so an unknown answer means "ask and see".
function policyForbidsLock() {
  const policy = document.permissionsPolicy || document.featurePolicy;
  if (!policy || typeof policy.allowsFeature !== "function" || typeof policy.features !== "function") return false;
  return policy.features().includes("pointer-lock") && !policy.allowsFeature("pointer-lock");
}

// Keyboard (by event.code) and mouse look, as in the arhitekt walks (owner, 2026-12-13): the keys walk
// at once and moving the mouse with the left button held looks around ("drag" mode, no click needed
// first). A double click on the canvas asks for the pointer lock (plain mouse look); Escape leaves
// it, back to drag mode. Where the lock is forbidden, refused or never answered, drag mode just stays.
// While an overlay is open (unlock()) nothing is active until lock() is called again.
// Touch mode (a touch screen): no lock; a finger on the left of the screen is the walking stick, any
// other finger looks, a tap is E (sim/touch.js). A touch on the canvas starts it; a mouse press leaves it.
// opts.free: input works without pointer lock (page check only).
// opts.lockOnClick: false disables click-to-lock and touch walking (fixed ?view camera, start screen).
// opts.touch: start in touch mode (the main pointer is a finger).
export function createInput(canvas, opts = {}) {
  const held = new Set();
  const codes = new Map(); // physical code -> action of the keys now down
  let pressed = [];
  let dx = 0;
  let dy = 0;
  let unlockCb = () => {};
  let changeCb = () => {};
  let paused = false; // unlock() was called (an overlay is open): no mode until lock()
  let dragging = false; // the left button went down on the canvas and is still held
  let everLocked = false; // the lock was granted at least once on this page
  let waitTimer = null;
  const walkable = opts.lockOnClick !== false;
  let touch = !!opts.touch && walkable; // touch mode is on
  let drag = walkable && !touch && !opts.free; // drag mode: keys walk, the held left button looks
  const gesture = touchState();
  let touchJump = false; // the HUD's Jump button is held (touch mode)
  const isLocked = () => document.pointerLockElement === canvas;
  const active = () => isLocked() || drag || touch || !!opts.free;

  // Clears held keys and any press not yet consumed (a key pressed just before the pointer was
  // released must not act once walking resumes).
  function release() {
    held.clear();
    codes.clear();
    pressed = [];
    dragging = false;
    gesture.stick = null;
    gesture.look = null;
  }
  function setCursor() { canvas.style.cursor = !drag ? "" : dragging ? "grabbing" : "grab"; }
  function enterDrag() {
    if (drag || isLocked()) return;
    drag = true;
    setCursor();
    changeCb();
  }
  function exitDrag() {
    if (!drag) return false;
    drag = false;
    release();
    setCursor();
    changeCb();
    return true;
  }
  function enterTouch() {
    if (touch || !walkable || isLocked()) return;
    clearTimeout(waitTimer);
    drag = false;
    touch = true;
    release();
    setCursor();
    changeCb();
  }
  function exitTouch() {
    if (!touch) return;
    touch = false;
    release();
    if (walkable && !paused && !opts.free) drag = true;
    setCursor();
    changeCb();
  }
  // The lock did not come: drag mode stays (or starts again).
  function refused() {
    clearTimeout(waitTimer);
    if (!isLocked() && !paused && !touch) enterDrag();
  }
  // requestPointerLock() may return a promise that rejects when the lock is refused; some embedders
  // neither grant nor refuse, hence the wait.
  function requestLock() {
    if (policyForbidsLock() || typeof canvas.requestPointerLock !== "function") return refused();
    try {
      const p = canvas.requestPointerLock();
      p?.catch?.(refused);
    } catch {
      refused();
      return;
    }
    clearTimeout(waitTimer);
    if (!everLocked) waitTimer = setTimeout(() => { if (!isLocked()) refused(); }, LOCK_WAIT_MS);
  }

  window.addEventListener("keydown", (e) => {
    const a = actionFor(e.code);
    if (!a || !active()) return;
    e.preventDefault();
    codes.set(e.code, a);
    if (!held.has(a) && !e.repeat) pressed.push(a);
    held.add(a);
  });
  window.addEventListener("keyup", (e) => {
    const a = codes.get(e.code) ?? actionFor(e.code);
    if (!a) return;
    codes.delete(e.code);
    // Another physical key for the same action may still be down.
    if (![...codes.values()].some((x) => x === a)) held.delete(a);
  });
  window.addEventListener("blur", () => { release(); setCursor(); });
  document.addEventListener("pointerlockchange", () => {
    if (isLocked()) {
      everLocked = true;
      clearTimeout(waitTimer);
      // A late lock after the fallback started: the lock takes over.
      if (drag) { drag = false; dragging = false; setCursor(); }
    } else {
      release();
      unlockCb();
      // Escape left the lock: back to drag mode, unless an overlay took the pointer (unlock()).
      if (walkable && !paused && !touch && !opts.free) { drag = true; setCursor(); }
    }
    changeCb();
  });
  document.addEventListener("pointerlockerror", () => { if (!isLocked()) refused(); });
  canvas.addEventListener("mousedown", (e) => {
    if (!drag || e.button !== 0) return;
    dragging = true;
    setCursor();
  });
  window.addEventListener("mouseup", (e) => {
    if (e.button !== 0 || !dragging) return;
    dragging = false;
    setCursor();
  });
  // Some browsers report one huge movementX/Y when the pointer lock starts or the window regains
  // focus; an event with a step over MAX_MOVE pixels is dropped instead of spinning the view.
  document.addEventListener("mousemove", (e) => {
    // In drag-look the button must still be down (it may have been released outside the window,
    // where no mouseup reaches the page).
    if (drag && dragging && !(e.buttons & 1)) { dragging = false; setCursor(); }
    if (!isLocked() && !(drag && dragging)) return;
    if (Math.abs(e.movementX) > MAX_MOVE || Math.abs(e.movementY) > MAX_MOVE) return;
    dx += e.movementX;
    dy += e.movementY;
  });
  // Touch: pointer events of fingers (and pens) on the canvas. The canvas has touch-action: none, so
  // the browser neither scrolls nor zooms; pointer capture keeps the moves coming over the HUD.
  canvas.addEventListener("pointerdown", (e) => {
    if (e.pointerType === "mouse") { exitTouch(); return; }
    if (!walkable) return;
    enterTouch();
    if (!touch) return;
    canvas.setPointerCapture?.(e.pointerId);
    touchDown(gesture, e.pointerId, e.clientX, e.clientY, now(), window.innerWidth, TOUCH);
  });
  canvas.addEventListener("pointermove", (e) => {
    if (e.pointerType === "mouse" || !touch) return;
    const d = touchMove(gesture, e.pointerId, e.clientX, e.clientY, TOUCH);
    dx += d.dx * TOUCH.lookScale;
    dy += d.dy * TOUCH.lookScale;
  });
  const lifted = (cancel) => (e) => {
    if (e.pointerType === "mouse" || !touch) return;
    if (touchUp(gesture, e.pointerId, now(), TOUCH, cancel).tap) pressed.push("interact");
  };
  canvas.addEventListener("pointerup", lifted(false));
  canvas.addEventListener("pointercancel", lifted(true));
  // A long press would open the context menu (Android) instead of walking.
  canvas.addEventListener("contextmenu", (e) => { if (touch) e.preventDefault(); });
  if (walkable) {
    canvas.addEventListener("dblclick", () => { if (!touch && !paused && !isLocked()) requestLock(); });
  }

  return {
    held,
    consume() {
      let axis = null;
      if (touch) {
        // The Jump button, merged with the keys (a keyboard may be attached too), and the stick.
        if (touchJump || [...codes.values()].includes("jump")) held.add("jump");
        else held.delete("jump");
        const a = touchAxis(gesture, TOUCH);
        if (a) axis = { f: a.f, l: a.l, speed: stickSpeed(a.mag, TOUCH, TUNING.player.run) };
      }
      const r = { dx, dy, pressed, axis };
      dx = 0; dy = 0; pressed = [];
      return r;
    },
    locked: () => active(),
    // The touch stick for the HUD: { x, y, dx, dy } in CSS pixels, or null.
    stick: () => (touch ? touchStick(gesture) : null),
    // "lock" (pointer lock), "drag" (drag-look fallback), "touch", "free" (page check) or "none".
    mode: () => (isLocked() ? "lock" : drag ? "drag" : touch ? "touch" : opts.free ? "free" : "none"),
    // unlock() stops everything while an overlay is open (leaving the pointer lock if it is held) and
    // clears pressed keys; lock() starts drag mode again. In touch mode there is nothing to start.
    lock() {
      paused = false;
      if (!touch && walkable && !opts.free) enterDrag();
    },
    unlock() {
      paused = true;
      if (isLocked()) document.exitPointerLock();
      if (!exitDrag()) release();
    },
    release,
    // The touch Jump button (ui/hud.js) pressed or let go.
    setTouchJump(on) { touchJump = !!on && touch; },
    onUnlock(cb) { unlockCb = cb; },
    // Called whenever the mode changes (lock gained or lost, drag-look started or ended).
    onChange(cb) { changeCb = cb; },
  };
}
