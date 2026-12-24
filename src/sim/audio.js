// Pure audio simulation logic: interior acoustic blend, surface type, reverb decay time from
// church volume, and footstep cadence. No three.js, no DOM, no Web Audio API.

function clamp(v, lo, hi) {
  return Math.min(hi, Math.max(lo, v));
}

function insideBox(p, b) {
  return p[0] >= b.min[0] && p[0] <= b.max[0] && p[1] >= b.min[1] && p[1] <= b.max[1] && p[2] >= b.min[2] && p[2] <= b.max[2];
}

// Horizontal distance from p to an AABB (0 when inside its floor plan).
function floorDistance(p, b) {
  const dx = Math.max(b.min[0] - p[0], 0, p[0] - b.max[0]);
  const dz = Math.max(b.min[2] - p[2], 0, p[2] - b.max[2]);
  return Math.hypot(dx, dz);
}

// Depth inside a box to its walls and ceiling (floor is not a boundary).
function boxDepth(p, b) {
  return Math.min(p[0] - b.min[0], b.max[0] - p[0], p[2] - b.min[2], b.max[2] - p[2], b.max[1] - p[1]);
}

// Acoustic interior mix (0 = open air, 1 = deep inside a church). Continuous across the doorway:
// 0 at `outsideFade` metres outside, 0.5 at the boundary, 1 at `blendDistance` metres inside.
export function interiorMix(eye, churches, blendDistance, outsideFade) {
  let maxMix = 0;
  for (const c of churches) {
    if (c.status !== "loaded" || !c.interiors?.length) continue;
    let inDepth = -Infinity;
    let minDist = Infinity;
    for (const b of c.interiors) {
      if (insideBox(eye, b)) {
        inDepth = Math.max(inDepth, boxDepth(eye, b));
      } else {
        minDist = Math.min(minDist, floorDistance(eye, b));
      }
    }
    let m = 0;
    if (inDepth > -Infinity) {
      m = blendDistance > 0 ? 0.5 + 0.5 * clamp(inDepth / blendDistance, 0, 1) : 1;
    } else if (outsideFade > 0 && minDist < outsideFade) {
      m = 0.5 * (1 - minDist / outsideFade);
    }
    if (m > maxMix) maxMix = m;
  }
  return clamp(maxMix, 0, 1);
}

// Footstep surface at the player's position: "stone" inside any loaded church's bounds (covers the
// nave, aisles, porches and atrium), "gravel" on the open ground and approach road.
export function surfaceFor(eye, churches) {
  for (const c of churches) {
    if (c.status !== "loaded" || !c.bounds) continue;
    if (floorDistance(eye, c.bounds) === 0) return "stone";
  }
  return "gravel";
}

// Reverb decay time (seconds) estimated from a church's total interior volume: RT60 ~ K * V^(1/3).
export function reverbDecay(interiors, cfg) {
  if (!interiors || !interiors.length) return cfg.reverbMin;
  let vol = 0;
  for (const b of interiors) {
    const dx = Math.max(0, b.max[0] - b.min[0]);
    const dy = Math.max(0, b.max[1] - b.min[1]);
    const dz = Math.max(0, b.max[2] - b.min[2]);
    vol += dx * dy * dz;
  }
  if (!(vol > 0)) return cfg.reverbMin;
  return clamp(cfg.reverbK * Math.cbrt(vol), cfg.reverbMin, cfg.reverbMax);
}

// Target gains, reverb wet level, and music filter cutoff for a given interior mix (0..1).
export function audioMix(interior, cfg) {
  const t = clamp(interior, 0, 1);
  return {
    windGain: cfg.windGain * (1 - t) * (1 - 0.5 * t),
    roomGain: cfg.roomGain * t * t,
    reverbWet: cfg.reverbWetOutside + (cfg.reverbWetInside - cfg.reverbWetOutside) * t,
    musicGain: cfg.musicGainOutside + (cfg.musicGainInside - cfg.musicGainOutside) * t,
    musicCutoff: cfg.musicFilterOutside * Math.pow(cfg.musicFilterInside / cfg.musicFilterOutside, t),
  };
}

export function createStepTracker() {
  return { accum: 0, count: 0 };
}

// Advances footstep cadence by horizontal distance moved in `dt` seconds.
// Pure: returns a new tracker state plus whether a footstep fired on this frame.
export function advanceSteps(tracker, movedDist, dt, running, cfg) {
  const stride = running ? cfg.runStride : cfg.walkStride;
  if (!(dt > 0) || !(movedDist > 0) || movedDist / dt < cfg.minMoveSpeed) {
    // Prime accumulator slightly while standing still so the first step feels responsive.
    return { tracker: { accum: Math.min(tracker.accum, stride * 0.4), count: tracker.count }, stepped: false, run: !!running, index: tracker.count };
  }
  let accum = tracker.accum + movedDist;
  let count = tracker.count;
  let stepped = false;
  if (accum >= stride) {
    accum = accum % stride;
    count += 1;
    stepped = true;
  }
  return { tracker: { accum, count }, stepped, run: !!running, index: count };
}
