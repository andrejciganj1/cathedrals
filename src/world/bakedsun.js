// Materials of full-light churches (manifest lighting "full", sim/fulllight.js): their lightmaps
// already hold the sun, so they must not also receive the live DirectionalLight.
//
// Mechanism: BakedSunMaterial, a MeshStandardNodeMaterial whose lighting model skips the directional
// light (the sun), so point lights (the altar candles) still light it and no direct sun work is left
// in its shader (nor shadow lookups: a full-light church takes no live shadow). The lightmap reaches
// the screen as on any standard material (indirect diffuse = irradiance * albedo / pi, less the share
// the specular lobe reflects, as in WebGL).
//
// Options:
// - stops: the lightmap is log-encoded (manifest lightmapEncoding.transfer "log2"): the shader decodes
//   irradiance = lightMapIntensity * 2^((texel - 1) * stops) per channel (the texture is NoColorSpace).
// - shadowFloor: the material also takes live shadows (the baked ground apron): where something unbaked
//   (a tree, a house, a prop) shadows it in the sun's shadow map, its baked light is scaled down toward shadowFloor
//   (the sky's share of open ground). Needs mesh.receiveShadow = true.
// - open: [sky, sun] luminance of the page's open ground (sim/fulllight.js apronOpen): the material
//   also gets the live sun's specular, where the baked irradiance says the sun reaches it. The page's
//   ground is a standard material lit by the live sun, whose specular (F0 0.04, roughness 1) adds a
//   few percent at grazing views; without it the apron's edge showed as a 4% step.
//
// setBakedSun(light, far) must be called once with the live sun (fx/sunlight.js) before the first
// frame: the apron's shadow and specular read it.
import * as THREE from "three";
import {
  BasicShadowFilter, BRDF_GGX, cameraViewMatrix, clamp, dot, exp2, float, materialColor, materialEmissive,
  cameraPosition, materialReference, max, min, mix, normalView, normalWorld, pmremTexture, positionWorld, reflect,
  smoothstep, uniform, vec3, vec4,
} from "three/tsl";
import { TUNING } from "../tuning.js";
import { stoneFactor } from "./ageing.js";

// The standard lighting model without the directional light (the sun): the scene's lights are
// built as for any material (candles added later are picked up), and the sun's direct term is left
// out of the shader. (A LightsNode wrapping the scene's, listing all but the sun, built light nodes
// whose uniforms the renderer never updated: faces came out lit or black at random.)
class NoSunLightingModel extends THREE.PhysicalLightingModel {
  direct(input, builder) {
    if (input.lightNode?.light?.isDirectionalLight) return;
    super.direct(input, builder);
  }
}

// The live sun, for the apron's live shadow and specular (setBakedSun).
const sun = {
  light: null,
  shadow: null,
  direction: uniform(new THREE.Vector3(0, 1, 0)), // world, toward the sun
  colour: uniform(new THREE.Color(0, 0, 0)), // colour * intensity
};

// The sun's shadow from two maps (fx/sunlight.js): its own, sharp and near the eye, and, outside it,
// a coarse one of the whole ground taken from the same direction by a second light that lights
// nothing (`far`, a shadow node of it). Over `blend` of the near map's width at its edge the near
// result gives way to the far one, so nothing switches on or off as the near map moves.
//
// Both maps are depth only: three.js gives a shadow map a colour texture next to its depth texture
// (for coloured shadows through transmissive casters, which nothing here has), 64 MB for each
// 4096 map (2026-12-13).
class DepthShadowNode extends THREE.ShadowNode {
  setupRenderTarget(shadow, builder) {
    const { width, height } = shadow.mapSize;
    const depthTexture = new THREE.DepthTexture(width, height);
    depthTexture.name = "ShadowDepthTexture";
    depthTexture.compareFunction = builder.renderer.reversedDepthBuffer ? THREE.GreaterEqualCompare : THREE.LessEqualCompare;
    const shadowMap = builder.createRenderTarget(width, height, { count: 0 });
    shadowMap.depthTexture = depthTexture;
    return { shadowMap, depthTexture };
  }
}

class NearFarShadowNode extends DepthShadowNode {
  constructor(light, far, blend) {
    super(light);
    this.far = far;
    this.blend = blend;
  }

  setupShadowFilter(builder, inputs) {
    const near = super.setupShadowFilter(builder, inputs);
    const c = inputs.shadowCoord;
    const edge = min(min(c.x, c.y), min(c.x.oneMinus(), c.y.oneMinus()));
    return mix(this.far, near, smoothstep(0, this.blend, edge));
  }
}

// The live sun (fx/sunlight.js): its shadow is shared, so the apron and the sun's own lighting read
// one shadow node (a second shadow node of the same light would render the map twice). farLight:
// the far map's light (null: the near map alone); blend: see NearFarShadowNode.
export function setBakedSun(light, farLight = null, blend = 0.1) {
  sun.light = light;
  // The far map shows only shadows beyond the near map, small on screen: one hardware-filtered tap
  // (2x2 texels) instead of the near map's five (0.7 ms less on the Romanesque fields at 1080p).
  if (farLight) farLight.shadow.filterNode = BasicShadowFilter;
  sun.shadow = farLight ? new NearFarShadowNode(light, new DepthShadowNode(farLight), blend) : new DepthShadowNode(light);
  light.shadow.shadowNode = sun.shadow;
}

// The live sun's shared state for other materials lit like the open ground (world/grass.js):
// {light, shadow (the shadow node, null before setBakedSun), direction, colour (uniforms)}.
export function liveSun() {
  return sun;
}

// Per frame, from fx/sunlight.js.
export function updateBakedSun() {
  const l = sun.light;
  if (!l) return;
  sun.direction.value.subVectors(l.position, l.target.position).normalize();
  sun.colour.value.copy(l.color).multiplyScalar(l.intensity);
}

class BakedSunMaterial extends THREE.MeshStandardNodeMaterial {
  constructor({ stops, shadowFloor, open, weather }) {
    super();
    // What the shader is built from (customProgramCacheKey): which terms it has. The numbers are
    // uniforms read from these properties, so the meshes share one program per set of terms; the
    // program is built from the first such material, so every input is a materialReference, which
    // reads the drawn mesh's own material (a texture() or reference(..., this) would stay bound to
    // the first one: its lightmap on every mesh).
    this.bakedSun = { log2: stops !== null, shadow: shadowFloor !== null, open: open !== null, weather };
    this.bakedStops = stops ?? 0;
    this.bakedShadowFloor = shadowFloor ?? 1;
    this.bakedOpen = new THREE.Vector2(...(open ?? [0, 1]));
  }

  // three keys a node material's program on the nodes set on it before setup(), and the terms below
  // are made in setup(): without this, an apron and a church floor would share one program.
  customProgramCacheKey() {
    const { log2, shadow, open, weather } = this.bakedSun;
    const emissive = this.emissive && this.emissive.getHex() !== 0;
    return `${super.customProgramCacheKey()}|bakedSun:${log2}:${shadow}:${open}:${weather}:${emissive}:${!!this.lightMap}:${!!sun.light}:${this.reflection ? `${this.reflection.texture.uuid}${JSON.stringify(this.reflection.polish)}` : ""}`;
  }

  // Shine from a capture of the church's interior (world/reflections.js): {texture (PMREM), room
  // {at, min, max}, polish {strength, roughness, metal}, ambient (the room's median irradiance)}.
  setReflection(r) {
    this.reflection = r;
    this.needsUpdate = true;
  }

  // The reflected light, to be added to what the lightmap gives; only the shine, no diffuse light.
  reflected() {
    const { texture, room, polish, ambient } = this.reflection;
    const view = positionWorld.sub(cameraPosition).normalize();
    const ray = reflect(view, normalWorld);
    // where the ray leaves the room's box, seen from the capture point
    const safe = ray.add(1e-5); // never exactly 0
    const far = max(vec3(...room.max).sub(positionWorld).div(safe), vec3(...room.min).sub(positionWorld).div(safe));
    const hit = positionWorld.add(ray.mul(max(min(far.x, far.y, far.z), 0)));
    const light = pmremTexture(texture, polish.curved ? ray : hit.sub(vec3(...room.at)).normalize(), float(polish.roughness));
    const lum = dot(this.bakedIrradiance(), vec3(0.2126, 0.7152, 0.0722));
    const shade = clamp(lum.div(Math.max(ambient ?? 0, 1e-6)), ...TUNING.reflections.shade);
    // Karis' fit of the environment BRDF for this roughness
    const nv = clamp(dot(normalWorld, view.negate()), 0, 1), q = polish.roughness;
    const x = 1 - q, y = 0.0425 - 0.0275 * q;
    const a = min(float(x * x), exp2(nv.mul(-9.28))).mul(x).add(y);
    const scale = a.mul(-1.04).add(1.04 - 0.572 * q), bias = a.mul(1.04).add(-0.04 + 0.022 * q);
    const f0 = mix(vec3(0.04), materialColor.rgb, polish.metal);
    return light.mul(f0.mul(scale).add(bias)).mul(shade).mul(polish.strength);
  }

  setupLightingModel() {
    return new NoSunLightingModel();
  }

  // The lightmap's irradiance (log-decoded), dimmed in the live shadow for the apron.
  bakedIrradiance() {
    const { log2, shadow } = this.bakedSun;
    const intensity = materialReference("lightMapIntensity", "float");
    const texel = materialReference("lightMap", "texture").rgb; // uv: the map's channel (uv1)
    let irr = log2 ? exp2(texel.sub(1).mul(materialReference("bakedStops", "float"))).mul(intensity) : texel.mul(intensity);
    if (shadow && sun.shadow) irr = irr.mul(mix(materialReference("bakedShadowFloor", "float"), 1, sun.shadow));
    return irr;
  }

  setupLightMap(builder) {
    if (!builder.material.lightMap) return null;
    return new THREE.IrradianceNode(this.bakedIrradiance());
  }

  setup(builder) {
    // rain streaks on the stone the bake says is out of doors (world/ageing.js)
    if (this.bakedSun.weather && this.lightMap) this.colorNode = materialColor.mul(vec4(stoneFactor(this.bakedIrradiance()), 1));
    if (this.reflection && this.lightMap) {
      this.emissiveNode = materialEmissive.add(this.reflected());
      if (this.reflection.polish.metal) this.colorNode = materialColor.mul(vec4(vec3(1 - this.reflection.polish.metal), 1));
    }
    if (this.bakedSun.open && this.lightMap && sun.light) {
      let added = this.emissive && this.emissive.getHex() !== 0 ? materialEmissive : vec3(0);
      // the live sun's specular (the page's ground has it), where the bake says the sun reaches:
      // visibility from the baked level irradiance, (E - sky) / sun, open-ground luminances
      const open = materialReference("bakedOpen", "vec2");
      const irr = this.bakedIrradiance();
      const vis = clamp(dot(irr, vec3(0.2126, 0.7152, 0.0722)).sub(open.x).div(open.y), 0, 1);
      const shadowed = sun.shadow ? vis.mul(sun.shadow) : vis;
      const L = cameraViewMatrix.mul(vec4(sun.direction, 0)).xyz.normalize();
      const nl = clamp(dot(normalView, L), 0, 1);
      const spec = BRDF_GGX({ lightDirection: L, f0: vec3(0.04), f90: float(1), roughness: materialReference("roughness", "float") });
      added = added.add(sun.colour.mul(nl).mul(shadowed).mul(spec));
      this.emissiveNode = added;
    }
    return super.setup(builder);
  }
}

// A BakedSunMaterial with the properties of `material` (a MeshStandardMaterial); use the returned
// material in its place.
export function bakedSunMaterial(material, { stops = null, shadowFloor = null, open = null, weather = false } = {}) {
  const m = new BakedSunMaterial({ stops, shadowFloor, open, weather });
  for (const key in material) {
    if (key.startsWith("baked")) continue;
    m[key] = material[key];
  }
  m.needsUpdate = true;
  return m;
}
