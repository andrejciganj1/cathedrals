// The day sky: the Sky addon (SkyMesh) for the sun-lit air, with a softer look on top (haze toward
// the horizon, a paler zenith) and the page's own clouds. Only what the eye sees: the skylight on
// the world is the bake's (TUNING.sky.groundIrradiance), so the look changes no lighting.
import * as THREE from "three";
import { SkyMesh } from "three/addons/objects/SkyMesh.js";
import {
  Fn, cameraPosition, clamp, dot, exp, max, mix, normalize, positionWorld, smoothstep, texture, time, uniform, vec2, vec3, vec4,
} from "three/tsl";
import { TUNING } from "../tuning.js";
import { agxInverse } from "../sim/agx.js";
import { noiseTexture } from "./ageing.js";

// A colour given as the screen shows it (sRGB values), in the scene's linear light: the page
// tone-maps at the end of the frame, so this is the colour that AgX at the current exposure turns
// into that screen colour (sim/agx.js), updated before each render. Used by the fog and the haze.
const srgbToLinear = (c) => (c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));
export function screenColour(screen) {
  const scene = agxInverse(screen.map(srgbToLinear)); // at exposure 1
  const value = new THREE.Color();
  return uniform(value).onRenderUpdate(({ renderer }) => value.setRGB(...scene).multiplyScalar(1 / renderer.toneMappingExposure));
}

// Fair-weather clouds on a flat layer overhead: {cover, colour}. frozen: they stand still.
function clouds(dir, sun, frozen) {
  const C = TUNING.sky.clouds;
  const drift = frozen ? vec2(0) : vec2(time.mul(C.speed), time.mul(C.speed * 0.3));
  const p = dir.xz.div(max(dir.y, 0).add(C.curve)).mul(C.scale).add(drift).add(vec2(...C.offset));
  const tex = noiseTexture();
  const density = (q) => {
    const n = texture(tex, q).rg;
    return n.r.mul(0.62).add(texture(tex, q.mul(2.7).add(0.31)).g.mul(0.38));
  };
  const d = density(p);
  const fine = texture(tex, p.mul(9.1)).r.sub(0.5).mul(C.fray);
  const cover = smoothstep(C.from, C.to, d.add(fine)).mul(C.density).mul(smoothstep(C.horizon[0], C.horizon[1], dir.y));
  // thinner toward the sun: lit; thicker: the cloud shades itself
  const lit = clamp(d.sub(density(p.add(normalize(sun.xz).mul(C.shadeStep)))).mul(C.shade).add(0.72), 0, 1);
  return { cover, colour: mix(vec3(...C.dark), vec3(...C.bright), lit) };
}

export function createDaySky(frozen) {
  const S = TUNING.sky;
  const sky = new SkyMesh();
  sky.scale.setScalar(3000);
  const m = sky.material;
  const base = m.colorNode;
  const haze = screenColour(S.look.haze);
  m.colorNode = Fn(() => {
    const dir = normalize(positionWorld.sub(cameraPosition)).toVar();
    const air = base.rgb.mul(uniform(S.scale)).toVar();
    const lum = dot(air, vec3(0.2126, 0.7152, 0.0722));
    air.assign(mix(air, vec3(lum), S.look.grey).mul(S.look.lift));
    const c = clouds(dir, normalize(sky.sunPosition), frozen);
    const seen = mix(air, c.colour, c.cover);
    return vec4(mix(seen, haze, exp(max(dir.y, 0).div(-S.look.hazeHeight)).mul(S.look.hazeShare)), 1);
  })();
  m.fog = false; // the sky is the far distance itself (WebGL's Sky took no fog either)
  // SkyMesh puts every vertex exactly on the far plane (z = w). On a phone's GPU the clipping there is
  // not exact, and parts of the sky dropped out while the view turned (owner, 2026-12-13, day scenes
  // only: the night sky is an ordinary sphere). Just inside the far plane instead: TUNING.sky.depth
  // of the way, which is still behind everything nearer than about 2.8 km.
  const onFarPlane = m.vertexNode;
  m.vertexNode = Fn(() => {
    const p = vec4(onFarPlane).toVar();
    p.z.assign(p.w.mul(S.depth));
    return p;
  })();
  sky.cloudCoverage.value = 0; // the addon's own clouds are lit mauve; see clouds() above
  sky.turbidity.value = 4;
  sky.rayleigh.value = 1.5;
  sky.mieCoefficient.value = 0.005;
  sky.mieDirectionalG.value = 0.8;
  sky.sunPosition.value.set(0, 0.77, 0.64);
  sky.name = "sky";
  return sky;
}
