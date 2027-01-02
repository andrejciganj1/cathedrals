// Live light for preview churches (built with --preview: no bake, so no lightmaps). Outside, the
// sky's constant ambient (the open ground's value, world/ground.js) weighted by how much sky a
// surface faces; inside an interior box, a small fixed fraction of it (TUNING.preview.inside).
// The live sun, its shadows and the stained-glass effects work as for a baked church. A rough
// stand-in for judging shapes and layout: no bounce light, no darkened corners.
import * as THREE from "three";
import { TUNING } from "../tuning.js";
import { applySkyLight } from "./ground.js";
import { Fn, Loop, clamp, float, materialLightMap, max, min, mix, normalWorld, positionWorld, uniform, uniformArray } from "three/tsl";

const MAX_BOXES = 48; // headroom: the Gothic has 37 (vessel, aisles, transept, apse, walkway, 3 per chapel, tower halls, triforia)

// Share of the open-ground sky light a surface gets. A surface faces into a church when a point
// `offset` in front of it lies inside an interior box; it fades in over `fade` metres past the box
// face. An open surface sees (1 + n.y) / 2 of the sky and the rest of the ground, which bounces a little.
function previewSky(u) {
  return Fn(() => {
    const n = normalWorld.normalize();
    const p = positionWorld.add(n.mul(u.offset));
    const inside = float(0).toVar();
    Loop({ start: 0, end: u.count, type: "int", condition: "<" }, ({ i }) => {
      const d = min(p.sub(u.min.element(i)), u.max.element(i).sub(p));
      inside.assign(max(inside, clamp(min(d.x, min(d.y, d.z)).div(u.fade), 0, 1)));
    });
    const open = float(0.5).mul(n.y.add(1)).add(u.bounce.mul(0.5).mul(float(1).sub(n.y)));
    return mix(open, u.inside, inside);
  })();
}

class PreviewLightMaterial extends THREE.MeshStandardNodeMaterial {
  // three shares one program among materials whose nodes match before setup(), and the program
  // reads the uniforms of the material it was built from: key it on the church's uniform set.
  customProgramCacheKey() {
    return `${super.customProgramCacheKey()}|preview:${this.previewLight.id}`;
  }

  setupLightMap(builder) {
    if (!builder.material.lightMap) return null;
    return new THREE.IrradianceNode(materialLightMap.mul(previewSky(this.previewLight)));
  }
}

// interiors: the church's interior boxes in world coordinates ({min, max}, as ChurchState.interiors).
// Returns a material to use in place of `material` (a MeshStandardMaterial).
export function applyPreviewLight(material, interiors) {
  const m = new PreviewLightMaterial();
  for (const key in material) m[key] = material[key];
  applySkyLight(m);
  m.previewLight = previewUniforms(interiors);
  m.needsUpdate = true;
  return m;
}

// One uniform set per church (its interiors array), shared by its meshes.
const uniformSets = new WeakMap();
let nextSet = 0;
function previewUniforms(interiors) {
  if (uniformSets.has(interiors)) return uniformSets.get(interiors);
  const P = TUNING.preview;
  const boxes = interiors.slice(0, MAX_BOXES);
  if (interiors.length > MAX_BOXES) console.warn(`preview light: only the first ${MAX_BOXES} interior boxes are used`);
  const pad = (list) => [...list, ...Array(MAX_BOXES - list.length).fill(new THREE.Vector3())];
  const set = {
    id: nextSet++,
    // Grown by P.grow so the walls and arcades between neighbouring boxes (nave and aisles) count as
    // inside too; less than a wall's thickness, so outer faces stay outside.
    min: uniformArray(pad(boxes.map((b) => new THREE.Vector3(...b.min).subScalar(P.grow))), "vec3"),
    max: uniformArray(pad(boxes.map((b) => new THREE.Vector3(...b.max).addScalar(P.grow))), "vec3"),
    count: uniform(boxes.length, "int"),
    inside: uniform(P.inside), offset: uniform(P.offset), fade: uniform(P.fade), bounce: uniform(P.bounce),
  };
  uniformSets.set(interiors, set);
  return set;
}

// The interior ambient a preview church reports for the eye's exposure (ChurchState.ambient).
export function previewAmbient() {
  return TUNING.sky.groundIrradiance * TUNING.preview.inside;
}
