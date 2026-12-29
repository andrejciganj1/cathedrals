// One standing cleric per church, in his period's liturgical vestments (research/topics/vestments.md).
// A procedural figure (no model file): the garments are surfaces of revolution with an elliptic
// section, cut at a hem whose height varies around the body (a cone-shaped chasuble lifted over the
// forearms, one cut back at the sides), with bands (orphreys, pallium, clavi, stole) laid on them.
//
// Light: the church is fully baked and takes no live sun (world/bakedsun.js), so the figure does not
// either. Once the church has loaded, a small cube map of the baked interior is rendered from his
// chest (TUNING.clergy.envSize) and prefiltered (PMREM): its irradiance lights the figure, so he is as
// bright as the stone around him, brighter on the side of the windows. The altar candles' point lights
// still reach him.
//
// VESTMENTS is the registry, keyed by period id: a later period adds one entry (and a spot per church
// in TUNING.clergy.spots, a label and question in TEXT.quiz["<church>.cleric"]). Dimensions are in
// metres in the figure's own frame: y up from his floor, front toward -z, his right toward +x.
import * as THREE from "three";
import { TUNING } from "../tuning.js";
import { bakedSunMaterial } from "./bakedsun.js";
import { withLampGlow } from "./lampglow.js";
import { idlePose } from "../sim/clergy.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

// A built figure (tools/blender/build_cleric.py: a MakeHuman body under cloth-draped vestments) replaces
// the procedural one for the periods listed in TUNING.clergy.models. Blender's front (-Y) arrives as +z,
// the figure's front is -z, so the model is turned half round.
function loadFigure(url, body, mats, onLoad, onError, light = 1) {
  new GLTFLoader().load(url, (gltf) => {
    gltf.scene.rotation.y = Math.PI;
    const baked = new Map(); // glTF material -> its BakedSunMaterial (shared like the original)
    const bake = (m) => {
      if (!baked.has(m)) {
        // the exporter marks every textured MakeHuman material as blended: skin is opaque, hair, brows
        // and lashes are cut out by their alpha (blending would need sorting against the skin)
        m.transparent = false;
        m.depthWrite = true;
        m.alphaTest = m.name.endsWith("_cutout") ? 0.35 : 0;
        if (m.name.startsWith("eyebrow") || m.name.startsWith("eyelash")) { // fine hairs: blended, not cut out
          m.transparent = true;
          m.depthWrite = false;
          m.alphaTest = 0.02;
        }
        m.envMapIntensity = light;
        const b = bakedSunMaterial(m);
        baked.set(m, b);
        mats.push(b);
      }
      return baked.get(m);
    };
    gltf.scene.traverse((o) => {
      if (!o.isMesh) return;
      o.material = Array.isArray(o.material) ? o.material.map(bake) : bake(o.material);
    });
    body.add(gltf.scene);
    onLoad(gltf.scene.getObjectByName("head"));
  }, undefined, onError);
}

const TAU = Math.PI * 2;
const LAYER_GAP = 0.012; // metres between garment layers

// Linear albedos.
const SKIN = [0.42, 0.25, 0.18];
const WHITE_LINEN = [0.72, 0.7, 0.64];
const WHITE_WOOL = [0.78, 0.76, 0.7];
const GOLD = [0.75, 0.5, 0.18];

// Shared body measurements (a man of about 1.75 m).
const BODY = {
  neckY: 1.5, neckR: [0.075, 0.07], shoulderY: 1.42, shoulder: [0.25, 0.15],
  shoulderJoint: [0.2, 1.41, 0.0], elbow: [0.225, 1.08, 0.02], headY: 1.645,
};

// Hem height around the body: `side` at the sides, blending to `front` and `back` with the
// sharpness kf / kb (a high value lifts only a narrow window in front, as cloth gathered on the
// forearms).
function hemAt(h, theta) {
  const c = Math.cos(theta);
  return h.side + (h.front - h.side) * Math.max(0, c) ** h.kf + (h.back - h.side) * Math.max(0, -c) ** h.kb;
}

// Radii [rx, rz] of a garment's section at height y: from the neck to the shoulders a rounded slope,
// then a straight flare to `hemR` at y = 0 (folds come on top).
function radiiAt(g, y) {
  const top = g.neckY ?? BODY.neckY;
  const sy = BODY.shoulderY;
  const sh = g.shoulder ?? BODY.shoulder;
  if (y >= sy) {
    const k = Math.min(1, (top - y) / (top - sy));
    const e = Math.sin((k * Math.PI) / 2);
    return [BODY.neckR[0] + (sh[0] - BODY.neckR[0]) * e, BODY.neckR[1] + (sh[1] - BODY.neckR[1]) * e];
  }
  const k = (sy - y) / sy;
  const f = k ** (g.flareCurve ?? 1);
  return [sh[0] + (g.hemR[0] - sh[0]) * f, sh[1] + (g.hemR[1] - sh[1]) * f];
}

// A point on the garment `g` at angle theta (0 front, pi/2 his right) and height y, pushed `out`
// metres along the outward normal of its section; folds ripple the radius below the shoulders.
function surfacePoint(g, theta, y, out = 0) {
  // each layer (g.layer, 0 innermost) lies a little outside the one under it; folds only bulge out,
  // so an inner garment never shows through an outer one
  const [rx0, rz0] = radiiAt(g, y);
  const grow = (g.layer ?? 0) * LAYER_GAP;
  const rx = rx0 + grow;
  const rz = rz0 + grow;
  const drop = Math.max(0, (BODY.shoulderY - y) / BODY.shoulderY);
  const fold = 1 + (g.folds ? g.folds.depth * drop ** 1.3 * (0.5 + 0.5 * Math.sin(g.folds.count * theta + 0.7)) : 0);
  const s = Math.sin(theta);
  const c = Math.cos(theta);
  const nx = s / rx;
  const nz = -c / rz;
  const nl = Math.hypot(nx, nz) || 1;
  return [rx * fold * s + (out * nx) / nl, y, -rz * fold * c + (out * nz) / nl];
}

// The garment surface from its neck down to its hem, as an indexed ring grid.
function garmentGeometry(g, segs = 56, rings = 26) {
  const top = g.neckY ?? BODY.neckY;
  const pos = [];
  const uv = [];
  for (let j = 0; j <= rings; j++) {
    const v = j / rings;
    for (let i = 0; i <= segs; i++) {
      const theta = (i / segs) * TAU;
      const hem = hemAt(g.hem, theta);
      const y = top + (hem - top) * v;
      pos.push(...surfacePoint(g, theta, y));
      uv.push((i / segs) * (g.uvRepeat?.[0] ?? 1), y * (g.uvRepeat?.[1] ?? 1));
    }
  }
  const index = [];
  for (let j = 0; j < rings; j++) {
    for (let i = 0; i < segs; i++) {
      const a = j * (segs + 1) + i;
      const b = a + segs + 1;
      index.push(a, b, a + 1, a + 1, b, b + 1);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  geo.setIndex(index);
  geo.computeVertexNormals();
  return geo;
}

// A flat band of width w along a path of [theta, y] points laid on garment g (2.5 mm proud of it).
function bandGeometry(g, path, w, out = 0.0025, samples = 6) {
  const pts = [];
  for (let i = 0; i < path.length - 1; i++) {
    for (let k = 0; k < samples; k++) {
      const t = k / samples;
      pts.push([path[i][0] + (path[i + 1][0] - path[i][0]) * t, path[i][1] + (path[i + 1][1] - path[i][1]) * t]);
    }
  }
  pts.push(path[path.length - 1]);
  const P = pts.map(([th, y]) => new THREE.Vector3(...surfacePoint(g, th, y, out)));
  const N = pts.map(([th, y]) => new THREE.Vector3(...surfacePoint(g, th, y, out + 0.05)).sub(new THREE.Vector3(...surfacePoint(g, th, y, out))).normalize());
  const pos = [];
  const uv = [];
  let len = 0;
  for (let i = 0; i < P.length; i++) {
    const t = (i < P.length - 1 ? P[i + 1].clone().sub(P[i]) : P[i].clone().sub(P[i - 1])).normalize();
    const side = new THREE.Vector3().crossVectors(t, N[i]).normalize().multiplyScalar(w / 2);
    if (i > 0) len += P[i].distanceTo(P[i - 1]);
    pos.push(...P[i].clone().add(side).toArray(), ...P[i].clone().sub(side).toArray());
    uv.push(0, len / w, 1, len / w);
  }
  const index = [];
  for (let i = 0; i < P.length - 1; i++) {
    const a = 2 * i;
    index.push(a, a + 2, a + 1, a + 1, a + 2, a + 3);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  geo.setIndex(index);
  geo.computeVertexNormals();
  return geo;
}

// A tapered tube between two points (a sleeve, a crozier shaft).
function limbGeometry(a, b, r0, r1 = r0, seg = 12) {
  const A = new THREE.Vector3(...a);
  const B = new THREE.Vector3(...b);
  const geo = new THREE.CylinderGeometry(r1, r0, A.distanceTo(B), seg, 1, false);
  geo.translate(0, A.distanceTo(B) / 2, 0);
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), B.clone().sub(A).normalize());
  geo.applyQuaternion(q);
  geo.translate(...a);
  return geo;
}

// Procedural cloth patterns (canvas textures): a woven brocade with a pomegranate-like motif, and a
// band of crosses (the Byzantine stole).
function patternTexture(kind, base, ink) {
  const S = 128;
  const cv = document.createElement("canvas");
  cv.width = S;
  cv.height = S;
  const g = cv.getContext("2d");
  const css = (c) => `rgb(${c.map((v) => Math.round(255 * Math.min(1, v ** (1 / 2.2)))).join(",")})`;
  g.fillStyle = css(base);
  g.fillRect(0, 0, S, S);
  g.fillStyle = css(ink);
  g.strokeStyle = css(ink);
  if (kind === "brocade") {
    // ogival lattice of thin stems with a fruit in each cell
    g.lineWidth = 3;
    for (const dx of [0, S]) {
      g.beginPath();
      g.moveTo(dx - S / 2, 0);
      g.bezierCurveTo(dx - S / 2 + 40, S * 0.25, dx - S / 2 + 40, S * 0.25, dx, S / 2);
      g.bezierCurveTo(dx - S / 2 + 40, S * 0.75, dx - S / 2 + 40, S * 0.75, dx - S / 2, S);
      g.moveTo(dx - S / 2, 0);
      g.bezierCurveTo(dx - S / 2 - 40, S * 0.25, dx - S / 2 - 40, S * 0.25, dx - S, S / 2);
      g.stroke();
    }
    const fruit = (x, y, s) => {
      g.beginPath();
      g.ellipse(x, y, 16 * s, 20 * s, 0, 0, TAU);
      g.fill();
      g.fillStyle = css(base);
      g.beginPath();
      g.ellipse(x, y + 3 * s, 8 * s, 11 * s, 0, 0, TAU);
      g.fill();
      g.fillStyle = css(ink);
      g.beginPath();
      g.moveTo(x - 12 * s, y - 16 * s);
      g.lineTo(x - 6 * s, y - 28 * s);
      g.lineTo(x, y - 18 * s);
      g.lineTo(x + 6 * s, y - 28 * s);
      g.lineTo(x + 12 * s, y - 16 * s);
      g.fill();
    };
    fruit(S / 2, S / 2, 1);
    fruit(0, 6, 0.7);
    fruit(S, 6, 0.7);
    fruit(0, S + 6, 0.7);
    fruit(S, S + 6, 0.7);
  } else if (kind === "lace") {
    // openwork lace (F42, F43): rosettes and a mesh of holes, shown as shaded dots (the cloth is opaque)
    for (let y = 6; y < S; y += 12) for (let x = (y / 12) % 2 ? 12 : 6; x < S; x += 12) {
      g.beginPath();
      g.arc(x, y, 2.6, 0, TAU);
      g.fill();
    }
    g.fillStyle = css(base);
    for (const [x, y] of [[S / 4, S / 2], [(3 * S) / 4, S / 2]]) {
      g.beginPath();
      g.arc(x, y, 22, 0, TAU);
      g.fill();
    }
    g.fillStyle = css(ink);
    g.lineWidth = 3;
    for (const [x, y] of [[S / 4, S / 2], [(3 * S) / 4, S / 2]]) {
      for (let k = 0; k < 8; k++) {
        const a = (k / 8) * TAU;
        g.beginPath();
        g.ellipse(x + 11 * Math.cos(a), y + 11 * Math.sin(a), 7, 3.2, a, 0, TAU);
        g.stroke();
      }
      g.beginPath();
      g.arc(x, y, 4, 0, TAU);
      g.fill();
    }
    g.fillRect(0, 0, S, 4);
    g.fillRect(0, S - 4, S, 4);
  } else if (kind === "crosses") {
    g.fillRect(0, 0, S, 10);
    g.fillRect(0, S - 10, S, 10);
    g.fillRect(0, 0, 10, S);
    g.fillRect(S - 10, 0, 10, S);
    g.fillRect(S / 2 - 9, 28, 18, 72);
    g.fillRect(S / 2 - 30, 46, 60, 16);
  }
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.anisotropy = 4;
  return tex;
}

// --- garments, per period ------------------------------------------------------------------------
// Each entry: hair (linear colour), beard, garments (inner to outer: hem, hemR, folds, colour,
// roughness, optional sheen/pattern), bands, pose ("joined", "book", "crozier") and headwear.
// Facts behind each choice: research/topics/vestments.md (fact ids in the comments).
const ALB = (hem = 0.03) => ({ hem: { front: hem, side: hem, back: hem, kf: 1, kb: 1 }, hemR: [0.27, 0.24], folds: { count: 14, depth: 0.04 }, color: WHITE_LINEN, roughness: 0.9 });

export const VESTMENTS = {
  // A bishop of about 500 (F3 to F12): light tunic, dalmatic with dark clavi, chestnut planeta, the
  // white pallium with black crosses in a V, ends from the left shoulder; bare head (no mitre yet,
  // F26). He holds a Gospel book.
  early_christian: {
    hair: [0.09, 0.08, 0.07], greyHair: true, beard: true,
    pose: "book",
    sleeve: WHITE_WOOL,
    garments: [
      { ...ALB(), color: WHITE_LINEN },
      { id: "dalmatic", hem: { front: 0.3, side: 0.3, back: 0.3, kf: 1, kb: 1 }, hemR: [0.31, 0.27], folds: { count: 10, depth: 0.035 }, color: WHITE_WOOL, roughness: 0.95 },
      { id: "outer", hem: { front: 1.02, side: 0.56, back: 0.46, kf: 3, kb: 1 }, hemR: [0.46, 0.4], flareCurve: 0.9, folds: { count: 11, depth: 0.06 }, color: [0.2, 0.09, 0.045], roughness: 0.95 },
    ],
    bands: [
      // clavi down the dalmatic (F9)
      { on: "dalmatic", w: 0.035, color: [0.2, 0.025, 0.05], path: [[-0.3, 0.98], [-0.3, 0.31]] },
      { on: "dalmatic", w: 0.035, color: [0.2, 0.025, 0.05], path: [[0.3, 0.98], [0.3, 0.31]] },
      // pallium: a V in front, round the shoulders, both ends from the left shoulder (F10)
      { on: "outer", w: 0.06, color: WHITE_WOOL, out: 0.004, path: [[-1.15, 1.415], [-0.55, 1.33], [0, 1.17], [0.55, 1.33], [1.15, 1.415], [1.9, 1.43], [2.6, 1.44], [3.14, 1.445], [3.7, 1.44], [4.4, 1.43], [5.13, 1.415]] },
      { on: "outer", w: 0.06, color: WHITE_WOOL, out: 0.006, path: [[-1.05, 1.42], [-0.62, 1.3], [-0.42, 1.12], [-0.4, 1.04]], cross: [-0.41, 1.1] },
      { on: "outer", w: 0.06, color: WHITE_WOOL, out: 0.006, path: [[-1.25, 1.42], [-2.0, 1.3], [-2.4, 1.0], [-2.45, 0.62]], cross: [-2.45, 0.72] },
    ],
    shoes: [0.06, 0.05, 0.045],
  },
  // A Carolingian priest of about 800 (F5, F21, F22): alb and the full chasuble cut from a semicircle,
  // falling below the knees all round and gathered on the forearms; no orphrey yet (the Y orphreys of
  // F23 are later medieval), the colour illustrative. Tonsured, bare-headed.
  pre_romanesque: {
    hair: [0.1, 0.07, 0.045], tonsure: true,
    pose: "joined",
    sleeve: WHITE_LINEN,
    garments: [
      ALB(),
      { id: "outer", hem: { front: 0.6, side: 0.34, back: 0.3, kf: 3, kb: 1 }, hemR: [0.48, 0.42], flareCurve: 0.9, folds: { count: 12, depth: 0.065 }, color: [0.24, 0.1, 0.06], roughness: 0.92 },
    ],
    bands: [],
    shoes: [0.05, 0.04, 0.035],
  },
  // A middle Byzantine priest (F13 to F18): white sticharion, the epitrachelion hanging in front to the
  // feet, and the full cone-shaped phelonion falling to the feet all round, lifted in front by his
  // arms (the colour is illustrative). Bearded, bare-headed.
  byzantine: {
    hair: [0.05, 0.035, 0.025], beard: true, longHair: true,
    pose: "joined",
    sleeve: WHITE_LINEN,
    garments: [
      { ...ALB(0.03), id: "sticharion" },
      { id: "outer", hem: { front: 1.0, side: 0.1, back: 0.06, kf: 3.2, kb: 1 }, hemR: [0.5, 0.44], flareCurve: 0.85, folds: { count: 12, depth: 0.06 }, color: [0.3, 0.035, 0.03], roughness: 0.75 },
    ],
    bands: [
      { on: "sticharion", w: 0.15, pattern: "crosses", color: [0.5, 0.06, 0.04], ink: GOLD, path: [[0, 1.02], [0, 0.1]] },
    ],
    shoes: [0.05, 0.04, 0.035],
  },
  // A priest of Muscovy, 16th and 17th centuries (F46 to F53): light sticharion, the epitrachelion with joined
  // ends, a phelonion of heavy gold brocade cut away in front, its yoke embroidered. Bearded, bare-headed.
  russian_orthodox: {
    hair: [0.16, 0.1, 0.06], beard: true, longHair: true,
    pose: "joined",
    sleeve: WHITE_LINEN,
    garments: [
      { ...ALB(0.03), id: "sticharion" },
      { id: "outer", hem: { front: 0.9, side: 0.4, back: 0.08, kf: 2.4, kb: 1 }, hemR: [0.48, 0.42], flareCurve: 0.85, folds: { count: 10, depth: 0.05 }, color: [0.42, 0.27, 0.085], roughness: 0.55 },
    ],
    bands: [
      { on: "sticharion", w: 0.17, pattern: "crosses", color: [0.3, 0.03, 0.035], ink: GOLD, path: [[0, 1.02], [0, 0.12]] },
    ],
    shoes: [0.05, 0.04, 0.035],
  },
  // A priest of the 11th and 12th centuries (F21 to F25): alb, amice turned over the collar with its
  // apparel, the full cone-shaped chasuble gathered on the forearms, a Y orphrey front and back.
  romanesque: {
    hair: [0.12, 0.08, 0.05], tonsure: true,
    pose: "joined",
    sleeve: WHITE_LINEN,
    garments: [
      ALB(),
      { id: "outer", hem: { front: 0.72, side: 0.4, back: 0.34, kf: 3, kb: 1 }, hemR: [0.47, 0.41], flareCurve: 0.9, folds: { count: 11, depth: 0.06 }, color: [0.06, 0.15, 0.07], roughness: 0.85 },
    ],
    bands: [
      { on: "outer", w: 0.075, color: GOLD, metal: true, path: [[-0.75, 1.415], [-0.35, 1.3], [0, 1.18], [0, 0.73]] },
      { on: "outer", w: 0.075, color: GOLD, metal: true, path: [[0.75, 1.415], [0.35, 1.3], [0, 1.18]] },
      { on: "outer", w: 0.075, color: GOLD, metal: true, path: [[Math.PI - 0.75, 1.415], [Math.PI - 0.35, 1.3], [Math.PI, 1.18], [Math.PI, 0.36]] },
      { on: "outer", w: 0.075, color: GOLD, metal: true, path: [[Math.PI + 0.75, 1.415], [Math.PI + 0.35, 1.3], [Math.PI, 1.18]] },
    ],
    amice: [0.55, 0.33, 0.1],
    shoes: [0.05, 0.04, 0.035],
  },
  // A 13th-century bishop (F26 to F32): alb with apparels, dalmatic, the chasuble cut back to the
  // elbows with a Y orphrey, the stole hanging straight, the amice's apparel at the collar, a low
  // mitre with its peaks over the forehead and the back of the head, and the crozier.
  gothic: {
    hair: [0.33, 0.31, 0.29], beard: false,
    pose: "crozier",
    sleeve: [0.62, 0.48, 0.22],
    garments: [
      ALB(),
      { id: "dalmatic", hem: { front: 0.36, side: 0.42, back: 0.36, kf: 1, kb: 1 }, hemR: [0.33, 0.28], folds: { count: 10, depth: 0.03 }, color: [0.62, 0.48, 0.22], roughness: 0.6 },
      { id: "outer", hem: { front: 0.5, side: 1.04, back: 0.46, kf: 1.1, kb: 1.1 }, hemR: [0.42, 0.33], flareCurve: 0.95, folds: { count: 9, depth: 0.05 }, color: [0.36, 0.025, 0.03], roughness: 0.55 },
    ],
    bands: [
      { on: "outer", w: 0.08, color: GOLD, metal: true, path: [[-0.75, 1.415], [-0.35, 1.3], [0, 1.16], [0, 0.5]] },
      { on: "outer", w: 0.08, color: GOLD, metal: true, path: [[0.75, 1.415], [0.35, 1.3], [0, 1.16]] },
      { on: "outer", w: 0.08, color: GOLD, metal: true, path: [[Math.PI - 0.75, 1.415], [Math.PI - 0.35, 1.3], [Math.PI, 1.16], [Math.PI, 0.47]] },
      { on: "outer", w: 0.08, color: GOLD, metal: true, path: [[Math.PI + 0.75, 1.415], [Math.PI + 0.35, 1.3], [Math.PI, 1.16]] },
      // stole ends below the chasuble (F32: a bishop's hangs straight)
      { on: "dalmatic", w: 0.05, color: [0.4, 0.04, 0.04], path: [[-0.17, 0.52], [-0.17, 0.2]] },
      { on: "dalmatic", w: 0.05, color: [0.4, 0.04, 0.04], path: [[0.17, 0.52], [0.17, 0.2]] },
      // apparel on the alb's hem (F29)
      { on: 0, w: 0.2, color: [0.34, 0.05, 0.08], path: [[0, 0.3], [0, 0.1]], pattern: "crosses", ink: GOLD },
    ],
    amice: [0.55, 0.33, 0.1],
    mitre: { color: [0.75, 0.73, 0.66], band: GOLD, height: 0.19 },
    crozier: { color: GOLD },
    shoes: [0.05, 0.04, 0.035],
  },
  // A priest of the 15th and 16th centuries (F33 to F38): alb, a brocade chasuble cut back to the
  // shoulders (still broad, not the later narrow "fiddleback"), a tall cross in front and a pillar
  // behind, and a soft black biretta with low ridges.
  renaissance: {
    hair: [0.1, 0.07, 0.045], beard: false,
    pose: "joined",
    sleeve: WHITE_LINEN,
    garments: [
      ALB(),
      { id: "outer", hem: { front: 0.55, side: 1.32, back: 0.5, kf: 0.75, kb: 0.75 }, hemR: [0.34, 0.3], shoulder: [0.26, 0.16], flareCurve: 1, folds: { count: 6, depth: 0.02 }, color: [1, 1, 1], pattern: "brocade", base: [0.32, 0.025, 0.03], ink: [0.6, 0.38, 0.1], uvRepeat: [7, 4.5], roughness: 0.55 },
    ],
    bands: [
      { on: "outer", w: 0.12, color: GOLD, metal: true, path: [[0, 1.47], [0, 0.56]] },
      { on: "outer", w: 0.1, color: GOLD, metal: true, path: [[-0.62, 1.24], [0, 1.25], [0.62, 1.24]] },
      { on: "outer", w: 0.16, color: GOLD, metal: true, path: [[Math.PI, 1.47], [Math.PI, 0.51]] },
    ],
    biretta: { color: [0.025, 0.022, 0.022] },
    shoes: [0.03, 0.025, 0.022],
  },
  // A priest of the centuries after the 16th (F38 to F45 give no sharper dates; the figure is
  // illustrative of the Baroque church): alb with a deep lace hem (below the knee)
  // and lace cuffs; a stiff, lined and heavily embroidered chasuble reaching hardly past the shoulders,
  // its front cut away further (the narrow "fiddleback"), with the Roman tall cross in front and pillar
  // behind; and the square black biretta with three ridges (front, right, back) and a tuft. Colours
  // illustrative (violet silk, gold embroidery).
  baroque: {
    hair: [0.08, 0.055, 0.035], beard: false,
    pose: "joined",
    sleeve: WHITE_LINEN,
    cuffs: { color: [0.82, 0.8, 0.74], ink: [0.5, 0.48, 0.43] },
    garments: [
      ALB(),
      { id: "outer", hem: { front: 0.62, side: 1.36, back: 0.56, kf: 2.2, kb: 1.2 }, hemR: [0.29, 0.26], shoulder: [0.245, 0.16], flareCurve: 1, folds: { count: 4, depth: 0.006 }, color: [1, 1, 1], pattern: "brocade", base: [0.1, 0.022, 0.13], ink: [0.62, 0.42, 0.12], uvRepeat: [8, 5], roughness: 0.5 },
    ],
    bands: [
      // lace round the alb's hem, to below the knee (F43)
      { on: 0, w: 0.34, pattern: "lace", color: [0.82, 0.8, 0.74], ink: [0.5, 0.48, 0.43], path: Array.from({ length: 33 }, (_, i) => [(i / 32) * TAU, 0.21]), repeat: [1, 0.5] },
      // Roman orphreys: a tall cross in front, a pillar behind (F38)
      { on: "outer", w: 0.09, color: GOLD, metal: true, path: [[0, 1.47], [0, 0.66]] },
      { on: "outer", w: 0.08, color: GOLD, metal: true, path: [[-0.5, 1.255], [0, 1.26], [0.5, 1.255]] },
      { on: "outer", w: 0.14, color: GOLD, metal: true, path: [[Math.PI, 1.47], [Math.PI, 0.6]] },
    ],
    biretta: { color: [0.008, 0.007, 0.007], square: true },
    shoes: [0.025, 0.022, 0.02],
  },
  // A Dutch Reformed minister of about 1670 (F54, F55): black gown over a black cassock, a white band of two halves.
  protestant: {
    hair: [0.11, 0.07, 0.04], longHair: true,
    pose: "joined",
    sleeve: [0.022, 0.02, 0.02],
    garments: [
      { ...ALB(), color: [0.018, 0.017, 0.018] },
      { id: "outer", hem: { front: 0.05, side: 0.05, back: 0.05, kf: 1, kb: 1 }, hemR: [0.4, 0.35], folds: { count: 14, depth: 0.05 }, color: [0.024, 0.022, 0.022], roughness: 0.75 },
    ],
    bands: [
      { on: "outer", w: 0.055, color: WHITE_LINEN, path: [[-0.2, 1.47], [-0.2, 1.31]] },
      { on: "outer", w: 0.055, color: WHITE_LINEN, path: [[0.2, 1.47], [0.2, 1.31]] },
    ],
    shoes: [0.025, 0.022, 0.02],
  },
  // A priest of about 1965 to 1970 (F58 to F62, F71): alb, stole hanging straight, a wide plain chasuble.
  modern: {
    hair: [0.12, 0.085, 0.055],
    pose: "joined",
    sleeve: WHITE_LINEN,
    garments: [
      ALB(),
      { id: "outer", hem: { front: 0.5, side: 0.62, back: 0.42, kf: 1.5, kb: 1 }, hemR: [0.46, 0.38], flareCurve: 0.9, folds: { count: 11, depth: 0.05 }, color: [0.075, 0.13, 0.05], roughness: 0.92 },
    ],
    bands: [
      { on: "outer", w: 0.06, color: [0.42, 0.27, 0.07], path: [[0, 1.47], [0, 0.52]] },
      { on: "outer", w: 0.06, color: [0.42, 0.27, 0.07], path: [[Math.PI, 1.47], [Math.PI, 0.44]] },
      { on: 0, w: 0.08, color: [0.075, 0.13, 0.05], path: [[-0.35, 0.56], [-0.35, 0.2]] },
      { on: 0, w: 0.08, color: [0.075, 0.13, 0.05], path: [[0.35, 0.56], [0.35, 0.2]] },
    ],
    shoes: [0.025, 0.022, 0.02],
  },
  // A priest of the early 19th century (F64 to F70): lace on the alb, a stiff cream chasuble with a pillar in front and a
  // cross behind (the built figure also has the maniple).
  neoclassical: {
    hair: [0.4, 0.37, 0.33],
    pose: "joined",
    sleeve: WHITE_LINEN,
    cuffs: { color: [0.82, 0.8, 0.74], ink: [0.5, 0.48, 0.43] },
    garments: [
      ALB(),
      { id: "outer", hem: { front: 0.6, side: 1.36, back: 0.5, kf: 2.2, kb: 1.2 }, hemR: [0.29, 0.26], shoulder: [0.245, 0.16], flareCurve: 1, folds: { count: 4, depth: 0.006 }, color: [0.74, 0.67, 0.5], roughness: 0.5 },
    ],
    bands: [
      { on: 0, w: 0.34, pattern: "lace", color: [0.82, 0.8, 0.74], ink: [0.5, 0.48, 0.43], path: Array.from({ length: 33 }, (_, i) => [(i / 32) * TAU, 0.21]), repeat: [1, 0.5] },
      { on: "outer", w: 0.12, color: GOLD, metal: true, path: [[0, 1.47], [0, 0.64]] },
      { on: "outer", w: 0.12, color: GOLD, metal: true, path: [[Math.PI, 1.47], [Math.PI, 0.54]] },
      { on: "outer", w: 0.12, color: GOLD, metal: true, path: [[Math.PI - 0.5, 1.23], [Math.PI, 1.24], [Math.PI + 0.5, 1.23]] },
    ],
    shoes: [0.025, 0.022, 0.02],
  },
};

// --- the figure ----------------------------------------------------------------------------------

function material(mats, color, opts = {}) {
  // no live sun: the church around him has none
  const m = bakedSunMaterial(new THREE.MeshStandardMaterial({
    color: new THREE.Color().setRGB(...color), roughness: opts.roughness ?? 0.85, metalness: opts.metalness ?? 0,
    map: opts.map ?? null, side: opts.side ?? THREE.FrontSide,
  }));
  mats.push(m);
  return m;
}

// Hands at chest (joined), or holding a book, or the left on a crozier: wrist points [x, y, z].
function handsFor(pose) {
  if (pose === "book") return { right: [0.12, 1.06, -0.27], left: [-0.12, 1.06, -0.27] };
  if (pose === "crozier") return { right: [0.06, 1.13, -0.25], left: [-0.27, 1.06, -0.2] };
  return { right: [0.03, 1.1, -0.26], left: [-0.03, 1.1, -0.26] };
}

function buildHead(spec, mats) {
  const head = new THREE.Group();
  head.position.set(0, BODY.headY, 0);
  const skin = material(mats, SKIN, { roughness: 0.85 });
  const hairMat = material(mats, spec.hair, { roughness: 0.9 });
  const add = (geo, mat, x = 0, y = 0, z = 0) => {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(x, y, z);
    head.add(m);
    return m;
  };
  add(new THREE.SphereGeometry(0.1, 24, 18).scale(0.86, 1.12, 0.98), skin);
  // nose, brows and eyes: just enough for a face at a few metres
  add(new THREE.SphereGeometry(1, 10, 8).scale(0.012, 0.026, 0.018), skin, 0, -0.03, -0.097);
  const eye = new THREE.SphereGeometry(0.0115, 10, 8);
  const eyeMat = material(mats, [0.03, 0.022, 0.018], { roughness: 0.4 });
  add(eye, eyeMat, 0.031, -0.002, -0.088);
  add(eye, eyeMat, -0.031, -0.002, -0.088);
  add(new THREE.BoxGeometry(0.075, 0.012, 0.02), skin, 0, 0.017, -0.093);
  const ear = new THREE.SphereGeometry(1, 10, 8).scale(0.012, 0.03, 0.02);
  add(ear, skin, 0.086, 0.0, 0.005);
  add(ear, skin, -0.086, 0.0, 0.005);
  // hair: a cap over the top and back of the head; a tonsure leaves the crown bare
  const t0 = spec.tonsure ? 0.38 : 0;
  const cap = add(new THREE.SphereGeometry(0.104, 24, 12, 0, TAU, t0, Math.PI * 0.55 - t0).scale(0.9, 1.1, 1.0), hairMat, 0, 0.006, 0.006);
  cap.rotation.x = 0.55; // tilted back: the hairline well above the brows, the nape covered
  if (spec.longHair) add(new THREE.CylinderGeometry(0.085, 0.1, 0.2, 18, 1, true, Math.PI * 0.35, Math.PI * 1.3), hairMat, 0, -0.08, 0.015).rotation.y = Math.PI;
  if (spec.beard) {
    // below the mouth and along the jaw, leaving the face clear
    add(new THREE.SphereGeometry(0.068, 18, 12).scale(1.08, spec.longHair ? 1.35 : 0.85, 0.8), hairMat, 0, spec.longHair ? -0.135 : -0.11, -0.035);
  }
  if (spec.mitre) head.add(mitre(spec.mitre, mats));
  if (spec.biretta) head.add(biretta(spec.biretta, mats));
  return head;
}

// A low mitre (13th century, F27): a shell over the head whose rim rises to two peaks, over the
// forehead and over the back of the head, its sides drawn in; gold band round the foot (circulus) and
// down the middle front and back (titulus), and two lappets hanging behind.
function mitre(M, mats) {
  const g = new THREE.Group();
  const seg = 48;
  const rows = 10;
  const rx = 0.098;
  const rz = 0.108;
  const base = 0.045; // above the head centre
  const pos = [];
  const heightAt = (th) => 0.06 + (M.height - 0.06) * Math.abs(Math.cos(th)) ** 3;
  for (let j = 0; j <= rows; j++) {
    for (let i = 0; i <= seg; i++) {
      const th = (i / seg) * TAU;
      const h = heightAt(th) * (j / rows);
      const k = 1 - 0.55 * (h / M.height) * Math.abs(Math.sin(th)) - 0.1 * (h / M.height);
      pos.push(rx * Math.sin(th) * k, base + h, -rz * Math.cos(th) * (1 - 0.25 * h / M.height));
    }
  }
  const idx = [];
  for (let j = 0; j < rows; j++) for (let i = 0; i < seg; i++) {
    const a = j * (seg + 1) + i;
    idx.push(a, a + seg + 1, a + 1, a + 1, a + seg + 1, a + seg + 2);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  geo.setIndex(idx);
  geo.computeVertexNormals();
  g.add(new THREE.Mesh(geo, material(mats, M.color, { roughness: 0.6, side: THREE.DoubleSide })));
  const gold = material(mats, M.band, { roughness: 0.4, metalness: 0.8 });
  const band = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 0.035, 40, 1, true).scale(rx + 0.003, 1, rz + 0.003), material(mats, M.band, { roughness: 0.4, metalness: 0.8, side: THREE.DoubleSide }));
  band.position.y = base + 0.0175;
  g.add(band);
  for (const front of [1, -1]) {
    const tit = new THREE.Mesh(new THREE.BoxGeometry(0.03, M.height * 0.92, 0.006), gold);
    tit.position.set(0, base + M.height * 0.46, -front * (rz * (1 - 0.12) + 0.002));
    tit.rotation.x = front * 0.13;
    g.add(tit);
  }
  for (const side of [1, -1]) {
    const lap = new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.26, 0.006), gold);
    lap.position.set(side * 0.045, base - 0.13, rz * 0.92);
    lap.rotation.x = -0.12;
    g.add(lap);
  }
  return g;
}

// A soft black biretta (15th century, F36): a rounded cap with three low ridges and a small tuft.
// B.square: the later stiff square biretta (F44, F45; the form described in 1907): a square crown with three upright ridges
// (front, his right, back; none on his left) and a tuft in the middle.
function biretta(B, mats) {
  if (B.square) return squareBiretta(B, mats);
  const g = new THREE.Group();
  const black = material(mats, B.color, { roughness: 0.85 });
  const cap = new THREE.Mesh(new THREE.SphereGeometry(0.116, 24, 10, 0, TAU, 0, Math.PI * 0.5).scale(0.95, 0.75, 1.0), black);
  cap.position.set(0, 0.048, 0.006);
  const rim = new THREE.Mesh(new THREE.CylinderGeometry(0.112, 0.112, 0.025, 24, 1, true).scale(0.95, 1, 1.0), black);
  rim.position.set(0, 0.04, 0.006);
  g.add(rim);
  g.add(cap);
  for (const [x, z, ry] of [[0, -0.02, Math.PI / 2], [0.055, 0.0, 0], [-0.055, 0.0, 0]]) {
    const ridge = new THREE.Mesh(new THREE.BoxGeometry(0.008, 0.03, 0.085), black);
    ridge.position.set(x, 0.135, z);
    ridge.rotation.y = ry;
    g.add(ridge);
  }
  const tuft = new THREE.Mesh(new THREE.SphereGeometry(0.014, 10, 8), black);
  tuft.position.y = 0.152;
  g.add(tuft);
  return g;
}

function squareBiretta(B, mats) {
  const g = new THREE.Group();
  const black = material(mats, B.color, { roughness: 0.9 });
  const rim = new THREE.Mesh(new THREE.CylinderGeometry(0.108, 0.108, 0.03, 24, 1, true).scale(0.95, 1, 1.0), black);
  rim.position.set(0, 0.045, 0.006);
  g.add(rim);
  const crown = new THREE.Mesh(new THREE.BoxGeometry(0.178, 0.058, 0.19), black);
  crown.position.set(0, 0.088, 0.006);
  g.add(crown);
  for (const [x, z, ry] of [[0, -0.056, 0], [0.054, 0.006, Math.PI / 2], [0, 0.068, 0]]) {
    // each ridge a thin upright fin, highest at its middle
    const fin = new THREE.Mesh(new THREE.CylinderGeometry(0.058, 0.058, 0.006, 20, 1, false, 0, Math.PI).rotateX(Math.PI / 2).rotateZ(Math.PI / 2).scale(1, 0.5, 1), black);
    fin.position.set(x, 0.117, z);
    fin.rotation.y = ry;
    g.add(fin);
  }
  const tuft = new THREE.Mesh(new THREE.SphereGeometry(0.018, 10, 8), black);
  tuft.position.set(0, 0.13, 0.006);
  g.add(tuft);
  return g;
}

function buildFigure(spec) {
  const mats = [];
  const body = new THREE.Group();
  const garments = new Map();
  const byIndex = [];
  for (const [layer, g0] of spec.garments.entries()) {
    const g = { ...g0, layer };
    const map = g.pattern ? patternTexture(g.pattern, g.base, g.ink) : null;
    const mesh = new THREE.Mesh(garmentGeometry(g), material(mats, g.color, { roughness: g.roughness, map, side: THREE.DoubleSide }));
    body.add(mesh);
    if (g.id) garments.set(g.id, g);
    byIndex.push(g);
  }
  const outer = garments.get("outer");
  for (const b of spec.bands || []) {
    const g = typeof b.on === "number" ? byIndex[b.on] : garments.get(b.on);
    const map = b.pattern ? patternTexture(b.pattern, b.color, b.ink) : null;
    const mat = material(mats, map ? [1, 1, 1] : b.color, { roughness: b.metal ? 0.4 : 0.8, metalness: b.metal ? 0.75 : 0, map, side: THREE.DoubleSide });
    if (map) map.repeat.set(...(b.repeat ?? [1, 1]));
    body.add(new THREE.Mesh(bandGeometry(g, b.path, b.w, b.out ?? 0.0025), mat));
    if (b.cross) {
      // a small black cross on the pallium's end (F10)
      const [th, y] = b.cross;
      const p = surfacePoint(g, th, y, (b.out ?? 0.0025) + 0.002);
      const crossMat = material(mats, [0.02, 0.02, 0.02], { roughness: 0.9 });
      for (const [w, h] of [[0.012, 0.05], [0.04, 0.012]]) {
        const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.003), crossMat);
        m.position.set(...p);
        m.rotation.y = -th;
        body.add(m);
      }
    }
  }
  if (spec.amice) {
    // the amice turned down over the chasuble's neck: an embroidered collar (F24)
    const collar = { ...outer, neckY: BODY.neckY };
    const ring = [];
    for (let i = 0; i <= 32; i++) ring.push([(i / 32) * TAU, BODY.neckY - 0.055]);
    body.add(new THREE.Mesh(bandGeometry(collar, ring, 0.07, 0.006), material(mats, spec.amice, { roughness: 0.6, metalness: 0.3, side: THREE.DoubleSide })));
  }
  // neck
  const skin = material(mats, SKIN, { roughness: 0.85 });
  const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.048, 0.055, 0.12, 14), skin);
  neck.position.y = 1.53;
  body.add(neck);
  // arms: upper arm to elbow, forearm to the hands, in the sleeve of the garment under the outer one
  const hands = handsFor(spec.pose);
  const sleeve = material(mats, spec.sleeve, { roughness: 0.85 });
  for (const s of [1, -1]) {
    const sh = [s * BODY.shoulderJoint[0], BODY.shoulderJoint[1], BODY.shoulderJoint[2]];
    const el = [s * BODY.elbow[0], BODY.elbow[1], BODY.elbow[2]];
    const wr = s > 0 ? hands.right : hands.left;
    body.add(new THREE.Mesh(limbGeometry(sh, el, 0.055, 0.05), sleeve));
    body.add(new THREE.Mesh(limbGeometry(el, wr, 0.05, 0.043), sleeve));
    if (spec.cuffs) {
      // lace cuffs over the alb's sleeves at the wrist (F42, F43)
      const lace = material(mats, [1, 1, 1], { roughness: 0.85, map: patternTexture("lace", spec.cuffs.color, spec.cuffs.ink), side: THREE.DoubleSide });
      const c0 = el.map((v, k) => v + (wr[k] - v) * 0.72);
      body.add(new THREE.Mesh(limbGeometry(c0, wr, 0.053, 0.06), lace));
    }
    const elJ = new THREE.Mesh(new THREE.SphereGeometry(0.05, 12, 8), sleeve);
    elJ.position.set(...el);
    body.add(elJ);
    // hand: a flattened ellipsoid past the wrist, pointing on along the forearm (up, when joined)
    const dir = new THREE.Vector3(...wr).sub(new THREE.Vector3(...el)).normalize();
    // hand: a flat ellipsoid (thickness along x, length along y, breadth along z) past the wrist;
    // joined hands point up and a little forward, palm to palm
    const hand = new THREE.Mesh(new THREE.SphereGeometry(1, 14, 10).scale(0.016, 0.085, 0.04), skin);
    const tip = spec.pose === "joined" ? new THREE.Vector3(0, 1, -0.35).normalize() : dir.clone().add(new THREE.Vector3(0, 0.6, 0)).normalize();
    hand.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), tip);
    hand.position.set(...wr).addScaledVector(tip, 0.06);
    if (spec.pose === "joined") hand.position.x = s * 0.017;
    body.add(hand);
  }
  if (spec.pose === "book") {
    // a Gospel book in a gilt cover, held between the hands
    const book = new THREE.Mesh(new THREE.BoxGeometry(0.17, 0.23, 0.045), material(mats, [0.42, 0.26, 0.07], { roughness: 0.5, metalness: 0.5 }));
    book.position.set(0, 1.13, -0.3);
    book.rotation.x = -0.25;
    body.add(book);
  }
  if (spec.crozier) {
    // the crozier in his left hand: a staff with a crook (F28)
    const gold = material(mats, spec.crozier.color, { roughness: 0.35, metalness: 0.85 });
    const x = hands.left[0] - 0.02;
    const z = hands.left[2] - 0.035;
    body.add(new THREE.Mesh(limbGeometry([x, 0.02, z], [x, 1.72, z], 0.014, 0.012, 10), gold));
    const crook = new THREE.Mesh(new THREE.TorusGeometry(0.065, 0.011, 8, 24, Math.PI * 1.5), gold);
    crook.position.set(x - 0.065, 1.72, z);
    crook.rotation.y = 0;
    body.add(crook);
    const knop = new THREE.Mesh(new THREE.SphereGeometry(0.026, 12, 10), gold);
    knop.position.set(x, 1.6, z);
    body.add(knop);
  }
  // shoes peeping out under the hem
  const shoeMat = material(mats, spec.shoes, { roughness: 0.6 });
  for (const s of [1, -1]) {
    const shoe = new THREE.Mesh(new THREE.SphereGeometry(0.05, 12, 8, 0, TAU, 0, Math.PI / 2).scale(0.85, 0.7, 1.7), shoeMat);
    shoe.position.set(s * 0.085, 0.0, -0.2);
    body.add(shoe);
  }
  const head = buildHead(spec, mats);
  body.add(head);
  return { body, head, mats };
}

// The cleric of `periodId` at `place` (sim/clergy.js clericPlacement), or null when the period has no
// vestments entry. update(t) moves him; light(renderer, scene) captures the baked light around him
// (once, after his church has loaded).
export function createCleric(scene, periodId, churchId, place, { procedural = false } = {}) {
  const spec = VESTMENTS[periodId];
  if (!spec) return null;
  return createFigure(scene, churchId, place, { model: procedural ? null : TUNING.clergy.models[periodId], spec });
}

// A standing or kneeling lay person (TUNING.people, sim/people.js personPlacement): a built model only, lit
// and idling as the clergy are. `id` is "<church>.<person>".
export function createPerson(scene, id, place, model) {
  const person = createFigure(scene, id, place, { model, light: TUNING.people.light, idle: { ...TUNING.clergy.idle, ...TUNING.people.idle } });
  person.group.add(floorShadow(place.shadow));
  return person;
}

// The soft dark patch where a figure meets the floor: the baked floor knows nothing of him, and nothing indoors
// casts a live shadow. `size` is [width, depth] in metres, `z` how far it lies behind the figure's centre.
let shadowTexture = null;
function floorShadow({ size, z }) {
  if (!shadowTexture) {
    const n = 64;
    const data = new Uint8Array(n * n * 4);
    for (let i = 0; i < n * n; i++) {
      const r = Math.min(1, Math.hypot((i % n) + 0.5 - n / 2, Math.floor(i / n) + 0.5 - n / 2) / (n / 2));
      data[i * 4 + 3] = Math.round(255 * TUNING.people.shadow * (1 - r * r) ** 2);
    }
    shadowTexture = new THREE.DataTexture(data, n, n);
    shadowTexture.magFilter = shadowTexture.minFilter = THREE.LinearFilter;
    shadowTexture.needsUpdate = true;
  }
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(...size).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ map: shadowTexture, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }));
  mesh.material.name = "shadow_cutout"; // fx/highlight.js draws no outline round a cutout
  mesh.position.set(0, 0.006, z);
  return mesh;
}

// The figure itself: `model` (a glb) or, for a cleric, the procedural one from `spec`, which also stands in when
// the model does not arrive. Its group is named "cleric_...": the captures of the baked light leave those out.
function createFigure(scene, churchId, place, { model = null, spec = null, light = 1, idle = TUNING.clergy.idle }) {
  const C = TUNING.clergy;
  const root = new THREE.Group();
  root.name = `cleric_${churchId}`;
  root.position.set(...place.pos);
  root.rotation.y = place.yaw;
  const sway = new THREE.Group();
  root.add(sway);
  const figure = model ? { body: new THREE.Group(), head: new THREE.Group(), mats: [] } : buildFigure(spec);
  const { body, mats } = figure;
  let head = figure.head;
  sway.add(body);
  scene.add(root);
  let envTarget = null;
  if (model) {
    const relight = () => {
      for (const m of mats) {
        m.envMap = envTarget?.texture ?? null;
        m.needsUpdate = true;
      }
    };
    loadFigure(new URL(`../../${model}`, import.meta.url).href, body, mats, (headNode) => {
      cleric.ready = true;
      if (headNode) head = headNode; // the model's own head node (head, hair, headgear) takes the idle turn
      relight();
    }, () => {
      // the model did not arrive (offline and not saved): the procedural figure stands in
      if (!spec) return void (root.visible = false, cleric.failed = true);
      const f = buildFigure(spec);
      body.add(f.body);
      mats.push(...f.mats);
      head = f.head;
      cleric.built = false;
      cleric.ready = true;
      relight();
    }, light);
  }
  // his own phase, from the church id, so two clerics never move in step
  const offset = [...churchId].reduce((a, ch) => (a * 31 + ch.charCodeAt(0)) % 997, 7) / 997 * TAU;
  const cleric = {
    id: churchId,
    group: root,
    built: !!model, // a dense draped model: the aim highlight draws its outlines, not every fold
    place,
    lit: false,
    ready: !model, // drawn: its model has arrived (or the procedural figure stands)
    update(t) {
      const p = idlePose(t, offset, idle);
      const d = idle.breathDepth * p.breath;
      body.scale.set(1 + 0.5 * d, 1 + 0.2 * d, 1 + d);
      sway.rotation.z = p.lean;
      sway.position.x = p.shift;
      head.rotation.set(p.headPitch, p.headYaw, 0);
    },
    // Renders the scene around him into a small cube map (without him, the glass shafts and the
    // highlight) and lights his materials with its prefiltered irradiance.
    light(renderer, sceneRoot) {
      const hidden = sceneRoot.children.filter((o) => o.visible && (o.name.startsWith("cleric_") || o.name === "glasslight" || o.name === "highlight"));
      for (const o of hidden) o.visible = false;
      const rt = withLampGlow(sceneRoot, C.envSize, TUNING.night.electric.envSize, (size) => {
        const target = new THREE.CubeRenderTarget(size, { type: THREE.HalfFloatType });
        const cam = new THREE.CubeCamera(0.05, 500, target);
        cam.position.set(place.pos[0], place.pos[1] + C.envHeight, place.pos[2]);
        cam.update(renderer, sceneRoot);
        return target;
      });
      for (const o of hidden) o.visible = true;
      const pmrem = new THREE.PMREMGenerator(renderer);
      envTarget?.dispose();
      envTarget = pmrem.fromCubemap(rt.texture);
      pmrem.dispose();
      rt.dispose();
      for (const m of mats) {
        m.envMap = envTarget.texture;
        m.needsUpdate = true;
      }
      this.lit = true;
    },
    dispose() {
      scene.remove(root);
      envTarget?.dispose();
      root.traverse((o) => {
        if (o.isMesh) o.geometry.dispose();
      });
      for (const m of mats) {
        m.map?.dispose();
        m.dispose();
      }
    },
  };
  return cleric;
}
