// Stained glass: the panes' look, coloured sun patches on the floor, faint light shafts and dust.
//
// Panes (stainedPaneMaterial, used by world/churches.js): opaque. From inside a pane shows only the
// light it transmits: its glass texture times a glow (sky glow plus a share of the sun when the sun is
// behind it). From outside it is dark: a faint trace of its colour plus a Fresnel reflection of a sky
// or ground colour. See TUNING.glass.
//
// Floor patches: the sun through each stained window of the nearest loaded church, projected onto the
// floor (sim/glass.js: projection, reveal trimming by the wall thickness, clipping to disjoint floor
// cells), patchLift above it (brief: 1 cm; the floor flags stand 2 cm proud), added to the floor
// (multiply-add and additive blending, below), the window's texture mapped by projecting each floor point back along the
// sun onto the pane, blurred and soft-edged by the beam length. The lightmap bake already holds the windows' soft coloured skylight, so
// a patch adds only the direct sun: texture * patchIntensity * sunStrength * cos(incidence).
// Light shafts: the prism from the window down along the sun, additive and faint, soft toward its
// edges, fading along its length and near the eye, cut off outside the church's interior boxes.
// Dust: one Points object of slow motes placed inside the lit shafts.
// Stained openings carry invisible shadow casters so the white sun does not pass through them (clear
// windows keep the shadow map's sunlight and get no patch).
// A full-light church (sim/fulllight.js) has its coloured sun patches baked into its lightmaps (the
// bake's stained panes transmit tinted light, ruling R20): it gets no live patches and no casters
// (it is not in the shadow map), only the panes' glow, the shafts and the dust.
//
// Geometry is built once per window and its vertices are rewritten only when the sun moves by more
// than TUNING.sun.shadowRefitHours (in angle); per frame only uniforms change.
import * as THREE from "three";
import { TUNING } from "../tuning.js";
import {
  Discard, Fn, If, Loop, abs, attribute, cameraPosition, clamp, cos, distance, dot, exp, float, instancedBufferAttribute,
  log2, max, min, mix, modelViewMatrix, normalize, positionWorld, pow, reflect, screenDPR, sin, smoothstep, texture,
  uniform, uniformArray, uv, varying, vec3, vec4,
} from "three/tsl";
import { isFullLight } from "../sim/fulllight.js";
import { disjointRects, patchPieces, windowPatch, projectWindow, polygonArea, shaftRays, backProject, windowUV } from "../sim/glass.js";

const G = () => TUNING.glass;
const MAX_BOXES = 48; // headroom: the Gothic has 37 (vessel, aisles, transept, apse, walkway, 3 per chapel, tower halls, triforia)

// ---------- panes ----------

// The material of a stained pane: `map` is the window's glass texture (sRGB, flipY false, TEXCOORD_0
// per manifest glassTextureEncoding); `inward` its unit normal into the church. Opaque: real stained
// glass hides what is behind it, and alpha blending would add the unfiltered sky on top of the
// transmitted glow (the light counted twice). From inside a pane shows only the light it transmits
// (glass * glow); from outside a faint trace of its colour plus a Fresnel reflection of a sky or
// ground colour. glow and outside are set per frame by createGlassLight (material.uniforms).
export function stainedPaneMaterial(map, inward) {
  const g = G();
  const u = {
    map: texture(map),
    inward: uniform(new THREE.Vector3(...inward)),
    glow: uniform(g.paneGlow),
    outside: uniform(g.outsideGlow),
    litInside: uniform(new THREE.Color(0, 0, 0)), // the lit church behind the pane, seen from outside at night
    skyReflect: uniform(new THREE.Color().setRGB(...g.skyReflect)),
    groundReflect: uniform(new THREE.Color().setRGB(...g.groundReflect)),
    reflectF0: uniform(g.reflectF0),
  };
  const colour = Fn(() => {
    const glass = u.map.rgb;
    const V = normalize(cameraPosition.sub(positionWorld));
    const c = vec3(0).toVar();
    If(dot(V, u.inward).greaterThan(0), () => {
      c.assign(glass.mul(u.glow)); // inside: the transmitted light is the pane's whole appearance
    }).Else(() => {
      const N = u.inward.negate();
      const F = u.reflectF0.add(float(1).sub(u.reflectF0).mul(pow(float(1).sub(clamp(dot(N, V), 0, 1)), 5)));
      const R = reflect(V.negate(), N);
      const env = mix(u.groundReflect, u.skyReflect, smoothstep(-0.05, 0.25, R.y));
      c.assign(glass.mul(u.litInside.add(u.outside)).add(env.mul(F)));
    });
    return c;
  })();
  const m = new THREE.MeshBasicNodeMaterial({ name: "glass_stained_pane", side: THREE.DoubleSide });
  m.colorNode = colour;
  m.fog = false;
  m.uniforms = u;
  return m;
}

// ---------- patches, shafts, dust ----------
// All three add light in linear radiance (bake-sun units, like the lightmaps) before the frame's tone
// mapping, which rolls bright sums off by itself.

// The patch blurs with the beam length: a spread of blur * length metres (the sun's disc plus the
// scatter of hand-made glass) is spread * texelsPerMetre texels of the glass texture, so the mip bias
// is its log2.
// Its edges are soft over the same spread: aperture holds the beam's crossing of the opening's inner
// face (xy) and outer face (zw) in window uv, both within [0, 1] inside the beam; size is the window's
// width and height in metres.
// The patch is drawn twice from one geometry (gain 1, multiplyAdd: the floor's own colour scaled by
// 1 + light; gain patchAdd, additive: light on top).
function patchMaterial(u, gain, blend) {
  const beam = attribute("beam", "float");
  const aperture = varying(attribute("aperture", "vec4"));
  const bias = varying(log2(max(1, beam.mul(u.spread))));
  const soft = varying(max(1e-3, beam.mul(u.blur)));
  const colour = Fn(() => {
    const a = min(aperture, vec4(1).sub(aperture)).mul(vec4(u.size, u.size)).div(soft); // distance inside, in spreads
    const e = smoothstep(0, 1, a);
    const edge = e.x.mul(e.y).mul(e.z).mul(e.w);
    return u.map.sample(uv()).bias(bias).rgb.mul(u.intensity).mul(edge).mul(gain);
  })();
  const m = new THREE.MeshBasicNodeMaterial({ name: "glass_patch", side: THREE.DoubleSide, ...blend }); // either winding
  m.colorNode = colour;
  m.fog = false;
  return m;
}

// The shaft: the prism from the window down along the sun. Soft toward its edges, fading along its
// length, near the eye and with distance (so that many shafts lined up toward the vanishing point do
// not pile up into a glare), dim where seen edge-on, and cut off outside the church's interior boxes.
// Back faces only: one layer per shaft whether the eye is outside it or inside it, so the brightness
// does not jump when walking into a beam and lined-up shafts pile up half as fast.
function shaftMaterial(u) {
  const along = attribute("along", "float");
  const across = attribute("across", "float");
  const faceNormal = attribute("faceNormal", "vec3");
  const colour = Fn(() => {
    const w = positionWorld;
    const inside = float(0).toVar();
    Loop({ start: 0, end: u.boxCount, type: "int", condition: "<" }, ({ i }) => {
      const lo = u.boxMin.element(i), hi = u.boxMax.element(i);
      If(w.x.greaterThan(lo.x).and(w.y.greaterThan(lo.y)).and(w.z.greaterThan(lo.z))
        .and(w.x.lessThan(hi.x)).and(w.y.lessThan(hi.y)).and(w.z.lessThan(hi.z)), () => { inside.assign(1); });
    });
    If(inside.lessThan(0.5), () => { Discard(); }); // the beam stops at the church's walls
    const V = normalize(cameraPosition.sub(w));
    const facing = abs(dot(normalize(faceNormal), V));
    const s = sin(clamp(across, 0, 1).mul(Math.PI));
    const edge = s.mul(s);
    const fade = exp(along.negate().div(u.fadeLength)).mul(smoothstep(0, 1.5, along));
    const dist = distance(cameraPosition, w);
    const depth = smoothstep(u.nearFade.x, u.nearFade.y, dist).mul(exp(dist.negate().div(u.farFade)));
    return u.colour.mul(facing).mul(edge).mul(fade).mul(depth);
  })();
  const m = new THREE.MeshBasicNodeMaterial({ name: "glass_shaft", side: THREE.BackSide, ...additive });
  m.colorNode = colour;
  m.fog = false;
  return m;
}

// Dust: one instanced sprite per mote (WebGPU has no point size), drifting slowly, twinkling, at
// least minPx pixels wide (sub-pixel motes keep their brightness), fading near the eye.
function dustMaterial(u, attrs) {
  const seed = instancedBufferAttribute(attrs.seed);
  const tint = instancedBufferAttribute(attrs.tint);
  const base = instancedBufferAttribute(attrs.position);
  const p = base.add(vec3(
    sin(u.time.mul(0.05).mul(seed.w).add(seed.x.mul(6.2832))),
    sin(u.time.mul(0.037).mul(seed.w).add(seed.y.mul(6.2832))).mul(0.6),
    cos(u.time.mul(0.043).mul(seed.w).add(seed.z.mul(6.2832)))).mul(u.drift));
  const d = max(0.01, modelViewMatrix.mul(vec4(p, 1)).z.negate());
  const px = u.size.mul(u.pxPerUnit).div(d); // drawing-buffer pixels
  const energy = min(1, px.mul(px).div(u.minPx.mul(u.minPx)));
  const twinkle = float(0.65).add(sin(u.time.mul(seed.w.add(0.7)).add(seed.x.mul(40))).mul(0.35));
  const colour = varying(tint.mul(u.intensity).mul(energy).mul(twinkle).mul(smoothstep(u.nearFade.x, u.nearFade.y, d)));
  const m = new THREE.PointsNodeMaterial({ name: "glass_dust", sizeAttenuation: false, ...additive });
  m.positionNode = p;
  m.sizeNode = max(u.minPx, px).div(screenDPR);
  m.colorNode = Fn(() => {
    const q = uv().mul(2).sub(1);
    const r = dot(q, q);
    If(r.greaterThan(1), () => { Discard(); });
    return colour.mul(float(1).sub(r));
  })();
  m.fog = false;
  return m;
}

// Added light (src + dst), for the shafts, dust and the patch's top layer.
const additive = { blending: THREE.AdditiveBlending, transparent: true, depthWrite: false };

// dst * (1 + src): brightens the floor in proportion to its own colour.
const multiplyAdd = {
  blending: THREE.CustomBlending, blendEquation: THREE.AddEquation,
  blendSrc: THREE.DstColorFactor, blendDst: THREE.OneFactor,
  transparent: true, depthWrite: false,
};

// Deterministic pseudo-random numbers (mulberry32), so the dust is the same on every load.
function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const srgbToLinear = (c) => (c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));

// Mean linear colour of a glass texture's glass pixels (black, outside the arch, left out).
function meanColour(texture) {
  const img = texture && texture.image;
  if (!img || !img.width) return [0.2, 0.2, 0.2];
  const n = 24;
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = n;
  const g = canvas.getContext("2d", { willReadFrequently: true });
  g.drawImage(img, 0, 0, n, n);
  const px = g.getImageData(0, 0, n, n).data;
  const acc = [0, 0, 0];
  let count = 0;
  for (let i = 0; i < px.length; i += 4) {
    if (px[i] + px[i + 1] + px[i + 2] < 24) continue;
    for (let k = 0; k < 3; k++) acc[k] += srgbToLinear(px[i + k] / 255);
    count++;
  }
  return count ? acc.map((v) => v / count) : [0.2, 0.2, 0.2];
}

const inBoxes = (p, boxes) => boxes.some((b) => p[0] > b.min[0] && p[0] < b.max[0] && p[1] > b.min[1] && p[1] < b.max[1] && p[2] > b.min[2] && p[2] < b.max[2]);

export function createGlassLight(scene) {
  const group = new THREE.Group();
  group.name = "glasslight";
  scene.add(group);
  const clock = { t0: performance.now() };
  let built = null; // { key, windows, dust, cells, floorY, boxes }
  let lastSun = null;
  const box3 = new THREE.Box3();
  const centre = new THREE.Vector3();

  function dispose() {
    if (!built) return;
    for (const w of built.windows) {
      for (const o of [w.patch, w.shaft, w.caster]) {
        group.remove(o);
        o.geometry.dispose();
        o.material.dispose();
      }
      w.patch.children[0].material.dispose();
    }
    group.remove(built.dust);
    built.dust.material.dispose();
    built = null;
  }

  function build(church, key) {
    const g = G();
    const floorY = Math.min(...church.interiors.map((b) => b.min[1]));
    const cells = disjointRects(church.interiors.map((b) => ({ x0: b.min[0], x1: b.max[0], z0: b.min[2], z1: b.max[2] })));
    const boxes = church.interiors.slice(0, MAX_BOXES).map((b) => ({
      min: b.min.map((v) => v - g.shaftBoxMargin), max: b.max.map((v) => v + g.shaftBoxMargin),
    }));
    if (church.interiors.length > MAX_BOXES) console.warn(`glass light: ${church.id} has more than ${MAX_BOXES} interior boxes; shafts use the first ${MAX_BOXES}`);
    const boxMin = Array.from({ length: MAX_BOXES }, (_, i) => new THREE.Vector3(...(boxes[i] ? boxes[i].min : [0, 0, 0])));
    const boxMax = Array.from({ length: MAX_BOXES }, (_, i) => new THREE.Vector3(...(boxes[i] ? boxes[i].max : [0, 0, 0])));
    const boxMinNode = uniformArray(boxMin, "vec3");
    const boxMaxNode = uniformArray(boxMax, "vec3");

    const windows = [];
    for (const w of church.windows) {
      if (w.glass !== "stained") continue;
      const pane = scene.getObjectByName(w.mesh);
      const map = pane && pane.material.uniforms && pane.material.uniforms.map.value;
      if (!pane || !map) continue;
      // Wall thickness: the pane sits mid-wall, half the thickness outward of the inner face.
      pane.updateWorldMatrix(true, false);
      box3.setFromObject(pane).getCenter(centre);
      const c0 = w.corners[0];
      const half = (c0[0] - centre.x) * w.inward[0] + (c0[1] - centre.y) * w.inward[1] + (c0[2] - centre.z) * w.inward[2];
      const thickness = Math.min(4, Math.max(0, 2 * half));
      const colour = meanColour(map);
      const width = Math.hypot(...w.corners[1].map((v, k) => v - c0[k]));
      const height = Math.hypot(...w.corners[3].map((v, k) => v - c0[k]));
      const texelsPerMetre = map.image && map.image.width ? map.image.width / width : 64;

      // The patch is drawn twice from one geometry: first scaling the floor's own colour by
      // (1 + light), so the flags and joints show through it as they would under real light, then
      // adding light for the brightness a doubling cannot reach.
      const patchGeo = new THREE.BufferGeometry();
      const shared = {
        map: texture(map), intensity: uniform(0), spread: uniform(g.patchBlur * texelsPerMetre),
        blur: uniform(g.patchBlur), size: uniform(new THREE.Vector2(width, height)),
      };
      const patch = new THREE.Mesh(patchGeo, patchMaterial(shared, 1, multiplyAdd));
      patch.material.uniforms = shared;
      patch.name = `patch_${w.id}`;
      patch.renderOrder = 1;
      patch.userData.capacity = 0;
      const patchLight = new THREE.Mesh(patchGeo, patchMaterial(shared, g.patchAdd, additive));
      patchLight.name = `patchlight_${w.id}`;
      patchLight.renderOrder = 1;
      patch.add(patchLight); // shown and hidden with the patch

      const shaftGeo = new THREE.BufferGeometry();
      shaftGeo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(24 * 3), 3));
      shaftGeo.setAttribute("along", new THREE.BufferAttribute(new Float32Array(24), 1));
      shaftGeo.setAttribute("across", new THREE.BufferAttribute(new Float32Array(24), 1));
      shaftGeo.setAttribute("faceNormal", new THREE.BufferAttribute(new Float32Array(24 * 3), 3));
      const shaftUniforms = {
        colour: uniform(new THREE.Color(0, 0, 0)), fadeLength: uniform(g.shaftFadeLength),
        nearFade: uniform(new THREE.Vector2(...g.shaftNearFade)), farFade: uniform(g.shaftFarFade),
        boxMin: boxMinNode, boxMax: boxMaxNode, boxCount: uniform(boxes.length, "int"),
      };
      const shaft = new THREE.Mesh(shaftGeo, shaftMaterial(shaftUniforms));
      shaft.material.uniforms = shaftUniforms;
      shaft.name = `shaft_${w.id}`;
      shaft.renderOrder = 2;

      // Shadow caster: the opening's rectangle on the pane plane, grown into the surrounding wall.
      const [a, b, , d] = w.corners;
      const eu = new THREE.Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
      const ev = new THREE.Vector3(d[0] - a[0], d[1] - a[1], d[2] - a[2]);
      const lu = eu.length();
      const lv = ev.length();
      eu.normalize();
      ev.normalize();
      const o = new THREE.Vector3(...a).addScaledVector(new THREE.Vector3(...w.inward), -thickness / 2)
        .addScaledVector(eu, -g.casterMargin).addScaledVector(ev, -g.casterMargin);
      const U = eu.clone().multiplyScalar(lu + 2 * g.casterMargin);
      const Vv = ev.clone().multiplyScalar(lv + 2 * g.casterMargin);
      const q = [o, o.clone().add(U), o.clone().add(U).add(Vv), o.clone().add(Vv)];
      const casterGeo = new THREE.BufferGeometry().setFromPoints([q[0], q[1], q[2], q[0], q[2], q[3]]);
      const casterMat = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, side: THREE.DoubleSide });
      casterMat.shadowSide = THREE.DoubleSide;
      const caster = new THREE.Mesh(casterGeo, casterMat);
      caster.name = `caster_${w.id}`;
      caster.castShadow = true;
      caster.receiveShadow = false;

      group.add(patch, shaft, caster);
      windows.push({ w, castsShaft: width >= (g.shaftMinWidth[church.id] ?? 0), pane, thickness, colour, patch, shaft, caster, passing: 0, sunSide: 0 });
    }

    // Dust: positions written when the sun moves; per-mote seeds fixed.
    const n = g.dustCount;
    const r = rng(0x5eed);
    const attrs = {
      position: new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3),
      tint: new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3),
    };
    const seeds = new Float32Array(n * 4);
    for (let i = 0; i < n * 4; i++) seeds[i] = i % 4 === 3 ? 0.6 + 0.8 * r() : r();
    attrs.seed = new THREE.InstancedBufferAttribute(seeds, 4);
    const place = new Float32Array(n * 3); // where in a shaft: u, v across the window, t along
    for (let i = 0; i < n * 3; i++) place[i] = r();
    const dustUniforms = {
      time: uniform(0), drift: uniform(g.dustDrift), size: uniform(g.dustSize), minPx: uniform(g.dustMinPx),
      pxPerUnit: uniform(600), intensity: uniform(0), nearFade: uniform(new THREE.Vector2(...g.dustNearFade)),
    };
    const dust = new THREE.Sprite(dustMaterial(dustUniforms, attrs));
    dust.count = n;
    dust.material.uniforms = dustUniforms;
    dust.name = "glass_dust";
    dust.frustumCulled = false;
    dust.renderOrder = 3;
    const size = new THREE.Vector2();
    dust.onBeforeRender = (renderer, _scene, camera) => {
      renderer.getDrawingBufferSize(size);
      dustUniforms.pxPerUnit.value = size.y / (2 * Math.tan((camera.fov * Math.PI) / 360));
    };
    dust.userData.attrs = attrs;
    dust.userData.place = place;
    group.add(dust);
    return { key, windows, dust, cells, floorY, boxes };
  }

  // Rewrite patch, shaft and dust vertices for this sun.
  function layout(sunDir) {
    const g = G();
    const { cells, floorY, boxes } = built;
    const lit = [];
    for (const win of built.windows) {
      const { w, thickness, patch, shaft } = win;
      // Patch pieces on the floor.
      const pieces = patchPieces(w.corners, w.inward, sunDir, floorY, g.minSunY, thickness, cells);
      const tris = pieces.reduce((s, p) => s + p.length - 2, 0);
      const geo = patch.geometry;
      if (tris * 3 > patch.userData.capacity) {
        const cap = Math.max(48, tris * 3 * 2);
        geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(cap * 3), 3));
        geo.setAttribute("uv", new THREE.BufferAttribute(new Float32Array(cap * 2), 2));
        geo.setAttribute("beam", new THREE.BufferAttribute(new Float32Array(cap), 1));
        geo.setAttribute("aperture", new THREE.BufferAttribute(new Float32Array(cap * 4), 4));
        patch.userData.capacity = cap;
      }
      const pos = geo.attributes.position;
      const uv = geo.attributes.uv;
      const beam = geo.attributes.beam;
      const ap = geo.attributes.aperture;
      let k = 0;
      const y = floorY + g.patchLift;
      for (const p of pieces) {
        for (let i = 1; i + 1 < p.length; i++) {
          for (const v of [p[0], p[i], p[i + 1]]) {
            pos.setXYZ(k, v[0], y, v[1]);
            uv.setXY(k, v[2], v[3]);
            beam.setX(k, v[4]);
            const inner = windowUV(w.corners, backProject(v, floorY, sunDir, w.corners, w.inward, 0));
            const outer = windowUV(w.corners, backProject(v, floorY, sunDir, w.corners, w.inward, thickness));
            ap.setXYZW(k, inner[0], inner[1], outer[0], outer[1]);
            k++;
          }
        }
      }
      if (pos) pos.needsUpdate = uv.needsUpdate = beam.needsUpdate = ap.needsUpdate = true;
      geo.setDrawRange(0, k);
      if (k) {
        // computeBoundingSphere would include the unused tail of the buffer
        box3.makeEmpty();
        for (let i = 0; i < k; i++) box3.expandByPoint(centre.set(pos.getX(i), pos.getY(i), pos.getZ(i)));
        if (!geo.boundingSphere) geo.boundingSphere = new THREE.Sphere();
        box3.getBoundingSphere(geo.boundingSphere);
      }
      patch.visible = k > 0;

      // The shaft: lit while any sun passes the reveal, wherever it lands; its brightness follows
      // the share of the opening the reveal lets through.
      const open = projectWindow(w.corners, w.inward, sunDir, floorY, g.minSunY);
      const through = open && windowPatch(w.corners, w.inward, sunDir, floorY, g.minSunY, thickness);
      win.passing = through ? Math.abs(polygonArea(through)) / Math.abs(polygonArea(open)) : 0;
      shaft.visible = win.passing > 0 && win.castsShaft;
      win.sunSide = Math.max(0, -(sunDir[0] * w.inward[0] + sunDir[1] * w.inward[1] + sunDir[2] * w.inward[2]));
      if (shaft.visible) {
        const c = w.corners;
        const mid = [0, 1, 2].map((j) => (c[0][j] + c[2][j]) / 2);
        const s = g.shaftInset;
        const inset = c.map((p) => p.map((v, j) => v + (mid[j] - v) * s));
        const rays = shaftRays(inset, sunDir, floorY, g.shaftMaxLength);
        const sp = shaft.geometry.attributes.position;
        const al = shaft.geometry.attributes.along;
        const ac = shaft.geometry.attributes.across;
        const fn = shaft.geometry.attributes.faceNormal;
        let m = 0;
        for (let i = 0; i < 4; i++) {
          const A = rays[i];
          const B = rays[(i + 1) % 4];
          const e1 = B.start.map((v, j) => v - A.start[j]);
          const e2 = A.end.map((v, j) => v - A.start[j]);
          const nx = e1[1] * e2[2] - e1[2] * e2[1];
          const ny = e1[2] * e2[0] - e1[0] * e2[2];
          const nz = e1[0] * e2[1] - e1[1] * e2[0];
          const nl = Math.hypot(nx, ny, nz) || 1;
          const verts = [[A.start, 0, 0], [B.start, 0, 1], [B.end, B.length, 1], [A.start, 0, 0], [B.end, B.length, 1], [A.end, A.length, 0]];
          for (const [p, along, across] of verts) {
            sp.setXYZ(m, p[0], p[1], p[2]);
            al.setX(m, along);
            ac.setX(m, across);
            fn.setXYZ(m, nx / nl, ny / nl, nz / nl);
            m++;
          }
        }
        sp.needsUpdate = al.needsUpdate = ac.needsUpdate = fn.needsUpdate = true;
        shaft.geometry.computeBoundingSphere();
        lit.push({ win, rays });
      }
    }

    // Dust motes: mote i goes to lit shaft i % lit.length (at most dustPerShaft each), at a fixed
    // place across the window and along the beam; a mote that would fall outside the interior boxes
    // tries a few other places along the beam, then hides.
    const dust = built.dust;
    const P = dust.userData.attrs.position;
    const T = dust.userData.attrs.tint;
    const place = dust.userData.place;
    const n = P.count;
    for (let i = 0; i < n; i++) {
      T.setXYZ(i, 0, 0, 0);
      if (!lit.length || Math.floor(i / lit.length) >= g.dustPerShaft) continue;
      const { win, rays } = lit[i % lit.length];
      const u = 0.1 + 0.8 * place[i * 3];
      const v = 0.1 + 0.8 * place[i * 3 + 1];
      // bilinear point on the (inset) window and the beam length there
      const start = [0, 1, 2].map((j) => {
        const bottom = rays[0].start[j] + (rays[1].start[j] - rays[0].start[j]) * u;
        const top = rays[3].start[j] + (rays[2].start[j] - rays[3].start[j]) * u;
        return bottom + (top - bottom) * v;
      });
      const len = rays[0].length + (rays[2].length - rays[0].length) * v; // shorter from the top
      let t = place[i * 3 + 2];
      for (let tries = 0; tries < 5; tries++, t = (t + 0.618034) % 1) {
        const d = t * Math.min(len, g.dustReach);
        const p = start.map((s, j) => s - sunDir[j] * d);
        if (!inBoxes(p, boxes) || p[1] < floorY + 0.2) continue;
        P.setXYZ(i, p[0], p[1], p[2]);
        const f = Math.exp(-d / g.shaftFadeLength) * win.passing;
        T.setXYZ(i, win.colour[0] * f, win.colour[1] * f, win.colour[2] * f);
        break;
      }
    }
    P.needsUpdate = T.needsUpdate = true;
    dust.visible = lit.length > 0;
  }

  // After a hidden spell (out of range, unloaded, another church nearest) the model may have been
  // reloaded with new panes and textures, so the build is checked again then.
  let recheck = true;
  function hide() {
    group.visible = false;
    recheck = true;
  }

  const refitAngle = (TUNING.sun.shadowRefitHours * 15 * Math.PI) / 180;
  return {
    group,
    get state() {
      return built ? {
        church: built.key, windows: built.windows.length,
        patches: built.windows.filter((w) => w.patch.visible).map((w) => w.w.id),
        shafts: built.windows.filter((w) => w.shaft.visible).map((w) => w.w.id),
      } : null;
    },
    // church: the nearest ChurchState (or null); sunDir: unit vector toward the sun; sunStrength: the
    // sun's DirectionalLight intensity now (sunlight.state.intensity).
    // time: the dust's clock in seconds (null: since the page started; ?debug&freeze passes 0).
    update(church, sunDir, sunStrength, time = null) {
      if (!church || church.status !== "loaded" || !church.windows.some((w) => w.glass === "stained")) {
        hide();
        return;
      }
      if (recheck || !built) {
        const first = church.windows.find((w) => w.glass === "stained");
        const pane = scene.getObjectByName(first.mesh);
        const key = `${church.id}:${pane ? pane.uuid : "none"}`;
        if (!built || built.key !== key) {
          dispose();
          built = build(church, key);
          lastSun = null;
        }
        recheck = false;
      }
      group.visible = true;
      const moved = !lastSun || Math.acos(Math.min(1, sunDir[0] * lastSun[0] + sunDir[1] * lastSun[1] + sunDir[2] * lastSun[2])) > refitAngle;
      if (moved) {
        layout(sunDir);
        lastSun = sunDir.slice();
      }

      const g = G();
      const cosFloor = Math.max(0, sunDir[1]);
      const full = isFullLight(church.manifest);
      for (const win of built.windows) {
        if (full) win.patch.visible = false; // baked
        win.caster.castShadow = !full;
        win.patch.material.uniforms.intensity.value = g.patchIntensity * sunStrength * cosFloor;
        const [r, gg, b] = win.colour;
        const slab = win.w.style === "slab"; // panes of every colour: their beams mix to a nearly neutral, faint haze
        const s = g.shaftIntensity * sunStrength * win.passing * (slab ? g.shaftSlabShare : 1);
        const k = slab ? g.shaftSlabNeutral : 0, mean = (r + gg + b) / 3;
        win.shaft.material.uniforms.colour.value.setRGB((r + (mean - r) * k) * s, (gg + (mean - gg) * k) * s, (b + (mean - b) * k) * s);
        // The pane glows brighter from inside where the sun reaches the glass through the reveal, and
        // shows a little more colour from outside where the sun falls on it.
        const u = win.pane.material.uniforms;
        u.glow.value = g.paneGlow + g.paneSunGlow * sunStrength * win.sunSide * win.passing;
        u.outside.value = g.outsideGlow + g.outsideSunGlow * sunStrength * win.sunSide;
      }
      built.dust.material.uniforms.intensity.value = g.dustIntensity * sunStrength;
      built.dust.material.uniforms.time.value = time ?? (performance.now() - clock.t0) / 1000;
    },
  };
}
