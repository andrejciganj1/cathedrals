// Reflections on the polished surfaces of a full-light church (marble, brass, gold mosaic). The bake
// holds only diffuse light, so these looked matte. Once a church has loaded, its baked interior is
// rendered once into a small cube map from the middle of its main room and prefiltered (PMREM), as is
// done around the cleric and the lectern; world/bakedsun.js adds it as the surface's shine alone.
// One capture stands for the whole church, so the reflected ray is corrected to the room's box, and
// the shine is dimmed where the lightmap says little light arrives. Numbers: TUNING.reflections.
import * as THREE from "three";
import { TUNING } from "../tuning.js";
import { reflectionRoom, polishOf } from "../sim/reflections.js";

const R = TUNING.reflections;

export function createReflections() {
  const done = new Map(); // church id -> { model, target }

  function capture(renderer, scene, c, model) {
    const meshes = [];
    model.traverse((o) => {
      const polish = o.isMesh && o.material.setReflection && polishOf(o.name, R.materials);
      if (polish) meshes.push([o, polish]);
    });
    const room = meshes.length ? reflectionRoom(c.interiors, R.height) : null;
    if (!room) return null;
    const rt = new THREE.CubeRenderTarget(R.size, { type: THREE.HalfFloatType });
    const cam = new THREE.CubeCamera(0.05, 500, rt);
    cam.position.set(...room.at);
    const hidden = scene.children.filter((o) => o.visible && (o.name.startsWith("cleric_") || o.name === "glasslight" || o.name === "highlight"));
    for (const o of hidden) o.visible = false;
    cam.update(renderer, scene);
    for (const o of hidden) o.visible = true;
    const pmrem = new THREE.PMREMGenerator(renderer);
    const target = pmrem.fromCubemap(rt.texture);
    pmrem.dispose();
    rt.dispose();
    for (const [o, polish] of meshes) o.material.setReflection({ texture: target.texture, room, polish, ambient: c.ambient });
    return target;
  }

  // Per frame: captures at most one newly loaded church; true while one was still waiting (the start
  // veil stays down for it). churches: world/churches.js's API.
  return {
    update(renderer, scene, churches) {
      for (const c of churches ? churches.all() : []) {
        const model = c.status === "loaded" ? churches.models().get(c.id) : null;
        const was = done.get(c.id);
        if (was && was.model !== model) { was.target?.dispose(); done.delete(c.id); }
        if (!model || done.has(c.id)) continue;
        done.set(c.id, { model, target: capture(renderer, scene, c, model) });
        return true;
      }
      return false;
    },
  };
}
