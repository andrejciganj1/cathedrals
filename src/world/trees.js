// Card trees: the models of tools/blender/trees.py (models/trees/<species>.glb, three levels of
// detail each, models/trees/manifest.json) in place of the procedural trees of world/surroundings.js,
// which stay until their species has loaded (and when it cannot load). Each species and level is one
// instanced mesh per part (bark, leaves); when the eye has moved, every tree picks its level by
// distance (TUNING.trees.lod) and the instances are written again.
//
// Light: as the procedural trees and the buildings around, the open ground's: the sky's constant
// light (a 1x1 lightmap, world/ground.js) and the live sun with its shadow. The leaves, after
// arhitekt's walk: their normal is half the card's and half the crown's (out of the crown ellipsoid
// of the manifest), so a crown shades as one round body instead of hundreds of flat cards; its
// underside and inside see less sky (ao); a leaf seen against the sun glows through (translucency).
// Bark and leaves sway in the shared wind (fx/wind.js), the top most; the leaves also flutter.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import {
  Fn, abs, attribute, cameraPosition, cameraViewMatrix, dFdx, dFdy, diffuseColor, dot, float, interleavedGradientNoise,
  length, log2, max, mix, normalFlat, normalViewGeometry, normalize, positionLocal, positionView, positionWorld, pow,
  saturate, screenCoordinate, select, sign, sin, smoothstep, uv, vec3,
} from "three/tsl";
import { TUNING } from "../tuning.js";
import { applyAmbient, applySkyLight } from "./ground.js";
import { liveSun } from "./bakedsun.js";
import { windOffset, windTime } from "../fx/wind.js";
import { mulberry32 } from "../sim/grass.js";

const T = TUNING.trees;
const W = TUNING.wind;
const MODELS = new URL("../../models/trees/", import.meta.url);

// The leaves' crown terms as vertex attributes, in the model's axes: `normal` becomes the direction
// out of the crown ellipsoid (its gradient) and `leafAo` the sky the leaf sees, less on the crown's
// underside and deeper inside it.
function shapeLeaves(geo, crown) {
  const pos = geo.attributes.position;
  const n = pos.count;
  const normal = new Float32Array(n * 3);
  const ao = new Float32Array(n);
  const [cx, cy, cz] = crown.centre;
  const [rx, ry, rz] = crown.radii;
  for (let i = 0; i < n; i++) {
    const dx = (pos.getX(i) - cx) / rx, dy = (pos.getY(i) - cy) / ry, dz = (pos.getZ(i) - cz) / rz;
    let gx = dx / rx, gy = dy / ry, gz = dz / rz;
    const g = Math.hypot(gx, gy, gz);
    if (g > 1e-6) { gx /= g; gy /= g; gz /= g; } else { gx = 0; gy = 1; gz = 0; }
    normal.set([gx, gy, gz], i * 3);
    const out = Math.min(1, Math.hypot(dx, dy, dz));
    ao[i] = (T.ao.underside + (1 - T.ao.underside) * (gy * 0.5 + 0.5)) * (T.ao.inside + (1 - T.ao.inside) * out);
  }
  geo.setAttribute("normal", new THREE.BufferAttribute(normal, 3));
  geo.setAttribute("leafAo", new THREE.BufferAttribute(ao, 1));
}

// Cross-fade between two levels (instance attribute `tree`.w): over TUNING.trees.fade metres around a
// switch a tree is drawn in both, each keeping the pixels the other drops by one screen noise, so it
// dissolves from one model into the other without holes or doubled pixels. w >= 0: fading out, drop
// where the noise is below w; w < 0: fading in, keep where it is below -w; 0 keeps every pixel.
function fadeKeep() {
  const w = attribute("tree", "vec4").w;
  const n = interleavedGradientNoise(screenCoordinate.xy);
  return select(w.greaterThanEqual(0), select(n.greaterThanEqual(w), 1, 0), select(n.lessThan(w.negate()), 1, 0));
}

// A cross-fading tree casts into the shadow maps with the same pixels it is drawn with.
function shadowMask() {
  return fadeKeep().greaterThan(0.5);
}

// Wind: the tree bends along the wind with the square of the height above its foot (instance
// attribute `tree`: foot x, z, height); leaves also flutter, a small fast motion by position.
// positionLocal is here the instanced, world position (the meshes stand at the origin).
function swayNode(leaves) {
  const tree = attribute("tree", "vec4");
  return Fn(() => {
    const p = positionLocal;
    const h = saturate(p.y.div(tree.z));
    let d = windOffset(tree.xy, tree.z.mul(W.treeBend), W.treeRate).mul(h.mul(h));
    if (leaves) {
      const f = dot(p, vec3(1.7, 2.3, 1.9)).add(windTime.mul(W.flutterSpeed));
      d = d.add(vec3(sin(f), sin(f.mul(1.37).add(2.1)).mul(0.6), sin(f.mul(0.83).add(4))).mul(h.mul(W.flutter)));
    }
    return p.add(d);
  })();
}

function barkMaterial(src) {
  const m = new THREE.MeshStandardNodeMaterial({
    name: src.name, map: src.map, color: src.color, roughness: Math.max(src.roughness, 0.9), metalness: 0,
  });
  applySkyLight(m);
  m.alphaTest = 0.5; // for the cross-fade's dropped pixels
  m.opacityNode = fadeKeep();
  m.maskShadowNode = shadowMask();
  m.positionNode = swayNode(false);
  return m;
}

function leafMaterial(src, kind) {
  const m = new THREE.MeshStandardNodeMaterial({
    name: src.name, map: src.map, color: src.color.clone().multiplyScalar(T.leafGain[kind] ?? 1), side: THREE.DoubleSide, alphaTest: src.alphaTest || 0.5,
    roughness: Math.max(src.roughness, 0.85), metalness: 0,
  });
  // the sky reaches a crown's leaves from every side and through its gaps, more than a flat ground
  applyAmbient(m, TUNING.sky.groundIrradiance * T.skyFill, TUNING.sky.groundTint);
  const sun = liveSun();
  // normal (view space): the card's, turned to the eye, mixed half and half with the crown's (the
  // geometry's normal, shapeLeaves); then bent toward the eye until it faces it by about 20 degrees,
  // or leaves seen edge-on at the crown's rim catch a white sheen of sky
  const toEye = normalize(positionView.negate());
  const card = normalFlat.mul(sign(dot(normalFlat, toEye)));
  const nm = normalize(mix(card, normalViewGeometry, 0.5));
  m.normalNode = normalize(nm.add(toEye.mul(saturate(float(0.35).sub(dot(nm, toEye))).mul(1.5))));
  m.aoNode = attribute("leafAo", "float");
  // the sun through the leaves, toward the eye
  const view = normalize(positionWorld.sub(cameraPosition));
  const glow = sun.colour.mul(diffuseColor.rgb).mul(pow(saturate(dot(view, sun.direction)), 4)).mul(T.translucency);
  // The sun through a leaf seen from its shaded side (a spray from below): `through` of what its lit
  // side gets. The shadow is looked up `shadowLift` metres toward the sun: three.js moves the lookup
  // along the shading normal (normalBias), which on that side points away from the sun, so a sunlit
  // leaf seen from below would always lie in its own shadow.
  m.receivedShadowPositionNode = positionWorld.add(sun.direction.mul(T.shadowLift));
  const away = saturate(dot(card.transformDirection(cameraViewMatrix), sun.direction).negate());
  const lit = glow.add(sun.colour.mul(diffuseColor.rgb).mul(away).mul(T.through / Math.PI));
  m.emissiveNode = sun.shadow ? lit.mul(sun.shadow) : lit;
  // cut-out alpha grows with the mip level, so a far crown keeps its leaves
  const size = src.map?.image?.width ?? 1024;
  const texel = uv().mul(size);
  const level = log2(max(max(length(dFdx(texel)), length(dFdy(texel))), 1));
  // a card seen edge-on is a bright sliver (its mips average to one colour and the alpha above grows):
  // it thins out over TUNING.trees.edge (cosine of the angle to the eye)
  const facing = smoothstep(T.edge[0], T.edge[1], abs(dot(normalFlat, toEye)));
  m.opacityNode = float(1).add(level.mul(T.alphaMip)).mul(facing).mul(fadeKeep());
  m.maskShadowNode = shadowMask();
  m.positionNode = swayNode(true);
  return m;
}

// trees: the surroundings' trees ({x, z, kind, scale, rot}); fallback: kind -> the procedural
// meshes to take away once that species has loaded.
// onLoad: called after a species has been put in place (the sun's far shadow map draws again).
export function createTrees(scene, { trees, fallback = new Map(), onLoad = () => {} }) {
  const group = new THREE.Group();
  group.name = "trees";
  scene.add(group);
  const kinds = new Map(); // kind -> { list, lods, matrices, heights, tints }
  for (const t of trees) {
    if (!kinds.has(t.kind)) kinds.set(t.kind, { list: [] });
    kinds.get(t.kind).list.push(t);
  }
  const eye = new THREE.Vector3(Infinity, 0, 0); // where the trees last picked their level
  let pending = kinds.size;

  function build(kind, k, sp, root) {
    root.updateMatrixWorld(true);
    const n = k.list.length;
    const height = T.height[kind] ?? sp.height;
    const rand = mulberry32(kind.charCodeAt(0) * 53 + kind.length);
    const q = new THREE.Quaternion();
    const up = new THREE.Vector3(0, 1, 0);
    k.matrices = k.list.map((t) => new THREE.Matrix4().compose(
      new THREE.Vector3(t.x, 0, t.z), q.setFromAxisAngle(up, t.rot), new THREE.Vector3().setScalar((height * t.scale) / sp.height)));
    k.heights = k.list.map((t) => height * t.scale);
    k.tints = k.list.map(() => {
      const v = T.tint[0] + rand() * (T.tint[1] - T.tint[0]);
      return new THREE.Color(v, v * (0.96 + rand() * 0.08), v * 0.94);
    });
    k.lods = sp.lods.map((lod, l) => {
      const node = root.getObjectByName(lod.mesh);
      const attr = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4);
      attr.setUsage(THREE.DynamicDrawUsage);
      const meshes = [];
      node?.traverse((o) => {
        if (!o.isMesh) return;
        const geo = o.geometry;
        if (!o.matrixWorld.equals(new THREE.Matrix4())) geo.applyMatrix4(o.matrixWorld);
        const leaves = o.material.alphaTest > 0 || /lea(f|ves)/.test(o.material.name);
        if (leaves) shapeLeaves(geo, lod.crown);
        geo.setAttribute("tree", attr);
        const im = new THREE.InstancedMesh(geo, leaves ? leafMaterial(o.material, kind) : barkMaterial(o.material), n);
        im.name = `tree_${kind}_lod${l}_${leaves ? "leaves" : "bark"}`;
        im.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
        if (leaves) im.setColorAt(0, k.tints[0]); // allocates the colours
        im.count = 0;
        im.castShadow = im.receiveShadow = true;
        meshes.push({ im, leaves });
        group.add(im);
      });
      return { meshes, attr };
    });
  }

  // Every loaded species' trees into the level their distance from the eye picks; within half the
  // fade band of a switch, into both levels, cross-faded (fadeKeep).
  function assign() {
    for (const k of kinds.values()) {
      if (!k.lods) continue;
      const fill = k.lods.map(() => 0);
      const put = (l, i, w) => {
        const L = k.lods[l];
        const j = fill[l]++;
        for (const { im, leaves } of L.meshes) {
          im.setMatrixAt(j, k.matrices[i]);
          if (leaves) im.setColorAt(j, k.tints[i]);
        }
        const t = k.list[i];
        L.attr.setXYZW(j, t.x, t.z, k.heights[i], w);
      };
      const last = k.lods.length - 1;
      k.list.forEach((t, i) => {
        const d = Math.hypot(t.x - eye.x, t.z - eye.z);
        const l = Math.min(last, T.lod.filter((e) => d >= e).length);
        const edge = T.lod.find((e, e_i) => e_i < last && Math.abs(d - e) < T.fade / 2);
        if (edge === undefined) return put(l, i, 0);
        const f = (d - (edge - T.fade / 2)) / T.fade; // 0 at the band's near end, 1 at its far end
        const near = T.lod.indexOf(edge);
        put(near, i, Math.max(f, 1e-3)); // fading out
        put(near + 1, i, -Math.max(f, 1e-3)); // fading in
      });
      k.lods.forEach((L, l) => {
        L.attr.needsUpdate = true;
        for (const { im } of L.meshes) {
          im.count = fill[l];
          im.instanceMatrix.needsUpdate = true;
          if (im.instanceColor) im.instanceColor.needsUpdate = true;
          im.computeBoundingSphere();
        }
      });
    }
  }

  (async () => {
    let manifest;
    try {
      const res = await fetch(new URL("manifest.json", MODELS));
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      manifest = await res.json();
    } catch (e) {
      console.warn("trees: no manifest, procedural trees stay:", e.message);
      pending = 0;
      return;
    }
    const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
    await Promise.all([...kinds.entries()].map(async ([kind, k]) => {
      const sp = manifest.species?.[T.card[kind] ?? kind]; // fruit trees: a small tree of another species
      try {
        if (!sp) throw new Error("not in the manifest");
        const gltf = await loader.loadAsync(new URL(sp.file, MODELS).href);
        build(kind, k, sp, gltf.scene);
        for (const m of fallback.get(kind) ?? []) m.removeFromParent();
        if (Number.isFinite(eye.x)) assign();
        onLoad();
      } catch (e) {
        console.warn(`trees: ${kind} stays procedural:`, e.message);
      } finally {
        pending--;
      }
    }));
  })();

  return {
    group,
    // true while species are still loading
    loading: () => pending > 0,
    update(at) {
      if (Math.hypot(at.x - eye.x, at.z - eye.z) < T.moved) return;
      eye.copy(at);
      assign();
    },
  };
}
