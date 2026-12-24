// The lectern inside each church (TUNING.lectern.spots, sim/lectern.js; owner, 2026-12-17: every
// historical lectern stood in a choir or a nave): the period's own reading stand, built in Blender
// (tools/blender/lecterns.py, build_lectern.py) as models/lecterns/<period>.glb, with its numbers in
// <period>.json (the desk's top centre and tilt, three.js axes in the model's frame, and the collider
// footprint). An open book in its period's manner lies on the desk (world/book.js); the menus open in it.
// If the model cannot be loaded, a plain stone stand drawn here takes its place.
//
// Light: as the clergy (world/clergy.js), the lectern and its book take no live sun (the church around
// them is fully baked, world/bakedsun.js). Once the church has loaded, a small cube map of the baked
// interior is rendered beside the desk and prefiltered (PMREM): its irradiance lights them, so they are
// as bright as the stone around them. The altar candles' point lights still reach them.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { lecternPlacement } from "../sim/lectern.js";
import { TUNING } from "../tuning.js";
import { bakedSunMaterial } from "./bakedsun.js";
import { withLampGlow } from "./lampglow.js";
import { createBook } from "./book.js";

const STONE = [0.32, 0.3, 0.26]; // linear albedo of the fallback stand, a pale weathered stone
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const models = new Map(); // period -> { state: "loading" | "ready" | "failed", scene, info }

// Starts loading a period's lectern; true once it is ready to place (or has failed, and the fallback
// stand will be used), false while it is still on its way.
export function lecternReady(periodId) {
  let m = models.get(periodId);
  if (!m) {
    m = { state: "loading", scene: null, info: null };
    models.set(periodId, m);
    const [glb, json] = [`models/lecterns/${periodId}.glb`, `models/lecterns/${periodId}.json`]
      .map((f) => new URL(`../../${f}`, import.meta.url).href);
    Promise.all([fetch(json).then((r) => (r.ok ? r.json() : Promise.reject(new Error(`${json}: ${r.status}`)))),
      loader.loadAsync(glb)])
      .then(([info, gltf]) => Object.assign(m, { state: "ready", scene: gltf.scene, info }))
      .catch((e) => {
        console.warn(`lectern ${periodId}:`, e.message);
        m.state = "failed";
      });
  }
  return m.state !== "loading";
}

function fallbackStand(g, light) {
  const PLINTH = TUNING.lectern.plinth;
  const stone = light(new THREE.MeshStandardMaterial({
    color: new THREE.Color().setRGB(...STONE), roughness: 1, metalness: 0,
  }));
  const part = (w, h, d, px, py, pz, rz = 0) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), stone);
    m.position.set(px, py, pz);
    m.rotation.z = rz;
    g.add(m);
  };
  const TILT = 0.45;
  part(PLINTH, 0.12, PLINTH, 0, 0.06, 0); // plinth
  part(0.34, 0.8, 0.5, 0, 0.52, 0); // post
  part(0.62, 0.1, 0.82, 0, 1.0, 0, TILT); // sloped desk, lower on the west side where the reader stands
  const h = PLINTH / 2;
  return {
    desk: { center: [-0.05 * Math.sin(TILT), 1.0 + 0.05 * Math.cos(TILT), 0], tilt: TILT },
    footprint: { x0: -h, x1: h, z0: -h, z1: h },
  };
}

// The lectern of church `churchId` (placement and walking colliders of that church). Call once
// lecternReady(periodId) is true. light(renderer, scene) captures the baked light around it, once,
// after the church has loaded; until then it is hidden (main.js shows it with its church).
export function createLectern(scene, churchId, placement, colliders, periodId) {
  const L = TUNING.lectern;
  const g = new THREE.Group();
  g.name = "lectern";
  const mats = [];
  const baked = new Map(); // a model material -> its baked-interior copy (shared like the original)
  const light = (m) => {
    if (!baked.has(m)) {
      m.envMapIntensity = 1;
      const b = bakedSunMaterial(m);
      baked.set(m, b);
      mats.push(b);
    }
    return baked.get(m);
  };
  const m = models.get(periodId);
  let desk, footprint;
  if (m?.state === "ready") {
    const model = m.scene.clone(); // shares geometry with the loaded model; materials are this lectern's
    model.traverse((o) => {
      if (o.isMesh) o.material = Array.isArray(o.material) ? o.material.map(light) : light(o.material);
    });
    g.add(model);
    ({ desk, footprint } = m.info);
  } else {
    ({ desk, footprint } = fallbackStand(g, light));
  }
  const place = lecternPlacement(L.spots[churchId], placement, colliders, footprint, L.maxFloor);
  const [x, y, z] = place.pos;
  g.position.set(x, y, z);
  g.rotation.y = place.yaw;
  g.visible = false;
  scene.add(g);
  const book = createBook(g, { center: desk.center, tilt: desk.tilt }, periodId, light);
  let envTarget = null;
  return {
    group: g,
    book,
    pos: [x, y + L.aimHeight, z],
    collider: place.collider,
    lit: false,
    // Renders the scene around it into a small cube map (without itself, the clergy, the glass shafts
    // and the highlight) and lights its materials with the prefiltered irradiance.
    light(renderer, sceneRoot) {
      const hidden = sceneRoot.children.filter((o) => o.visible &&
        (o === g || o.name.startsWith("cleric_") || o.name === "glasslight" || o.name === "highlight"));
      for (const o of hidden) o.visible = false;
      const rt = withLampGlow(sceneRoot, L.envSize, TUNING.night.electric.envSize, (size) => {
        const target = new THREE.CubeRenderTarget(size, { type: THREE.HalfFloatType });
        const cam = new THREE.CubeCamera(0.05, 500, target);
        cam.position.set(x, y + L.envHeight, z);
        cam.update(renderer, sceneRoot);
        return target;
      });
      for (const o of hidden) o.visible = true;
      const pmrem = new THREE.PMREMGenerator(renderer);
      envTarget?.dispose();
      envTarget = pmrem.fromCubemap(rt.texture);
      pmrem.dispose();
      rt.dispose();
      for (const mat of mats) {
        mat.envMap = envTarget.texture;
        mat.needsUpdate = true;
      }
      this.lit = true;
    },
  };
}
