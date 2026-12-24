// Procedural 3D surroundings per period: the houses, walls, towers and cloister (built in
// world/houses.js), paved squares, fountain and obelisk, sculpted multi-cluster instanced trees, distant horizon hills and
// subtle atmospheric fog. Every material uses applySkyLight() so its skylight matches the baked
// full-light churches seamlessly, and takes the live sun + shadows.
import * as THREE from "three";
import { cameraPosition, color, densityFogFactor, fog, materialColor, mix, mx_noise_float, positionWorld, vec3, vec4 } from "three/tsl";
import { applySkyLight } from "./ground.js";
import { screenColour } from "./daysky.js";
import { pavingFactor } from "./ageing.js";
import { createHouses } from "./houses.js";
import { surroundingsFor } from "../sim/surroundings.js";
import { TUNING } from "../tuning.js";

function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Merges an array of BufferGeometries into one non-indexed BufferGeometry (preserves position,
// normal, uv, and optional vertex color). Self-contained, zero extra CDN imports.
function mergeGeos(geos) {
  const list = geos.map((g) => (g.index ? g.toNonIndexed() : g));
  const hasColor = list.some((g) => g.attributes.color);
  let total = 0;
  for (const g of list) total += g.attributes.position.count;
  const pos = new Float32Array(total * 3);
  const nrm = new Float32Array(total * 3);
  const uv = new Float32Array(total * 2);
  const col = hasColor ? new Float32Array(total * 3) : null;
  let off = 0;
  for (const g of list) {
    const n = g.attributes.position.count;
    pos.set(g.attributes.position.array, off * 3);
    if (g.attributes.normal) nrm.set(g.attributes.normal.array, off * 3);
    if (g.attributes.uv) uv.set(g.attributes.uv.array, off * 2);
    if (col) {
      if (g.attributes.color) {
        col.set(g.attributes.color.array, off * 3);
      } else {
        col.fill(1, off * 3, (off + n) * 3);
      }
    }
    off += n;
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  out.setAttribute("normal", new THREE.BufferAttribute(nrm, 3));
  out.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
  if (col) out.setAttribute("color", new THREE.BufferAttribute(col, 3));
  return out;
}

// Applies a subtle organic vertex perturbation + height-based AO/sunlight vertex colour to a
// foliage cluster so canopies look sculptural and natural instead of flat geometric primitives.
function sculptCluster(geo, seed, jitter, darkBottom, brightTop) {
  const g = geo.index ? geo.toNonIndexed() : geo.clone();
  const pos = g.attributes.position;
  const rand = mulberry32(seed);
  // Quantised vertex-position noise so shared corners stay welded
  const noiseMap = new Map();
  let yMin = Infinity, yMax = -Infinity;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const key = `${Math.round(x * 100)},${Math.round(y * 100)},${Math.round(z * 100)}`;
    if (!noiseMap.has(key)) {
      noiseMap.set(key, [
        1 + (rand() - 0.5) * 2 * jitter,
        1 + (rand() - 0.5) * 2 * jitter,
        1 + (rand() - 0.5) * 2 * jitter,
      ]);
    }
    const [sx, sy, sz] = noiseMap.get(key);
    const nx = x * sx, ny = y * sy, nz = z * sz;
    pos.setXYZ(i, nx, ny, nz);
    if (ny < yMin) yMin = ny;
    if (ny > yMax) yMax = ny;
  }
  g.computeVertexNormals();
  const col = new Float32Array(pos.count * 3);
  const span = Math.max(0.01, yMax - yMin);
  for (let i = 0; i < pos.count; i++) {
    const t = Math.max(0, Math.min(1, (pos.getY(i) - yMin) / span));
    const s = darkBottom + (brightTop - darkBottom) * t;
    col[i * 3] = s;
    col[i * 3 + 1] = s * (0.97 + 0.06 * t);
    col[i * 3 + 2] = s * 0.94;
  }
  g.setAttribute("color", new THREE.BufferAttribute(col, 3));
  return g;
}

// --- Detailed organic tree geometries (merged trunk+branches and multi-cluster canopies) ---

function makeBranch(p0, p1, r0, r1, segs = 6) {
  const dir = new THREE.Vector3().subVectors(p1, p0);
  const len = dir.length();
  const g = new THREE.CylinderGeometry(r1, r0, len, segs);
  g.translate(0, len / 2, 0);
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.clone().normalize());
  g.applyQuaternion(q);
  g.translate(p0.x, p0.y, p0.z);
  return g;
}

function buildTreeSpecies(kind) {
  const rand = mulberry32(kind.charCodeAt(0) * 131 + kind.length * 17);
  const trunk = TUNING.surroundings.trunkRadius[kind] ?? 0.3; // base radius, also the collider's
  const wood = [];
  const leaves = [];

  if (kind === "cypress") {
    // Slender Italian cypress: tapered trunk + 8 overlapping flame-shaped foliage plumes
    wood.push(makeBranch(new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, 2.2, 0), trunk, 0.14, 7));
    const tiers = [
      [1.8, 0.88, 1.9], [2.7, 1.00, 2.0], [3.7, 0.96, 2.0], [4.7, 0.86, 1.95],
      [5.7, 0.72, 1.85], [6.6, 0.56, 1.7], [7.5, 0.40, 1.5], [8.3, 0.22, 1.25],
    ];
    tiers.forEach(([y, r, h], i) => {
      const c = new THREE.IcosahedronGeometry(1, 1);
      c.scale(r, h * 0.72, r);
      c.rotateY(rand() * Math.PI);
      const sc = sculptCluster(c, 100 + i * 7, 0.13, 0.70 + i * 0.03, 1.08);
      sc.translate((rand() - 0.5) * 0.08, y, (rand() - 0.5) * 0.08);
      leaves.push(sc);
    });
  } else if (kind === "pine") {
    // Mediterranean umbrella stone pine: tall curved trunk, 4 spreading boughs, broad flat layered crown
    const mid = new THREE.Vector3(0.2, 3.6, -0.1);
    const top = new THREE.Vector3(0.05, 6.4, 0.05);
    wood.push(makeBranch(new THREE.Vector3(0, 0, 0), mid, trunk, 0.25, 8));
    wood.push(makeBranch(mid, top, 0.25, 0.18, 7));
    for (let i = 0; i < 4; i++) {
      const a = (i / 4) * Math.PI * 2 + 0.3;
      const bEnd = new THREE.Vector3(Math.cos(a) * 1.9, 7.2 + (rand() - 0.5) * 0.3, Math.sin(a) * 1.9);
      wood.push(makeBranch(new THREE.Vector3(0.05, 5.8, 0.05), bEnd, 0.14, 0.07, 5));
      const pad = new THREE.IcosahedronGeometry(1, 1);
      pad.scale(1.65 + rand() * 0.3, 0.62, 1.55 + rand() * 0.3);
      const sc = sculptCluster(pad, 200 + i * 11, 0.16, 0.62, 1.08);
      sc.translate(bEnd.x, bEnd.y + 0.25, bEnd.z);
      leaves.push(sc);
    }
    // Central upper crown cushions
    for (let i = 0; i < 3; i++) {
      const a = (i / 3) * Math.PI * 2;
      const pad = new THREE.IcosahedronGeometry(1, 1);
      pad.scale(1.9, 0.72, 1.85);
      const sc = sculptCluster(pad, 250 + i * 9, 0.15, 0.72, 1.12);
      sc.translate(Math.cos(a) * 0.65, 7.75 + i * 0.14, Math.sin(a) * 0.65);
      leaves.push(sc);
    }
  } else if (kind === "olive") {
    // Gnarled Mediterranean olive: stout split trunk + 3 limbs + 8 airy silvery-green clusters
    const fork = new THREE.Vector3(0, 1.7, 0);
    wood.push(makeBranch(new THREE.Vector3(0, 0, 0), fork, trunk, 0.24, 7));
    for (let i = 0; i < 3; i++) {
      const a = (i / 3) * Math.PI * 2 + 0.4;
      const tip = new THREE.Vector3(Math.cos(a) * 1.35, 3.0 + rand() * 0.4, Math.sin(a) * 1.35);
      wood.push(makeBranch(fork, tip, 0.17, 0.08, 6));
      for (let j = 0; j < 2; j++) {
        const cl = new THREE.IcosahedronGeometry(1, 1);
        cl.scale(1.15 + rand() * 0.35, 0.85 + rand() * 0.2, 1.1 + rand() * 0.3);
        const sc = sculptCluster(cl, 300 + i * 13 + j * 5, 0.22, 0.72, 1.12);
        sc.translate(tip.x + (rand() - 0.5) * 0.7, tip.y + 0.3 + j * 0.45, tip.z + (rand() - 0.5) * 0.7);
        leaves.push(sc);
      }
    }
    const crown = new THREE.IcosahedronGeometry(1, 1);
    crown.scale(1.45, 0.95, 1.4);
    const sc = sculptCluster(crown, 340, 0.2, 0.78, 1.15);
    sc.translate(0, 3.9, 0);
    leaves.push(sc);
  } else if (kind === "birch") {
    // Silver birch of the northern plain: slender white trunk with a slight lean, light upswept limbs
    // and a narrow, airy oval crown of small clusters
    const top = new THREE.Vector3(0.25, 9.2, 0.1);
    wood.push(makeBranch(new THREE.Vector3(0, 0, 0), top, trunk, 0.06, 7));
    for (let i = 0; i < 5; i++) {
      const a = (i / 5) * Math.PI * 2 + 0.4;
      const y0 = 3.6 + i * 0.9;
      const tip = new THREE.Vector3(Math.cos(a) * 1.4, y0 + 1.8, Math.sin(a) * 1.4);
      wood.push(makeBranch(new THREE.Vector3(0.1 * (y0 / 9), y0, 0.04), tip, 0.08, 0.03, 5));
    }
    const clusters = [
      [3.4, 1.3, 1.5], [4.6, 1.6, 1.6], [5.9, 1.7, 1.6], [7.2, 1.5, 1.5], [8.4, 1.1, 1.3], [9.4, 0.7, 1.0],
    ];
    clusters.forEach(([y, r, h], i) => {
      for (let j = 0; j < (i < 4 ? 3 : 1); j++) {
        const a = (j / 3) * Math.PI * 2 + i * 0.9;
        const off = i < 4 ? r * 0.5 : 0;
        const c = new THREE.IcosahedronGeometry(1, 1);
        c.scale(r * 0.75, h * 0.8, r * 0.75);
        const sc = sculptCluster(c, 700 + i * 11 + j * 3, 0.24, 0.7 + i * 0.04, 1.16);
        sc.translate(Math.cos(a) * off + 0.03 * y, y, Math.sin(a) * off);
        leaves.push(sc);
      }
    });
  } else if (kind === "spruce") {
    // Norway spruce: straight trunk under a tall, dense cone of drooping tiers
    wood.push(makeBranch(new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, 11.5, 0), trunk, 0.05, 7));
    const tiers = 9;
    for (let i = 0; i < tiers; i++) {
      const t = i / (tiers - 1);
      const r = 2.5 * (1 - t) + 0.35;
      const y = 1.6 + t * 9.6;
      const c = new THREE.ConeGeometry(r, 2.3 - t * 0.9, 14, 2);
      c.rotateY(rand() * Math.PI);
      const sc = sculptCluster(c, 760 + i * 7, 0.1, 0.62 + t * 0.12, 1.02);
      sc.translate(0, y, 0);
      leaves.push(sc);
    }
  } else if (kind === "lime") {
    // Lime (linden), native across temperate Europe: tall straight trunk, three upswept limbs and a
    // broad ovoid crown. (It replaces a columnar Lombardy poplar, a form that spread only in the
    // 18th century.)
    wood.push(makeBranch(new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, 4.4, 0), trunk, 0.2, 7));
    for (let i = 0; i < 3; i++) {
      const a = (i / 3) * Math.PI * 2 + 0.6;
      const tip = new THREE.Vector3(Math.cos(a) * 1.3, 7.2 + rand() * 0.5, Math.sin(a) * 1.3);
      wood.push(makeBranch(new THREE.Vector3(0, 3.9, 0), tip, 0.16, 0.07, 6));
    }
    const tiers = [
      [4.9, 2.15, 1.5, 4], [6.6, 2.45, 1.7, 4], [8.3, 2.0, 1.6, 3], [9.7, 1.25, 1.3, 1],
    ];
    tiers.forEach(([y, r, h, n], i) => {
      for (let j = 0; j < n; j++) {
        const a = (j / n) * Math.PI * 2 + i * 0.7;
        const off = n > 1 ? r * 0.45 : 0;
        const c = new THREE.IcosahedronGeometry(1, 1);
        c.scale(r * (n > 1 ? 0.75 : 1), h, r * (n > 1 ? 0.75 : 1));
        const sc = sculptCluster(c, 400 + i * 9 + j * 5, 0.2, 0.66 + i * 0.05, 1.13);
        sc.translate(Math.cos(a) * off + (rand() - 0.5) * 0.3, y, Math.sin(a) * off + (rand() - 0.5) * 0.3);
        leaves.push(sc);
      }
    });
  } else {
    // Broadleaf European oak: flared trunk, 4 sturdy limbs, 10 rich overlapping foliage clusters
    const fork = new THREE.Vector3(0, 3.1, 0);
    wood.push(makeBranch(new THREE.Vector3(0, 0, 0), fork, trunk, 0.28, 8));
    for (let i = 0; i < 4; i++) {
      const a = (i / 4) * Math.PI * 2 + 0.35;
      const tip = new THREE.Vector3(Math.cos(a) * 2.1, 4.7 + rand() * 0.6, Math.sin(a) * 2.1);
      wood.push(makeBranch(new THREE.Vector3(0, 2.7, 0), tip, 0.20, 0.09, 6));
      for (let j = 0; j < 2; j++) {
        const cl = new THREE.IcosahedronGeometry(1, 1);
        cl.scale(1.65 + rand() * 0.45, 1.25 + rand() * 0.35, 1.6 + rand() * 0.45);
        const sc = sculptCluster(cl, 500 + i * 17 + j * 7, 0.22, 0.62, 1.12);
        sc.translate(tip.x + (rand() - 0.5) * 0.9, tip.y + 0.3 + j * 0.8, tip.z + (rand() - 0.5) * 0.9);
        leaves.push(sc);
      }
    }
    for (let k = 0; k < 2; k++) {
      const top = new THREE.IcosahedronGeometry(1, 1);
      top.scale(2.1 - k * 0.4, 1.45, 2.0 - k * 0.35);
      const sc = sculptCluster(top, 580 + k * 13, 0.2, 0.74 + k * 0.08, 1.15);
      sc.translate((rand() - 0.5) * 0.5, 5.9 + k * 1.15, (rand() - 0.5) * 0.5);
      leaves.push(sc);
    }
  }
  return { woodGeo: mergeGeos(wood), leafGeo: mergeGeos(leaves) };
}

// --- Seamless procedural canvas textures ---

function makeCanvasTexture(size, draw, repeat = [1, 1]) {
  const c = document.createElement("canvas");
  c.width = c.height = size;
  draw(c.getContext("2d"), size);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeat[0], repeat[1]);
  tex.anisotropy = 4;
  return tex;
}

export function makeGroundTexture() {
  return makeCanvasTexture(256, (g, s) => {
    g.fillStyle = "#f2f2ee";
    g.fillRect(0, 0, s, s);
    const rand = mulberry32(77);
    for (let i = 0; i < 1600; i++) {
      const x = rand() * s, y = rand() * s, r = 1 + rand() * 5;
      const v = Math.round(216 + rand() * 36);
      g.fillStyle = `rgba(${v},${v + 2},${v - 6},0.22)`;
      g.beginPath();
      g.arc(x, y, r, 0, Math.PI * 2);
      g.fill();
    }
  }, [220, 220]);
}

export function makeRoadTexture() {
  return makeCanvasTexture(256, (g, s) => {
    g.fillStyle = "#ece6da";
    g.fillRect(0, 0, s, s);
    const rand = mulberry32(88);
    for (let i = 0; i < 950; i++) {
      const x = rand() * s, y = rand() * s;
      const w = 4 + rand() * 10, h = 3 + rand() * 7;
      const v = Math.round(202 + rand() * 44);
      g.fillStyle = `rgba(${v},${v - 5},${v - 14},0.28)`;
      g.fillRect(x, y, w, h);
    }
  }, [2, 36]);
}

// The paving of a square: [metres per tile, texture]. How each city's squares were paved is partly a
// guess: brown stone flags in Florence, small setts in Rome (H#F57); brick along a square's sides
// follows Palladio's advice for streets (H#F52).
const PAVINGS = {
  concrete: [4, () => makeCanvasTexture(1024, (g, s) => { // square concrete flags of half a metre, in rows
    const rand = mulberry32(1117), n = 8, c = s / n;
    g.fillStyle = "#6d6b66";
    g.fillRect(0, 0, s, s);
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
      const v = Math.round(158 + rand() * 24);
      g.fillStyle = `rgb(${v},${v - 2},${v - 8})`;
      g.fillRect(i * c + 1.5, j * c + 1.5, c - 3, c - 3);
    }
    for (let i = 0; i < 900; i++) {
      g.fillStyle = rand() < 0.5 ? `rgba(60,58,52,${0.02 + rand() * 0.05})` : `rgba(255,252,240,${0.02 + rand() * 0.05})`;
      g.fillRect(rand() * s, rand() * s, 3 + rand() * 24, 3 + rand() * 18);
    }
  })],
  florence: [6, () => makeCanvasTexture(1024, (g, s) => {
    const rand = mulberry32(519);
    g.fillStyle = "#6b5f4c"; // the joints
    g.fillRect(0, 0, s, s);
    const rows = 9;
    let y = 0;
    for (let r = 0; r < rows; r++) {
      const h = r === rows - 1 ? s - y : Math.round((s / rows) * (0.8 + rand() * 0.4));
      const n = 5 + (r % 2), shift = rand() * s, cuts = Array.from({ length: n }, (_, i) => ((i + (rand() - 0.5) * 0.5) / n) * s);
      cuts.forEach((c, i) => {
        const w = (i + 1 < n ? cuts[i + 1] : cuts[0] + s) - c, v = 138 + rand() * 42, warm = 9 + rand() * 8;
        for (const dx of [0, -s, -2 * s]) {
          const x = c + shift + dx;
          g.fillStyle = `rgb(${Math.round(v)},${Math.round(v - warm)},${Math.round(v - warm * 2.3)})`;
          g.fillRect(x + 2, y + 2, w - 4, h - 4);
          g.fillStyle = "rgba(255,244,220,0.12)";
          g.fillRect(x + 2, y + 2, w - 4, 3);
        }
      });
      y += h;
    }
    for (let i = 0; i < 500; i++) {
      g.fillStyle = rand() < 0.5 ? `rgba(70,56,36,${0.03 + rand() * 0.06})` : `rgba(255,240,210,${0.03 + rand() * 0.05})`;
      g.fillRect(rand() * s, rand() * s, 6 + rand() * 40, 4 + rand() * 20);
    }
  })],
  rome: [2.4, () => makeCanvasTexture(1024, (g, s) => {
    const rand = mulberry32(733), n = 20, c = s / n;
    g.fillStyle = "#57514a";
    g.fillRect(0, 0, s, s);
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
      const v = 118 + rand() * 46, warm = 3 + rand() * 8, j0 = () => (rand() - 0.5) * c * 0.12;
      const x = i * c + c * 0.07, y = j * c + c * 0.07, w = c * 0.86;
      g.fillStyle = `rgb(${Math.round(v)},${Math.round(v - warm)},${Math.round(v - warm * 1.9)})`;
      g.beginPath();
      g.moveTo(x + c * 0.08 + j0(), y + j0()); g.lineTo(x + w + j0() * 0.5, y + c * 0.05); g.lineTo(x + w, y + w + j0() * 0.5); g.lineTo(x + j0() * 0.5, y + w);
      g.closePath();
      g.fill();
      g.fillStyle = "rgba(255,248,232,0.10)";
      g.fillRect(x + c * 0.12, y + c * 0.08, w * 0.6, w * 0.4);
    }
  })],
  brick: [1.8, () => makeCanvasTexture(512, (g, s) => { // bricks on edge, in herringbone
    const rand = mulberry32(211), u = s / 12;
    g.fillStyle = "#8f7a62";
    g.fillRect(0, 0, s, s);
    const brick = (x, y, w, h, seed) => {
      const q = mulberry32(seed), t = q();
      g.fillStyle = `rgb(${Math.round(138 + t * 40)},${Math.round(84 + t * 30)},${Math.round(62 + t * 22)})`;
      for (const dx of [0, s, -s]) for (const dy of [0, s, -s]) g.fillRect(x + dx + 1.2, y + dy + 1.2, w - 2.4, h - 2.4);
    };
    for (let k = 0; k < 12; k++) for (let m = 0; m < 3; m++) {
      const a = (k + m * 4) % 12, seed = k * 31 + m * 7 + 3;
      brick(a * u, k * u, 2 * u, u, seed);
      brick(((a + 2) % 12) * u, k * u, u, 2 * u, seed + 900);
    }
    for (let i = 0; i < 160; i++) { g.fillStyle = `rgba(60,46,32,${0.04 + rand() * 0.08})`; g.fillRect(rand() * s, rand() * s, 6 + rand() * 30, 4 + rand() * 14); }
  })],
};

// The walk across a paved square to the church door (u along it, v across): rows of large slabs in
// broken joints between two grey border bands, WALK_TILE metres along and WALK_WIDTH across.
const WALK_TILE = 4.8, WALK_WIDTH = 6;
function makeWalkTexture() {
  return makeCanvasTexture(512, (g, s) => {
    const rand = mulberry32(907);
    g.fillStyle = "#77715f"; // the joints
    g.fillRect(0, 0, s, s);
    const slab = (x, y, w, h, v, warm) => {
      for (const dx of [0, -s]) { // a slab over the end goes on at the start
        g.fillStyle = `rgb(${v},${Math.round(v - warm)},${Math.round(v - warm * 2.6)})`;
        g.fillRect(x + dx + 1.5, y + 1.5, w - 3, h - 3);
        g.fillStyle = "rgba(255,252,240,0.16)";
        g.fillRect(x + dx + 1.5, y + 1.5, w - 3, 2);
      }
    };
    const band = s * 0.075, rows = 6, h = (s - 2 * band) / rows;
    for (const y of [0, s - band]) for (let i = 0; i < 4; i++) slab((i * s) / 4 + s / 8, y, s / 4, band, Math.round(128 + rand() * 18), 3);
    for (let r = 0; r < rows; r++) {
      const cuts = [0, 0.3 + rand() * 0.08, 0.64 + rand() * 0.08, 1], shift = (r % 2 ? 0.17 : 0) + rand() * 0.05;
      for (let i = 0; i < 3; i++) slab((cuts[i] + shift) * s, band + r * h, (cuts[i + 1] - cuts[i]) * s, h, Math.round(186 + rand() * 34), 5 + rand() * 5);
    }
  });
}

function skyMat(opts) {
  return applySkyLight(new THREE.MeshStandardMaterial({ roughness: 0.94, metalness: 0, ...opts }));
}

// skyMat with wear over its colour: factor: a node from world/ageing.js (wallFactor, roofFactor).
function agedMat(opts, factor) {
  const m = applySkyLight(new THREE.MeshStandardNodeMaterial({ roughness: 0.94, metalness: 0, ...opts }));
  m.colorNode = materialColor.mul(vec4(factor, 1));
  return m;
}

function addInstanced(group, geo, mat, matrices, colors = null, castShadow = true, receiveShadow = true) {
  if (!matrices.length) return;
  const mesh = new THREE.InstancedMesh(geo, mat, matrices.length);
  matrices.forEach((m, i) => mesh.setMatrixAt(i, m));
  mesh.instanceMatrix.needsUpdate = true;
  if (colors) {
    colors.forEach((c, i) => mesh.setColorAt(i, c));
    mesh.instanceColor.needsUpdate = true;
  }
  mesh.castShadow = castShadow;
  mesh.receiveShadow = receiveShadow;
  group.add(mesh);
  return mesh;
}

// --- Procedural sculpted horizon foothills & mountain rings ---

function hash2(ix, iz, seed) {
  let n = Math.imul(ix, 374761393) + Math.imul(iz, 668265263) + Math.imul(seed, 1442695041);
  n = (n ^ (n >>> 13)) >>> 0;
  n = Math.imul(n, 1274126177) >>> 0;
  return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
}

function noise2D(x, z, seed) {
  const ix = Math.floor(x);
  const iz = Math.floor(z);
  const fx = x - ix;
  const fz = z - iz;
  const ux = fx * fx * fx * (fx * (fx * 6 - 15) + 10);
  const uz = fz * fz * fz * (fz * (fz * 6 - 15) + 10);
  const a = hash2(ix, iz, seed);
  const b = hash2(ix + 1, iz, seed);
  const c = hash2(ix, iz + 1, seed);
  const d = hash2(ix + 1, iz + 1, seed);
  return a + (b - a) * ux + (c - a) * uz + (a - b - c + d) * ux * uz;
}

function fbm2D(x, z, seed, octaves = 5) {
  let sum = 0;
  let amp = 0.5;
  let norm = 0;
  let freq = 1;
  for (let i = 0; i < octaves; i++) {
    sum += amp * noise2D(x * freq, z * freq, seed + i * 31);
    norm += amp;
    amp *= 0.5;
    freq *= 2.04;
  }
  return sum / norm;
}

// Musgrave-style ridged multifractal noise: sharp mountain crests, spurs and eroded valleys.
function ridged2D(x, z, seed, octaves = 5) {
  let sum = 0;
  let amp = 0.55;
  let weight = 1.0;
  let norm = 0;
  let freq = 1;
  for (let i = 0; i < octaves; i++) {
    let n = 1.0 - Math.abs(noise2D(x * freq, z * freq, seed + i * 47) * 2.0 - 1.0);
    n = n * n * weight;
    weight = Math.max(0.25, Math.min(1.0, n * 1.8));
    sum += n * amp;
    norm += amp;
    amp *= 0.48;
    freq *= 2.12;
  }
  return sum / norm;
}

function smoothstep(e0, e1, x) {
  const t = Math.max(0, Math.min(1, (x - e0) / (e1 - e0)));
  return t * t * (3 - 2 * t);
}

function makeTerrainTexture() {
  return makeCanvasTexture(256, (g, s) => {
    g.fillStyle = "#e8e8e4";
    g.fillRect(0, 0, s, s);
    const rand = mulberry32(313);
    // Dappled distant forest / scrub / rock mottling (subtle, near-white so vertex colors drive hue)
    for (let i = 0; i < 1400; i++) {
      const x = rand() * s;
      const y = rand() * s;
      const r = 1.5 + rand() * 7;
      const v = Math.round(188 + rand() * 64);
      g.fillStyle = `rgba(${v},${v + 2},${v - 4},0.20)`;
      g.beginPath();
      g.arc(x, y, r, 0, Math.PI * 2);
      g.fill();
    }
    // Fine horizontal strata / scree streaks
    for (let i = 0; i < 140; i++) {
      const x = rand() * s;
      const y = rand() * s;
      const w = 10 + rand() * 34;
      const v = Math.round(195 + rand() * 55);
      g.fillStyle = `rgba(${v},${v},${v - 4},0.16)`;
      g.fillRect(x, y, w, 1.5 + rand() * 2);
    }
  }, [32, 6]);
}

function buildMountainRing({ seed, rIn, rOut, maxH, ridge, freq, angSegs, radSegs, lowCol, midCol, rockCol, isFar }) {
  const stride = angSegs + 1;
  const vCount = stride * (radSegs + 1);
  const pos = new Float32Array(vCount * 3);
  const uv = new Float32Array(vCount * 2);
  const col = new Float32Array(vCount * 3);

  // Large-scale angular massif envelope (varying mountain massifs & valleys around 360 deg)
  const p1 = hash2(1, 2, seed) * Math.PI * 2;
  const p2 = hash2(3, 4, seed) * Math.PI * 2;
  const p3 = hash2(5, 6, seed) * Math.PI * 2;
  function massifAt(angle) {
    const m = 0.62
      + 0.24 * Math.sin(angle * 3 + p1)
      + 0.16 * Math.sin(angle * 5 + p2)
      + 0.12 * Math.sin(angle * 8 + p3);
    return Math.max(0.22, Math.min(1.18, m));
  }

  function heightAt(x, z, u, angle) {
    // Domain-warped world coordinates so ridges curve organically instead of grid-aligning
    const wx = x + (fbm2D(x * 0.0014, z * 0.0014, seed + 101, 3) - 0.5) * 170;
    const wz = z + (fbm2D(x * 0.0014, z * 0.0014, seed + 202, 3) - 0.5) * 170;

    const base = fbm2D(wx * freq, wz * freq, seed + 303, 5);
    const crag = ridged2D(wx * freq * 1.15, wz * freq * 1.15, seed + 404, 5);
    const detail = ridged2D(x * freq * 3.1, z * freq * 3.1, seed + 505, 3);

    // Blend smooth rolling fBm with sharp ridged multifractal crests
    const shape = (1 - ridge) * Math.pow(base, 1.15) + ridge * Math.pow(crag, 1.25);
    const terrain = Math.max(0.06, shape * 0.88 + detail * 0.14);

    // Smooth radial rise from below the ground plane to the crest, then slope down behind
    const env = smoothstep(0.0, 0.44, u) * smoothstep(1.0, 0.54, u);
    const massif = massifAt(angle);
    return -2.2 + (maxH + 2.2) * env * massif * terrain;
  }

  // First pass: positions & UVs
  for (let ir = 0; ir <= radSegs; ir++) {
    const u = ir / radSegs;
    for (let ia = 0; ia <= angSegs; ia++) {
      const a = (ia / angSegs) * Math.PI * 2;
      const ca = Math.cos(a);
      const sa = Math.sin(a);
      // Perturb inner/outer edges so foothills jut out in natural spurs instead of a ruler circle
      const edgeWarp = (fbm2D(ca * 2.4, sa * 2.4, seed + 17, 3) - 0.5) * 75;
      const r = (rIn + edgeWarp) + u * (rOut - rIn);
      const x = ca * r;
      const z = sa * r;
      const y = heightAt(x, z, u, a);
      const idx = ir * stride + ia;
      pos[idx * 3] = x;
      pos[idx * 3 + 1] = y;
      pos[idx * 3 + 2] = z;
      uv[idx * 2] = ia / angSegs;
      uv[idx * 2 + 1] = u;
    }
  }

  // Build indices (wound so normals face upward / +y)
  const indices = [];
  for (let ir = 0; ir < radSegs; ir++) {
    for (let ia = 0; ia < angSegs; ia++) {
      const a0 = ir * stride + ia;
      const a1 = ir * stride + ia + 1;
      const b0 = (ir + 1) * stride + ia;
      const b1 = (ir + 1) * stride + ia + 1;
      indices.push(a0, a1, b1, a0, b1, b0);
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  geo.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();

  // Weld seam normals (ia = 0 and ia = angSegs) so there is zero lighting crease
  const nrm = geo.attributes.normal;
  for (let ir = 0; ir <= radSegs; ir++) {
    const i0 = ir * stride;
    const i1 = ir * stride + angSegs;
    const nx = nrm.getX(i0) + nrm.getX(i1);
    const ny = nrm.getY(i0) + nrm.getY(i1);
    const nz = nrm.getZ(i0) + nrm.getZ(i1);
    const len = Math.hypot(nx, ny, nz) || 1;
    nrm.setXYZ(i0, nx / len, ny / len, nz / len);
    nrm.setXYZ(i1, nx / len, ny / len, nz / len);
  }
  nrm.needsUpdate = true;

  // Second pass: natural elevation + slope + patch vertex coloring
  for (let i = 0; i < vCount; i++) {
    const x = pos[i * 3];
    const y = pos[i * 3 + 1];
    const z = pos[i * 3 + 2];
    const ny = Math.max(0, Math.min(1, nrm.getY(i)));
    const hNorm = Math.max(0, Math.min(1, y / Math.max(1, maxH * 0.72)));
    const patch = fbm2D(x * 0.007, z * 0.007, seed + 607, 3);

    // Lower wooded/forested base blending into meadow/grass on mid slopes
    const meadowMix = isFar ? 0 : smoothstep(0.18, 0.72, hNorm + (patch - 0.5) * 0.45);
    let r = lowCol[0] + (midCol[0] - lowCol[0]) * meadowMix;
    let g = lowCol[1] + (midCol[1] - lowCol[1]) * meadowMix;
    let b = lowCol[2] + (midCol[2] - lowCol[2]) * meadowMix;

    // Steep slopes & high ridges expose weathered limestone/granite rock
    const slopeRock = smoothstep(0.08, 0.34, 1.0 - ny);
    const peakRock = smoothstep(isFar ? 0.32 : 0.58, isFar ? 0.85 : 0.96, hNorm + (patch - 0.5) * 0.25);
    const rockMix = Math.max(0, Math.min(1, Math.max(slopeRock * 0.85, peakRock * (isFar ? 0.92 : 0.68))));
    r = r + (rockCol[0] - r) * rockMix;
    g = g + (rockCol[1] - g) * rockMix;
    b = b + (rockCol[2] - b) * rockMix;

    // Subtle valley AO (darker bases/valleys, brighter crests)
    const ao = 0.78 + 0.28 * Math.pow(hNorm, 0.65);
    col[i * 3] = r * ao;
    col[i * 3 + 1] = g * ao;
    col[i * 3 + 2] = b * ao;
  }
  geo.setAttribute("color", new THREE.BufferAttribute(col, 3));
  return geo;
}

const COL_R = 0.19; // a portico column's radius in its own geometry

// night: the night's light (sim/light.js nightState) when the visit is by night: the fog takes the
// night look's colour and a few abbey buildings have lit windows.
// Still canal water: dark from above, taking the sky's tone toward the horizon, with a faint ripple.
function canalWater({ x0, x1, z0, z1 }) {
  const geo = new THREE.PlaneGeometry(x1 - x0, z1 - z0);
  geo.rotateX(-Math.PI / 2);
  const mat = applySkyLight(new THREE.MeshStandardNodeMaterial({ roughness: 0.22, metalness: 0 }));
  const w = positionWorld.xz, ripple = mx_noise_float(vec3(w.x.mul(1.3), w.y.mul(0.55), 0)).mul(0.5).add(mx_noise_float(vec3(w.x.mul(4.1), w.y.mul(1.9), 3)).mul(0.25));
  const facing = cameraPosition.sub(positionWorld).normalize().y.abs();
  const sky = facing.add(ripple.mul(0.09)).clamp(0, 1).oneMinus().pow(3.2);
  mat.colorNode = mix(color(0.022, 0.034, 0.026), color(0.36, 0.42, 0.46), sky);
  const mesh = new THREE.Mesh(geo, mat);
  mesh.position.set((x0 + x1) / 2, -1.15, (z0 + z1) / 2);
  mesh.receiveShadow = true;
  mesh.name = "canal_water";
  return mesh;
}

export function createSurroundings(scene, periodId, layout, { night = null } = {}) {
  const NL = night ? TUNING.night.looks[night.look] : null;
  // by night, three in eight buildings have someone awake: their windows glow
  const isLit = (i) => (i * 3) % 8 < 3;
  const spec = surroundingsFor(periodId, layout);
  if (!spec) return { colliders: [] };

  const group = new THREE.Group();
  group.name = `surroundings_${periodId}`;
  scene.add(group);

  if (spec.fogColor && spec.fogDensity) {
    const fogScreen = NL ? NL.fog : spec.fogColor;
    scene.fog = new THREE.FogExp2(new THREE.Color().setRGB(...fogScreen), spec.fogDensity);
    scene.fogNode = fog(screenColour(fogScreen), densityFogFactor(spec.fogDensity));
  }

  const dummy = new THREE.Object3D();
  // Unit column: radius COL_R at the base (scaled per column to its radius), height 1.
  const colGeo = new THREE.CylinderGeometry(COL_R * 0.84, COL_R, 1, 8);

  const stoneTrimMat = skyMat({ color: new THREE.Color().setRGB(0.42, 0.38, 0.31) });
  // --- 1. Houses, precinct walls, towers, gates, cloister and yard pieces (world/houses.js) ---
  createHouses(group, spec, { glow: NL ? night.fire.color.map((v) => v * NL.windows) : null, isLit });
  // columns of the late Roman porticoes (positions from sim/surroundings.js, which also gives each one a
  // collider)
  const porticoColMats = [];
  for (const b of spec.buildings) {
    for (const c of b.columns ?? []) {
      dummy.position.set(c.x, c.h / 2, c.z);
      dummy.scale.set(c.r / COL_R, c.h, c.r / COL_R);
      dummy.updateMatrix();
      porticoColMats.push(dummy.matrix.clone());
    }
  }
  addInstanced(group, colGeo, stoneTrimMat, porticoColMats);

  // --- 2. Paved squares, fountain and obelisk ---
  if (spec.piazza) {
    const { x0, x1, z0, z1 } = spec.piazza;
    const pw = x1 - x0;
    const pd = z1 - z0;
    const paving = (map, polygonOffsetUnits) => agedMat({
      color: new THREE.Color().setRGB(0.80, 0.77, 0.71), map, roughness: 0.92,
      polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits,
    }, pavingFactor());
    // the open middle, and for Florence a band of brick along the houses on both sides
    const BRICK = spec.piazza.paving === "florence" ? 5 : 0;
    const area = (kind, a0, a1, name) => {
      const [metres, make] = PAVINGS[kind], geo = new THREE.PlaneGeometry(pw, a1 - a0);
      geo.rotateX(-Math.PI / 2);
      const map = make();
      map.repeat.set(pw / metres, (a1 - a0) / metres);
      map.anisotropy = 12;
      const mesh = new THREE.Mesh(geo, paving(map, 2));
      mesh.position.set((x0 + x1) / 2, 0.008, (a0 + a1) / 2);
      mesh.receiveShadow = true;
      mesh.name = name;
      group.add(mesh);
    };
    area(spec.piazza.paving, z0 + BRICK, z1 - BRICK, "piazza_paving");
    if (BRICK) { area("brick", z0, z0 + BRICK, "piazza_brick_n"); area("brick", z1 - BRICK, z1, "piazza_brick_s"); }

    // the walk on the axis, 12 mm above the paving
    const walkGeo = new THREE.PlaneGeometry(pw, WALK_WIDTH);
    walkGeo.rotateX(-Math.PI / 2);
    const walkTex = makeWalkTexture();
    walkTex.repeat.set(Math.round(pw / WALK_TILE), 1);
    const walk = new THREE.Mesh(walkGeo, paving(walkTex, 1));
    walk.position.set((x0 + x1) / 2, 0.02, 0);
    walk.receiveShadow = true;
    walk.name = "piazza_walk";
    group.add(walk);

    // Subtle stone curb border framing the north, south & west edges of the piazza
    const curbMat = skyMat({ color: new THREE.Color().setRGB(0.48, 0.46, 0.42) });
    const curbGeoN = new THREE.BoxGeometry(pw + 0.6, 0.14, 0.45);
    for (const cz of [z0, z1]) {
      const m = new THREE.Mesh(curbGeoN, curbMat);
      m.position.set((x0 + x1) / 2, 0.07, cz);
      m.receiveShadow = true;
      group.add(m);
    }
    // West piazza curb split around the 6 m approach road
    const sideLen = (pd - 7.2) / 2;
    const curbGeoW = new THREE.BoxGeometry(0.45, 0.14, sideLen);
    for (const sign of [-1, 1]) {
      const m = new THREE.Mesh(curbGeoW, curbMat);
      m.position.set(x0, 0.07, sign * (3.6 + sideLen / 2));
      m.receiveShadow = true;
      group.add(m);
    }
  }

  // more paved ground (quays) and the water of canals (the Protestant town)
  for (const r of spec.paved ?? []) {
    const [metres, make] = PAVINGS[r.paving], geo = new THREE.PlaneGeometry(r.x1 - r.x0, r.z1 - r.z0), map = make();
    geo.rotateX(-Math.PI / 2);
    map.repeat.set((r.x1 - r.x0) / metres, (r.z1 - r.z0) / metres);
    map.anisotropy = 12;
    const mesh = new THREE.Mesh(geo, agedMat({ color: new THREE.Color().setRGB(0.80, 0.77, 0.71), map, roughness: 0.92, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 2 }, pavingFactor()));
    mesh.position.set((r.x0 + r.x1) / 2, 0.008, (r.z0 + r.z1) / 2);
    mesh.receiveShadow = true;
    mesh.name = "quay_paving";
    group.add(mesh);
  }
  for (const c of (spec.pieces ?? []).filter((q) => q.kind === "canal")) group.add(canalWater(c));

  if (spec.props && spec.props.length) {
    const marbleMat = skyMat({ color: new THREE.Color().setRGB(0.66, 0.64, 0.59), roughness: 0.72 });
    const waterMat = applySkyLight(new THREE.MeshStandardMaterial({
      color: new THREE.Color().setRGB(0.14, 0.28, 0.34),
      roughness: 0.18,
      metalness: 0.12,
    }));
    for (const p of spec.props) {
      if (p.kind === "obelisk") {
        // Granite obelisk on a stepped travertine pedestal, a bronze cross on top
        const og = new THREE.Group();
        og.position.set(p.x, 0, p.z);
        const graniteMat = skyMat({ color: new THREE.Color().setRGB(0.47, 0.36, 0.31), roughness: 0.6 });
        const bronzeMat = skyMat({ color: new THREE.Color().setRGB(0.30, 0.24, 0.12), roughness: 0.5, metalness: 0.4 });
        const w = p.r * 2;
        const parts = [
          [new THREE.BoxGeometry(w, 0.3, w), stoneTrimMat, 0.15],
          [new THREE.BoxGeometry(w - 0.5, 0.3, w - 0.5), stoneTrimMat, 0.45],
          [new THREE.BoxGeometry(w - 1.1, 2.6, w - 1.1), marbleMat, 1.9],
          [new THREE.BoxGeometry(w - 0.8, 0.35, w - 0.8), marbleMat, 3.375],
        ];
        for (const [geo, mat, y] of parts) {
          const m = new THREE.Mesh(geo, mat);
          m.position.y = y;
          m.castShadow = m.receiveShadow = true;
          og.add(m);
        }
        const shaftH = p.h - 3.55 - 2.6;
        const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.92, shaftH, 4, 1), graniteMat);
        shaft.rotation.y = Math.PI / 4;
        shaft.position.y = 3.55 + shaftH / 2;
        shaft.castShadow = shaft.receiveShadow = true;
        og.add(shaft);
        const tip = new THREE.Mesh(new THREE.ConeGeometry(0.62, 1.0, 4), graniteMat);
        tip.rotation.y = Math.PI / 4;
        tip.position.y = 3.55 + shaftH + 0.5;
        tip.castShadow = true;
        og.add(tip);
        const post = new THREE.Mesh(new THREE.BoxGeometry(0.09, 1.5, 0.09), bronzeMat);
        post.position.y = p.h - 0.85;
        og.add(post);
        const bar = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.09, 0.6), bronzeMat);
        bar.position.y = p.h - 0.55;
        og.add(bar);
        group.add(og);
        continue;
      }
      if (p.kind !== "fountain") continue;
      const fg = new THREE.Group();
      fg.position.set(p.x, 0, p.z);
      const r = p.r || 2.0;

      // Stepped octagonal base plinth
      const step1 = new THREE.Mesh(new THREE.CylinderGeometry(r + 0.45, r + 0.50, 0.18, 8), stoneTrimMat);
      step1.position.y = 0.09;
      step1.castShadow = step1.receiveShadow = true;
      fg.add(step1);

      const step2 = new THREE.Mesh(new THREE.CylinderGeometry(r + 0.12, r + 0.16, 0.18, 8), stoneTrimMat);
      step2.position.y = 0.27;
      step2.castShadow = step2.receiveShadow = true;
      fg.add(step2);

      // Octagonal basin wall (8 stone segments framing the water basin)
      const rimH = 0.72;
      const rimBase = 0.36;
      const rimR = r - 0.18;
      const sideW = 2 * rimR * Math.tan(Math.PI / 8) + 0.16;
      const wallSegGeo = new THREE.BoxGeometry(sideW, rimH, 0.26);
      const capSegGeo = new THREE.BoxGeometry(sideW + 0.12, 0.12, 0.36);
      for (let i = 0; i < 8; i++) {
        const a = (i / 8) * Math.PI * 2 + Math.PI / 8;
        const wx = Math.cos(a) * rimR;
        const wz = Math.sin(a) * rimR;
        const seg = new THREE.Mesh(wallSegGeo, marbleMat);
        seg.position.set(wx, rimBase + rimH / 2, wz);
        seg.rotation.y = -a + Math.PI / 2;
        seg.castShadow = seg.receiveShadow = true;
        fg.add(seg);

        const cap = new THREE.Mesh(capSegGeo, marbleMat);
        cap.position.set(wx, rimBase + rimH + 0.06, wz);
        cap.rotation.y = -a + Math.PI / 2;
        cap.castShadow = cap.receiveShadow = true;
        fg.add(cap);
      }

      // Shimmering basin water surface
      const water = new THREE.Mesh(new THREE.CylinderGeometry(rimR - 0.08, rimR - 0.08, 0.04, 8), waterMat);
      water.position.y = rimBase + rimH - 0.10;
      water.rotation.y = Math.PI / 8;
      water.receiveShadow = true;
      fg.add(water);

      // Carved central pedestal, upper tazza bowl & finial
      const ped = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.42, 1.35, 8), marbleMat);
      ped.position.y = rimBase + 0.675;
      ped.castShadow = ped.receiveShadow = true;
      fg.add(ped);

      const tazza = new THREE.Mesh(new THREE.CylinderGeometry(0.88, 0.30, 0.32, 12), marbleMat);
      tazza.position.y = rimBase + 1.48;
      tazza.castShadow = tazza.receiveShadow = true;
      fg.add(tazza);

      const upperWater = new THREE.Mesh(new THREE.CylinderGeometry(0.76, 0.76, 0.03, 12), waterMat);
      upperWater.position.y = rimBase + 1.63;
      fg.add(upperWater);

      const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.22, 0.68, 8), marbleMat);
      stem.position.y = rimBase + 1.98;
      stem.castShadow = true;
      fg.add(stem);

      const finial = new THREE.Mesh(new THREE.SphereGeometry(0.20, 10, 8), marbleMat);
      finial.position.y = rimBase + 2.42;
      finial.castShadow = true;
      fg.add(finial);

      group.add(fg);
    }
  }

  // --- 3. Sculpted multi-cluster instanced trees (branching trunks + layered foliage) ---
  const barkMat = skyMat({ color: new THREE.Color().setRGB(0.11, 0.075, 0.048) });
  const leafColors = {
    cypress: [0.042, 0.088, 0.040],
    pine: [0.052, 0.098, 0.044],
    olive: [0.105, 0.132, 0.080],
    oak: [0.062, 0.118, 0.046],
    lime: [0.070, 0.122, 0.048],
    birch: [0.095, 0.140, 0.052],
    spruce: [0.030, 0.064, 0.036],
  };
  // Bark per species (the default is dark brown); the birch's is white
  const barkMats = { birch: skyMat({ color: new THREE.Color().setRGB(0.56, 0.54, 0.50) }) };

  // The procedural trees stay until the card trees of their species have loaded (world/trees.js),
  // and when those cannot load.
  const treeMeshes = new Map();
  const treesByKind = new Map();
  for (const t of spec.trees) {
    if (!treesByKind.has(t.kind)) treesByKind.set(t.kind, []);
    treesByKind.get(t.kind).push(t);
  }
  for (const [kind, list] of treesByKind) {
    const { woodGeo, leafGeo } = buildTreeSpecies(kind);
    const baseRgb = leafColors[kind] || [0.06, 0.11, 0.05];
    const leafMat = skyMat({ color: new THREE.Color().setRGB(...baseRgb), vertexColors: true, roughness: 0.96 });
    const mats = [];
    const cols = [];
    const rand = mulberry32(kind.charCodeAt(0) * 53);
    for (const t of list) {
      dummy.position.set(t.x, 0, t.z);
      dummy.rotation.set(0, t.rot, 0);
      dummy.scale.setScalar(t.scale);
      dummy.updateMatrix();
      mats.push(dummy.matrix.clone());
      // Subtle per-tree foliage hue/brightness variation (0.86..1.14)
      const v = 0.86 + rand() * 0.28;
      cols.push(new THREE.Color(v, v * (0.96 + rand() * 0.08), v * 0.94));
    }
    treeMeshes.set(kind, [
      addInstanced(group, woodGeo, barkMats[kind] ?? barkMat, mats),
      addInstanced(group, leafGeo, leafMat, mats, cols),
    ]);
  }

  // --- 4. Distant sculpted foothills & mountain ranges ---
  if (spec.horizon) {
    const terrainTex = makeTerrainTexture();
    const { seed, near, far, palette } = spec.horizon;
    const nearGeo = buildMountainRing({
      seed: seed * 13 + 7,
      rIn: near.rIn, rOut: near.rOut,
      maxH: near.height, ridge: near.ridge, freq: near.freq,
      angSegs: 240, radSegs: 16,
      lowCol: palette.forest, midCol: palette.grass, rockCol: palette.rock,
      isFar: false,
    });
    const nearMat = skyMat({ color: 0xffffff, map: terrainTex, vertexColors: true, roughness: 1.0 });
    const nearMesh = new THREE.Mesh(nearGeo, nearMat);
    nearMesh.name = "horizon_foothills";
    group.add(nearMesh);

    const farGeo = buildMountainRing({
      seed: seed * 29 + 19,
      rIn: far.rIn, rOut: far.rOut,
      maxH: far.height, ridge: far.ridge, freq: far.freq,
      angSegs: 280, radSegs: 18,
      lowCol: palette.farBase, midCol: palette.farBase, rockCol: palette.farPeak,
      isFar: true,
    });
    const farMat = skyMat({ color: 0xffffff, map: terrainTex, vertexColors: true, roughness: 1.0 });
    const farMesh = new THREE.Mesh(farGeo, farMat);
    farMesh.name = "horizon_mountains";
    group.add(farMesh);
  }

  return { colliders: spec.colliders, group, spec, treeMeshes };
}
