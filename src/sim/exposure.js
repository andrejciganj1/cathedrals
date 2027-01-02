// Exposure target from the eye position, and eye adaptation. Pure: no three.js, no DOM.
import { aabbToWorld } from "./place.js";
// Exposure is blended in log space (log exposure is linear in distance), so each step of the
// way through a doorway changes the brightness by the same ratio.

function insideBox(p, b) {
  return p[0] >= b.min[0] && p[0] <= b.max[0] && p[1] >= b.min[1] && p[1] <= b.max[1] && p[2] >= b.min[2] && p[2] <= b.max[2];
}

// Depth inside a box, by distance to its walls and ceiling (the floor is not a boundary: the eye
// stands on it).
function boxDepth(p, b) {
  return Math.min(p[0] - b.min[0], b.max[0] - p[0], p[2] - b.min[2], b.max[2] - p[2], b.max[1] - p[1]);
}

// Horizontal distance from p to a box (0 inside it).
function floorDistance(p, b) {
  const dx = Math.max(b.min[0] - p[0], 0, p[0] - b.max[0]);
  const dz = Math.max(b.min[2] - p[2], 0, p[2] - b.max[2]);
  return Math.hypot(dx, dz);
}

// Approach length (metres) for one opening: `approach` is a number (the same for every opening) or a
// function of the opening (main.js weights it by the view direction against the opening's inward
// direction, approachWeight).
function approachFor(approach, o) {
  const a = typeof approach === "function" ? approach(o) : approach;
  return a > 0 ? a : 0;
}

// Blend fraction (0 outside .. 1 inside, of the log ratio) at signed distance d from one opening
// (negative outside it, positive inside), for an approach of a metres and a blend of `blend` metres.
// shape.lead (metres): the last straight run starts lead metres before the threshold (at most half
// the approach, so a short, view-weighted approach keeps its shape); shape.hold (metres): that run
// starts a / (a + hold) of the way adapted; shape.ease: before it, the approach eases out as
// 1 - (1 - s)^ease over s = 0..1, so it rises early and levels off before the door. The default
// shape (lead 0, hold = blend, ease 1) is one straight ramp from a metres out to blend metres in.
function ramp(d, a, blend, shape) {
  const hold = shape && shape.hold != null ? shape.hold : blend;
  const ease = shape && shape.ease != null ? shape.ease : 1;
  const lead = Math.min(shape && shape.lead ? shape.lead : 0, a / 2);
  const t0 = a > 0 ? a / (a + hold) : 0;
  if (d >= -lead) return blend + lead > 0 ? t0 + (1 - t0) * Math.min(1, (d + lead) / (blend + lead)) : 1;
  if (!(a > 0)) return 0;
  const s = Math.max(0, (d + a) / (a - lead));
  return t0 * (1 - Math.pow(1 - s, ease));
}

// p: eye [x,y,z]; interiors: [{min,max}]. Inside a box, the depth is the distance to the nearest
// opening when `openings` (boxes such as doorways, on the interior boundary) are given, otherwise
// the distance to that box's walls. Outside every box the depth is minus the horizontal distance to
// an opening (only with openings and approach > 0), so the blend already starts `approach` metres
// outside the door (ruling R22: a player standing in the doorway is partly adapted).
// Per opening, depth <= -approach -> outside, depth >= blend -> inside, log space in between, shaped
// by ramp (shape: { hold, ease, lead }, see ramp; omitted, one straight ramp).
// Inside, the opening that leaves the eye least adapted counts (the nearest, for one approach);
// outside, the one that adapts it most. With approach 0, everything outside the boxes is `outside`.
// approach: metres, or a function of the opening (see approachFor).
export function exposureTarget(p, interiors, outside, inside, blend, openings = null, approach = 0, shape = null) {
  let depth = -Infinity;
  for (const b of interiors) {
    if (!insideBox(p, b)) continue;
    depth = Math.max(depth, openings ? Infinity : boxDepth(p, b));
  }
  const hasOpenings = !!(openings && openings.length);
  let t;
  if (depth === -Infinity) {
    if (!hasOpenings) return outside;
    t = 0;
    for (const o of openings) {
      const a = approachFor(approach, o);
      if (a > 0) t = Math.max(t, ramp(-floorDistance(p, o), a, blend, shape));
    }
  } else if (hasOpenings) {
    t = Infinity;
    for (const o of openings) t = Math.min(t, ramp(floorDistance(p, o), approachFor(approach, o), blend, shape));
  } else {
    t = ramp(depth, typeof approach === "function" ? 0 : approachFor(approach, null), blend, shape);
  }
  t = Math.min(1, Math.max(0, t));
  if (t === 0) return outside;
  if (t === 1) return inside;
  return Math.exp(Math.log(outside) + (Math.log(inside) - Math.log(outside)) * t);
}

// Weight of the approach (0..1) from the eye's horizontal view direction (dx, dz) and a doorway's
// inward direction (world [x, y, z], horizontal; default +x, the west door's: churches face east).
// facing = cos(angle between the view and the way in); weight 0 at or below range[0], 1 at or above
// range[1], smoothstep in between. Looking out of a doorway gets no approach boost, so the sunlit
// road is shown near the outside exposure. No direction -> 1.
export function approachWeight(dx, dz, range, inward = [1, 0, 0]) {
  const len = Math.hypot(dx, dz);
  const il = Math.hypot(inward[0], inward[2]);
  if (!(len > 0) || !(il > 0)) return 1;
  const facing = (dx * inward[0] + dz * inward[2]) / (len * il);
  const t = Math.min(1, Math.max(0, (facing - range[0]) / (range[1] - range[0])));
  return t * t * (3 - 2 * t);
}

// Exponential approach to the target with time constant tau (seconds); never overshoots.
export function adapt(current, target, dt, tau) {
  return current + (target - current) * (1 - Math.exp(-dt / tau));
}

// A doorway: the west door (manifest.door, its way in +x) or a side door (manifest.sideDoors, with
// its own axis-aligned `inward` [x, 0, z]), in church-local coordinates. `passage` is the box through
// the wall, from the door threshold to the face of the nearest interior box it opens into (one that
// spans the door's width, on the inward side); it counts as inside, since you are under the arch.
// `threshold` is the door's outer face, the opening that exposure depth is measured from; it carries
// the door's `inward` direction (approachWeight).
export function doorway(door, interiors) {
  const inward = door.inward || [1, 0, 0];
  const a = Math.abs(inward[0]) >= Math.abs(inward[2]) ? 0 : 2; // the axis of the way in
  const c = 2 - a; // across the door
  const s = Math.sign(inward[a]) || 1;
  const pos = [door.x, 0, door.z];
  const half = door.width / 2;
  const into = interiors.filter((b) => b.min[1] <= 0.5 && b.min[c] <= pos[c] - half && b.max[c] >= pos[c] + half &&
    (s > 0 ? b.min[a] >= pos[a] : b.max[a] <= pos[a]));
  const far = into.length ? (s > 0 ? Math.min(...into.map((b) => b.min[a])) : Math.max(...into.map((b) => b.max[a]))) : pos[a];
  const y1 = into.length ? Math.min(...into.map((b) => b.max[1])) : 0;
  const box = (a0, a1) => {
    const min = [0, 0, 0], max = [0, y1, 0];
    min[a] = Math.min(a0, a1); max[a] = Math.max(a0, a1);
    min[c] = pos[c] - half; max[c] = pos[c] + half;
    return { min, max };
  };
  return {
    passage: box(pos[a], far),
    threshold: { ...box(pos[a], pos[a]), inward: [...inward] },
  };
}

// Inside exposure of one church (ruling R18). `ambient` is its interior ambient level (the median
// irradiance of its interior lightmap texels, world/churches.js); E is TUNING.exposure. A church
// brighter inside than the reference (E.refAmbient, the Romanesque) gets less exposure, by the ratio
// to the power E.ambientK < 1, so it still reads brighter on screen without blowing out:
// E.inside * (E.refAmbient / ambient)^E.ambientK, clamped to [E.insideMin, E.insideMax].
// Unknown ambient (not measured) -> E.inside.
// full: the church's lightmaps hold all light (manifest lighting "full", sim/fulllight.js). Its L
// includes the baked sun and comes from a bake with the sun where the page's sun stands (not the
// 50-degree reference sun of the default bake), so it is compared with E.refAmbientFull, the
// full-light Romanesque's L: each lighting mode has its own reference, the Romanesque keeps
// E.inside in either mode, and a Gothic still baked the default way keeps its exposure.
export function insideExposure(ambient, E, full = false) {
  if (!(ambient > 0)) return E.inside;
  const ref = full ? E.refAmbientFull : E.refAmbient;
  const v = E.inside * Math.pow(ref / ambient, E.ambientK);
  return Math.min(E.insideMax, Math.max(E.insideMin, v));
}

// Which churches drive exposure: only those whose model is shown (status "loaded"). A placeholder
// block has no interior light, so its interior boxes must not raise the exposure. The key changes
// whenever a manifest, a status or a measured ambient changes, so main.js re-snaps the exposure then.
export function zonesKey(churches) {
  return churches.filter((c) => c.manifest).map((c) => `${c.id}:${c.status}:${c.ambient ?? ""}`).join(",");
}

// World interiors (plus each doorway passage) and door thresholds (each with its `inward` direction)
// of the loaded churches, flat and per church (`zones`, each with its inside exposure from
// insideExposure when E is given). The doorways are the main door and every side door
// (manifest.sideDoors); a placement is a translation only, so inward directions carry over unchanged.
export function exposureZones(churches, E = null) {
  const loaded = churches.filter((c) => c.manifest && c.status === "loaded");
  const interiors = [];
  const openings = [];
  const zones = [];
  for (const c of loaded) {
    const ds = [c.manifest.door, ...(c.manifest.sideDoors || [])].map((door) => doorway(door, c.manifest.interiors));
    const zone = {
      id: c.id,
      interiors: [...c.interiors, ...ds.map((d) => aabbToWorld(c.placement, d.passage))],
      openings: ds.map((d) => aabbToWorld(c.placement, d.threshold)),
      inside: E ? insideExposure(c.ambient, E, c.manifest.lighting === "full") : undefined,
    };
    // Parts with a brightness of their own (a crypt; manifest.rooms), each measured by the build.
    if (c.manifest.rooms && E) {
      zone.rooms = c.manifest.rooms.map((r) => ({
        id: r.id,
        interiors: r.interiors.map((b) => aabbToWorld(c.placement, b)),
        openings: r.openings.map((o) => ({ ...aabbToWorld(c.placement, o), inward: o.inward })),
        inside: insideExposure(r.ambient, { ...E, insideMax: Math.max(E.insideMax, E.roomMax ?? 0) }, c.manifest.lighting === "full"),
      }));
    }
    interiors.push(...zone.interiors);
    openings.push(...zone.openings);
    zones.push(zone);
  }
  return { key: zonesKey(churches), interiors, openings, zones };
}

// The church's inside exposure at eye p, blended into that of a room it opens into (zone.rooms). A room
// counts only below its own ceiling: the choir above a crypt keeps the church's exposure. No approach outside its
// openings: they lie beside the choir stair, and the eye climbing it would brighten and darken again.
export function roomTarget(p, zone, blend) {
  let v = zone.inside;
  for (const r of zone.rooms || []) {
    if (p[1] > Math.max(...r.interiors.map((b) => b.max[1]))) continue;
    v = exposureTarget(p, r.interiors, v, r.inside, blend, r.openings);
  }
  return v;
}

// Exposure target over every church zone: the eye is in at most one church (they stand far apart),
// so the zone whose target differs most from outside wins. approach: metres, or a function of the
// opening; shape: the ramp's { hold, ease, lead } (see exposureTarget).
export function zonesTarget(p, zones, outside, blend, approach = 0, shape = null) {
  let best = outside;
  for (const z of zones) {
    const v = exposureTarget(p, z.interiors, outside, roomTarget(p, z, blend), blend, z.openings, approach, shape);
    if (Math.abs(Math.log(v / outside)) > Math.abs(Math.log(best / outside))) best = v;
  }
  return best;
}

// Identity of the exposure zone the eye is in, or nearest to: the church (with a manifest) whose
// bounds, else its placement origin, are horizontally closest to the eye, with its status and
// ambient. main.js re-snaps the exposure only when this changes, so another church loading far away
// does not jump the exposure of a player standing in the open or in the other church.
export function eyeZoneKey(p, churches) {
  let best = null;
  let bestD = Infinity;
  for (const c of churches) {
    if (!c.manifest) continue;
    const d = c.bounds
      ? floorDistance(p, c.bounds)
      : Math.hypot(p[0] - c.placement.pos[0], p[2] - c.placement.pos[1]);
    if (d < bestD) { best = c; bestD = d; }
  }
  return best ? `${best.id}:${best.status}:${best.ambient ?? ""}` : "";
}
