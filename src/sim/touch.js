// Touch gestures (pure; times in seconds, positions in CSS pixels). T is TUNING.touch.
// As in the arhitekt walks: a finger that lands on the left T.stickShare of the screen is the walking
// stick, centred where it landed; pushing it up walks forward, down back, sideways strafes, the
// further the faster (stickSpeed). Any other finger looks around: moving it turns the view. A touch
// of either kind shorter than T.tapTime that moved less than T.slop is a tap (the E action on what
// the crosshair aims at). One stick and one look finger at most; further fingers do nothing.
export function touchState() {
  return { stick: null, look: null };
}

// width: the screen's width. Returns what the finger became: "stick", "look" or null.
export function touchDown(s, id, x, y, t, width, T) {
  if (s.stick?.id === id || s.look?.id === id) return null;
  if (x < width * T.stickShare && !s.stick) {
    s.stick = { id, x0: x, y0: y, dx: 0, dy: 0, t0: t, far: false };
    return "stick";
  }
  if (!s.look) {
    s.look = { id, x0: x, y0: y, x, y, t0: t, far: false };
    return "look";
  }
  return null;
}

// The look movement in pixels since the look finger's last move (the stick finger: none).
export function touchMove(s, id, x, y, T) {
  const k = s.stick;
  if (k && id === k.id) {
    let dx = x - k.x0, dy = y - k.y0;
    const len = Math.hypot(dx, dy);
    if (len > T.slop) k.far = true;
    if (len > T.stickRadius) { dx *= T.stickRadius / len; dy *= T.stickRadius / len; }
    k.dx = dx;
    k.dy = dy;
    return { dx: 0, dy: 0 };
  }
  const p = s.look;
  if (!p || id !== p.id) return { dx: 0, dy: 0 };
  const d = { dx: x - p.x, dy: y - p.y };
  p.x = x;
  p.y = y;
  if (Math.hypot(x - p.x0, y - p.y0) > T.slop) p.far = true;
  return d;
}

// A finger lifted (or the touch cancelled: cancel = true). Returns { tap }.
export function touchUp(s, id, t, T, cancel = false) {
  for (const key of ["stick", "look"]) {
    const p = s[key];
    if (!p || id !== p.id) continue;
    s[key] = null;
    return { tap: !cancel && !p.far && t - p.t0 < T.tapTime };
  }
  return { tap: false };
}

// The stick for drawing: where it was put down and how far it is pushed (pixels), or null.
export function touchStick(s) {
  const k = s.stick;
  return k ? { x: k.x0, y: k.y0, dx: k.dx, dy: k.dy } : null;
}

// The stick as a walking direction: f forward (up on the screen), l to the left, each -1 to 1, and
// mag, how far it is pushed (0 to 1). null when there is no stick or it is within T.stickDead.
export function touchAxis(s, T) {
  const k = s.stick;
  if (!k) return null;
  const f = -k.dy / T.stickRadius, l = -k.dx / T.stickRadius;
  const mag = Math.min(1, Math.hypot(f, l));
  return mag > T.stickDead ? { f, l, mag } : null;
}

// Speed in m/s for a stick pushed `mag` of the way: up to T.walk at T.runFrom, then on to `run` at
// the rim (looking around a church at walking pace; a full push gets across the map).
export function stickSpeed(mag, T, run) {
  if (mag <= T.runFrom) return (T.walk * mag) / T.runFrom;
  return T.walk + ((run - T.walk) * (mag - T.runFrom)) / (1 - T.runFrom);
}

// Vertical field of view in degrees for a viewport aspect (width / height): the tuned one, widened on
// a portrait screen so the horizontal view is at least minHorizontal degrees, never above max.
export function fitFov(fov, aspect, minHorizontal, max) {
  const rad = Math.PI / 180;
  const needed = (2 * Math.atan(Math.tan((minHorizontal * rad) / 2) / aspect)) / rad;
  return Math.min(max, Math.max(fov, needed));
}
