import * as THREE from "three";
import { materialColor, vec4 } from "three/tsl";
import { TUNING } from "../tuning.js";
import { makeGroundTexture, makeRoadTexture } from "./surroundings.js";
import { createNightSky } from "./nightsky.js";
import { createDaySky } from "./daysky.js";
import { groundFactors, roadFactors } from "./ageing.js";

const GROUND_SIZE = 2000; // metres, when a layout gives no ground size
const ROAD_LIFT = 0.02;
const ROAD_SAMPLES = 240;

// The part of the road west of a paved square: the road comes in from the west, along the way in.
function outsidePaving(road) {
  if (road.pavedFrom === undefined) return road;
  const points = road.points.filter(([x]) => x < road.pavedFrom);
  const next = road.points[points.length];
  return { ...road, points: [...points, [road.pavedFrom, next ? next[1] : 0]] };
}

function roadGeometry(road) {
  const curve = new THREE.CatmullRomCurve3(road.points.map(([x, z]) => new THREE.Vector3(x, 0, z)));
  const half = road.width / 2;
  const positions = [];
  const uvs = [];
  const index = [];
  for (let i = 0; i <= ROAD_SAMPLES; i++) {
    const t = i / ROAD_SAMPLES;
    const p = curve.getPointAt(t);
    const d = curve.getTangentAt(t);
    const nx = -d.z, nz = d.x; // horizontal normal
    const len = Math.hypot(nx, nz) || 1;
    positions.push(p.x - (nx / len) * half, ROAD_LIFT, p.z - (nz / len) * half);
    positions.push(p.x + (nx / len) * half, ROAD_LIFT, p.z + (nz / len) * half);
    uvs.push(0, t, 1, t);
    if (i < ROAD_SAMPLES) {
      const a = i * 2;
      // wound so the face normal points up (+y)
      index.push(a, a + 1, a + 3, a, a + 3, a + 2);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  g.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  g.setIndex(index);
  g.computeVertexNormals();
  return g;
}

// Constant ambient light as a 1x1 lightmap, for surfaces without a baked lightmap. Their geometry
// needs a uv attribute. Textures are cached per tint and shared: do not dispose them.
const ambientMaps = new Map();
function ambientMap(tint) {
  const key = tint.join(",");
  if (!ambientMaps.has(key)) {
    const [r, g, b] = tint.map((v) => Math.round(Math.min(1, Math.max(0, v)) * 255));
    const tex = new THREE.DataTexture(new Uint8Array([r, g, b, 255]), 1, 1);
    tex.colorSpace = THREE.NoColorSpace; // linear values
    tex.needsUpdate = true;
    tex.userData.shared = true;
    ambientMaps.set(key, tex);
  }
  return ambientMaps.get(key);
}

// irradiance: in bake-sun units (the lightmaps' unit); tint: linear rgb, at most 1 per channel.
export function applyAmbient(material, irradiance, tint = [1, 1, 1]) {
  material.lightMap = ambientMap(tint);
  material.lightMapIntensity = irradiance;
  material.needsUpdate = true;
  return material;
}

// Skylight on the open ground, road and church placeholders: the church lightmaps already hold the
// sky (Task 6), so there is no HemisphereLight to light them twice. The value is the bake's own
// sky irradiance on a level, unoccluded surface (TUNING.sky.groundIrradiance), so the open ground
// matches the baked ground next to the church; the sun adds its live direct light on top.
export function applySkyLight(material) {
  return applyAmbient(material, TUNING.sky.groundIrradiance, TUNING.sky.groundTint);
}

// Node materials, so the grass can tint the ground toward turf (world/grass.js).
// The ground and road are pushed back in depth (polygonOffset) so a church floor that lies at
// ground level (the Gothic apse) always wins the depth test instead of z-fighting the ground plane.
// The road keeps its ROAD_LIFT above the ground; both carry the same offset.
function groundMaterial(linearRgb, map = null) {
  return applySkyLight(new THREE.MeshStandardNodeMaterial({
    color: new THREE.Color().setRGB(...linearRgb), map, roughness: 1, metalness: 0,
    polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 4,
  }));
}

// layout: a period layout (src/world/periods/<id>.json): `ground.size` (metres, square, centred on
// the origin) and an optional `road` ({width, points: [[x, z], ...], pavedFrom: x}; the
// start screen has none). pavedFrom: a paved square starts there (its walk is in world/surroundings.js).
// The ground plane (size x size, centred on the origin, lying in x/z) with rectangular holes
// ({x0, x1, z0, z1}, world): a ShapeGeometry in its own x/y plane, laid down like the plane
// (rotation.x = -pi/2 maps shape (x, y) to world (x, 0, -y)); uv as the shape coordinates.
function groundGeometry(size, holes) {
  if (!holes.length) return new THREE.PlaneGeometry(size, size);
  const h = size / 2;
  const shape = new THREE.Shape([new THREE.Vector2(-h, -h), new THREE.Vector2(h, -h), new THREE.Vector2(h, h), new THREE.Vector2(-h, h)]);
  for (const r of holes) {
    shape.holes.push(new THREE.Path([
      new THREE.Vector2(r.x0, -r.z1), new THREE.Vector2(r.x0, -r.z0), new THREE.Vector2(r.x1, -r.z0), new THREE.Vector2(r.x1, -r.z1),
    ]));
  }
  const g = new THREE.ShapeGeometry(shape);
  const uv = g.attributes.uv;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) / size + 0.5, uv.getY(i) / size + 0.5);
  uv.needsUpdate = true;
  return g;
}

// frozen: the clouds stand still (?debug&freeze). night: the night's light (sim/light.js nightState)
// when the visit is by night: the night sky (world/nightsky.js) in place of the day's.
export function createGround(scene, layout, { frozen = false, night = null } = {}) {
  const size = layout.ground?.size ?? GROUND_SIZE;
  const fixed = layout.ground?.holes ?? []; // a layout's own holes (a canal), clear of any church's apron
  const ground = new THREE.Mesh(groundGeometry(size, fixed), groundMaterial(TUNING.sky.groundAlbedo, makeGroundTexture()));
  ground.rotation.x = -Math.PI / 2;
  ground.receiveShadow = true;
  ground.name = "ground";
  // bare earth; where grass grows, world/grass.js replaces this with earth and turf by its cover
  ground.material.colorNode = materialColor.mul(vec4(groundFactors().earth, 1));
  scene.add(ground);

  let road = null;
  if (layout.road && !(layout.road.points[0][0] >= layout.road.pavedFrom)) { // a road that starts on the paving needs no ribbon
    road = new THREE.Mesh(roadGeometry(outsidePaving(layout.road)), groundMaterial(TUNING.sky.roadAlbedo, makeRoadTexture()));
    const { factor, opacity } = roadFactors(layout.road.width);
    road.material.colorNode = materialColor.mul(vec4(factor, 1));
    road.material.opacityNode = opacity; // its edges break up into the ground
    road.material.transparent = true;
    road.receiveShadow = true;
    road.name = "road";
    scene.add(road);
  }

  const sky = night ? createNightSky(night) : createDaySky(frozen);
  scene.add(sky);
  // Holes where a full-light church's baked ground apron lies (sim/fulllight.js groundHoles): the
  // apron replaces the ground there, so the two never z-fight. Rebuilt only when `key` changes.
  let holesKey = "";
  function setHoles({ key, rects }) {
    if (key === holesKey) return;
    holesKey = key;
    ground.geometry.dispose();
    ground.geometry = groundGeometry(size, [...fixed, ...rects]);
  }
  return { ground, road, sky, setHoles };
}
