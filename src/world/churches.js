// Church manifests, glb models with baked lightmaps, and placeholder blocks.
// Manifests are fetched for every church at start (they are small), so colliders, the period menu and
// quiz work before any model loads. Models stream in and out with the player (TUNING.stream).
// A church whose manifest, model or lightmap fails to load, or whose model lacks a mesh the
// manifest names, logs one console.warn and keeps a grey placeholder block.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { TUNING } from "../tuning.js";
import { toWorld, boxToWorld, aabbToWorld } from "../sim/place.js";
import { plan, resolveStatus, missingMeshes } from "../sim/stream.js";
import { interiorLightmaps, texelIrradiance, median } from "../sim/ambient.js";
import { applySkyLight } from "./ground.js";
import { applyPreviewLight, previewAmbient } from "./preview.js";
import { stainedPaneMaterial } from "../fx/glasslight.js";
import { buildTriangleBVH, TRI_DOUBLE, TRI_PANE } from "../sim/pick.js";
import { previewChanged } from "../sim/preview.js";
import { isFullLight, apronOpen } from "../sim/fulllight.js";
import { bakedSunMaterial } from "./bakedsun.js";
import { markLamp } from "./lampglow.js";
import { withLight } from "../sim/light.js";

// Baked models, or with { preview: true } the --preview builds (tools/preview.py), lit live.
const MODELS = new URL("../../models/", import.meta.url);
const PREVIEW_MODELS = new URL("../../models-preview/", import.meta.url);
// Placeholder without a manifest: TUNING.placeholder (20 m east-west, 20 m north-south, 15 m high,
// east of the door); its collider is the floor plan of the same bounds.
const FALLBACK_BOUNDS = TUNING.placeholder;
const FALLBACK_COLLIDER = { x0: FALLBACK_BOUNDS.min[0], x1: FALLBACK_BOUNDS.max[0], z0: FALLBACK_BOUNDS.min[2], z1: FALLBACK_BOUNDS.max[2] };
const PLACEHOLDER_COLOR = 0x8a8a8a;

const gltfLoader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const textureLoader = new THREE.TextureLoader();

async function fetchManifest(id, models, { noStore = false } = {}) {
  const res = await fetch(new URL(`${id}/manifest.json`, models), noStore ? { cache: "no-store" } : undefined);
  if (!res.ok) throw new Error(`manifest HTTP ${res.status}`);
  const m = await res.json();
  if (m.id !== id) throw new Error(`manifest id "${m.id}" does not match "${id}"`);
  return m;
}

function placeholderMesh(id, bounds) {
  const [x0, y0, z0] = bounds.min;
  const [x1, y1, z1] = bounds.max;
  const mesh = new THREE.Mesh(
    new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0),
    applySkyLight(new THREE.MeshStandardMaterial({ color: PLACEHOLDER_COLOR, roughness: 1, metalness: 0 }))
  );
  mesh.position.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
  mesh.castShadow = mesh.receiveShadow = true;
  mesh.name = `${id}_placeholder`;
  return mesh;
}

function disposeObject(root) {
  root.traverse((o) => {
    if (!o.isMesh) return;
    o.geometry.dispose();
    for (const m of Array.isArray(o.material) ? o.material : [o.material]) {
      // material maps, and a ShaderMaterial's texture uniforms (stained panes); keep the shared sky map
      const values = [...Object.values(m), ...Object.values(m.uniforms || {}).map((u) => u && u.value)];
      for (const v of values) if (v && v.isTexture && !v.userData.shared) v.dispose();
      m.dispose();
    }
  });
}

// Interior ambient level: the median irradiance of the texels of the interior-only lightmaps
// (sim/ambient.js), read from the loaded images at up to 128 px. For non-baked things inside the
// church (candle wax) through world/ground.js applyAmbient.
const AMBIENT_SAMPLE_PX = 128;
function interiorAmbient(manifest, textures) {
  const names = new Set(interiorLightmaps(manifest.lightmaps));
  const canvas = document.createElement("canvas");
  const g = canvas.getContext("2d", { willReadFrequently: true });
  const values = [];
  for (const [name, tex] of textures) {
    if (!names.has(name)) continue;
    const img = tex.image;
    const k = Math.min(1, AMBIENT_SAMPLE_PX / Math.max(img.width, img.height));
    canvas.width = Math.max(1, Math.round(img.width * k));
    canvas.height = Math.max(1, Math.round(img.height * k));
    g.drawImage(img, 0, 0, canvas.width, canvas.height);
    const px = g.getImageData(0, 0, canvas.width, canvas.height).data;
    const intensity = manifest.lightmaps[name].intensity;
    for (let i = 0; i < px.length; i += 4) {
      const e = texelIrradiance(px[i], px[i + 1], px[i + 2], intensity);
      if (e !== null) values.push(e);
    }
  }
  return median(values);
}

// interiors: the church's interior boxes in world coordinates (preview light only). progress: { done,
// total }, the files fetched so far, for the start veil's loading line.
async function loadModel(id, manifest, models, interiors, progress) {
  const base = new URL(`${id}/`, models);
  const entries = Object.entries(manifest.lightmaps || {});
  const stained = (manifest.windows || []).filter((w) => w.glass === "stained");
  // Fetch the glb, lightmaps and stained glass in parallel (the manifest already lists every file).
  Object.assign(progress, { done: 0, total: 1 + entries.length + stained.length });
  const counted = (loader, file) => loader.loadAsync(new URL(file, base).href).then((r) => { progress.done++; return r; });
  const [gltf, maps, glassMaps] = await Promise.all([
    counted(gltfLoader, manifest.model),
    Promise.all(entries.map(([, lm]) => counted(textureLoader, lm.file))),
    Promise.all(stained.map((w) => counted(textureLoader, w.texture))),
  ]);
  const model = gltf.scene;
  const disposeTextures = () => {
    for (const t of maps) t.dispose();
    for (const t of glassMaps) t.dispose();
  };
  try {
    const missing = missingMeshes(manifest, (n) => {
      const o = model.getObjectByName(n);
      return { isMesh: !!o?.isMesh, hasUv1: !!o?.geometry?.attributes?.uv1 };
    });
    if (missing.length) {
      disposeTextures();
      disposeObject(model);
      return { model: null, result: "stale", detail: `model lacks ${missing.join(", ")}` };
    }

    const glass = new Set((manifest.windows || []).map((w) => w.mesh));
    // The ground aprons of the light states not shown (sim/light.js withLight): the day's at night,
    // the night's by day.
    for (const name of manifest.otherAprons || []) {
      const o = model.getObjectByName(name);
      if (o) o.visible = false;
    }
    // A full-light church (sim/fulllight.js) neither casts nor takes the live sun's shadow: its
    // lightmaps hold the sun, shadows included. Only its ground apron takes live shadows (of trees,
    // houses and props), below.
    const full = isFullLight(manifest);
    model.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = !full && !glass.has(o.name);
      o.receiveShadow = !full;
    });

    const log2 = manifest.lightmapEncoding?.transfer === "log2";
    entries.forEach(([name, lm], i) => {
      const mesh = model.getObjectByName(name);
      const tex = maps[i];
      tex.flipY = false;
      tex.channel = 1; // TEXCOORD_1, which GLTFLoader exposes as uv1
      // log-encoded maps hold log values, not sRGB colours: no decode on upload
      tex.colorSpace = log2 ? THREE.NoColorSpace : THREE.SRGBColorSpace;
      // Bright and _dim parts share one glTF material: clone before giving each its own map.
      mesh.material = mesh.material.clone();
      mesh.material.lightMap = tex;
      mesh.material.lightMapIntensity = lm.intensity;
      if (full) {
        const apron = lm.part === "apron";
        mesh.material = bakedSunMaterial(mesh.material, {
          stops: log2 ? lm.stops : null,
          shadowFloor: apron ? manifest.apron.shadowFloor : null,
          open: apron ? apronOpen(manifest.apron) : null,
          // by day only: at night the candlelit inside is as bright as the outside, so the bake
          // cannot tell them apart
          weather: !manifest.lightSet && /_(stone|brick|plaster)_/.test(name) && !/_(pier|dim)/.test(name),
        });
        // at night an electric lamp's glass glows (the light it throws is in the lightmaps)
        const el = manifest.lightSet && manifest.electric;
        if (el && lm.material === el.glass) {
          const E = TUNING.night.electric;
          const shown = E.glass / TUNING.night.looks[manifest.lightSets[manifest.lightSet].look].inside;
          mesh.material.emissive.setRGB(...el.color.map((v) => v * shown));
          markLamp(mesh.material, (el.lamps[0].candelas * TUNING.candles.intensity) / E.area / shown);
        }
        if (apron) {
          // The ground: the page's ground plane has a hole here (world/ground.js), and like that
          // plane the apron is pushed back in depth so a church floor at ground level wins.
          Object.assign(mesh.material, { metalness: 0, roughness: 1, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 4 });
          mesh.receiveShadow = true;
        }
      }
    });
    // A preview build has no lightmaps: its opaque meshes get the live preview light instead.
    if (manifest.preview) {
      model.traverse((o) => {
        if (!o.isMesh || glass.has(o.name)) return;
        o.material = applyPreviewLight(o.material.clone(), interiors);
      });
    }
    // Stained panes show their glass: the window's texture (manifest glassTextureEncoding: sRGB,
    // flipY false, TEXCOORD_0) in fx/glasslight.js's opaque pane material, which glows from inside and
    // looks dark from outside. Clear panes keep their plain tinted material. No pane casts a shadow;
    // fx/glasslight.js puts an invisible caster in each stained opening.
    stained.forEach((w, i) => {
      const mesh = model.getObjectByName(w.mesh);
      const tex = glassMaps[i];
      tex.flipY = false;
      tex.colorSpace = THREE.SRGBColorSpace;
      mesh.material.dispose();
      mesh.material = stainedPaneMaterial(tex, w.inward);
      if (manifest.lightSet && manifest.electric) { // a church lit inside by electric light shows its glass to the street
        const k = TUNING.night.electric.pane / TUNING.night.looks[manifest.lightSets[manifest.lightSet].look].outside;
        mesh.material.uniforms.litInside.value.setRGB(...manifest.electric.color.map((v) => v * k));
      }
    });
    // Clear panes of a full-light church: no live sun either (it is not in the shadow map, so the sun
    // would light the inner face of a north window); they keep their tint over what lies behind.
    if (full) {
      const patched = new Map(); // the panes share their glTF material: one patched copy each
      for (const w of manifest.windows || []) {
        const mesh = w.glass === "stained" ? null : model.getObjectByName(w.mesh);
        if (!mesh?.material?.isMeshStandardMaterial) continue;
        if (!patched.has(mesh.material)) patched.set(mesh.material, bakedSunMaterial(mesh.material.clone()));
        mesh.material = patched.get(mesh.material);
      }
    }
    // Shadows from the sun-facing (front) faces. three's default for FrontSide materials draws back
    // faces into the shadow map, which lets light leak in a strip a few cm wide where the floor
    // meets the inside face of a wall; the walls are closed solids, so front faces are correct.
    model.traverse((o) => {
      if (o.isMesh && o.castShadow) o.material.shadowSide = THREE.FrontSide;
    });
    // Interior ambient level: the build's manifest.interiorAmbient (R18b: area-weighted median
    // irradiance of the visible faces inside the interior boxes); the canvas measure of the interior
    // lightmaps is only a fallback for a manifest without it.
    let ambient = manifest.preview ? previewAmbient() : manifest.interiorAmbient;
    if (!(ambient > 0) && !log2) { // the canvas fallback reads sRGB maps only
      try {
        ambient = interiorAmbient(manifest, entries.map(([name], i) => [name, maps[i]]));
      } catch (e) {
        console.warn(`church ${id}: interior ambient not measured (${e.message})`);
      }
    }
    return { model, result: "ok", ambient: Number.isFinite(ambient) ? ambient : null };
  } catch (e) {
    disposeTextures();
    disposeObject(model);
    throw e;
  }
}

// Occlusion for the quiz pick ray: a triangle BVH (sim/pick.js) over every mesh of the placed model,
// in world coordinates, except clear glass panes (you see through them). Stained panes block: their
// pane material is opaque, so nothing behind them is visible. fx/glasslight.js's invisible shadow
// casters are not part of the model. The model must already be in the scene graph (world matrices).
// Without it (a build failure, which only warns) the church's quiz targets are not picked.
function occluderBVH(model, manifest) {
  const clear = new Set((manifest.windows || []).filter((w) => w.glass !== "stained").map((w) => w.mesh));
  const panes = new Set((manifest.windows || []).map((w) => w.mesh));
  model.updateWorldMatrix(true, true);
  const meshes = [];
  model.traverse((o) => { if (o.isMesh && !clear.has(o.name)) meshes.push(o); });
  const count = (g) => (g.index ? g.index.count : g.attributes.position.count) / 3;
  const n = meshes.reduce((a, m) => a + count(m.geometry), 0);
  const tris = new Float32Array(n * 9);
  const flags = new Uint8Array(n);
  const v = new THREE.Vector3();
  let k = 0;
  for (const m of meshes) {
    const g = m.geometry;
    const pos = g.attributes.position;
    const mats = Array.isArray(m.material) ? m.material : [m.material];
    const f = (mats.some((mt) => mt.side !== THREE.FrontSide) ? TRI_DOUBLE : 0) | (panes.has(m.name) ? TRI_PANE : 0);
    const flip = m.matrixWorld.determinant() < 0; // mirrored: winding reverses
    for (let t = 0; t < count(g); t++, k++) {
      for (let c = 0; c < 3; c++) {
        const corner = flip && c > 0 ? 3 - c : c;
        const i = g.index ? g.index.getX(t * 3 + corner) : t * 3 + corner;
        v.fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld);
        tris[k * 9 + c * 3] = v.x;
        tris[k * 9 + c * 3 + 1] = v.y;
        tris[k * 9 + c * 3 + 2] = v.z;
      }
      flags[k] = f;
    }
  }
  return buildTriangleBVH(tris, flags);
}

function worldData(placement, manifest) {
  if (!manifest) {
    return {
      bounds: aabbToWorld(placement, FALLBACK_BOUNDS),
      colliders: [boxToWorld(placement, FALLBACK_COLLIDER)],
      interiors: [], windows: [], quiz: [],
    };
  }
  return {
    bounds: aabbToWorld(placement, manifest.bounds),
    colliders: manifest.colliders.map((b) => boxToWorld(placement, b)),
    interiors: manifest.interiors.map((b) => aabbToWorld(placement, b)),
    windows: manifest.windows.map((w) => ({ ...w, corners: w.corners.map((c) => toWorld(placement, c)) })),
    quiz: manifest.quiz.map((b) => aabbToWorld(placement, b)),
  };
}

// opts.preview: load the --preview builds from models-preview/ (?preview). opts.light: the visit's
// light (sim/light.js pickLight): at night a church with that light set is shown by its manifest as
// withLight makes it (the set's lightmaps, apron and interior ambient).
export function createChurches(scene, layout, opts = {}) {
  const models = opts.preview ? PREVIEW_MODELS : MODELS;
  const churches = layout.churches.map((c) => {
    const placement = { pos: [c.pos[0], c.pos[1]] };
    const root = new THREE.Group();
    root.name = `church_${c.id}`;
    root.position.set(placement.pos[0], 0, placement.pos[1]);
    scene.add(root);
    return {
      // public ChurchState
      state: {
        id: c.id, era: c.era, placement, manifest: null,
        bounds: null, colliders: [], interiors: [], windows: [], quiz: [],
        ambient: null, // interior ambient irradiance (bake-sun units), known once the model loads
        status: "pending",
        progress: { done: 0, total: 0 }, // files of the model fetched so far
      },
      // private
      root, placeholder: null, model: null,
      occluder: null, // triangle BVH of the loaded model, for the quiz pick ray (see occluders())
      phase: "idle", // idle | loading | loaded | failed
      wanted: false,
    };
  });

  // Occlusion BVHs and loaded 3D model groups by church id, kept up to date on load and unload.
  const occluderMap = new Map();
  const modelMap = new Map();

  function fail(c, why) {
    console.warn(`church ${c.state.id}: ${why}; showing a placeholder`);
    c.phase = "failed";
    c.state.status = "failed";
  }

  function show(c, result) {
    const shown = resolveStatus({ manifest: !!c.state.manifest, model: result });
    if (c.placeholder) c.placeholder.visible = shown === "placeholder";
    if (c.state.status !== "failed") c.state.status = shown;
  }

  async function init(c) {
    let m, data;
    try {
      m = withLight(await fetchManifest(c.state.id, models, { noStore: !!opts.preview }), opts.light);
      data = worldData(c.state.placement, m);
    } catch (e) {
      Object.assign(c.state, worldData(c.state.placement, null));
      c.placeholder = placeholderMesh(c.state.id, FALLBACK_BOUNDS);
      c.root.add(c.placeholder);
      fail(c, `manifest failed (${e.message})`);
      return;
    }
    c.state.manifest = m;
    Object.assign(c.state, data);
    c.placeholder = placeholderMesh(c.state.id, m.bounds);
    c.root.add(c.placeholder);
    show(c);
  }
  churches.forEach(init);

  async function load(c) {
    c.phase = "loading";
    let r;
    try {
      r = await loadModel(c.state.id, c.state.manifest, models, c.state.interiors, c.state.progress);
    } catch (e) {
      fail(c, `model failed (${e.message})`);
      show(c, "error");
      return;
    }
    if (r.result !== "ok") {
      fail(c, r.detail);
      show(c, r.result);
      return;
    }
    if (!c.wanted) { // walked away while it was loading
      disposeObject(r.model);
      c.phase = "idle";
      return;
    }
    c.model = r.model;
    c.state.ambient = r.ambient;
    c.root.add(c.model);
    modelMap.set(c.state.id, c.model);
    try {
      c.occluder = occluderBVH(c.model, c.state.manifest); // about 30 ms, once per load
      occluderMap.set(c.state.id, c.occluder);
    } catch (e) {
      console.warn(`church ${c.state.id}: no quiz occlusion (${e.message})`);
    }
    c.phase = "loaded";
    show(c, "ok");
  }

  function unload(c) {
    if (c.model) {
      c.root.remove(c.model);
      disposeObject(c.model);
      c.model = null;
      c.occluder = null;
      occluderMap.delete(c.state.id);
      modelMap.delete(c.state.id);
      c.phase = "idle";
      show(c);
    }
  }

  const busy = (c) => c.phase !== "idle";

  return {
    update(player) {
      const ready = churches.filter((c) => c.state.manifest);
      const loaded = new Set(ready.filter(busy).map((c) => c.state.id));
      const { loadRadius, keepRadius } = TUNING.stream;
      const where = (list) => list.map((c) => ({ id: c.state.id, pos: c.state.placement.pos }));
      const p = plan(player, where(ready), loaded, loadRadius, keepRadius);
      // Came back within range while a model was still loading: keep it when it arrives.
      const loading = ready.filter((c) => c.phase === "loading");
      for (const id of plan(player, where(loading), new Set(), loadRadius, keepRadius).load) {
        churches.find((k) => k.state.id === id).wanted = true;
      }
      for (const id of p.load) {
        const c = churches.find((k) => k.state.id === id);
        c.wanted = true;
        load(c);
      }
      for (const id of p.unload) {
        const c = churches.find((k) => k.state.id === id);
        c.wanted = false;
        if (c.phase === "loaded") unload(c);
      }
    },
    all: () => churches.map((c) => c.state),
    // Occlusion BVHs of the loaded models (see occluderBVH), by church id. Placeholders are left
    // out: a church shown as a placeholder has no quiz targets (main.js picks only in loaded churches
    // that have a BVH).
    occluders: () => occluderMap,
    // Loaded THREE.Group models by church id (used by fx/highlight.js for exact mesh-edge outlines).
    models: () => modelMap,
    // Re-reads every manifest and reports whether a new --preview build landed (sim/preview.js),
    // including a church whose manifest was missing at start.
    async changed() {
      const now = await Promise.all(churches.map((c) => fetchManifest(c.state.id, models, { noStore: true }).catch(() => null)));
      return previewChanged(churches.map((c) => c.state.manifest), now);
    },
  };
}
