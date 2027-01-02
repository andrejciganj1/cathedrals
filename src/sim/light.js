// The light state of a visit: day (the sun standing at TUNING.sun.hour, every church's `lightmaps`)
// or night (TUNING.night; a church's manifest.lightSets, baked by build_church.py for a church with
// `night`). It is chosen before the period loads (?light=night, from the period menu or the start
// screen) and never changes in play. Pure: no three.js, no DOM.
import { directionFromAngles } from "./sun.js";

const luma = ([r, g, b]) => 0.2126 * r + 0.7152 * g + 0.0722 * b;

// The light to load: {id: "day"} or {id: "night", look, set}. url: ?light=; look: ?night= (a look of
// N.looks, else N.look); hasNight: the period has a night (periods.json `night`).
export function pickLight({ url = null, look = null } = {}, N, hasNight) {
  if (!hasNight || String(url ?? "").toLowerCase() !== "night") return { id: "day" };
  const l = typeof look === "string" && N.looks[look.toLowerCase()] ? look.toLowerCase() : N.look;
  return { id: "night", look: l, set: `night_${l}` };
}

// The night's light in the lightmaps' unit (N: TUNING.night; candela: TUNING.candles.intensity):
// moon (perpendicular irradiance), its colour and direction (unit vector toward it, three.js axes),
// sky and open (irradiance on open level ground: the sky alone, and with the moon), skyRadiance (the
// sky's mean radiance). The same numbers as tools/blender/fulllight.py night_moon, night_sky and
// night_open_ground (the manifest's `night.looks` holds the bake's; nightMismatch compares).
export function nightState(N, candela, look) {
  const L = N.looks[look];
  const moon = L.moonLux * candela;
  const level = moon * Math.sin((N.moon.elevationDeg * Math.PI) / 180);
  const k = (N.skyShare * level * luma(N.moon.color)) / luma(N.skyTint);
  const sky = N.skyTint.map((t) => k * t);
  return {
    look, moon, color: [...N.moon.color],
    direction: directionFromAngles(N.moon.azimuthDeg, N.moon.elevationDeg),
    sky, open: sky.map((s, i) => s + level * N.moon.color[i]),
    skyRadiance: luma(sky) / Math.PI,
    fire: { color: [...N.fireColor], candle: candela, lamp: N.lamp * candela, lantern: N.lantern * candela },
  };
}

// Does a manifest's baked night (manifest.night) agree with the page's (nightState)? A list of
// mismatches, empty when it agrees.
export function nightMismatch(baked, state, tol = 1e-3) {
  const b = baked?.looks?.[state.look];
  if (!b) return [`no night look "${state.look}"`];
  const out = [];
  const near = (x, y) => Math.abs(x - y) <= tol * Math.max(Math.abs(y), 1e-12);
  if (!near(b.moon, state.moon)) out.push(`moon ${b.moon} (page ${state.moon})`);
  b.sky.forEach((v, i) => { if (!near(v, state.sky[i])) out.push(`sky[${i}] ${v} (page ${state.sky[i]})`); });
  baked.moon.direction.forEach((v, i) => { if (Math.abs(v - state.direction[i]) > tol) out.push(`moon direction[${i}] ${v} (page ${state.direction[i]})`); });
  baked.moon.color.forEach((v, i) => { if (!near(v, state.color[i])) out.push(`moon colour[${i}] ${v}`); });
  baked.fire.color.forEach((v, i) => { if (!near(v, state.fire.color[i])) out.push(`fire colour[${i}] ${v}`); });
  return out;
}

// A manifest as the chosen light sees it: by day itself; at night, for a church with that light set,
// a copy whose `lightmaps`, `apron` and `interiorAmbient` are the set's (so everything that reads
// them shows the night), with `lightSet` (the set's name) and `otherAprons` (the apron meshes of the
// other states, which the page hides). A church without the set keeps its day light.
export function withLight(manifest, light) {
  const set = light?.id === "night" ? manifest?.lightSets?.[light.set] : null;
  const aprons = [manifest?.apron?.mesh, ...Object.values(manifest?.lightSets || {}).map((s) => s.apron?.mesh)].filter(Boolean);
  const mine = set ? set.apron.mesh : manifest?.apron?.mesh;
  const otherAprons = [...new Set(aprons.filter((n) => n !== mine))];
  if (!set) return otherAprons.length ? { ...manifest, otherAprons } : manifest;
  // a room (a crypt) has a night ambient of its own; without one it is not measured (sim/exposure.js)
  const rooms = manifest.rooms ? { rooms: manifest.rooms.map((r) => ({ ...r, ambient: set.rooms?.[r.id] })) } : {};
  return { ...manifest, ...rooms, lightmaps: set.lightmaps, apron: set.apron, interiorAmbient: set.interiorAmbient, lightSet: light.set, otherAprons };
}

// TUNING.exposure for a night look: its own outside exposure and inside reference (sim/exposure.js
// insideExposure reads inside, refAmbientFull, insideMin and insideMax).
export function nightExposure(E, L) {
  return { ...E, outside: L.outside, inside: L.inside, refAmbientFull: L.refAmbient, insideMin: L.insideMin, insideMax: L.insideMax };
}

// What the constant sky light and the glass of the page read from TUNING, set for the night before
// anything is built (main.js, once): sky.groundIrradiance * groundTint becomes the night sky's
// light on open ground, and the panes' sky glow and reflections fall by the night sky's share of
// the day's. Returns T.
export function applyNight(T, state) {
  const day = T.sky.groundIrradiance * luma(T.sky.groundTint);
  const top = Math.max(...state.sky);
  T.sky.groundTint = state.sky.map((v) => v / top);
  T.sky.groundIrradiance = top;
  const k = luma(state.sky) / day;
  const g = T.glass;
  Object.assign(g, {
    paneGlow: g.paneGlow * k, outsideGlow: g.outsideGlow * k,
    skyReflect: g.skyReflect.map((v) => v * k), groundReflect: g.groundReflect.map((v) => v * k),
  });
  return T;
}

// The address that loads the page with another light, keeping everything else (flags stay bare).
export function lightSearch(search, id) {
  const p = new URLSearchParams(search);
  p.delete("light");
  if (id === "night") p.append("light", "night");
  const enc = encodeURIComponent;
  const q = [...p].map(([k, v]) => (v === "" ? enc(k) : `${enc(k)}=${enc(v)}`)).join("&");
  return q ? `?${q}` : "";
}
