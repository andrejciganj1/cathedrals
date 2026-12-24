// Drawing a period's book on a 2D canvas (sim/book.js BOOKS): the page ground, the decorated
// initial, the headpiece over the first page and flowing text. The same code draws the pages of
// the book on the lectern (world/book.js, a canvas texture) and the initial and headpiece of the
// book-styled overlay (ui/book.js, canvases in the page), so both look alike. Everything is
// procedural and seeded (sim/book.js rng), so a letter is drawn the same every time. Needs a DOM
// canvas; letters are drawn in the period faces (sim/lettering.js), which must be loaded first
// (fontsReady).
import { FACES, PLAIN } from "../sim/lettering.js";
import { rng, seedOf } from "../sim/book.js";

export const fontOf = (face, px) => `${px}px "${FACES[face] ?? face}", ${PLAIN}`;

// Wait until the faces are loaded (the browser loads a face only when asked or used).
export async function fontsReady(faces, text = "AaBbQ") {
  if (!globalThis.document?.fonts) return;
  await Promise.all(faces.filter(Boolean).map((f) => document.fonts.load(fontOf(f, 40), text).catch(() => null)));
}

export function makeCanvas(w, h) {
  const c = document.createElement("canvas");
  c.width = Math.max(1, Math.round(w));
  c.height = Math.max(1, Math.round(h));
  return c;
}

const GOLD = ["#9a6a1a", "#e9c76a", "#b88a2e", "#f6df93", "#8f601a"];
function gold(g, x0, y0, x1, y1) {
  const gr = g.createLinearGradient(x0, y0, x1, y1);
  GOLD.forEach((c, i) => gr.addColorStop(i / (GOLD.length - 1), c));
  return gr;
}
// The gold of the overlay's lettering (CSS), matching the canvas gold.
export const GOLD_CSS = `linear-gradient(170deg, ${GOLD.join(", ")})`;

function shade(hex, f) {
  const n = parseInt(hex.slice(1), 16);
  const ch = (s) => Math.max(0, Math.min(255, Math.round(((n >> s) & 255) * f)));
  return `rgb(${ch(16)}, ${ch(8)}, ${ch(0)})`;
}

// --- page ground -------------------------------------------------------------------------------

// Parchment, purple-dyed parchment or laid paper: the base colour with soft blotches, fine grain
// and (paper) chain and laid lines.
export function drawGround(g, w, h, style, seed = 1) {
  const r = rng(seed);
  g.fillStyle = style.page;
  g.fillRect(0, 0, w, h);
  const big = Math.max(w, h);
  for (let i = 0; i < 26; i++) {
    const x = r() * w;
    const y = r() * h;
    const rad = big * (0.08 + r() * 0.25);
    const gr = g.createRadialGradient(x, y, 0, x, y, rad);
    const dark = r() < 0.6;
    gr.addColorStop(0, dark ? "rgba(120, 85, 40, 0.06)" : "rgba(255, 250, 235, 0.07)");
    gr.addColorStop(1, "rgba(0, 0, 0, 0)");
    g.fillStyle = gr;
    g.fillRect(0, 0, w, h);
  }
  const img = g.getImageData(0, 0, w, h);
  const d = img.data;
  for (let i = 0; i < d.length; i += 4) {
    const n = (r() - 0.5) * 14;
    d[i] += n;
    d[i + 1] += n;
    d[i + 2] += n * 0.8;
  }
  g.putImageData(img, 0, 0);
  if (style.paper === "paper") {
    g.strokeStyle = "rgba(90, 70, 40, 0.07)";
    g.lineWidth = 1;
    for (let y = 0; y < h; y += Math.max(2, big / 260)) {
      g.beginPath();
      g.moveTo(0, y);
      g.lineTo(w, y);
      g.stroke();
    }
    g.strokeStyle = "rgba(90, 70, 40, 0.09)";
    g.lineWidth = 2;
    for (let x = big * 0.07; x < w; x += big / 9) {
      g.beginPath();
      g.moveTo(x, 0);
      g.lineTo(x, h);
      g.stroke();
    }
  }
  // the page darkens toward its edges (handled and aged)
  const v = g.createRadialGradient(w / 2, h / 2, Math.min(w, h) * 0.35, w / 2, h / 2, big * 0.75);
  v.addColorStop(0, "rgba(0, 0, 0, 0)");
  v.addColorStop(1, "rgba(90, 60, 25, 0.22)");
  g.fillStyle = v;
  g.fillRect(0, 0, w, h);
}

// --- letters -----------------------------------------------------------------------------------

// The font and pen position that fit `letter` (its ink, not its advance) centred in a box.
function fitLetter(g, letter, face, x, y, w, h) {
  g.font = fontOf(face, 100);
  const m = g.measureText(letter);
  const bw = Math.max(1, m.actualBoundingBoxLeft + m.actualBoundingBoxRight);
  const bh = Math.max(1, m.actualBoundingBoxAscent + m.actualBoundingBoxDescent);
  const s = Math.min(w / bw, h / bh);
  return {
    letter,
    font: fontOf(face, 100 * s),
    x: x + (w - bw * s) / 2 + m.actualBoundingBoxLeft * s,
    y: y + (h - bh * s) / 2 + m.actualBoundingBoxAscent * s,
    box: { x: x + (w - bw * s) / 2, y: y + (h - bh * s) / 2, w: bw * s, h: bh * s },
  };
}
// Fill the letter, fattened by `fat` pixels of stroke all round.
function letterShape(g, L, fat = 0) {
  g.font = L.font;
  g.lineJoin = "round";
  g.fillText(L.letter, L.x, L.y);
  if (fat > 0) {
    g.lineWidth = fat * 2;
    g.strokeText(L.letter, L.x, L.y);
  }
}
// The letter (fattened by `fat`) shrunk by `inset` pixels all round: its core, for a second colour
// inside a rim.
function letterCore(g, L, fat, inset) {
  if (fat >= inset) return letterShape(g, L, fat - inset);
  letterShape(g, L, 0);
  const op = g.globalCompositeOperation;
  g.globalCompositeOperation = "destination-out";
  g.lineJoin = "round";
  g.lineWidth = (inset - fat) * 2;
  g.strokeText(L.letter, L.x, L.y);
  g.globalCompositeOperation = op;
}
// A pattern drawn by `paint(g)` on a layer the size of the canvas, kept only inside the letter's
// core (shrunk by `inset`, 0 for the whole letter).
function inCore(ctx, S, L, fat, inset, paint) {
  const c = makeCanvas(S, S);
  const g = c.getContext("2d");
  paint(g);
  const m = makeCanvas(S, S);
  const mg = m.getContext("2d");
  mg.fillStyle = mg.strokeStyle = "#000";
  letterCore(mg, L, fat, inset);
  g.globalCompositeOperation = "destination-in";
  g.drawImage(m, 0, 0);
  ctx.drawImage(c, 0, 0);
}
// A pattern drawn by `paint(g)` on a layer the size of the canvas, kept only inside the letter.
function inLetter(ctx, S, L, fat, paint) {
  const c = makeCanvas(S, S);
  const g = c.getContext("2d");
  paint(g);
  g.globalCompositeOperation = "destination-in";
  g.fillStyle = g.strokeStyle = "#000";
  letterShape(g, L, fat);
  ctx.drawImage(c, 0, 0);
}
// A dark outline round the letter (drawn before its fill, so half of it shows).
function outline(ctx, L, fat, width, color) {
  ctx.save();
  ctx.fillStyle = ctx.strokeStyle = color;
  letterShape(ctx, L, fat + width);
  ctx.restore();
}

// Points along the outline of the letter pushed `off` pixels outward, `spacing` apart, each with
// its outward direction (from the letter's centre): [{x, y, nx, ny}].
function contourPoints(S, L, fat, off, spacing) {
  const c = makeCanvas(S, S);
  const g = c.getContext("2d", { willReadFrequently: true });
  g.fillStyle = g.strokeStyle = "#000";
  letterShape(g, L, fat + off);
  const d = g.getImageData(0, 0, S, S).data;
  const inside = (x, y) => x >= 0 && y >= 0 && x < S && y < S && d[(y * S + x) * 4 + 3] > 127;
  const step = Math.max(1, Math.round(spacing / 5));
  const cand = [];
  for (let y = 0; y < S; y += step) {
    for (let x = 0; x < S; x += step) {
      if (inside(x, y) && (!inside(x - step, y) || !inside(x + step, y) || !inside(x, y - step) || !inside(x, y + step))) cand.push([x, y]);
    }
  }
  const cx = L.box.x + L.box.w / 2;
  const cy = L.box.y + L.box.h / 2;
  const out = [];
  const cell = new Map();
  const key = (x, y) => `${Math.floor(x / spacing)},${Math.floor(y / spacing)}`;
  for (const [x, y] of cand) {
    const gx = Math.floor(x / spacing);
    const gy = Math.floor(y / spacing);
    let ok = true;
    for (let j = -1; j <= 1 && ok; j++) {
      for (let i = -1; i <= 1 && ok; i++) {
        for (const p of cell.get(`${gx + i},${gy + j}`) ?? []) if ((p.x - x) ** 2 + (p.y - y) ** 2 < spacing ** 2) { ok = false; break; }
      }
    }
    if (!ok) continue;
    const len = Math.hypot(x - cx, y - cy) || 1;
    const p = { x, y, nx: (x - cx) / len, ny: (y - cy) / len };
    out.push(p);
    const k = key(x, y);
    if (!cell.has(k)) cell.set(k, []);
    cell.get(k).push(p);
  }
  return out;
}

// --- ornament ----------------------------------------------------------------------------------

function leafShape(g, x, y, h, s, fill, line, lw = 1) {
  g.save();
  g.translate(x, y);
  g.rotate(h);
  g.beginPath();
  g.moveTo(0, 0);
  g.bezierCurveTo(s * 0.25, -s * 0.55, s * 0.8, -s * 0.35, s, 0);
  g.bezierCurveTo(s * 0.8, s * 0.35, s * 0.25, s * 0.55, 0, 0);
  if (fill) {
    g.fillStyle = fill;
    g.fill();
  }
  if (line) {
    g.strokeStyle = line;
    g.lineWidth = lw;
    g.stroke();
    g.beginPath();
    g.moveTo(s * 0.1, 0);
    g.lineTo(s * 0.8, 0);
    g.stroke();
  }
  g.restore();
}
function trefoil(g, x, y, h, s, fill, line, lw) {
  for (const a of [-0.75, 0, 0.75]) leafShape(g, x, y, h + a, s * (a ? 0.75 : 1), fill, line, lw);
}

// A curling stem: it bends ever tighter into a spiral and ends in a leaf; `depth` levels of side
// shoots curl the other way. o: { width, color, line (outline colour or null), leaf (fill), leafLine,
// leafSize, curl, dir }.
function vine(g, r, x, y, h, len, depth, o) {
  const dir = o.dir ?? (r() < 0.5 ? 1 : -1);
  const n = 36;
  const ds = len / n;
  let k = ((o.curl ?? 1.2) / len) * dir;
  const pts = [];
  for (let i = 0; i <= n; i++) {
    pts.push({ x, y, h });
    x += Math.cos(h) * ds;
    y += Math.sin(h) * ds;
    h += k * ds;
    k *= 1.065;
  }
  const w = o.width * (0.55 + 0.45 * (depth / (o.depth0 ?? Math.max(1, depth))));
  const path = () => {
    g.beginPath();
    g.moveTo(pts[0].x, pts[0].y);
    for (const p of pts) g.lineTo(p.x, p.y);
  };
  g.lineCap = "round";
  g.lineJoin = "round";
  if (o.line) {
    path();
    g.strokeStyle = o.line;
    g.lineWidth = w + Math.max(1.5, o.width * 0.35);
    g.stroke();
  }
  path();
  g.strokeStyle = o.color;
  g.lineWidth = w;
  g.stroke();
  const end = pts[n];
  if (o.leaf || o.leafLine) {
    const s = (o.leafSize ?? len * 0.22) * (0.7 + 0.3 * r());
    (o.trefoil ? trefoil : leafShape)(g, end.x, end.y, end.h, s, o.leaf, o.leafLine, Math.max(1, o.width * 0.3));
  }
  if (depth > 0) {
    for (const f of [0.3, 0.58]) {
      const p = pts[Math.round(n * f)];
      vine(g, r, p.x, p.y, p.h - dir * (0.9 + r() * 0.5), len * (0.5 + r() * 0.12), depth - 1, { ...o, dir: -dir, depth0: o.depth0 ?? depth });
    }
  }
}

// Knotwork: a plait of diagonal strands going over and under in turn, clipped to a rectangle.
function plait(g, x0, y0, w, h, cell, colors, edge = "#1b1510") {
  g.save();
  g.beginPath();
  g.rect(x0, y0, w, h);
  g.clip();
  const band = cell * 0.38;
  const half = (ax, ay, bx, by, color) => {
    g.lineCap = "butt";
    g.strokeStyle = edge;
    g.lineWidth = band + Math.max(2, cell * 0.12);
    g.beginPath();
    g.moveTo(ax, ay);
    g.lineTo(bx, by);
    g.stroke();
    g.strokeStyle = color;
    g.lineWidth = band;
    g.stroke();
  };
  const ni = Math.ceil(w / cell) + 2;
  const nj = Math.ceil(h / cell) + 2;
  for (let j = -1; j <= nj; j++) {
    for (let i = -1; i <= ni; i++) {
      if ((i + j) % 2 !== 0) continue;
      const px = x0 + i * cell;
      const py = y0 + j * cell;
      const m = cell / 2;
      const col = (id) => colors[((id % colors.length) + colors.length) % colors.length];
      const a = () => {
        half(px, py, px + m, py + m, col(i - j));
        half(px, py, px - m, py - m, col(i - j));
      };
      const b = () => {
        half(px, py, px + m, py - m, col(i + j));
        half(px, py, px - m, py + m, col(i + j));
      };
      if (((i % 2) + 2) % 2 === 0) { b(); a(); } else { a(); b(); }
    }
  }
  g.restore();
}

function dots(g, pts, r, color) {
  g.fillStyle = color;
  for (const p of pts) {
    g.beginPath();
    g.arc(p.x, p.y, r, 0, Math.PI * 2);
    g.fill();
  }
}

// --- initials ----------------------------------------------------------------------------------

// Draw the decorated initial of `letter` in a square of S pixels at the canvas origin.
export function drawInitial(ctx, letter, S, style) {
  const r = rng(seedOf(`${style.kind}:${letter}`));
  const a = style.accents;
  const face = style.face;
  ctx.save();
  switch (style.kind) {
    case "rubric": {
      const L = fitLetter(ctx, letter, face, S * 0.06, S * 0.06, S * 0.88, S * 0.88);
      ctx.fillStyle = style.rubric;
      letterShape(ctx, L, S * 0.006);
      // an ivy leaf (hedera), the late antique text ornament, at the letter's foot
      leafShape(ctx, L.box.x + L.box.w + S * 0.02, L.box.y + L.box.h - S * 0.04, -0.4, S * 0.13, a[0] ?? style.rubric, null);
      break;
    }
    case "gilded": {
      const L = fitLetter(ctx, letter, face, S * 0.14, S * 0.12, S * 0.72, S * 0.76);
      const fat = S * 0.045;
      outline(ctx, L, fat, S * 0.008, "#5a2c10");
      inLetter(ctx, S, L, fat, (g) => {
        g.fillStyle = gold(g, 0, 0, S * 0.4, S);
        g.fillRect(0, 0, S, S);
      });
      // the strokes' core in blue enamel, set with small gold rosettes with red hearts
      inCore(ctx, S, L, fat, S * 0.045, (g) => {
        g.fillStyle = a[0];
        g.fillRect(0, 0, S, S);
        const step = S * 0.07;
        for (let y = step / 2, row = 0; y < S; y += step, row++) {
          for (let x = (row % 2 ? step / 2 : 0); x < S; x += step) {
            for (let k = 0; k < 4; k++) leafShape(g, x, y, (k * Math.PI) / 2 + Math.PI / 4, step * 0.36, "#e9c76a", null);
            g.fillStyle = a[2] ?? style.rubric;
            g.beginPath();
            g.arc(x, y, step * 0.09, 0, Math.PI * 2);
            g.fill();
          }
        }
      });
      // leafy sprouts from the letter's top and foot, blue and green in gold outline
      const b = L.box;
      trefoil(ctx, b.x + b.w * 0.18, b.y + S * 0.01, -Math.PI / 2 - 0.5, S * 0.13, a[0], "#b88a2e", S * 0.008);
      trefoil(ctx, b.x + b.w * 0.82, b.y + b.h - S * 0.01, Math.PI / 2 - 0.5, S * 0.13, a[1] ?? a[0], "#b88a2e", S * 0.008);
      break;
    }
    case "interlace": {
      const L = fitLetter(ctx, letter, face, S * 0.15, S * 0.13, S * 0.7, S * 0.74);
      const fat = S * 0.045;
      const ground = style.knotGround ?? "#1b1510";
      outline(ctx, L, fat, S * 0.02, style.outline ?? "#1b1510");
      inLetter(ctx, S, L, fat, (g) => {
        g.fillStyle = ground;
        g.fillRect(0, 0, S, S);
        plait(g, 0, 0, S, S, S * 0.085, a, shade(ground, 0.6));
      });
      // the Insular ring of red-lead dots round the letter
      dots(ctx, contourPoints(S, L, fat, S * 0.05, S * 0.042), S * 0.011, style.dots ?? style.rubric);
      break;
    }
    case "foliate": {
      // a pale green ground dotted red round a pale blue inner ground; vine scrolls; a red letter with gold in its strokes
      const m = S * 0.04;
      ctx.fillStyle = style.rubric;
      ctx.fillRect(m, m, S - 2 * m, S - 2 * m);
      ctx.fillStyle = a[1];
      ctx.fillRect(m + S * 0.01, m + S * 0.01, S - 2 * m - S * 0.02, S - 2 * m - S * 0.02);
      const im = m + S * 0.07;
      dots(ctx, Array.from({ length: 40 }, (_, i) => {
        const t = (i / 40) * 4;
        const side = Math.floor(t);
        const f = t - side;
        const lo = m + S * 0.035;
        const hi = S - m - S * 0.035;
        const span = hi - lo;
        return [{ x: lo + f * span, y: lo }, { x: hi, y: lo + f * span }, { x: hi - f * span, y: hi }, { x: lo, y: hi - f * span }][side];
      }), S * 0.008, style.rubric);
      ctx.fillStyle = a[0];
      ctx.fillRect(im, im, S - 2 * im, S - 2 * im);
      ctx.save();
      ctx.beginPath();
      ctx.rect(im, im, S - 2 * im, S - 2 * im);
      ctx.clip();
      const o = { width: S * 0.018, color: "#e9c76a", line: "#7a3a18", leaf: style.versal ?? a[1], leafLine: "#2a1a0c", leafSize: S * 0.09, trefoil: true, curl: 1.4 };
      vine(ctx, r, S * 0.14, S * 0.88, -Math.PI / 2.6, S * 0.6, 2, { ...o, dir: 1 });
      vine(ctx, r, S * 0.86, S * 0.12, Math.PI - Math.PI / 2.6, S * 0.6, 2, { ...o, dir: 1, leaf: style.rubric });
      ctx.restore();
      const L = fitLetter(ctx, letter, face, S * 0.18, S * 0.16, S * 0.64, S * 0.68);
      const fat = S * 0.04;
      outline(ctx, L, fat, S * 0.016, "#3a1a0c");
      ctx.fillStyle = ctx.strokeStyle = style.rubric;
      letterShape(ctx, L, fat);
      inCore(ctx, S, L, fat, S * 0.03, (g) => {
        g.fillStyle = gold(g, 0, 0, S * 0.5, S);
        g.fillRect(0, 0, S, S);
      });
      break;
    }
    case "flourished": {
      const L = fitLetter(ctx, letter, face, S * 0.2, S * 0.17, S * 0.62, S * 0.66);
      const fat = S * 0.02;
      // blue with red flourishing, the next letter red with blue (by the letter, so it alternates)
      const [body, red] = letter.codePointAt(0) % 2 ? [a[0], style.rubric] : [style.rubric, a[0]];
      const hair = Math.max(1, S * 0.0045);
      // pen flourishing in red: fine lines following the letter at two distances (a thick red
      // stroke cleared by a slightly thinner one in the page colour), small open curls on the
      // outer one, and a long tendril with pearls down the margin
      for (const off of [S * 0.065, S * 0.035]) {
        ctx.lineJoin = "round";
        ctx.font = L.font;
        ctx.strokeStyle = red;
        ctx.lineWidth = (fat + off) * 2 + hair;
        ctx.strokeText(L.letter, L.x, L.y);
        ctx.strokeStyle = style.page;
        ctx.lineWidth = (fat + off) * 2 - hair;
        ctx.strokeText(L.letter, L.x, L.y);
        ctx.fillStyle = style.page;
        ctx.fillText(L.letter, L.x, L.y);
      }
      ctx.strokeStyle = red;
      ctx.lineWidth = hair;
      ctx.lineCap = "round";
      for (const p of contourPoints(S, L, fat, S * 0.065, S * 0.075)) {
        const px = p.x + p.nx * S * 0.028;
        const py = p.y + p.ny * S * 0.028;
        ctx.beginPath();
        ctx.moveTo(p.x, p.y);
        ctx.lineTo(px, py);
        ctx.stroke();
        const side = (Math.round(p.x + p.y) % 2) ? 1 : -1;
        ctx.beginPath();
        ctx.arc(px + p.ny * side * S * 0.012, py - p.nx * side * S * 0.012, S * 0.012, Math.atan2(p.nx * side, -p.ny * side), Math.atan2(p.nx * side, -p.ny * side) + Math.PI * 1.5);
        ctx.stroke();
      }
      const tx = S * 0.07;
      ctx.beginPath();
      ctx.moveTo(tx, S * 0.08);
      for (let y = S * 0.08; y <= S * 0.98; y += S * 0.01) ctx.lineTo(tx + Math.sin(y / (S * 0.045)) * S * 0.012, y);
      ctx.stroke();
      for (let y = S * 0.14, i = 0; y < S * 0.95; y += S * 0.085, i++) {
        const sx = tx + (i % 2 ? 1 : -1) * S * 0.03;
        ctx.beginPath();
        ctx.arc(sx, y, S * 0.016, 0, Math.PI * 1.7);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(sx, y, S * 0.004, 0, Math.PI * 2);
        ctx.fillStyle = red;
        ctx.fill();
      }
      // the letter, with white hairline reserves in its strokes
      inLetter(ctx, S, L, fat, (g) => {
        g.fillStyle = body;
        g.fillRect(0, 0, S, S);
      });
      inCore(ctx, S, L, fat, S * 0.022, (g) => {
        g.fillStyle = "rgba(255, 250, 238, 0.9)";
        g.fillRect(0, 0, S, S);
      });
      inCore(ctx, S, L, fat, S * 0.03, (g) => {
        g.fillStyle = body;
        g.fillRect(0, 0, S, S);
      });
      break;
    }
    case "whitevine": {
      const m = S * 0.03;
      ctx.fillStyle = gold(ctx, 0, 0, S, S);
      ctx.fillRect(m, m, S - 2 * m, S - 2 * m);
      const im = m + S * 0.022;
      const iw = S - 2 * im;
      ctx.save();
      ctx.beginPath();
      ctx.rect(im, im, iw, iw);
      ctx.clip();
      ctx.fillStyle = a[0];
      ctx.fillRect(im, im, iw, iw);
      for (let i = 0; i < 7; i++) {
        ctx.fillStyle = i % 2 ? a[1] : a[2];
        ctx.beginPath();
        ctx.arc(im + r() * iw, im + r() * iw, S * (0.1 + r() * 0.1), 0, Math.PI * 2);
        ctx.fill();
      }
      const o = { width: S * 0.03, color: "#f4efe1", line: "#b9ad92", curl: 1.6 };
      vine(ctx, r, im, im + iw * 0.85, -0.7, S * 0.75, 2, { ...o, dir: 1 });
      vine(ctx, r, im + iw, im + iw * 0.15, Math.PI - 0.7, S * 0.75, 2, { ...o, dir: 1 });
      vine(ctx, r, im + iw * 0.5, im + iw, -Math.PI / 2 + 0.3, S * 0.5, 1, { ...o, dir: -1 });
      // clusters of three small dots on the coloured ground
      for (let i = 0; i < 26; i++) {
        const x = im + r() * iw;
        const y = im + r() * iw;
        ctx.fillStyle = r() < 0.5 ? "#f6f0dc" : "#f2d57a";
        for (const [dx, dy] of [[0, 0], [1, 0], [0.5, 0.85]]) {
          ctx.beginPath();
          ctx.arc(x + dx * S * 0.018, y + dy * S * 0.018, S * 0.006, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      ctx.restore();
      const L = fitLetter(ctx, letter, face, S * 0.2, S * 0.17, S * 0.6, S * 0.66);
      const fat = S * 0.014;
      outline(ctx, L, fat, S * 0.016, "#3b2410");
      inLetter(ctx, S, L, fat, (g) => {
        g.fillStyle = gold(g, 0, 0, S * 0.6, S);
        g.fillRect(0, 0, S, S);
      });
      break;
    }
    case "woodcut": {
      const ink = style.ink;
      ctx.fillStyle = ink;
      ctx.fillRect(0, 0, S, S);
      ctx.strokeStyle = style.page;
      ctx.lineWidth = S * 0.012;
      ctx.strokeRect(S * 0.04, S * 0.04, S * 0.92, S * 0.92);
      ctx.lineWidth = S * 0.005;
      ctx.strokeRect(S * 0.065, S * 0.065, S * 0.87, S * 0.87);
      ctx.save();
      ctx.beginPath();
      ctx.rect(S * 0.07, S * 0.07, S * 0.86, S * 0.86);
      ctx.clip();
      const o = { width: S * 0.012, color: style.page, line: null, leaf: style.page, leafLine: ink, leafSize: S * 0.11, curl: 1.5 };
      vine(ctx, r, S * 0.08, S * 0.92, -0.8, S * 0.62, 2, { ...o, dir: 1 });
      vine(ctx, r, S * 0.92, S * 0.08, Math.PI - 0.8, S * 0.62, 2, { ...o, dir: 1 });
      // the cutter's hatching in the ground
      ctx.strokeStyle = shade(style.page, 0.75);
      ctx.lineWidth = Math.max(1, S * 0.003);
      for (let y = S * 0.08; y < S * 0.93; y += S * 0.022) {
        ctx.beginPath();
        ctx.moveTo(S * 0.07, y);
        ctx.lineTo(S * 0.11, y);
        ctx.moveTo(S * 0.89, y);
        ctx.lineTo(S * 0.93, y);
        ctx.stroke();
      }
      ctx.restore();
      const L = fitLetter(ctx, letter, face, S * 0.2, S * 0.17, S * 0.6, S * 0.66);
      const fat = S * 0.01;
      outline(ctx, L, fat, S * 0.045, ink);
      ctx.fillStyle = ctx.strokeStyle = style.page;
      letterShape(ctx, L, fat);
      ctx.fillStyle = ctx.strokeStyle = ink;
      letterShape(ctx, { ...L, x: L.x + S * 0.012, y: L.y + S * 0.006 }, 0);
      ctx.fillStyle = ctx.strokeStyle = style.page;
      letterShape(ctx, L, 0);
      break;
    }
    case "cinnabar": {
      const L = fitLetter(ctx, letter, face, S * 0.18, S * 0.14, S * 0.64, S * 0.72);
      const fat = S * 0.035;
      const b = L.box;
      const o = { width: S * 0.014, color: style.rubric, line: null, leaf: a[0], leafLine: style.rubric, leafSize: S * 0.1, curl: 1.6, trefoil: true };
      vine(ctx, r, b.x + b.w * 0.5, b.y + S * 0.02, -Math.PI / 2 - 0.4, S * 0.28, 1, { ...o, dir: 1 });
      vine(ctx, r, b.x + b.w * 0.5, b.y + b.h - S * 0.02, Math.PI / 2 - 0.4, S * 0.28, 1, { ...o, dir: 1 });
      outline(ctx, L, fat, S * 0.012, shade(style.rubric, 0.55));
      ctx.fillStyle = ctx.strokeStyle = style.rubric;
      letterShape(ctx, L, fat);
      // a gold hairline down the middle of the strokes, the cinnabar rim left round it
      inCore(ctx, S, L, fat, S * 0.022, (g) => {
        g.fillStyle = a[2] ?? "#d4a43a";
        g.fillRect(0, 0, S, S);
      });
      inCore(ctx, S, L, fat, S * 0.03, (g) => {
        g.fillStyle = style.rubric;
        g.fillRect(0, 0, S, S);
      });
      break;
    }
    default: {
      const L = fitLetter(ctx, letter, face, 0, 0, S, S);
      ctx.fillStyle = style.rubric;
      letterShape(ctx, L, 0);
    }
  }
  ctx.restore();
}

// --- headpieces --------------------------------------------------------------------------------

// The part of a w x h band that the title sits in, under or inside the headpiece: {x, y, w, h}.
export function titleBox(kind, w, h) {
  switch (kind) {
    case "ansata": return { x: w * 0.16, y: h * 0.18, w: w * 0.68, h: h * 0.64 };
    case "pi": return { x: w * 0.1, y: h * 0.36, w: w * 0.8, h: h * 0.62 };
    case "knot": return { x: 0, y: h * 0.38, w, h: h * 0.62 };
    case "zastavka": return { x: w * 0.12, y: h * 0.2, w: w * 0.76, h: h * 0.6 };
    case "fleuron": return { x: 0, y: h * 0.3, w, h: h * 0.52 };
    default: return { x: 0, y: 0, w, h };
  }
}

// Draw the headpiece of a period's first page in a w x h band (no title; titleBox says where it goes).
export function drawHead(g, w, h, style) {
  const r = rng(seedOf(`head:${style.head}`));
  const a = style.accents;
  g.save();
  switch (style.head) {
    case "ansata": {
      // a tabula ansata: a framed panel with a dovetail handle on each side
      const t = titleBox("ansata", w, h);
      g.strokeStyle = style.rubric;
      g.lineWidth = Math.max(1.5, h * 0.03);
      g.beginPath();
      g.rect(t.x, t.y, t.w, t.h);
      for (const s of [-1, 1]) {
        const x = s < 0 ? t.x : t.x + t.w;
        g.moveTo(x, t.y + t.h * 0.3);
        g.lineTo(x + s * t.h * 0.55, t.y + t.h * 0.05);
        g.lineTo(x + s * t.h * 0.55, t.y + t.h * 0.95);
        g.lineTo(x, t.y + t.h * 0.7);
      }
      g.stroke();
      g.lineWidth = Math.max(1, h * 0.012);
      g.strokeRect(t.x + h * 0.05, t.y + h * 0.05, t.w - h * 0.1, t.h - h * 0.1);
      for (const s of [-1, 1]) leafShape(g, w / 2 + s * t.w * 0.56, t.y + t.h / 2, s < 0 ? Math.PI : 0, h * 0.14, a[0] ?? style.rubric, null);
      break;
    }
    case "pi": {
      // a Pi-shaped gold frame filled with flowers on blue
      const bw = Math.min(w, h) * 0.2;
      const top = h * 0.3;
      const draw = (x, y, ww, hh) => {
        g.fillStyle = gold(g, x, y, x + ww, y + hh);
        g.fillRect(x, y, ww, hh);
        g.fillStyle = a[0];
        const p = Math.max(2, bw * 0.16);
        g.fillRect(x + p, y + p, ww - 2 * p, hh - 2 * p);
        const step = (hh - 2 * p) * 1.1;
        const horiz = ww > hh;
        const n = Math.max(1, Math.floor((horiz ? ww : hh) / step));
        for (let i = 0; i < n; i++) {
          const cx = horiz ? x + (i + 0.5) * (ww / n) : x + ww / 2;
          const cy = horiz ? y + hh / 2 : y + (i + 0.5) * (hh / n);
          const s = (Math.min(ww, hh) - 2 * p) * 0.42;
          for (let k = 0; k < 4; k++) leafShape(g, cx, cy, (k * Math.PI) / 2 + Math.PI / 4, s, k % 2 ? a[1] : a[2], "#e9c76a", 1);
          g.fillStyle = "#f6df93";
          g.beginPath();
          g.arc(cx, cy, s * 0.22, 0, Math.PI * 2);
          g.fill();
        }
      };
      draw(w * 0.05, 0, w * 0.9, top);
      draw(w * 0.05, top - 1, bw * 0.6, h - top);
      draw(w * 0.95 - bw * 0.6, top - 1, bw * 0.6, h - top);
      break;
    }
    case "knot": {
      const bh = h * 0.3;
      const ground = style.knotGround ?? "#1b1510";
      g.fillStyle = style.outline ?? ground;
      g.fillRect(w * 0.04, 0, w * 0.92, bh);
      g.fillStyle = ground;
      g.fillRect(w * 0.04 + 3, 3, w * 0.92 - 6, bh - 6);
      plait(g, w * 0.04 + 3, 3, w * 0.92 - 6, bh - 6, bh * 0.5, a, shade(ground, 0.6));
      dots(g, Array.from({ length: Math.floor((w * 0.92) / (bh * 0.25)) }, (_, i) => ({ x: w * 0.04 + (i + 0.5) * bh * 0.25, y: bh + bh * 0.2 })), bh * 0.06, style.dots ?? style.rubric);
      break;
    }
    case "zastavka": {
      // a Rus' headpiece: a frame of knotwork in cinnabar and green round the title, with sprouts
      const t = titleBox("zastavka", w, h);
      const fb = Math.min(t.h * 0.35, h * 0.16);
      const x0 = t.x - fb;
      const y0 = t.y - fb;
      const ww = t.w + 2 * fb;
      const hh = t.h + 2 * fb;
      g.fillStyle = style.page;
      g.fillRect(x0, y0, ww, hh);
      const cols = [style.rubric, a[0]];
      plait(g, x0, y0, ww, fb, fb * 0.75, cols, shade(style.rubric, 0.45));
      plait(g, x0, y0 + hh - fb, ww, fb, fb * 0.75, cols, shade(style.rubric, 0.45));
      plait(g, x0, y0, fb, hh, fb * 0.75, cols, shade(style.rubric, 0.45));
      plait(g, x0 + ww - fb, y0, fb, hh, fb * 0.75, cols, shade(style.rubric, 0.45));
      g.strokeStyle = style.rubric;
      g.lineWidth = 2;
      g.strokeRect(x0, y0, ww, hh);
      for (const s of [-1, 1]) {
        const o = { width: Math.max(1.5, h * 0.015), color: style.rubric, leaf: a[0], leafLine: style.rubric, leafSize: h * 0.12, trefoil: true, curl: 1.5 };
        vine(g, r, s < 0 ? x0 : x0 + ww, y0, s < 0 ? -Math.PI * 0.75 : -Math.PI * 0.25, h * 0.26, 1, { ...o, dir: s });
      }
      break;
    }
    case "fleuron": {
      // a printer's band: a row of flowers between double rules
      const y = h * 0.1;
      g.strokeStyle = style.ink;
      g.lineWidth = Math.max(1, h * 0.012);
      for (const yy of [y, y + h * 0.14]) {
        g.beginPath();
        g.moveTo(w * 0.05, yy);
        g.lineTo(w * 0.95, yy);
        g.stroke();
      }
      const n = Math.max(3, Math.round((w * 0.9) / (h * 0.14)));
      for (let i = 0; i < n; i++) {
        const cx = w * 0.05 + (i + 0.5) * ((w * 0.9) / n);
        const cy = y + h * 0.07;
        for (let k = 0; k < 4; k++) leafShape(g, cx, cy, (k * Math.PI) / 2, h * 0.055, style.ink, null);
      }
      g.lineWidth = Math.max(1, h * 0.008);
      g.beginPath();
      g.moveTo(w * 0.3, h * 0.92);
      g.lineTo(w * 0.7, h * 0.92);
      g.stroke();
      break;
    }
    default:
      break;
  }
  g.restore();
}

// How a period colours its title: "gold", "rubric", "ink" or "alternate" (each letter in turn).
export function titleColour(style) {
  // alternate: red and the versal colour in turn
  return { pi: "gold", gold: "gold", alternate: "alternate", fleuron: "ink" }[style.head] ?? "rubric";
}

// --- text --------------------------------------------------------------------------------------

// Words of `text` set in lines no wider than w: [string].
export function wrap(g, text, w) {
  const words = text.split(/\s+/).filter(Boolean);
  const lines = [];
  let line = "";
  for (const word of words) {
    const next = line ? `${line} ${word}` : word;
    if (line && g.measureText(next).width > w) {
      lines.push(line);
      line = word;
    } else line = next;
  }
  if (line) lines.push(line);
  return lines;
}
