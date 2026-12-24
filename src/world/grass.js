// Grass on the open ground: five-bladed tufts (after arhitekt's walk) in square tiles around the
// eye, swaying in the shared wind (fx/wind.js). Where they grow comes from sim/grass.js; this file
// builds the blocked-ground grid (the surroundings, then each loaded church by rays cast down onto
// its model), the tuft geometry and material, and keeps the tiles near the eye.
//
// Light: a tuft takes the light of the ground it stands on, so it never glows where the ground is
// dark. On a full-light church's baked apron that is the apron's own lightmap at the tuft's root
// (the church's shadow is baked there, not cast live), dimmed in the live shadow as the apron is
// (world/bakedsun.js); elsewhere the open ground's: the sky's constant light plus the live sun in
// its shadow map. The blades' feet see less of it than their tips (TUNING.grass.ao), and a blade
// between the eye and the sun glows through (translucency).
import * as THREE from "three";
import {
  Fn, abs, attribute, cameraPosition, materialColor, clamp, dot, exp2, float, max, min, mix, normalWorld,
  normalize, positionLocal, positionWorld, pow, saturate, select, texture, uniform, uv, vec2, vec3, vec4,
} from "three/tsl";
import { TUNING } from "../tuning.js";
import { groundFactors } from "./ageing.js";
import {
  TUFT_STRIDE, blockRect, blockSurroundings, blockWhere, coverGrid, createGrid, tileShare, tileTufts,
} from "../sim/grass.js";
import { raycastBVH } from "../sim/pick.js";
import { liveSun } from "./bakedsun.js";
import { windOffset } from "../fx/wind.js";

const G = TUNING.grass;
const LUMA = vec3(0.2126, 0.7152, 0.0722);

// One tuft: five curved blades from one root, height 1 (each instance scales it), uv.y = height
// along the blade. The blades lean out in five directions.
function tuftGeometry() {
  const P = [], U = [], I = [], SEG = 3, N = 5;
  for (let b = 0; b < N; b++) {
    const angle = (b * 2 * Math.PI) / N + 0.6 * Math.sin(b * 7.3);
    const cx = Math.cos(angle), cz = Math.sin(angle);
    const lean = [0.32, 0.18, 0.45, 0.26, 0.38][b], height = [1, 0.85, 0.7, 0.92, 0.6][b];
    const width = G.bladeWidth / 2, r0 = 0.02;
    const first = P.length / 3;
    for (let r = 0; r <= SEG; r++) {
      const h = r / SEG, w = width * (1 - 0.9 * h);
      const rad = r0 + lean * h * h * height;
      const x = cx * rad, z = cz * rad, y = h * height * (1 - 0.25 * lean * h);
      P.push(x - cz * w, y, z + cx * w, x + cz * w, y, z - cx * w); // width across the lean
      U.push(0, h, 1, h);
    }
    for (let r = 0; r < SEG; r++) { const a = first + r * 2; I.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3));
  g.setAttribute("uv", new THREE.Float32BufferAttribute(U, 2));
  g.setIndex(I);
  g.computeVertexNormals();
  return g;
}

const lin = (c) => new THREE.Color().setRGB(...c);

// The apron a tuft may stand on: its lightmap and how world x/z maps onto it (u = a x + b,
// v = c z + d), set when the church loads (setApron). Until then every tuft takes the open ground's light.
function apronUniforms() {
  const blank = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1);
  blank.needsUpdate = true;
  return {
    on: uniform(0),
    map: uniform(new THREE.Vector4(0, 0, 0, 0)),
    stops: uniform(0),
    intensity: uniform(1),
    floor: uniform(1),
    texture: blank,
  };
}

function grassMaterial(theme, apron) {
  const m = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide });
  const sun = liveSun();
  const tuft = attribute("tuft", "vec4"); // root x, root z, dry, shade
  const h = uv().y;
  const root = tuft.xy;

  // albedo: dark foot to lighter tip, greener or drier per tuft (colours as uniforms: a vec3(Color)
  // constant came out black in this material, three 0.187, 2026-12-11)
  const tip = mix(uniform(lin(theme.tip)), uniform(lin(theme.dryTip)), tuft.z);
  const albedo = mix(uniform(lin(theme.foot)), tip, pow(h, 0.8)).mul(tuft.w);

  // the light on the ground at the root
  const shadow = sun.shadow ?? float(1);
  const L = sun.direction;
  const sky = uniform(lin(TUNING.sky.groundTint)).mul(TUNING.sky.groundIrradiance);
  const sunLevel = sun.colour.mul(max(L.y, 0));
  const open = sky.add(sunLevel.mul(shadow));
  const auv = vec2(root.x.mul(apron.map.x).add(apron.map.y), root.y.mul(apron.map.z).add(apron.map.w));
  const inside = apron.on.greaterThan(0.5)
    .and(auv.x.greaterThanEqual(0)).and(auv.x.lessThanEqual(1)).and(auv.y.greaterThanEqual(0)).and(auv.y.lessThanEqual(1));
  apron.sample = texture(apron.texture, auv);
  const baked = exp2(apron.sample.rgb.sub(1).mul(apron.stops)).mul(apron.intensity).mul(mix(apron.floor, 1, shadow));
  const E = select(inside, baked, open);
  const skyPart = min(E, sky);
  const sunPart = E.sub(skyPart);
  const vis = clamp(dot(sunPart, LUMA).div(max(dot(sunLevel, LUMA), 1e-4)), 0, 1);

  // blades facing the sun a little brighter, those edge-on a little darker
  const facing = float(0.8).add(abs(dot(normalize(normalWorld), L)).mul(0.4));
  const ao = mix(G.ao[0], G.ao[1], h);
  const lit = skyPart.mul(ao).add(sunPart.mul(mix(0.6, 1, h)).mul(facing));
  const view = normalize(positionWorld.sub(cameraPosition));
  const through = sun.colour.mul(albedo).mul(pow(saturate(dot(view, L)), 4)).mul(G.translucency).mul(h).mul(vis);
  m.colorNode = vec4(albedo.mul(lit).div(Math.PI).add(through), 1);

  // wind: the tip sways, the root stays (positionLocal is here the instanced, world position: the
  // tiles stand at the origin)
  m.positionNode = Fn(() => positionLocal.add(windOffset(root, TUNING.wind.grassSway).mul(positionLocal.y).mul(h)))();
  return m;
}

// The apron's lightmap mapping from its mesh: u and v as affine functions of world x and z,
// fitted by least squares; null if the fit is off by more than a texel (not a flat, axis-aligned map).
function apronMapping(mesh) {
  mesh.updateWorldMatrix(true, false);
  const pos = mesh.geometry.attributes.position;
  const uv1 = mesh.geometry.attributes.uv1;
  if (!uv1) return null;
  const v = new THREE.Vector3();
  const pts = [];
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld);
    pts.push([v.x, v.z, uv1.getX(i), uv1.getY(i)]);
  }
  const fit = (c, k) => {
    let sx = 0, sy = 0, sxx = 0, sxy = 0;
    for (const p of pts) { sx += p[c]; sy += p[k]; sxx += p[c] * p[c]; sxy += p[c] * p[k]; }
    const n = pts.length;
    const a = (n * sxy - sx * sy) / (n * sxx - sx * sx);
    const b = (sy - a * sx) / n;
    const err = Math.max(...pts.map((p) => Math.abs(a * p[c] + b - p[k])));
    return { a, b, err };
  };
  const u = fit(0, 2), w = fit(1, 3);
  const size = mesh.material.lightMap?.image?.width ?? 1;
  if (!(u.err < 1 / size && w.err < 1 / size)) return null;
  return [u.a, u.b, w.a, w.b];
}

// The turf tint: a texture of how grassy each grid cell is (sim/grass.js coverGrid), and a colour
// factor reading it at the drawn point's world x/z: worn earth on bare ground, the theme's turf over
// the ground's albedo where grass grows fully, both varied by world/ageing.js.
function turf(grid, theme) {
  const tex = new THREE.DataTexture(new Uint8Array(grid.n * grid.n), grid.n, grid.n, THREE.RedFormat, THREE.UnsignedByteType);
  tex.colorSpace = THREE.NoColorSpace;
  tex.magFilter = THREE.LinearFilter;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.generateMipmaps = true;
  const span = 2 * grid.half;
  const at = vec2(positionWorld.x.add(grid.half).div(span), positionWorld.z.add(grid.half).div(span));
  const ratio = uniform(new THREE.Color().setRGB(...theme.turf.map((v, i) => v / TUNING.sky.groundAlbedo[i])));
  const { earth, turf: sward } = groundFactors(); // world/ageing.js
  const factor = mix(earth, ratio.mul(sward), texture(tex, at).r);
  return {
    tex,
    // tints a node material's colour (its color and map) toward turf
    apply(material) {
      material.colorNode = materialColor.mul(vec4(factor, 1));
      material.needsUpdate = true;
    },
    refresh() {
      tex.image.data.set(coverGrid(grid, theme, G.clear));
      tex.needsUpdate = true;
    },
  };
}

// scene; spec, layout: the period's surroundings (sim/surroundings.js) and layout; ground: the
// ground plane mesh (world/ground.js), tinted toward turf; touch: fewer tufts.
export function createGrass(scene, { spec, layout, ground = null, touch = false }) {
  const theme = spec && TUNING.grass.themes[spec.theme];
  if (!theme) return { update() {} };
  const grid = createGrid(G.half, G.cell);
  blockSurroundings(grid, spec, layout, G.margin);
  const tint = turf(grid, theme);
  tint.refresh();
  if (ground) tint.apply(ground.material);
  const geometry = tuftGeometry();
  const apron = apronUniforms();
  const material = grassMaterial(theme, apron);
  const group = new THREE.Group();
  group.name = "grass";
  scene.add(group);
  const opts = { tile: G.tile, spacing: touch ? G.touchSpacing : G.spacing, theme, clear: G.clear };

  const tiles = new Map(); // "tx,tz" -> {mesh, n, x, z}
  const marked = new Set(); // church ids whose ground is marked in the grid
  let lecternsMarked = 0;

  function buildTile(tx, tz) {
    const { count, data } = tileTufts(grid, tx, tz, opts);
    if (!count) return { mesh: null, n: 0 };
    const mesh = new THREE.InstancedMesh(geometry, material, count);
    const attr = new Float32Array(count * 4);
    const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0);
    const P = new THREE.Vector3(), S = new THREE.Vector3();
    for (let i = 0; i < count; i++) {
      const [x, z, height, width, rot, dry, shade] = data.subarray(i * TUFT_STRIDE, (i + 1) * TUFT_STRIDE);
      Q.setFromAxisAngle(Y, rot);
      M.compose(P.set(x, -0.02, z), Q, S.set(width, height, width));
      mesh.setMatrixAt(i, M);
      attr.set([x, z, dry, shade], i * 4);
    }
    mesh.geometry = geometry.clone(); // the per-instance attribute belongs to this tile
    mesh.geometry.setAttribute("tuft", new THREE.InstancedBufferAttribute(attr, 4));
    mesh.instanceMatrix.needsUpdate = true;
    mesh.castShadow = false;
    mesh.receiveShadow = false; // the material reads the sun's shadow itself
    mesh.computeBoundingSphere();
    mesh.name = `grass_${tx}_${tz}`;
    group.add(mesh);
    return { mesh, n: count };
  }

  function dropTile(key) {
    const t = tiles.get(key);
    if (t.mesh) {
      group.remove(t.mesh);
      t.mesh.geometry.dispose();
      t.mesh.dispose();
    }
    tiles.delete(key);
  }

  // Marks a loaded church's ground: every cell within its bounds where a ray cast down meets the
  // model higher than churchLift above the ground. Its apron (a flat quad at ground level) passes.
  function markChurch(c, bvh) {
    const b = c.bounds;
    const top = b.max[1] + 1;
    const d = [0, -1, 0];
    const r = { x0: b.min[0] - 1, x1: b.max[0] + 1, z0: b.min[2] - 1, z1: b.max[2] + 1 };
    blockWhere(grid, r, (x, z) => {
      const hit = raycastBVH(bvh, [x, top, z], d, top + 1);
      return !!hit && top - hit.dist > G.churchLift;
    });
  }

  function useApron(c, model) {
    let mesh = null;
    model.traverse((o) => { if (o.isMesh && o.name === c.manifest?.apron?.mesh) mesh = o; });
    const map = mesh && apronMapping(mesh);
    if (!map) return;
    const m = mesh.material;
    apron.map.value.set(...map);
    apron.stops.value = m.bakedStops ?? 0;
    apron.intensity.value = m.lightMapIntensity ?? 1;
    apron.floor.value = m.bakedShadowFloor ?? 1;
    apron.sample.value = m.lightMap;
    apron.on.value = 1;
    tint.apply(m);
  }

  return {
    group,
    // eye: the camera position; churches: world/churches.js's API (all(), occluders(), models());
    // lecterns: their colliders ({x0, x1, z0, z1}).
    update(eye, churches, lecterns = []) {
      let changed = false;
      if (churches) {
        const occ = churches.occluders();
        for (const c of churches.all()) {
          if (marked.has(c.id) || c.status !== "loaded" || !occ.has(c.id) || !c.bounds) continue;
          markChurch(c, occ.get(c.id)); // 13 to 19 ms (M1 Pro, 2026-12-11)
          const model = churches.models().get(c.id);
          if (model) useApron(c, model);
          marked.add(c.id);
          changed = true;
        }
      }
      if (lecterns.length !== lecternsMarked) {
        for (const l of lecterns.slice(lecternsMarked)) blockRect(grid, l, G.margin);
        lecternsMarked = lecterns.length;
        changed = true;
      }
      // tiles built before a church was marked may hold tufts in it: build them again
      if (changed) {
        for (const key of [...tiles.keys()]) dropTile(key);
        tint.refresh();
      }
      // no grass until every church near the eye is marked (its floors and porches stay bare)
      if (churches && churches.all().some((c) => c.status === "loading")) return;

      const T = G.tile;
      const cx = Math.floor(eye.x / T), cz = Math.floor(eye.z / T);
      const reach = Math.ceil(G.radius / T) + 1;
      const wanted = [];
      for (let tz = cz - reach; tz <= cz + reach; tz++) {
        for (let tx = cx - reach; tx <= cx + reach; tx++) {
          const mx = (tx + 0.5) * T, mz = (tz + 0.5) * T;
          const d = Math.hypot(mx - eye.x, mz - eye.z);
          if (d <= G.radius + T * 0.71) wanted.push({ key: `${tx},${tz}`, tx, tz, d });
        }
      }
      // the nearest missing tiles first, a few per frame
      wanted.sort((a, b) => a.d - b.d);
      let built = 0;
      for (const w of wanted) {
        if (!tiles.has(w.key)) {
          if (built >= G.buildPerFrame) continue;
          tiles.set(w.key, buildTile(w.tx, w.tz));
          built++;
        }
        const t = tiles.get(w.key);
        if (t.mesh) t.mesh.count = Math.max(1, Math.ceil(t.n * tileShare(w.d, G.near, G.minShare)));
      }
      const keep = new Set(wanted.map((w) => w.key));
      for (const key of [...tiles.keys()]) if (!keep.has(key)) dropTile(key);
    },
  };
}
