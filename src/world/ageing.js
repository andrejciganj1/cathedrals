// Wear and weather on the outside, drawn by the page over the plain materials (no bake involved):
// bare earth and turf that vary, a road with ruts and ragged edges, damp and streaks on house walls,
// and rain streaks on the churches' outer stone. Everything here is a colour factor with a mean of
// about 1, so the baked and calibrated brightness holds. Numbers: TUNING.ageing.
import * as THREE from "three";
import {
  clamp, dot, float, max, mix, normalWorldGeometry, positionWorld, smoothstep, texture, uv, vec2, vec3,
} from "three/tsl";
import { TUNING } from "../tuning.js";
import { tileNoise } from "../sim/noise.js";

const A = TUNING.ageing;
const SIZE = 256;
let noiseTex = null;

// Two independent tileable noises (r: broad, g: finer), mean 0.5; one texture for the whole page.
export function noiseTexture() {
  if (noiseTex) return noiseTex;
  const r = tileNoise(SIZE, { seed: 11, cells: 4, octaves: 5 });
  const g = tileNoise(SIZE, { seed: 23, cells: 8, octaves: 5 });
  const data = new Uint8Array(SIZE * SIZE * 2);
  for (let i = 0; i < r.length; i++) { data[i * 2] = r[i]; data[i * 2 + 1] = g[i]; }
  noiseTex = new THREE.DataTexture(data, SIZE, SIZE, THREE.RGFormat, THREE.UnsignedByteType);
  noiseTex.colorSpace = THREE.NoColorSpace;
  noiseTex.wrapS = noiseTex.wrapT = THREE.RepeatWrapping;
  noiseTex.magFilter = THREE.LinearFilter;
  noiseTex.minFilter = THREE.LinearMipmapLinearFilter;
  noiseTex.generateMipmaps = true;
  noiseTex.anisotropy = 4;
  noiseTex.needsUpdate = true;
  return noiseTex;
}

// noise at a point given in metres, one tile every `metres`; -1..1, mean 0
const at = (p, metres) => texture(noiseTexture(), p.div(metres)).rg.sub(0.5).mul(2);

// The open ground at the drawn point: {earth, turf}, colour factors for bare soil and for grass.
export function groundFactors() {
  const G = A.ground;
  const p = positionWorld.xz;
  const broad = at(p, G.tiles[0]), mid = at(p.yx, G.tiles[1]), fine = at(p, G.tiles[2]), grit = at(p.yx, G.tiles[3]);
  // worn and dry (light, warm) against damp and trodden (dark)
  const wear = clamp(broad.r.mul(0.6).add(mid.r.mul(0.7)).mul(0.5).add(0.5), 0, 1);
  const grain = fine.g.mul(G.grain).add(grit.g.mul(G.grit)).add(mid.g.mul(G.mottle)).add(1);
  const stones = smoothstep(G.stones[0], G.stones[1], fine.r).mul(G.stones[2]);
  const earth = mix(vec3(...G.damp), vec3(...G.dry), wear).mul(grain).add(stones);
  const turf = mix(vec3(...G.lush), vec3(...G.straw), wear).mul(mid.g.mul(G.mottle).add(1));
  return { earth, turf };
}

// The road: {factor, opacity}. uv.x runs across it (roadGeometry): two wheel ruts, a trodden
// middle, and edges that break up into the ground.
export function roadFactors(width) {
  const R = A.road;
  const p = positionWorld.xz;
  const broad = at(p, R.tiles[0]), fine = at(p.yx, R.tiles[1]);
  const across = uv().x.sub(0.5).mul(width).add(broad.r.mul(R.wander)); // metres from the middle
  const rut = smoothstep(R.rutWidth, 0, across.abs().sub(R.gauge / 2).abs());
  const wear = broad.g.mul(0.5).add(0.5);
  const factor = mix(vec3(...R.damp), vec3(...R.dry), wear)
    .mul(fine.g.mul(R.grain).add(1))
    .mul(rut.mul(R.rut).oneMinus());
  const edge = float(width / 2).sub(uv().x.sub(0.5).mul(width).abs()); // metres to the edge
  const opacity = smoothstep(0, R.edge, edge.add(broad.r.add(fine.r.mul(0.6)).mul(R.ragged)).sub(R.ragged * 0.4));
  return { factor, opacity };
}

// Stone paving: dirt trodden into it in patches, cleaner where people walk.
export function pavingFactor() {
  const P = A.paving;
  const p = positionWorld.xz;
  const broad = at(p, P.tiles[0]), fine = at(p.yx, P.tiles[1]);
  const dirt = clamp(broad.r.mul(0.5).add(fine.r.mul(0.3)).add(0.5), 0, 1);
  return mix(vec3(...P.clean), vec3(...P.dirty), dirt).mul(fine.g.mul(P.grain).add(1));
}

// Coordinates on an upright face: metres along it and metres above the ground.
function onWall() {
  const n = normalWorldGeometry, p = positionWorld;
  const flat = vec2(n.z.negate(), n.x).div(max(n.xz.length(), 0.2));
  return { along: dot(p.xz, flat).add(n.x.mul(3.7)), y: p.y };
}

// House walls: splash-back damp near the ground, streaks under the eaves, blotches.
// eaves: darken the top of a box wall (uv.y near 1), where the roof overhangs.
export function wallFactor({ eaves = false } = {}) {
  const W = A.wall;
  const { along, y } = onWall();
  const blotch = at(vec2(along, y), W.tiles[0]);
  const streak = at(vec2(along, y.mul(W.stretch)), W.tiles[1]);
  const damp = smoothstep(W.dampHeight, 0, y.add(blotch.g.mul(0.5))).mul(W.damp);
  let f = vec3(1).add(vec3(...W.blotch).mul(blotch.r)).mul(streak.g.mul(W.streak).add(1));
  f = f.mul(mix(vec3(1), vec3(...W.dampTint), damp));
  if (eaves) f = f.mul(smoothstep(1 - W.eavesDepth, 1, uv().y).mul(W.eaves).oneMinus());
  return f;
}

// Roofs: moss and lichen in patches, paler sun-bleached areas.
export function roofFactor() {
  const R = A.roof;
  const p = vec2(positionWorld.x.add(positionWorld.y.mul(0.7)), positionWorld.z.add(positionWorld.y.mul(0.7)));
  const broad = at(p, R.tiles[0]), fine = at(p.yx, R.tiles[1]);
  const moss = smoothstep(R.moss[0], R.moss[1], broad.r.add(fine.g.mul(0.5)));
  return mix(vec3(1), vec3(...R.mossTint), moss.mul(R.mossShare)).mul(broad.g.mul(R.blotch).add(1)).mul(fine.r.mul(R.grain).add(1));
}

// A church's outer stone: rain streaks and soot, only where the bake says the surface is out of
// doors (irradiance: the lightmap's, in bake units; inside it is many times darker).
export function stoneFactor(irradiance) {
  const S = A.stone;
  const { along, y } = onWall();
  const blotch = at(vec2(along, y), S.tiles[0]);
  const streak = at(vec2(along, y.mul(S.stretch)), S.tiles[1]);
  const lum = dot(irradiance, vec3(0.2126, 0.7152, 0.0722));
  const open = smoothstep(S.open[0], S.open[1], lum);
  const upright = smoothstep(0.9, 0.5, normalWorldGeometry.y.abs());
  const run = clamp(streak.g.mul(0.5).add(blotch.r.mul(0.5)).mul(0.9).add(0.45), 0, 1);
  const foot = smoothstep(S.dampHeight, 0, y.add(blotch.g)).mul(S.damp);
  const worn = mix(vec3(...S.clean), vec3(...S.stained), run.mul(upright)).mul(foot.oneMinus());
  return mix(vec3(1), worn, open);
}
