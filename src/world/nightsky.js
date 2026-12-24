// The night sky (the visit is by night, sim/light.js): a dome with a dark gradient, stars, and the
// full moon where the baked moon stands, with a soft glow round it. In place of the day's SkyMesh
// (world/ground.js); named "sky" like it. The gradient is the night sky's own light (its mean
// radiance, state.skyRadiance), so it sits in the same units as the lit world; the moon's disc and
// the stars are given as what the screen should show at the outside exposure (TUNING.night.sky), for
// a real full moon at a night-adapted exposure is a white glare without a face.
// The moon's image: src/world/moon.webp (tools/sky.py, from NASA's CGI Moon Kit, public domain).
import * as THREE from "three";
import {
  acos, cameraPosition, clamp, cross, dot, exp, float, floor, fract, length, mix, normalize, positionWorld,
  pow, sin, smoothstep, step, texture, vec2, vec3, vec4,
} from "three/tsl";
import { TUNING } from "../tuning.js";

const luma = ([r, g, b]) => 0.2126 * r + 0.7152 * g + 0.0722 * b;

// state: sim/light.js nightState.
export function createNightSky(state) {
  const S = TUNING.night.sky;
  const outside = TUNING.night.looks[state.look].outside;
  const moonTex = new THREE.TextureLoader().load(new URL("./moon.webp", import.meta.url).href);
  moonTex.colorSpace = THREE.SRGBColorSpace;

  const dir = normalize(positionWorld.sub(cameraPosition));
  // the sky's own light: darker overhead, lighter toward the horizon (and below it, where the far
  // hills and the fog stand in front)
  const tint = vec3(...state.sky.map((v) => (v / luma(state.sky)) * state.skyRadiance));
  let col = tint.mul(mix(float(S.horizon), float(S.zenith), pow(clamp(dir.y, 0, 1), 0.45)));

  // stars: one in `starShare` of the cells of a grid across the direction, each a small soft dot,
  // few of them bright; none near the horizon
  const p = dir.mul(S.starCells);
  const cell = floor(p);
  const h = fract(sin(dot(cell, vec3(127.1, 311.7, 74.7))).mul(43758.5453));
  const off = vec3(fract(h.mul(57.31)), fract(h.mul(113.7)), fract(h.mul(7.13))).sub(0.5).mul(0.6);
  const d = length(fract(p).sub(0.5).sub(off));
  const bright = pow(fract(h.mul(311.3)), 4).mul(0.9).add(0.1);
  const star = smoothstep(S.starSize, 0, d).mul(step(1 - S.starShare, h)).mul(bright).mul(smoothstep(0.02, 0.2, dir.y));
  col = col.add(vec3(1, 0.96, 0.9).mul(S.stars / outside).mul(star));

  // the moon: a disc of moonDeg across, its image looked up in the plane across the moon's direction
  const md = new THREE.Vector3(...state.direction).normalize();
  const right = new THREE.Vector3().crossVectors(md, new THREE.Vector3(0, 1, 0)).normalize();
  const up = new THREE.Vector3().crossVectors(right, md).normalize();
  const r = Math.sin((S.moonDeg * Math.PI) / 360);
  const x = dot(dir, vec3(right.x, right.y, right.z));
  const y = dot(dir, vec3(up.x, up.y, up.z));
  const facing = dot(dir, vec3(md.x, md.y, md.z));
  const disc = smoothstep(r, r * 0.96, length(vec2(x, y))).mul(step(0, facing));
  const face = texture(moonTex, vec2(x.div(r).mul(0.5).add(0.5), y.div(r).mul(0.5).add(0.5))).rgb;
  const moonColour = vec3(...state.color.map((v) => 0.5 + 0.5 * v)); // the disc itself is nearly white
  const moon = face.mul(moonColour).mul(S.moon / outside);
  const angle = acos(clamp(facing, -1, 1));
  const halo = vec3(...state.color).mul((S.moon * S.halo) / outside).mul(exp(angle.negate().div((S.haloDeg * Math.PI) / 180)));
  col = mix(col.add(halo), moon, disc);

  const m = new THREE.MeshBasicNodeMaterial({ side: THREE.BackSide, depthWrite: false });
  m.colorNode = vec4(col, 1);
  m.fog = false; // the sky is the far distance itself
  const sky = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), m);
  sky.scale.setScalar(3000);
  sky.name = "sky";
  sky.frustumCulled = false;
  return sky;
}
