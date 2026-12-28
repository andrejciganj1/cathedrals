// The surroundings' houses as real geometry: walls with
// recessed windows and doors, frames, hoods, shutters, string courses, cornices and tiled roofs,
// from the plans of sim/houses.js. Everything of one finish is merged into one mesh, with uvs in
// metres, so stones and bricks have the same size on every wall. Precinct walls use the same finishes,
// and so do the towers, gates, apses, cloister walks and yard pieces of world/precinct.js.
import * as THREE from "three";
import { materialColor, uniform, uv, vec4 } from "three/tsl";
import { applySkyLight } from "./ground.js";
import { roofFactor, wallFactor } from "./ageing.js";
import { headRise, housePlan } from "../sim/houses.js";
import { buildApse, buildCloister, buildGate, buildLoggia, buildPiece, buildTower } from "./precinct.js";

function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// --- Finishes: tileable textures, `metres` wide and high ---

const grey = (v, warm = 0) => `rgb(${Math.round(v)},${Math.round(v - warm)},${Math.round(v - warm * 2.2)})`;

function mottle(g, s, r, n, color, lo, hi) {
  for (let i = 0; i < n; i++) {
    const w = lo + r() * (hi - lo), h = lo * 0.6 + r() * (hi - lo) * 0.6, x = r() * s, y = r() * s;
    g.fillStyle = color(r);
    for (const dx of [0, -s]) for (const dy of [0, -s]) g.fillRect(x + dx, y + dy, w, h); // wraps
  }
}

// Courses of stones or bricks: rows, stones per row, a gap in pixels, and a colour per stone. wild:
// how much the widths vary. Stones that cross the edge are drawn on both sides.
function courses(g, s, r, { rows, cols, gap, joint, color, wild = 0, chip = 0 }) {
  g.fillStyle = joint;
  g.fillRect(0, 0, s, s);
  for (let row = 0; row < rows; row++) {
    const y0 = (row / rows) * s, h = s / rows, cuts = [];
    for (let c = 0; c < cols; c++) cuts.push(((c + (row % 2) * 0.5 + (r() - 0.5) * wild) / cols) * s);
    for (let c = 0; c < cols; c++) {
      const x0 = cuts[c], x1 = c + 1 < cols ? cuts[c + 1] : cuts[0] + s;
      const dy = r() * chip, dh = r() * chip;
      const paint = color(r, row, c);
      for (const dx of [0, -s]) {
        g.fillStyle = paint;
        g.fillRect(x0 + dx + gap / 2, y0 + gap / 2 + dy, x1 - x0 - gap, h - gap - dy - dh);
        g.fillStyle = "rgba(255,250,235,0.13)";
        g.fillRect(x0 + dx + gap / 2, y0 + gap / 2 + dy, x1 - x0 - gap, Math.max(1, h * 0.06));
        g.fillStyle = "rgba(30,22,14,0.12)";
        g.fillRect(x0 + dx + gap / 2, y0 + h - gap / 2 - dh - Math.max(1, h * 0.06), x1 - x0 - gap, Math.max(1, h * 0.06));
      }
    }
  }
}

function plasterOn(g, s, r, base, spots) {
  g.fillStyle = base;
  g.fillRect(0, 0, s, s);
  mottle(g, s, r, 420, (q) => (q() < 0.5 ? `rgba(255,252,244,${0.05 + q() * 0.08})` : `rgba(120,104,84,${0.03 + q() * 0.05})`), 14, 80);
  mottle(g, s, r, spots, (q) => `rgba(110,92,72,${0.08 + q() * 0.12})`, 3, 12);
}

const brickColor = (r) => { const t = r(); return `rgb(${Math.round(158 + t * 42)},${Math.round(92 + t * 34 + r() * 10)},${Math.round(66 + t * 26 + r() * 8)})`; };
const FINISHES = {
  plaster: { metres: 5, draw: (g, s, r) => plasterOn(g, s, r, "#e6e0d4", 70) },
  smooth: { metres: 4.8, draw: (g, s, r) => { // finely jointed ashlar
    courses(g, s, r, { rows: 12, cols: 6, gap: 1.6, joint: "#a99c86", wild: 0.12, color: (q) => grey(214 + q() * 22, 8 + q() * 5) });
  } },
  ashlar: { metres: 4, draw: (g, s, r) => {
    courses(g, s, r, { rows: 10, cols: 6, gap: 3, joint: "#a3967e", wild: 0.45, chip: 1.5, color: (q) => grey(190 + q() * 42, 8 + q() * 9) });
    mottle(g, s, r, 200, (q) => `rgba(110,98,78,${0.04 + q() * 0.08})`, 4, 26);
  } },
  rubble: { metres: 3.4, draw: (g, s, r) => {
    courses(g, s, r, { rows: 14, cols: 9, gap: 6, joint: "#b9ab92", wild: 0.75, chip: 5, color: (q) => grey(150 + q() * 66, 7 + q() * 13) });
    mottle(g, s, r, 260, (q) => `rgba(205,192,166,${0.1 + q() * 0.2})`, 3, 14);
  } },
  rustic: { metres: 4.2, draw: (g, s, r) => { // heavy blocks with sunk joints
    courses(g, s, r, { rows: 7, cols: 4, gap: 11, joint: "#7f7462", wild: 0.3, color: (q) => grey(196 + q() * 32, 9 + q() * 6) });
    mottle(g, s, r, 420, (q) => (q() < 0.5 ? `rgba(255,248,232,${0.05 + q() * 0.1})` : `rgba(90,78,60,${0.05 + q() * 0.1})`), 4, 18);
  } },
  brick: { metres: 2.4, draw: (g, s, r) => courses(g, s, r, { rows: 32, cols: 8, gap: 3, joint: "#c6b299", wild: 0.12, color: brickColor }) },
  mixtum: { metres: 3.2, draw: (g, s, r) => { // stone courses between brick bands
    courses(g, s, r, { rows: 16, cols: 8, gap: 5, joint: "#c9b89c", wild: 0.6, chip: 3, color: (q) => grey(176 + q() * 46, 8 + q() * 11) });
    for (const band of [0, 8]) {
      const h = s / 16;
      g.fillStyle = "#c6b299";
      g.fillRect(0, band * h, s, h * 2.5);
      for (let row = 0; row < 5; row++) {
        for (let c = 0; c < 10; c++) {
          g.fillStyle = brickColor(r);
          const x = ((c + (row % 2) * 0.5) / 10) * s;
          for (const dx of [0, -s]) g.fillRect(x + dx + 1.5, band * h + (row * h) / 2 + 2, s / 10 - 3, h / 2 - 4);
        }
      }
    }
  } },
  bands: { metres: 2.8, draw: (g, s, r) => { // four courses of stone, four of brick, in turn
    courses(g, s, r, { rows: 16, cols: 8, gap: 5, joint: "#c9b89c", wild: 0.5, chip: 2, color: (q) => grey(182 + q() * 42, 8 + q() * 10) });
    for (const at of [0, 0.5]) {
      const y = at * s, h = (s * 0.17) / 4;
      g.fillStyle = "#c6b299";
      g.fillRect(0, y, s, h * 4 + 2);
      for (let row = 0; row < 4; row++) for (let c = 0; c < 9; c++) {
        g.fillStyle = brickColor(r);
        const x = ((c + (row % 2) * 0.5) / 9) * s;
        for (const dx of [0, -s]) g.fillRect(x + dx + 1.5, y + row * h + 2.5, s / 9 - 3, h - 4);
      }
    }
  } },
  patched: { metres: 5.6, draw: (g, s, r) => { // plaster over reused walls, bare brick and stone in patches
    plasterOn(g, s, r, "#e3dac8", 160);
    const cv = document.createElement("canvas");
    cv.width = cv.height = s;
    const q = cv.getContext("2d");
    for (const [n, draw] of [[5, () => courses(q, s, r, { rows: 72, cols: 18, gap: 1.6, joint: "#c6b299", wild: 0.12, color: brickColor })], [3, () => courses(q, s, r, { rows: 22, cols: 14, gap: 4, joint: "#b9ab92", wild: 0.7, chip: 3, color: (k) => grey(150 + k() * 60, 7 + k() * 12) })]]) {
      draw();
      for (let i = 0; i < n; i++) {
        const cx = r() * s, cy = r() * s, R = 26 + r() * 48, pts = Array.from({ length: 11 }, (_, k) => [Math.cos((k / 11) * 6.283) * R * (0.7 + r() * 0.6) * 1.3, Math.sin((k / 11) * 6.283) * R * (0.6 + r() * 0.5)]);
        for (const dx of [0, -s, s]) for (const dy of [0, -s, s]) {
          g.save();
          g.beginPath();
          pts.forEach(([x, y], k) => (k ? g.lineTo(cx + dx + x, cy + dy + y) : g.moveTo(cx + dx + x, cy + dy + y)));
          g.closePath();
          g.strokeStyle = "rgba(120,104,82,0.55)";
          g.lineWidth = 4;
          g.stroke();
          g.clip();
          g.drawImage(cv, 0, 0);
          g.restore();
        }
      }
    }
  } },
  sgraffito: { metres: 3.2, draw: (g, s, r) => { // grey-white lime scratched down to a black ground
    plasterOn(g, s, r, "#d9d4c8", 60);
    const dark = "#4b4a48", u = s / 8;
    g.strokeStyle = dark;
    g.lineWidth = 3;
    for (let row = 0; row < 6; row++) { // drawn ashlar
      const y = u * 2 + row * u;
      g.strokeRect(-4, y, s + 8, u);
      for (let c = 0; c < 4; c++) { const x = ((c + (row % 2) * 0.5) / 4) * s; g.beginPath(); g.moveTo(x, y); g.lineTo(x, y + u); g.stroke(); }
    }
    g.fillStyle = dark; // a frieze: discs and leaves between two bands
    g.fillRect(0, 0, s, u * 2);
    g.fillStyle = "#d9d4c8";
    g.fillRect(0, u * 0.14, s, u * 0.1);
    g.fillRect(0, u * 1.76, s, u * 0.1);
    for (let c = 0; c < 4; c++) {
      const x = (c + 0.5) * 2 * u;
      g.beginPath(); g.arc(x, u, u * 0.5, 0, 6.284); g.fill();
      g.fillStyle = dark; g.beginPath(); g.arc(x, u, u * 0.34, 0, 6.284); g.fill();
      g.fillStyle = "#d9d4c8";
      for (let k = 0; k < 6; k++) { g.beginPath(); g.ellipse(x + Math.cos(k * 1.047) * u * 0.17, u + Math.sin(k * 1.047) * u * 0.17, u * 0.14, u * 0.06, k * 1.047, 0, 6.284); g.fill(); }
      for (const dy of [-1, 1]) for (const dx of [0, -s]) { g.beginPath(); g.ellipse(x + u + dx, u + dy * u * 0.22, u * 0.36, u * 0.12, dy * 0.5, 0, 6.284); g.fill(); }
    }
  } },
  limewash: { metres: 4.2, draw: (g, s, r) => {
    courses(g, s, r, { rows: 48, cols: 14, gap: 1.5, joint: "#dcd5c8", wild: 0.1, color: (q) => grey(232 + q() * 10, 3 + q() * 2) });
    mottle(g, s, r, 240, (q) => (q() < 0.6 ? `rgba(250,248,240,${0.1 + q() * 0.25})` : `rgba(130,118,98,${0.03 + q() * 0.06})`), 10, 60);
  } },
  daub: { metres: 4, draw: (g, s, r) => plasterOn(g, s, r, "#dccfb4", 420) },
  boards: { metres: 2, draw: (g, s, r) => { // upright planks
    const n = 10;
    for (let c = 0; c < n; c++) {
      g.fillStyle = grey(186 + r() * 54, 1 + r() * 5);
      g.fillRect((c / n) * s, 0, s / n, s);
      for (let k = 0; k < 7; k++) { g.fillStyle = `rgba(60,44,28,${0.05 + r() * 0.12})`; g.fillRect(((c + r()) / n) * s, 0, 1 + r() * 2, s); }
      g.fillStyle = "rgba(26,18,10,0.7)";
      g.fillRect((c / n) * s, 0, 3, s);
    }
  } },
  timber: { metres: 1.6, draw: (g, s, r) => { // hewn beams, the grain along u: long streaks, checks and knots
    g.fillStyle = "#e4dfd8";
    g.fillRect(0, 0, s, s);
    const streak = (color, y, x, w, h) => { g.fillStyle = color; for (const dx of [0, -s]) g.fillRect(x + dx, y, w, h); };
    for (let k = 0; k < 900; k++) streak(r() < 0.35 ? `rgba(255,250,240,${0.1 + r() * 0.25})` : `rgba(52,38,26,${0.06 + r() * 0.2})`, r() * s, r() * s, 60 + r() * 320, 1 + r() * 2.5);
    for (let k = 0; k < 46; k++) streak(`rgba(24,16,10,${0.45 + r() * 0.35})`, r() * s, r() * s, 50 + r() * 170, 1.5 + r() * 1.5);
    for (let k = 0; k < 26; k++) { g.fillStyle = `rgba(40,26,16,${0.35 + r() * 0.3})`; g.beginPath(); g.ellipse(20 + r() * (s - 40), 10 + r() * (s - 20), 5 + r() * 7, 3 + r() * 3, 0, 0, 6.284); g.fill(); }
  } },
  log: { metres: 2.24, draw: (g, s, r) => { // eight logs of 28 cm
    for (let row = 0; row < 8; row++) {
      const y = (row / 8) * s, h = s / 8, v = 0.88 + r() * 0.24;
      const c = g.createLinearGradient(0, y, 0, y + h);
      for (const [t, q] of [[0, 0.72], [0.3, 1.1], [0.6, 0.95], [0.92, 0.5], [1, 0.22]]) c.addColorStop(t, `rgb(${Math.round(158 * v * q)},${Math.round(126 * v * q)},${Math.round(92 * v * q)})`);
      g.fillStyle = c;
      g.fillRect(0, y, s, h);
      for (let k = 0; k < 12; k++) {
        g.fillStyle = `rgba(48,32,18,${0.06 + r() * 0.14})`;
        const x = r() * s, w = 40 + r() * 180, yy = y + h * (0.1 + r() * 0.75);
        for (const dx of [0, -s]) g.fillRect(x + dx, yy, w, 1 + r());
      }
    }
  } },
  // roofs: v runs up the slope
  tile: { metres: 2.4, roof: true, draw: (g, s, r) => { // rows of half-round clay tiles
    const cols = 10, rows = 6, w = s / cols, h = s / rows;
    for (let c = 0; c < cols; c++) for (let row = 0; row < rows; row++) {
      const t = r(), base = [168 + t * 40, 104 + t * 34 + r() * 12, 74 + t * 30 + r() * 10];
      const grad = g.createLinearGradient(c * w, 0, (c + 1) * w, 0);
      for (const [p, q] of [[0, 0.36], [0.18, 0.72], [0.45, 1.12], [0.72, 0.86], [1, 0.36]]) grad.addColorStop(p, `rgb(${base.map((x) => Math.round(Math.min(255, x * q))).join(",")})`);
      g.fillStyle = grad;
      g.fillRect(c * w, row * h, w, h);
      g.fillStyle = "rgba(30,14,8,0.5)";
      g.fillRect(c * w, row * h + h - 4, w, 4);
    }
    mottle(g, s, r, 120, (q) => `rgba(86,80,58,${0.06 + q() * 0.14})`, 6, 34);
  } },
  tile_flat: { metres: 2.6, roof: true, draw: (g, s, r) => courses(g, s, r, { rows: 14, cols: 14, gap: 2, joint: "#4a352a", chip: 3, color: (q) => { const t = q(); return `rgb(${Math.round(134 + t * 46)},${Math.round(88 + t * 38)},${Math.round(66 + t * 34)})`; } }) },
  tile_town: { metres: 2.8, roof: true, draw: (g, s, r) => courses(g, s, r, { rows: 16, cols: 16, gap: 2, joint: "#5c5854", chip: 4, color: (q) => grey(176 + q() * 62, q() * 10) }) },
  shingle: { metres: 2.6, roof: true, draw: (g, s, r) => courses(g, s, r, { rows: 12, cols: 18, gap: 2, joint: "#3a352e", wild: 0.5, chip: 4, color: (q) => grey(112 + q() * 54, 4 + q() * 8) }) },
  thatch: { metres: 3, roof: true, draw: (g, s, r) => {
    g.fillStyle = "#8d7a58";
    g.fillRect(0, 0, s, s);
    for (let i = 0; i < 5200; i++) {
      const v = 96 + r() * 92, x = r() * s, y = r() * s, h = 14 + r() * 34;
      g.fillStyle = `rgba(${Math.round(v)},${Math.round(v * 0.86)},${Math.round(v * 0.62)},0.6)`;
      for (const dy of [0, -s]) g.fillRect(x, y + dy, 1.5, h);
    }
  } },
  boards_roof: { metres: 2.4, roof: true, draw: (g, s, r) => { FINISHES.boards.draw(g, s, r); g.fillStyle = "rgba(92,92,88,0.42)"; g.fillRect(0, 0, s, s); } },
};

const textures = new Map();
function finishTexture(name) {
  if (textures.has(name)) return textures.get(name);
  const c = document.createElement("canvas");
  c.width = c.height = 512;
  FINISHES[name].draw(c.getContext("2d"), 512, mulberry32(name.length * 131 + name.charCodeAt(0)));
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.anisotropy = 8;
  textures.set(name, tex);
  return tex;
}

// --- Geometry ---

const DEPTH = 0.24; // how far panes and doors stand back in the wall
const DARK = 0x1b1713, BAR = 0x4a4038, IRON = 0x35322e;
const LOG = 0.28;

const tmp = new THREE.Color();
const linear = new Map();
function rgb(hex) {
  if (!linear.has(hex)) linear.set(hex, tmp.setHex(hex).toArray());
  return linear.get(hex);
}

// The triangles gathered per finish ("plain": vertex colour only; "glow": lit panes at night).
function createBins() {
  const bins = new Map();
  const bin = (name) => {
    if (!bins.has(name)) bins.set(name, { pos: [], nrm: [], uv: [], col: [] });
    return bins.get(name);
  };
  // a, b, c, d counter-clockwise seen from outside; uvs in metres
  const quad = (name, a, b, c, d, color, uvs) => {
    const B = bin(name), k = 1 / (FINISHES[name]?.metres ?? 1), col = rgb(color);
    const ux = c[0] - a[0], uy = c[1] - a[1], uz = c[2] - a[2], vx = d[0] - b[0], vy = d[1] - b[1], vz = d[2] - b[2];
    let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    const l = Math.hypot(nx, ny, nz) || 1;
    nx /= l; ny /= l; nz /= l;
    const P = [a, b, c, d];
    for (const i of [0, 1, 2, 0, 2, 3]) {
      B.pos.push(P[i][0], P[i][1], P[i][2]);
      B.nrm.push(nx, ny, nz);
      B.uv.push(uvs[i][0] * k, uvs[i][1] * k);
      B.col.push(col[0], col[1], col[2]);
    }
  };
  // an upright box, uvs in metres round it; without its underside
  const box = (name, x0, x1, y0, y1, z0, z1, color) => {
    const side = (ax, az, bx, bz, u0, u1) => quad(name, [ax, y0, az], [bx, y0, bz], [bx, y1, bz], [ax, y1, az], color, [[u0, y0], [u1, y0], [u1, y1], [u0, y1]]);
    side(x0, z1, x1, z1, x0, x1);
    side(x1, z1, x1, z0, -z1, -z0);
    side(x1, z0, x0, z0, -x1, -x0);
    side(x0, z0, x0, z1, z0, z1);
    quad(name, [x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], color, [[x0, -z1], [x1, -z1], [x1, -z0], [x0, -z0]]);
    if (y0 > 0.5) quad(name, [x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], color, [[x0, z0], [x1, z0], [x1, z1], [x0, z1]]);
  };
  // a square timber or stone bar from a to b, `h` half as thick
  const beam = (a, b, h, color, name = "plain", up = [0, 1, 0]) => {
    const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], len = Math.hypot(...d) || 1, t = d.map((v) => v / len);
    const cross = (p, q) => [p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]];
    let s = cross(t, Math.abs(t[0] * up[0] + t[1] * up[1] + t[2] * up[2]) > 0.95 ? [1, 0, 0] : up);
    const l = Math.hypot(...s);
    s = s.map((v) => (v / l) * h);
    const n = cross(s, t);
    const at = (p, i, j) => [0, 1, 2].map((k) => p[k] + s[k] * i + n[k] * j);
    const ring = [[1, -1], [1, 1], [-1, 1], [-1, -1]];
    const o = name === "timber" ? (a[0] + a[2]) * 0.37 + a[1] : 0; // each beam its own piece of the grain
    ring.forEach(([i, j], k) => {
      const [i2, j2] = ring[(k + 1) % 4];
      quad(name, at(a, i, j), at(b, i, j), at(b, i2, j2), at(a, i2, j2), color, [[o, o], [o + len, o], [o + len, o + h * 2], [o, o + h * 2]]);
    });
    const uvs = [[0, 0], [h, 0], [h, h], [0, h]];
    quad(name, at(b, -1, -1), at(b, -1, 1), at(b, 1, 1), at(b, 1, -1), color, uvs);
    quad(name, at(a, 1, -1), at(a, 1, 1), at(a, -1, 1), at(a, -1, -1), color, uvs);
  };
  // the sides of an upright prism or drum round (x, z): radius r0 at y0, r1 at y1, `n` sides over the
  // angles a0..a1 (x = cos, z = sin); a cone when r1 is 0
  const drum = (name, x, z, r0, r1, y0, y1, n, color, a0 = 0, a1 = Math.PI * 2) => {
    const len = Math.hypot(r1 - r0, y1 - y0), at = (a, r, y) => [x + Math.cos(a) * r, y, z + Math.sin(a) * r];
    for (let i = 0; i < n; i++) {
      const A = a0 + (i / n) * (a1 - a0), B = a0 + ((i + 1) / n) * (a1 - a0), v0 = r1 === r0 ? y0 : 0;
      quad(name, at(B, r0, y0), at(A, r0, y0), at(A, r1, y1), at(B, r1, y1), color, [[-B * r0, v0], [-A * r0, v0], [-A * r1, v0 + len], [-B * r1, v0 + len]]);
    }
  };
  // a level ring or disc (r0: inner radius) seen from above
  const ring = (name, x, z, r0, r1, y, n, color, a0 = 0, a1 = Math.PI * 2) => {
    const at = (a, r) => [x + Math.cos(a) * r, y, z + Math.sin(a) * r], uvs = (p) => [p[0], -p[2]];
    for (let i = 0; i < n; i++) {
      const A = a0 + (i / n) * (a1 - a0), B = a0 + ((i + 1) / n) * (a1 - a0), q = [at(B, r1), at(A, r1), at(A, r0), at(B, r0)];
      quad(name, ...q, color, q.map(uvs));
    }
  };
  return { bins, bin, quad, box, beam, drum, ring };
}

// The frame of one face: p(u, y, out) gives the world point.
function faceFrame(b, face) {
  const x = [b.x, b.x1, b.x, b.x0][face], z = [b.z1, b.z, b.z0, b.z][face];
  const [ux, uz] = [[1, 0], [0, -1], [-1, 0], [0, 1]][face];
  const [nx, nz] = [[0, 1], [1, 0], [0, -1], [-1, 0]][face];
  return (u, y, out = 0) => [x + u * ux + out * nx, y, z + u * uz + out * nz];
}

const OAKEN = 0x5a4632;
const CLOTHS = [0xa9563c, 0xc9a24f, 0x6c7f4e, 0xb9a88a, 0x7d4a58, 0x50667a, 0xd8cbb0];
const CLAYS = [0xa8683f, 0xb98352, 0x8a5a3c, 0xc4a070], CRUSTS = [0xa8713a, 0x8f5a2c, 0xbd8a4c], FRUITS = [0xa53b2c, 0x8a9a45, 0xc89a3c, 0x7b3a4a];

// The goods on a shop's board from u = a to b, its top at y: one trade a shop (bread, pots, folded
// cloth, baskets of fruit; which trades is a guess).
function shopGoods(kit, p, block, a, b, y, r) {
  const { drum, ring } = kit, trade = Math.floor(r() * 4), any = (list) => list[Math.floor(r() * list.length)];
  const N = 8, at = (u, out) => { const q = p(u, 0, out); return [q[0], q[2]]; };
  // a round body: [radius, height] pairs from the foot up, closed on top
  const turned = (u, out, foot, rings, color, lid = color) => {
    const [x, z] = at(u, out);
    for (let k = 0; k + 1 < rings.length; k++) drum("plain", x, z, rings[k][0], rings[k + 1][0], foot + rings[k][1], foot + rings[k + 1][1], N, color);
    ring("plain", x, z, 0, rings.at(-1)[0], foot + rings.at(-1)[1], N, lid);
  };
  const step = [0.3, 0.32, 0.46, 0.48][trade], n = Math.max(1, Math.floor((b - a - 0.1) / step));
  for (let k = 0; k < n; k++) {
    const u = a + 0.05 + ((k + 0.5) / n) * (b - a - 0.1);
    if (r() < 0.12) continue; // sold
    if (trade === 2) {
      let h = y;
      for (let j = 3 + Math.floor(r() * 4); j > 0; j--) {
        const w = 0.17 + r() * 0.03, t = 0.035 + r() * 0.025, d = 0.24 + r() * 0.05;
        block(u - w, u + w, h, h + t - 0.004, d, any(CLOTHS), "plain", -0.16);
        h += t;
      }
    } else if (trade === 3) {
      const R = 0.2, fruit = any(FRUITS);
      turned(u, 0.1, y, [[R * 0.78, 0], [R, 0.15], [R * 1.04, 0.17], [R * 0.9, 0.17], [R * 0.88, 0.13]], 0x9a7b4c, fruit);
      for (let j = 0; j < 6; j++) {
        const q = (j / 5) * 6.283, e = j < 5 ? 0.1 : 0;
        turned(u + Math.cos(q) * e, 0.1 + Math.sin(q) * e, y + (j < 5 ? 0.12 : 0.16), [[0.045, 0], [0.055, 0.035], [0.03, 0.075]], fruit);
      }
    } else for (const out of [-0.14, 0.2]) {
      const v = 0.85 + r() * 0.3, d = u + (r() - 0.5) * 0.05;
      if (trade === 0) turned(d, out, y, [[0.115 * v, 0], [0.13 * v, 0.03], [0.1 * v, 0.075], [0.045 * v, 0.095]], any(CRUSTS));
      else turned(d, out, y, [[0.06 * v, 0], [0.115 * v, 0.1 * v], [0.1 * v, 0.17 * v], [0.055 * v, 0.21 * v], [0.075 * v, 0.25 * v]], any(CLAYS), DARK);
    }
  }
}

// The timber frame of one bay of one storey: sill beam, wall plate, post, rail, studs and braces.
// Timbers that cross, or meet at a corner, differ by a few millimetres in depth: their grain runs
// different ways, and in one plane it would flicker.
function frameCell(c, color, block, brace) {
  const { u0, u1, y0, y1, opening: o } = c, h = y1 - y0, mid = (u0 + u1) / 2, half = o ? o.w / 2 + (o.frame?.w ?? 0) : 0;
  const rail = y0 + (o && o.sill ? o.sill - 0.17 : h * 0.48), first = c.brace === 1;
  block(u0 - (first ? 0.07 : 0), u1 + (c.last ? 0.07 : 0), y0, y0 + 0.2, 0.08, color);
  block(u0 - (first ? 0.07 : 0), u1 + (c.last ? 0.07 : 0), y1 - 0.17, y1, 0.08, color);
  block(u0 - (first ? 0.066 : 0.09), u0 + (first ? 0.16 : 0.09), y0 + 0.2, y1 - 0.17, 0.07, color);
  if (c.last) block(u1 - 0.16, u1 + 0.066, y0 + 0.2, y1 - 0.17, 0.07, color);
  if (o && !o.sill) return;
  block(u0 + 0.1, u1 - 0.1, rail - 0.07, rail + 0.07, 0.055, color);
  if (!o) {
    if (c.brace) brace(c.brace > 0 ? u0 + 0.12 : u1 - 0.12, y0 + 0.2, c.brace > 0 ? u1 - 0.15 : u0 + 0.15, y1 - 0.2);
    else block(mid - 0.07, mid + 0.07, y0 + 0.2, y1 - 0.17, 0.05, color);
    return;
  }
  // beside the window a stud each side when there is room, under it crossed braces or short studs
  if (mid - half - u0 > 0.45) for (const s of [-1, 1]) block(mid + s * (half + 0.02) - 0.06, mid + s * (half + 0.02) + 0.06, y0 + 0.2, y1 - 0.17, 0.045, color);
  const n = Math.max(1, Math.round((u1 - u0) / 1.4)), w = (u1 - u0 - 0.2) / n;
  for (let i = 0; i < n; i++) {
    const a = u0 + 0.1 + i * w, b = a + w;
    if (o.lights) { brace(a, y0 + 0.2, b, rail - 0.05); brace(b, y0 + 0.2, a, rail - 0.05, 0.006); }
    if (i) block(a - 0.06, a + 0.06, y0 + 0.2, rail, 0.05, color);
  }
  // a tall wall over the window: a rail on its head and short studs up to the plate
  const head = y0 + o.sill + o.h + headRise(o) + (o.frame?.w ?? 0) + 0.07;
  if (y1 - 0.17 - head > 0.6) {
    block(u0 + 0.1, u1 - 0.1, head - 0.07, head + 0.07, 0.05, color);
    for (let i = 1; i < n + 1; i++) { const u = u0 + ((u1 - u0) * i) / (n + 1); block(u - 0.06, u + 0.06, head + 0.07, y1 - 0.17, 0.045, color); }
  }
}

function buildFace(kit, plan, face, frame, lit, r) {
  const { quad, beam } = kit;
  let off = 0; // how far the storey stands out (a jetty)
  const p = (u, y, out = 0) => frame(u, y, out + off);
  const { w, cells } = face;
  const flat = (name, u0, u1, y0, y1, out, color) => {
    if (u1 - u0 < 1e-4 || y1 - y0 < 1e-4) return;
    quad(name, p(u0, y0, out), p(u1, y0, out), p(u1, y1, out), p(u0, y1, out), color, [[u0, y0], [u1, y0], [u1, y1], [u0, y1]]);
  };
  // a box standing on the wall
  const block = (u0, u1, y0, y1, out, color, name = "plain", from = 0) => {
    const up = name === "timber" && y1 - y0 > u1 - u0, turn = (uvs) => (up ? uvs.map(([u, v]) => [v, u]) : uvs); // the grain runs along a timber
    quad(name, p(u0, y0, out), p(u1, y0, out), p(u1, y1, out), p(u0, y1, out), color, turn([[u0, y0], [u1, y0], [u1, y1], [u0, y1]]));
    const s = (a, b, c, d) => quad(name, a, b, c, d, color, turn([[0, y0], [out - from, y0], [out - from, y1], [0, y1]]));
    s(p(u1, y0, out), p(u1, y0, from), p(u1, y1, from), p(u1, y1, out));
    s(p(u0, y0, from), p(u0, y0, out), p(u0, y1, out), p(u0, y1, from));
    s(p(u0, y1, out), p(u1, y1, out), p(u1, y1, from), p(u0, y1, from));
    s(p(u0, y0, from), p(u1, y0, from), p(u1, y0, out), p(u0, y0, out));
  };
  const dado = plan.dado;
  const wall = (c, u0, u1, y0, y1) => {
    const cut = dado && y0 < dado.h ? Math.min(y1, dado.h) : y0;
    if (cut > y0) flat(c.finish, u0, u1, y0, cut, 0, dado.tint);
    flat(c.finish, u0, u1, cut, y1, 0, c.tint);
  };
  const doors = [];

  for (const c of cells) {
    const o = c.opening;
    off = c.out;
    if (c.framed) frameCell(c, plan.timber.color, (...q) => block(...q, "timber"), (u0, y0, u1, y1, out = 0) => beam(p(u0, y0, out), p(u1, y1, out), 0.065, plan.timber.color, "timber"));
    if (!o) { wall(c, c.u0, c.u1, c.y0, c.y1); continue; }
    const mid = (c.u0 + c.u1) / 2, h2 = o.w / 2, sill = c.y0 + o.sill, spring = sill + o.h, rise = headRise(o);
    const R = rise ? (h2 * h2 + rise * rise) / (2 * rise) : 0, cy = spring + rise - R;
    const n = o.head === "arch" ? 12 : o.head === "segment" ? 6 : 1;
    const half = R ? Math.asin(Math.min(1, h2 / R)) : 0;
    // the head's outline from left to right, grown by g
    const head = (g) => Array.from({ length: n + 1 }, (_, i) => {
      if (!R) return [mid + (i ? 1 : -1) * (h2 + g), spring + g];
      const a = -half + (i / n) * 2 * half;
      return [mid + Math.sin(a) * (R + g), cy + Math.cos(a) * (R + g)];
    });
    const top = head(0), f = o.frame?.w ?? 0, edge = f ? 0.05 : 0;
    if (o.sill === 0) doors.push([mid - h2 - f, mid + h2 + f]);

    wall(c, c.u0, mid - h2, c.y0, c.y1);
    wall(c, mid + h2, c.u1, c.y0, c.y1);
    if (o.sill > 0) wall(c, mid - h2, mid + h2, c.y0, sill);
    for (let i = 0; i < n; i++) {
      const [a, b] = [top[i], top[i + 1]];
      quad(c.finish, p(a[0], a[1]), p(b[0], b[1]), p(b[0], c.y1), p(a[0], c.y1), c.tint, [a, b, [b[0], c.y1], [a[0], c.y1]]);
    }

    // the reveal, from the frame's face back to the pane; a deep opening is the front of a room
    const D = o.depth ?? DEPTH, room = o.depth ? o.back : 0;
    const rc = f ? o.frame.color : c.tint, rn = f ? "plain" : c.finish;
    const outline = [[mid - h2, sill], ...top, [mid + h2, sill]];
    for (let i = 0; i + 1 < outline.length; i++) {
      const [a, b] = [outline[i], outline[i + 1]];
      if (Math.hypot(a[0] - b[0], a[1] - b[1]) < 1e-5) continue;
      const back = room ? -0.35 : -D;
      quad(rn, p(a[0], a[1], back), p(b[0], b[1], back), p(b[0], b[1], edge), p(a[0], a[1], edge), rc, [[0, a[1]], [0, b[1]], [-back, b[1]], [-back, a[1]]]);
      if (room) quad("plain", p(a[0], a[1], -D), p(b[0], b[1], -D), p(b[0], b[1], back), p(a[0], a[1], back), room, [[0, 0], [1, 0], [1, 1], [0, 1]]);
    }
    quad(rn, p(mid - h2, sill, edge), p(mid + h2, sill, edge), p(mid + h2, sill, -D), p(mid - h2, sill, -D), rc, [[0, 0], [o.w, 0], [o.w, D], [0, D]]);

    // the frame round it, 5 cm proud
    if (f) {
      const out = [[mid - h2 - f, sill], ...head(f), [mid + h2 + f, sill]];
      if (R) { out[1] = [mid - h2 - f * Math.max(1, Math.sin(half)), out[1][1]]; out[n + 1] = [mid + h2 + f, out[n + 1][1]]; }
      for (let i = 0; i + 1 < out.length; i++) {
        const [a, b, A, B] = [outline[i], outline[i + 1], out[i], out[i + 1]];
        quad("plain", p(a[0], a[1], edge), p(b[0], b[1], edge), p(B[0], B[1], edge), p(A[0], A[1], edge), o.frame.color, [a, b, B, A]);
        quad("plain", p(A[0], A[1], edge), p(B[0], B[1], edge), p(B[0], B[1], 0), p(A[0], A[1], 0), o.frame.color, [a, b, B, A]);
      }
      if (o.sill > 0) block(mid - h2 - f - 0.06, mid + h2 + f + 0.06, sill - 0.12, sill, 0.12, o.frame.color);
    }

    // what fills it
    const isLit = lit && o.sill > 0 && !["shut", "door", "barred", "shop"].includes(o.fill) && r() < 0.6;
    const boards = o.fill === "shut" || o.fill === "door";
    const back = boards ? -DEPTH * 0.6 : -D;
    const [name, color] = boards ? ["boards", o.color ?? 0x6a5a48] : isLit ? ["glow", 0xffffff] : ["plain", o.pane ?? (room || DARK)];
    const height = spring + rise - sill;
    for (let i = 0; i < n; i++) {
      const [a, b] = [top[i], top[i + 1]];
      const v = (y) => (isLit ? (y - sill) / height : y);
      quad(name, p(a[0], sill, back), p(b[0], sill, back), p(b[0], b[1], back), p(a[0], a[1], back), color, [[a[0], v(sill)], [b[0], v(sill)], [b[0], v(b[1])], [a[0], v(a[1])]]);
    }
    if (boards) {
      const full = spring + rise * 0.6;
      block(mid - 0.015, mid + 0.015, sill, full, back + 0.012, DARK, "plain", back); // between the leaves
      for (const t of [0.2, 0.78]) for (const s of [-1, 1]) block(mid + (s < 0 ? -h2 + 0.02 : 0.06), mid + (s < 0 ? -0.06 : h2 - 0.02), sill + o.h * t, sill + o.h * t + 0.07, back + 0.03, IRON, "plain", back);
    } else if (o.fill === "glazed") {
      block(mid - 0.03, mid + 0.03, sill, spring + rise, back + 0.05, BAR, "plain", back);
      for (const t of o.h > 1.6 ? [0.34, 0.68] : [0.5]) block(mid - h2, mid + h2, sill + o.h * t - 0.025, sill + o.h * t + 0.025, back + 0.05, BAR, "plain", back);
    } else if (o.fill === "balcony") {
      // glazed doors behind a concrete slab with a coloured parapet
      for (const t of [-0.5, 0.5]) block(mid + t * h2 - 0.03, mid + t * h2 + 0.03, sill, spring, back + 0.05, 0xe9e7e0, "plain", back);
      const e = h2 + 0.35;
      block(mid - e, mid + e, sill - 0.16, sill - 0.02, 1.15, 0xb9b6ae);
      block(mid - e, mid + e, sill + 0.05, sill + 0.95, 1.12, o.panel ?? 0xb9b6ae, "plain", 1.07);
      for (const t of [-1, 1]) block(mid + t * e - 0.03, mid + t * e + 0.03, sill - 0.02, sill + 0.98, 1.1, 0xb9b6ae);
    } else if (o.fill === "barred") {
      const k = Math.max(2, Math.round(o.w / 0.22));
      for (let i = 1; i < k; i++) block(mid - h2 + (i / k) * o.w - 0.014, mid - h2 + (i / k) * o.w + 0.014, sill, spring + rise * 0.8, -0.06, IRON, "plain", -0.1);
    } else if (o.fill === "lights") {
      // posts between the lights, and a rail near the top
      for (let i = 1; i < o.lights; i++) block(mid - h2 + (i / o.lights) * o.w - 0.055, mid - h2 + (i / o.lights) * o.w + 0.055, sill, spring, 0.03, o.frame.color, "timber", -0.12);
      block(mid - h2, mid + h2, sill + o.h * 0.68, sill + o.h * 0.68 + 0.08, 0.01, o.frame.color, "timber", -0.12);
      // some lights shuttered from inside
      for (let i = 0; i < o.lights; i++) if (r() < 0.3) flat("boards", mid - h2 + (i / o.lights) * o.w, mid - h2 + ((i + 1) / o.lights) * o.w, sill, sill + o.h * 0.68, -0.1, 0x7a6850);
    } else if (o.fill === "shop") {
      // the low wall for the goods, broken by a way in, and its folded-down board
      const way = 0.95, s = Math.round(mid) % 2 ? 1 : -1, a = s > 0 ? mid - h2 : mid - h2 + way, b = s > 0 ? mid + h2 - way : mid + h2;
      block(a, b, 0, 0.82, 0.02, c.tint, c.finish, -0.3);
      block(a + 0.03, b - 0.03, 0.82, 0.88, 0.42, o.color ?? 0x7a6850, "boards", -0.34);
      for (const u of [a + 0.25, b - 0.25]) beam(p(u, 0.42, 0.02), p(u, 0.8, 0.36), 0.03, OAKEN);
      shopGoods(kit, p, block, a, b, 0.88, r);
    } else if (o.fill === "bifora") {
      // two small arches under the big one, on a colonnette
      const q = h2 / 2 - 0.04, at = -0.1;
      const under = (u) => { const d = Math.abs(Math.abs(u - mid) - h2 / 2); return d < q ? spring - 0.05 + Math.sqrt(q * q - d * d) : spring - 0.05; };
      const m = 24, xs = Array.from({ length: m + 1 }, (_, i) => mid - h2 + (i / m) * o.w);
      const over = (u) => cy + Math.sqrt(Math.max(0, R * R - (u - mid) ** 2));
      for (let i = 0; i < m; i++) {
        const [u0, u1] = [xs[i], xs[i + 1]];
        const [a, b, c1, d] = [under(u0), under(u1), over(u1), over(u0)];
        quad("plain", p(u0, Math.min(a, d), at), p(u1, Math.min(b, c1), at), p(u1, c1, at), p(u0, d, at), rc, [[u0, a], [u1, b], [u1, c1], [u0, d]]);
      }
      block(mid - 0.05, mid + 0.05, sill, spring - 0.12, at + 0.02, 0xd6cdbb, "plain", at - 0.08);
      block(mid - 0.1, mid + 0.1, spring - 0.14, spring - 0.03, at + 0.04, rc, "plain", at - 0.08);
    }

    if (o.leaves) {
      const lw = h2 * 0.95;
      for (const s of [-1, 1]) {
        const e = mid + s * (h2 + f + 0.02), u0 = s < 0 ? e - lw : e, u1 = u0 + lw;
        block(u0, u1, sill, spring, 0.06, o.leaves, "boards");
        for (const t of [0.15, 0.8]) block(u0 + 0.03, u1 - 0.03, sill + o.h * t, sill + o.h * t + 0.06, 0.08, o.leaves, "boards", 0.06);
      }
    }
    if (o.canopy) {
      // a lean-to roof on brackets over the shop, or a cloth stretched on poles
      const y = Math.min(c.y1 - 0.06, spring + rise + f + 0.42), cloth = o.canopy === "cloth", out = cloth ? 1.35 : 1.15, drop = cloth ? 0.5 : 0.42;
      const a = mid - h2 - f - 0.1, b = mid + h2 + f + 0.1, len = Math.hypot(out, drop), t = cloth ? 0.015 : 0.06;
      const [name, tint] = cloth ? ["plain", [0xa8483a, 0xc9b88f, 0x6f7d5a][Math.floor(r() * 3)]] : ["boards_roof", 0xcfc4b2];
      quad(name, p(a, y - drop, out), p(b, y - drop, out), p(b, y, 0), p(a, y, 0), tint, [[a, 0], [b, 0], [b, len], [a, len]]);
      quad("plain", p(b, y - drop - t, out), p(a, y - drop - t, out), p(a, y - t, 0), p(b, y - t, 0), cloth ? tint : OAKEN, [[0, 0], [1, 0], [1, 1], [0, 1]]);
      quad("plain", p(a, y - drop - t, out), p(b, y - drop - t, out), p(b, y - drop, out), p(a, y - drop, out), cloth ? tint : OAKEN, [[0, 0], [1, 0], [1, 1], [0, 1]]);
      for (const [u, s] of [[a, -1], [b, 1]]) {
        const q = [p(u, y - drop - t, out), p(u, y - t, 0), p(u, y, 0), p(u, y - drop, out)];
        quad("plain", ...(s > 0 ? q : q.reverse()), cloth ? tint : OAKEN, [[0, 0], [1, 0], [1, 1], [0, 1]]);
        const v = u - s * 0.12;
        beam(p(v, y - drop - 0.05, out - 0.08), p(v, y - drop - 0.75, 0), 0.035, OAKEN);
        if (!cloth) beam(p(v, y - drop - 0.05, out - 0.02), p(v, y - drop - 0.05, 0), 0.035, OAKEN);
      }
    }
    if (o.hood) {
      const y = spring + rise + f + 0.06, hw = h2 + f + 0.16, d = 0.22;
      const room = c.y1 - y;
      const kind = room > 0.62 ? o.hood : room > 0.2 ? "flat" : null;
      if (kind) block(mid - hw, mid + hw, y, y + 0.12, d, o.frame.color);
      if (kind === "triangle" || kind === "segment") {
        const rise2 = Math.min(hw * 0.48, room - 0.18), k = kind === "triangle" ? 2 : 8;
        const pts = Array.from({ length: k + 1 }, (_, i) => { const t = (i / k) * 2 - 1; return [mid + t * hw, y + 0.12 + rise2 * (k === 2 ? 1 - Math.abs(t) : 1 - t * t)]; });
        for (let i = 0; i < k; i++) {
          const [a, b] = [pts[i], pts[i + 1]], base = y + 0.12, uvs = [[0, 0], [1, 0], [1, 1], [0, 1]];
          quad("plain", p(a[0], base, d * 0.45), p(b[0], base, d * 0.45), p(b[0], b[1], d * 0.45), p(a[0], a[1], d * 0.45), o.frame.color, uvs);
          // the raking cornice
          quad("plain", p(a[0], a[1] - 0.08, d), p(b[0], b[1] - 0.08, d), p(b[0], b[1], d), p(a[0], a[1], d), o.frame.color, uvs);
          quad("plain", p(a[0], a[1], d), p(b[0], b[1], d), p(b[0], b[1], 0), p(a[0], a[1], 0), o.frame.color, uvs);
          quad("plain", p(a[0], a[1] - 0.08, 0), p(b[0], b[1] - 0.08, 0), p(b[0], b[1] - 0.08, d), p(a[0], a[1] - 0.08, d), o.frame.color, uvs);
        }
      }
    }
  }

  off = 0;
  // the plinth runs between the doors
  if (plan.plinth) {
    const { h, out, color } = plan.plinth;
    let u = -w / 2 - out;
    for (const [a, b] of [...doors.sort((x, y) => x[0] - y[0]), [w / 2 + out, 0]]) {
      if (a > u) block(u, a, 0, h, out, color);
      u = b;
    }
  }
  if (plan.posts) {
    const { w: pw, out, color, bay } = plan.posts, n = Math.max(1, Math.round(w / bay));
    const y1 = cells.at(-1).y1 - (plan.cornice?.h ?? 0);
    for (let k = 0; k <= n; k++) {
      const u = -w / 2 + pw / 2 + (k / n) * (w - pw);
      // a post stays clear of an opening it would cover
      if (cells.some(({ u0, u1, opening: o }) => o && Math.abs(u - (u0 + u1) / 2) < o.w / 2 + (o.frame?.w ?? 0) + pw / 2)) continue;
      block(u - pw / 2 - (k ? 0 : out), u + pw / 2 + (k === n ? out : 0), 0, y1, out, color);
    }
  }
}

// The roof over the rectangle b.x0..x1, b.z0..z1 at height b.h: its ridge along the longer side. plan.ends:
// how far a gable roof reaches past its two ends (north and south, or east and west), where it joins another roof.
function buildRoof(kit, b, plan) {
  const { quad, box } = kit;
  const { kind, over, thick = 0, lift = 0 } = plan.roof, finish = plan.roof.finish === "boards" ? "boards_roof" : plan.roof.finish;
  const alongX = plan.roof.along ? plan.roof.along === "x" : b.x1 - b.x0 >= b.z1 - b.z0;
  const L = (alongX ? b.x1 - b.x0 : b.z1 - b.z0) / 2, D = (alongX ? b.z1 - b.z0 : b.x1 - b.x0) / 2, H = plan.roofH;
  // l along the ridge, d across it
  const p = (l, y, d) => (alongX ? [b.x + l, y, b.z + d] : [b.x + d, y, b.z - l]);
  const t = 0.09 + thick, tint = plan.roof.tint ?? 0xffffff, slope = H / D, y1 = b.h + H + t + lift; // lift: raises a gable roof's slopes, so that its eaves clear a deep cornice
  const len = Math.hypot(D + over, slope * (D + over));
  const eave = y1 - slope * (D + over);
  if (kind === "flat") {
    // a shallow edge of concrete round a flat roof, and the head of the stairs or the lift
    kit.box("plain", b.x0 - over, b.x1 + over, b.h - 0.02, b.h + 0.34, b.z0 - over, b.z1 + over, 0xa9a7a0);
    if (b.h > 9) for (const f of b.h > 30 ? [0] : [-0.3, 0.3]) kit.box("plain", b.x + (alongX ? f * 2 * L : 0) - 2, b.x + (alongX ? f * 2 * L : 0) + 2, b.h + 0.3, b.h + 2.4, b.z + (alongX ? 0 : f * 2 * L) - 1.8, b.z + (alongX ? 0 : f * 2 * L) + 1.8, 0xc4c1b8);
    return;
  }
  if (kind === "hip") {
    const l = L + over, d = D + over, e = b.h + 0.02, ridge = Math.max(0.05, L - D), up = Math.hypot(d, H), lo = e + 0.1;
    for (const s of [1, -1]) {
      quad(finish, p(-s * l, lo, s * d), p(s * l, lo, s * d), p(s * ridge, e + H, 0), p(-s * ridge, e + H, 0), tint, [[-l, 0], [l, 0], [ridge, up], [-ridge, up]]);
      quad(finish, p(s * l, lo, s * d), p(s * l, lo, -s * d), p(s * ridge, e + H, 0), p(s * ridge, e + H, 0), tint, [[-d, 0], [d, 0], [0, up], [0, up]]);
      quad("plain", p(-s * l, e, s * d), p(s * l, e, s * d), p(s * l, lo, s * d), p(-s * l, lo, s * d), 0x6b4a38, [[0, 0], [1, 0], [1, 1], [0, 1]]);
      quad("plain", p(s * l, e, s * d), p(s * l, e, -s * d), p(s * l, lo, -s * d), p(s * l, lo, s * d), 0x6b4a38, [[0, 0], [1, 0], [1, 1], [0, 1]]);
    }
    quad("plain", p(-l, e, -d), p(l, e, -d), p(l, e, d), p(-l, e, d), 0x7a6650, [[0, 0], [1, 0], [1, 1], [0, 1]]);
  } else {
    const l = L + over * 0.8, reach = plan.ends ?? [l - L, l - L], at = (s) => s * (L + reach[s > 0 ? 0 : 1]), under = finish === "thatch" ? 0x6e5d40 : 0x5a4734;
    const side = finish === "thatch" ? [finish, 0xcfc4ac] : ["plain", under], one = [[0, 0], [1, 0], [1, t], [0, t]];
    for (const s of [1, -1]) {
      const z = s * (D + over);
      quad(finish, p(at(-s), eave, z), p(at(s), eave, z), p(at(s), y1, 0), p(at(-s), y1, 0), tint, [[s * at(-s), 0], [s * at(s), 0], [s * at(s), len], [s * at(-s), len]]);
      quad("plain", p(at(s), eave - t, z), p(at(-s), eave - t, z), p(at(-s), y1 - t, 0), p(at(s), y1 - t, 0), under, one);
      quad(side[0], p(at(-s), eave - t, z), p(at(s), eave - t, z), p(at(s), eave, z), p(at(-s), eave, z), side[1], [[s * at(-s), 0], [s * at(s), 0], [s * at(s), t], [s * at(-s), t]]);
      quad(side[0], p(at(s), eave - t, z), p(at(s), y1 - t, 0), p(at(s), y1, 0), p(at(s), eave, z), side[1], [[0, 0], [len, 0], [len, t], [0, t]]);
      quad(side[0], p(at(-s), y1 - t, 0), p(at(-s), eave - t, z), p(at(-s), eave, z), p(at(-s), y1, 0), side[1], [[0, 0], [len, 0], [len, t], [0, t]]);
      // the gable wall under the slopes, and its small opening
      const g = s * L, top = p(g, b.h + H, 0), a = p(g, b.h, s * D), c = p(g, b.h, -s * D);
      const name = plan.finish === "log" ? "boards" : plan.finish, gt = plan.finish === "log" ? 0xa08a6e : plan.tint;
      quad(name, a, c, top, top, gt, [[-D, b.h], [D, b.h], [0, b.h + H], [0, b.h + H]]);
      if (plan.timber) {
        // the gable's own frame: tie beam, collar, posts and the slopes' first rafters
        const at = (d, y) => p(g + s * 0.02, b.h + y, d), bar = (d0, h0, d1, h1, t = 0.07) => kit.beam(at(d0, h0), at(d1, h1), t, plan.timber.color, "timber");
        const room = (d) => H * (1 - Math.abs(d) / D);
        bar(-D * 0.97, 0.05, D * 0.97, 0.05);
        const half = Math.max(1.1, H * 0.62);
        bar(-D * (1 - half / H) * 0.98, half, D * (1 - half / H) * 0.98, half);
        for (const e of [-1, 1]) { bar(e * D * 0.98, 0.02, 0, H * 0.98, e > 0 ? 0.076 : 0.08); for (const d of [0.3, 0.62]) bar(e * D * d, 0.05, e * D * d, room(D * d) - 0.05, 0.064); }
        bar(0, half, 0, H * 0.96, 0.064);
        if (H > 1.6) { const y = H * 0.22 - 0.16, d = D * (1 - y / H) * 0.98; bar(-d, y, d, y); } // under the small opening
      }
      if (plan.carved) {
        // carved and painted boards along the slopes, and one hanging from the ridge
        const e = p(s * (l + 0.03), 0, 0), at = (y, d) => { const q = p(s * (l + 0.03), y, d); return q; };
        for (const k of [-1, 1]) kit.beam(at(eave - 0.05, k * (D + over)), at(y1 - 0.06, 0), 0.075, plan.carved);
        kit.beam([e[0], y1 + 0.05, e[2]], [e[0], y1 - 0.85, e[2]], 0.08, plan.carved);
        for (const k of [-1, 1]) for (let j = 1; j < 9; j++) { const f = j / 9, d = k * (D + over) * (1 - f), y = eave + (y1 - eave) * f; kit.beam(at(y - 0.1, d), at(y - 0.24, d), 0.035, plan.carved); }
      }
      if (H > 1.6) {
        const o = 0.03, hw = 0.24, y = b.h + H * 0.22, hh = Math.min(0.7, H * 0.3);
        const pane = (w, y0, y2, out, color) => quad("plain", p(g + s * out, y0, s * w), p(g + s * out, y0, -s * w), p(g + s * out, y2, -s * w), p(g + s * out, y2, s * w), color, [[0, 0], [1, 0], [1, 1], [0, 1]]);
        pane(hw + 0.1, y - 0.1, y + hh + 0.1, o, plan.hatch?.color ?? plan.cornice?.color ?? 0x5d4631);
        pane(hw, y, y + hh, o + 0.015, DARK);
      }
    }
  }
  for (let i = 0; i < plan.chimneys; i++) {
    const [cx, , cz] = p((i ? 0.38 : -0.45) * L, 0, 0.42 * D * (i ? -1 : 1)), y = b.h + H * 0.3, y2 = b.h + H * 0.6 + 1.2;
    box("plaster", cx - 0.35, cx + 0.35, y, y2, cz - 0.3, cz + 0.3, 0xcdb594);
    box("plain", cx - 0.45, cx + 0.45, y2, y2 + 0.12, cz - 0.4, cz + 0.4, 0x9a6a50);
  }
}

// The gable standing up before the roof's end on a canal house's street front (sim/houses.js "canal"): the
// outline as [half width, height above the eaves] from the foot up, drawn as a slab of brick with pale
// copings, scrolls, an attic door and a hoisting beam.
function buildFrontGable(kit, b, plan) {
  const { kind, trim, wood } = plan.frontGable, H = plan.roofH, p = faceFrame(b, plan.front), D = plan.faces[plan.front].w / 2;
  const e = 0.0, t = 0.09, back = -0.32, top = H + 0.75, outline = [], caps = [];
  if (kind === "step") {
    const n = 5, dx = (D - 0.55) / n, dy = (H + 0.35) / n;
    for (let k = 0; k <= n; k++) {
      const w = D - k * dx, y0 = k * dy + (k ? 0.35 : 0), y1 = k === n ? top : (k + 1) * dy + 0.35;
      outline.push([w, y0], [w, y1]);
      caps.push([w, y1]);
    }
  } else if (kind === "spout") {
    outline.push([D, 0], [D, 0.35], [0.5, H - 0.1], [0.5, top]);
    caps.push([0.5, top]);
  } else if (kind === "neck") {
    const w = Math.max(1.0, D * 0.42);
    outline.push([D, 0], [D, 0.35], [w, 0.36], [w, top - 0.1]);
    caps.push([D, 0.35], [w, top - 0.1]);
  } else {
    const w = 0.85;
    outline.push([D, 0], [D, 0.4]);
    for (let k = 1; k <= 8; k++) { const f = k / 8; outline.push([D - (D - w) * (0.5 - 0.5 * Math.cos(Math.PI * Math.min(1, f * 1.02))), 0.4 + (H - 0.5) * f ** 0.82]); }
    outline.push([w, top - 0.15]);
    caps.push([w, top - 0.15]);
  }
  const Y = (y) => b.h + y, one = (y0, y1, z) => [[0, y0], [z, y0], [z, y1], [0, y1]];
  for (let k = 0; k + 1 < outline.length; k++) {
    const [w0, y0] = outline[k], [w1, y1] = outline[k + 1];
    if (y1 - y0 > 1e-4) {
      const uv = [[-w0, y0], [w0, y0], [w1, y1], [-w1, y1]];
      kit.quad("brick", p(-w0, Y(y0), t), p(w0, Y(y0), t), p(w1, Y(y1), t), p(-w1, Y(y1), t), plan.tint, uv);
      kit.quad("brick", p(w0, Y(y0), back), p(-w0, Y(y0), back), p(-w1, Y(y1), back), p(w1, Y(y1), back), plan.tint, uv);
    }
    for (const s of [1, -1]) {
      const q = [p(s * w0, Y(y0), t), p(s * w0, Y(y0), back), p(s * w1, Y(y1), back), p(s * w1, Y(y1), t)];
      kit.quad(kind === "step" || Math.abs(w0 - w1) < 0.01 ? "brick" : "plain", ...(s > 0 ? q : q.reverse()), kind === "step" || Math.abs(w0 - w1) < 0.01 ? plan.tint : trim, one(y0, y1, t - back));
    }
  }
  kit.quad("brick", p(-outline.at(-1)[0], Y(outline.at(-1)[1]), t), p(outline.at(-1)[0], Y(outline.at(-1)[1]), t), p(outline.at(-1)[0], Y(outline.at(-1)[1]), back), p(-outline.at(-1)[0], Y(outline.at(-1)[1]), back), plan.tint, one(0, 1, 1));
  const slab = (u0, u1, y0, y1, o0, o1, color, name = "plain") => {
    const a = p(u0, 0, o0), c = p(u1, 0, o1);
    kit.box(name, Math.min(a[0], c[0]), Math.max(a[0], c[0]), Y(y0), Y(y1), Math.min(a[2], c[2]), Math.max(a[2], c[2]), color);
  };
  caps.forEach(([w, y], k) => { // copings; on the steps one each side, on the top one across
    const last = k === caps.length - 1, inner = last ? 0 : kind === "step" ? caps[k + 1][0] - 0.02 : Math.max(1.0, D * 0.42);
    for (const s of last ? [0] : [1, -1]) slab(s ? s * inner : -w - 0.07, s ? s * (w + 0.06) : w + 0.07, y, y + 0.1, back - 0.05, t + 0.07, trim);
  });
  slab(-D - 0.02, D + 0.02, -0.16, 0.06, 0, t + 0.09, trim); // a band at the gable's foot
  if (kind === "neck" || kind === "bell" || kind === "spout") { // a small pediment on the top
    const w = outline.at(-1)[0] + 0.1, y = outline.at(-1)[1] + 0.1;
    for (const [o, flip] of [[t + 0.05, false], [back, true]]) {
      const q = [p(-w, Y(y), o), p(w, Y(y), o), p(0, Y(y + 0.45), o), p(0, Y(y + 0.45), o)];
      kit.quad("plain", ...(flip ? [q[1], q[0], q[2], q[3]] : q), trim, one(0, 1, 1));
    }
    for (const s of [1, -1]) {
      const q = [p(s * w, Y(y), t + 0.05), p(s * w, Y(y), back), p(0, Y(y + 0.45), back), p(0, Y(y + 0.45), t + 0.05)];
      kit.quad("plain", ...(s > 0 ? q : q.reverse()), trim, one(0, 1, 1));
    }
  }
  if (kind === "neck") { // the scrolls that lead from the house's width to the neck
    const w0 = Math.max(1.0, D * 0.42), n = 7, R = Math.min(D - w0 - 0.08, H * 0.7), Ry = Math.min(H * 0.8, R * 1.35);
    for (const s of [1, -1]) for (let k = 0; k < n; k++) {
      const c = (f) => [w0 + R * (1 - Math.sin((f * Math.PI) / 2)), 0.45 + Ry * (1 - Math.cos((f * Math.PI) / 2))], [u0, y0] = c(k / n), [u1, y1] = c((k + 1) / n), o = t - 0.02;
      const f = [p(s * w0, Y(y0), o), p(s * u0, Y(y0), o), p(s * u1, Y(y1), o), p(s * w0, Y(y1), o)];
      kit.quad("plain", ...(s > 0 ? f : [f[1], f[0], f[3], f[2]]), trim, one(y0, y1, 1));
      const g = [p(s * u0, Y(y0), o), p(s * u0, Y(y0), o - 0.2), p(s * u1, Y(y1), o - 0.2), p(s * u1, Y(y1), o)];
      kit.quad("plain", ...(s > 0 ? g : g.reverse()), trim, one(y0, y1, 1));
      kit.quad("plain", ...(s > 0 ? [f[1], f[0], f[3], f[2]] : f).map((v) => { const d = p(0, 0, -0.2), z = p(0, 0, 0); return [v[0] + d[0] - z[0], v[1], v[2] + d[2] - z[2]]; }), trim, one(y0, y1, 1));
    }
  }
  // attic door and window, and the hoisting beam over them
  const pane = (w, y0, y1, o, color, name = "plain") => kit.quad(name, p(-w, Y(y0), o), p(w, Y(y0), o), p(w, Y(y1), o), p(-w, Y(y1), o), color, [[-w, y0], [w, y0], [w, y1], [-w, y1]]);
  const y0 = 0.35, y1 = Math.min(H * 0.52, 2.0);
  pane(0.58, y0 - 0.1, y1 + 0.12, t + 0.012, trim);
  pane(0.46, y0, y1, t + 0.024, wood, "boards");
  const h2 = Math.max(y1 + 0.35, H * 0.62);
  slab(-0.07, 0.07, h2, h2 + 0.17, 0, t + 0.95, 0x4a3a2c);
}

function buildHouse(kit, b, i, lit) {
  const plan = housePlan(b, i), r = mulberry32(i * 31 + 7);
  plan.faces.forEach((face, k) => buildFace(kit, plan, face, faceFrame(b, k), lit, r));
  const band = (y0, y1, out, color) => kit.box("plain", b.x0 - out, b.x1 + out, y0, y1, b.z0 - out, b.z1 + out, color);
  for (const y of plan.strings) band(y - 0.1, y + 0.1, 0.13, plan.stringColor);
  if (plan.cornice) {
    const { h, out, color, steps = 1 } = plan.cornice;
    for (let k = 0; k < steps; k++) band(b.h - h + (k * h) / steps, b.h - h + ((k + 1) * h) / steps, (out * (k + 1)) / steps, color);
  }
  if (plan.jetty) {
    // under each stepped-out storey: its boards and the ends of its floor beams
    const face = plan.faces[plan.front], p = faceFrame(b, plan.front);
    let y = 0, out = 0;
    for (const s of plan.storeys) {
      if (s.jetty) {
        const a = -face.w / 2, e = face.w / 2, n = Math.max(2, Math.round(face.w / 0.75)), to = out + s.jetty;
        kit.quad("plain", p(a, y, out), p(e, y, out), p(e, y, to), p(a, y, to), 0x6d5943, [[0, 0], [1, 0], [1, 1], [0, 1]]);
        for (let k = 0; k <= n; k++) { const u = a + 0.09 + (k / n) * (face.w - 0.18); kit.beam(p(u, y - 0.09, out - 0.1), p(u, y - 0.09, to + 0.1), 0.085, plan.timber.color, "timber"); }
        out = to;
      }
      y += s.h;
    }
  }
  if (plan.sideChimneys) {
    // one on each side wall, from the ground up (H#F42)
    for (const f of [(plan.front + 1) % 4, (plan.front + 3) % 4]) {
      const p = faceFrame(b, f), top = b.h + plan.roofH + 0.8;
      for (const [w, d, y0, y1, name] of [[0.75, 0.32, 0, b.h * 0.55, "ashlar"], [0.42, 0.32, b.h * 0.55, top, "ashlar"], [0.52, 0.42, top, top + 0.14, "plain"]]) {
        const a = p(-w, 0, d), e = p(w, 0, -0.5);
        kit.box(name, Math.min(a[0], e[0]), Math.max(a[0], e[0]), y0, y1, Math.min(a[2], e[2]), Math.max(a[2], e[2]), 0xe9dcc2);
      }
    }
  }
  if (b.apse) buildApse(kit, b, plan);
  const corners = [[b.x0, b.z0, -1, -1], [b.x1, b.z0, 1, -1], [b.x0, b.z1, -1, 1], [b.x1, b.z1, 1, 1]];
  if (plan.quoins) {
    // long and short stones in turn, 4 cm proud
    const n = Math.max(2, Math.round((b.h - (plan.cornice?.h ?? 0)) / 0.45)), h = (b.h - (plan.cornice?.h ?? 0)) / n;
    for (const [x, z, sx, sz] of corners.filter((_, j) => !b.quoins || b.quoins.includes(j))) for (let k = 0; k < n; k++) {
      const a = k % 2 ? 0.7 : 0.42, c = k % 2 ? 0.42 : 0.7, xs = [x + sx * 0.04, x - sx * a].sort((p, q) => p - q), zs = [z + sz * 0.04, z - sz * c].sort((p, q) => p - q);
      kit.box("plain", xs[0], xs[1], k * h + 0.012, (k + 1) * h - 0.012, zs[0], zs[1], plan.quoins.color);
    }
  }
  if (plan.logEnds) {
    // the crossed logs run 25 cm past the corners
    for (const [x, z, sx, sz] of corners) for (let y = 0; y + LOG <= b.h + 0.01; y += LOG) {
      for (const alongX of [true, false]) {
        const o = LOG * 0.44, e = 0.25, m = 6, cy = y + LOG / 2 + (alongX ? 0 : 0.01);
        const at = (a, out) => (alongX ? [x + sx * out, cy + Math.cos(a) * o, z - sz * o + Math.sin(a) * o] : [x - sx * o + Math.sin(a) * o, cy + Math.cos(a) * o, z + sz * out]);
        // drawn from the end's outside whichever way the log runs
        const flip = (alongX ? sx : -sz) < 0;
        for (let k = 0; k < m; k++) {
          const a0 = (k / m) * Math.PI * 2, a1 = ((k + 1) / m) * Math.PI * 2;
          const uvs = [[0, 0], [0.1, 0], [0.1, 0.1], [0, 0.1]];
          const mid = alongX ? [x + sx * e, cy, z - sz * o] : [x - sx * o, cy, z + sz * e];
          const ring = [at(a0, 0), at(a0, e), at(a1, e), at(a1, 0)], cap = [at(a0, e), mid, mid, at(a1, e)];
          kit.quad("plain", ...(flip ? ring : ring.reverse()), 0x86694a, uvs);
          kit.quad("plain", ...(flip ? cap : cap.reverse()), 0xb59a72, uvs);
        }
      }
    }
  }
  // over a jettied house the roof reaches out with the top storey
  const rb = { ...b }, j = plan.jetty;
  if (j) rb[["z1", "x1", "z0", "x0"][plan.front]] += plan.front < 2 ? j : -j;
  rb.x = (rb.x0 + rb.x1) / 2;
  rb.z = (rb.z0 + rb.z1) / 2;
  buildRoof(kit, rb, plan);
  if (plan.frontGable) buildFrontGable(kit, b, plan);
  // a tiled lean-to over the shop fronts' columns
  if (b.columns && b.style === "roman") {
    const s = b.z > 0 ? -1 : 1, z = s < 0 ? b.z0 : b.z1, out = 1.75, x0 = b.x0 - 0.1, x1 = b.x1 + 0.1, w = x1 - x0;
    const at = (e, y, d) => [e * s > 0 ? x1 : x0, y, z + s * d], one = [[0, 0], [1, 0], [1, 1], [0, 1]];
    kit.quad("tile", at(-1, 3.38, out), at(1, 3.38, out), at(1, 3.92, 0), at(-1, 3.92, 0), 0xffffff, [[0, 0], [w, 0], [w, 1.85], [0, 1.85]]);
    kit.quad("plain", at(1, 3.3, out), at(-1, 3.3, out), at(-1, 3.8, 0), at(1, 3.8, 0), 0x5d4631, one);
    kit.quad("plain", at(-1, 3.28, out), at(1, 3.28, out), at(1, 3.38, out), at(-1, 3.38, out), 0x6b4a38, one);
    for (const e of [1, -1]) {
      const q = [at(e, 3.3, out), at(e, 3.8, 0), at(e, 3.92, 0), at(e, 3.38, out)];
      kit.quad("plain", ...(e > 0 ? q : q.reverse()), 0x6b4a38, one);
    }
    const zs = [z + s * 1.18, z + s * 1.42].sort((p, q) => p - q);
    kit.box("plain", b.x0 + 0.3, b.x1 - 0.3, 3.08, 3.32, zs[0], zs[1], 0x7a5f42); // the beam on the columns
  }
}

// Precinct walls: which finish a wall style of sim/surroundings.js has.
const WALLS = { brick: ["brick", 0xffffff], stone: ["ashlar", 0xece2cc], rubble: ["rubble", 0xf0e6d4], kremlin: ["limewash", 0xf7f3ea], concrete: ["plain", 0xaaa79f], canons: ["plaster", 0xf3ead6], order: ["brick", 0xe9cdb8] };

// spec: the period's surroundings (buildings, walls, towers, gates, pieces); glow: the radiance of a
// lit window at night, null by day; isLit(i): whether anyone is awake in house i.
export function createHouses(group, spec, { glow = null, isLit = () => false } = {}) {
  const kit = createBins(), count = {};
  for (const b of spec.buildings) {
    const i = (count[b.style] = (count[b.style] ?? -1) + 1);
    buildHouse(kit, b, i, !!glow && isLit(i));
  }
  for (const w of spec.walls) {
    if (w.style === "cloister") { (w.storeys ? buildLoggia : buildCloister)(kit, w); continue; }
    const [finish, tint] = WALLS[w.style];
    kit.box(finish, w.x0, w.x1, 0, w.h, w.z0, w.z1, tint);
    kit.box("tile_flat", w.x0 - 0.12, w.x1 + 0.12, w.h, w.h + 0.2, w.z0 - 0.12, w.z1 + 0.12, 0xffffff); // coping
  }
  for (const t of spec.towers ?? []) buildTower(kit, t, WALLS[t.style]);
  for (const g of spec.gates ?? []) buildGate(kit, g, WALLS[g.style], buildRoof);
  for (const q of spec.pieces ?? []) buildPiece(kit, q);
  // shadowSide: by default only faces turned from the sun cast, and sunlight then reached the reveals
  for (const [name, b] of kit.bins) {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(b.pos, 3));
    geo.setAttribute("normal", new THREE.Float32BufferAttribute(b.nrm, 3));
    geo.setAttribute("uv", new THREE.Float32BufferAttribute(b.uv, 2));
    geo.setAttribute("color", new THREE.Float32BufferAttribute(b.col, 3));
    const F = FINISHES[name];
    const mat = applySkyLight(new THREE.MeshStandardNodeMaterial({ roughness: 0.94, metalness: 0, shadowSide: THREE.DoubleSide, vertexColors: name !== "glow", map: F ? finishTexture(name) : null }));
    if (name === "glow") {
      mat.color.setHex(DARK);
      // brighter low down, where the lamp stands
      mat.emissiveNode = uniform(new THREE.Color().setRGB(...glow)).mul(uv().y.mul(-0.85).add(1));
    } else {
      mat.colorNode = materialColor.mul(vec4(F?.roof ? roofFactor() : wallFactor(), 1));
    }
    const mesh = new THREE.Mesh(geo, mat);
    mesh.name = `houses_${name}`;
    mesh.castShadow = mesh.receiveShadow = true;
    group.add(mesh);
  }
}
