// The open book on a lectern's desk, drawn in its period's manner (sim/book.js BOOKS,
// ui/illuminate.js): a leather binding, two page blocks and two curved pages whose canvas
// textures carry the period's text (the era's panel and examples, in the current language) with
// its headpiece, title and decorated initial. The book lies in the desk's frame (the desk slopes
// up toward the east); `pose(dist)` gives the eye's reading pose over it (sim/book.js readingPose).
import * as THREE from "three";
import { TUNING } from "../tuning.js";
import { applySkyLight } from "./ground.js";
import { bookStyle, readingPose, splitInitial } from "../sim/book.js";
import { LETTERING, bookLettering } from "../sim/lettering.js";
import { drawGround, drawHead, drawInitial, fontOf, fontsReady, makeCanvas, titleBox, titleColour, wrap, GOLD_CSS } from "../ui/illuminate.js";

// Page canvas in pixels (a page is TUNING.book.page metres: [along the slope, across]).
const PX = 1100;

// The height of a page over the cover at s (0 at the spine, 1 at the outer edge): it dips into the
// gutter at the spine and arches over its block.
function profile(s, lift) {
  const arch = Math.sin((Math.PI / 2) * Math.min(1, s / 0.55));
  return lift * (0.25 + 0.75 * arch) - lift * 0.15 * Math.max(0, (s - 0.55) / 0.45) ** 2;
}

// The page block's edges under a page: strips from the page's outline down to the cover along the
// head, the foot and the outer edge (seen as the stack of leaves).
function edgeGeometry(L, W, side, lift) {
  const pos = [];
  const quad = (a, b) => { // a, b: [x, y, z] on top; down to y = 0
    pos.push(...a, a[0], 0, a[2], ...b, ...b, a[0], 0, a[2], b[0], 0, b[2]);
  };
  const n = 18;
  for (const x of [-L / 2, L / 2]) {
    for (let i = 0; i < n; i++) {
      const s0 = i / n;
      const s1 = (i + 1) / n;
      quad([x, profile(s0, lift), side * W * s0], [x, profile(s1, lift), side * W * s1]);
    }
  }
  const y = profile(1, lift);
  quad([-L / 2, y, side * W], [L / 2, y, side * W]);
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("uv", new THREE.Float32BufferAttribute(new Float32Array((pos.length / 3) * 2), 2));
  g.computeVertexNormals();
  return g;
}

// A curved page: across from the spine (z = 0) to z = side * W, along the slope x from -L/2 (foot)
// to +L/2 (head), at the height of profile().
function pageGeometry(L, W, side, lift) {
  const nu = 18;
  const nv = 2;
  const pos = [];
  const uv = [];
  const idx = [];
  for (let j = 0; j <= nv; j++) {
    const x = -L / 2 + (L * j) / nv;
    for (let i = 0; i <= nu; i++) {
      const u = i / nu; // left to right as the reader sees it
      const z = side < 0 ? -W + W * u : W * u;
      pos.push(x, profile(Math.abs(z) / W, lift), z);
      uv.push(u, j / nv);
    }
  }
  for (let j = 0; j < nv; j++) {
    for (let i = 0; i < nu; i++) {
      const a = j * (nu + 1) + i;
      idx.push(a, a + 1, a + nu + 1, a + 1, a + nu + 2, a + nu + 1);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

// Lay out and draw both pages. content: { title, paras: [string], examplesTitle, examples: [{ name,
// place, facts: [string] }] }.
export function drawPages(canvases, style, periodId, content) {
  const textFace = bookLettering(periodId)?.face ?? null;
  const headFace = LETTERING[periodId]?.display ?? null;
  const [W, H] = [canvases[0].width, canvases[0].height];
  const gs = canvases.map((c) => c.getContext("2d"));
  gs.forEach((g, i) => drawGround(g, W, H, style, 11 + i));
  const size = Math.round(W * 0.027 * (bookLettering(periodId)?.size ?? 1));
  const lh = Math.round(size * 1.32);
  const top = H * 0.085;
  const bottom = H * 0.86;
  // inner margin narrower than the outer, as in a written book (left page: inner on the right)
  const frame = (p) => (p === 0 ? { x: W * 0.13, w: W * 0.8 } : { x: W * 0.07, w: W * 0.8 });
  const cols = style.columns;
  const gap = W * 0.045;
  const colW = (p) => (frame(p).w - gap * (cols - 1)) / cols;
  const colX = (p, c) => frame(p).x + c * (colW(p) + gap);
  const hh = H * 0.15; // the headpiece and title over the first page
  const topOf = (p) => (p === 0 ? top + hh + lh * 0.6 : top);
  const cur = { p: 0, c: 0, y: topOf(0) };
  const advance = (h) => {
    if (cur.p >= gs.length) return false;
    if (cur.y + h <= bottom) return true;
    cur.c += 1;
    if (cur.c >= cols) {
      cur.c = 0;
      cur.p += 1;
    }
    cur.y = topOf(cur.p);
    return cur.p < gs.length;
  };
  // ruling: the faint pricked lines the scribe wrote on
  if (style.paper !== "paper") {
    gs.forEach((g, p) => {
      g.strokeStyle = style.redRuling ? "rgba(190, 60, 40, 0.14)" : "rgba(120, 90, 50, 0.08)";
      g.lineWidth = 1;
      for (let c = 0; c < cols; c++) {
        for (let y = topOf(p) + lh * 0.25; y < bottom; y += lh) {
          g.beginPath();
          g.moveTo(colX(p, c), y);
          g.lineTo(colX(p, c) + colW(p), y);
          g.stroke();
        }
      }
    });
  }
  // a printed page: the text block within a ruled frame
  if (style.ruled) {
    gs.forEach((g, p) => {
      const f = frame(p);
      g.strokeStyle = style.ink;
      for (const [d, lw] of [[W * 0.018, 2.5], [W * 0.026, 1]]) {
        g.lineWidth = lw;
        g.strokeRect(f.x - d, top - d, f.w + 2 * d, bottom - top + 2 * d);
      }
    });
  }
  // headpiece and title across the first page's text block
  const g0 = gs[0];
  const f0 = frame(0);
  g0.save();
  g0.translate(f0.x, top);
  drawHead(g0, f0.w, hh, style);
  g0.restore();
  const tb = titleBox(style.head, f0.w, hh);
  g0.font = fontOf(headFace ?? textFace, Math.round(Math.min(tb.h * 0.62, (tb.w / Math.max(6, content.title.length)) * 1.7)));
  g0.textAlign = "center";
  g0.textBaseline = "middle";
  const tx = f0.x + tb.x + tb.w / 2;
  const ty = top + tb.y + tb.h / 2;
  const colour = titleColour(style);
  if (colour === "alternate") {
    const letters = [...content.title];
    const total = g0.measureText(content.title).width;
    let x = tx - total / 2;
    g0.textAlign = "left";
    letters.forEach((ch, i) => {
      g0.fillStyle = i % 2 ? style.versal ?? style.accents[0] : style.rubric;
      g0.fillText(ch, x, ty);
      x += g0.measureText(ch).width;
    });
  } else {
    if (colour === "gold") {
      const gr = g0.createLinearGradient(0, ty - 30, 0, ty + 30);
      gr.addColorStop(0, "#b88a2e");
      gr.addColorStop(0.5, "#f2d27a");
      gr.addColorStop(1, "#9a6a1a");
      g0.fillStyle = gr;
    } else g0.fillStyle = colour === "ink" ? style.ink : style.rubric;
    g0.fillText(content.title, tx, ty);
  }
  g0.textAlign = "left";
  g0.textBaseline = "alphabetic";

  const setText = (g) => {
    g.font = fontOf(textFace, size);
    g.fillStyle = style.ink;
  };
  // the paragraphs; the first opens with the decorated initial
  content.paras.forEach((text, n) => {
    let rest = text;
    let drop = 0;
    if (n === 0) {
      const sp = splitInitial(text);
      if (sp) {
        drop = style.lines;
        rest = sp.lead + sp.rest;
        const S = lh * drop + size * 0.2;
        if (!advance(S)) return;
        const g = gs[cur.p];
        g.save();
        g.translate(colX(cur.p, cur.c) - S * 0.06, cur.y - size * 0.15);
        drawInitial(g, sp.letter, S, style);
        g.restore();
      }
    }
    const g = gs[Math.min(cur.p, gs.length - 1)];
    setText(g);
    const S = lh * drop + size * 0.2;
    const narrow = colW(cur.p) - S - size * 0.4;
    // the lines beside the initial are narrower
    const first = drop ? wrap(g, rest, narrow) : [];
    const beside = first.slice(0, drop);
    const after = drop ? first.slice(drop).join(" ") : rest;
    let firstLine = n === 0 && style.firstLine;
    const ink = (gg) => {
      gg.fillStyle = firstLine ? style.rubric : style.ink;
      firstLine = false;
    };
    for (const line of beside) {
      if (!advance(lh)) return;
      const gg = gs[cur.p];
      setText(gg);
      ink(gg);
      gg.fillText(line, colX(cur.p, cur.c) + S + size * 0.3, cur.y + size);
      cur.y += lh;
    }
    const lines = wrap(g, after, colW(cur.p));
    lines.forEach((line, i) => {
      if (!advance(lh)) return;
      const gg = gs[cur.p];
      setText(gg);
      ink(gg);
      gg.fillText(line, colX(cur.p, cur.c), cur.y + size);
      // a large red dot at the paragraph's end (Rus' books, at verse ends)
      if (style.endDot && i === lines.length - 1) {
        gg.fillStyle = style.rubric;
        gg.beginPath();
        gg.arc(colX(cur.p, cur.c) + gg.measureText(line).width + size * 0.45, cur.y + size * 0.72, size * 0.2, 0, Math.PI * 2);
        gg.fill();
      }
      cur.y += lh;
    });
    cur.y += lh * 0.35;
  });
  // the examples, each under a red heading (a rubric)
  if (content.examples?.length && advance(lh * 2)) {
    const g = gs[cur.p];
    g.font = fontOf(headFace ?? textFace, Math.round(size * 1.15));
    g.fillStyle = style.rubric;
    g.fillText(content.examplesTitle ?? "", colX(cur.p, cur.c), cur.y + size);
    cur.y += lh * 1.4;
  }
  for (const ex of content.examples ?? []) {
    if (!advance(lh * 2)) break;
    let g = gs[cur.p];
    g.font = fontOf(headFace ?? textFace, Math.round(size * 1.05));
    g.fillStyle = style.rubric;
    g.fillText(ex.name, colX(cur.p, cur.c), cur.y + size);
    cur.y += lh;
    for (const fact of ex.facts) {
      g = gs[Math.min(cur.p, gs.length - 1)];
      setText(g);
      for (const line of wrap(g, fact, colW(cur.p))) {
        if (!advance(lh)) return;
        const gg = gs[cur.p];
        setText(gg);
        gg.fillText(line, colX(cur.p, cur.c), cur.y + size);
        cur.y += lh;
      }
    }
    cur.y += lh * 0.4;
  }
}

// Build the book on a lectern group. desk: { center: [x, y, z] (local, the desk's top centre),
// tilt (radians) }. light: wraps each new material for the light it stands in (default the outdoor
// sky level; world/lectern.js passes the baked-interior one). Returns { group, pose(dist) (world
// reading pose), setContent(content) }.
export function createBook(lectern, desk, periodId, light = applySkyLight) {
  const B = TUNING.book;
  const style = bookStyle(periodId);
  const frame = new THREE.Group();
  frame.name = "book";
  frame.position.set(...desk.center);
  frame.rotation.z = desk.tilt;
  const [L, W] = B.page;
  const mat = (o) => light(new THREE.MeshStandardMaterial({ roughness: 0.85, metalness: 0, ...o }));
  const color = (hex) => new THREE.Color(hex);
  const cover = new THREE.Mesh(new THREE.BoxGeometry(L + 0.03, 0.012, 2 * W + 0.04), mat({ color: color(style.cover), roughness: 0.7 }));
  cover.position.y = 0.006;
  const edge = mat({ color: color(style.edge), side: THREE.DoubleSide });
  const parts = [cover];
  for (const side of [-1, 1]) {
    const block = new THREE.Mesh(edgeGeometry(L, W * 0.995, side, B.block + 0.004), edge);
    block.position.y = 0.012;
    parts.push(block);
  }
  const canvases = [makeCanvas(PX * (W / L), PX), makeCanvas(PX * (W / L), PX)];
  const textures = canvases.map((c) => {
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 8;
    return t;
  });
  const pageMats = textures.map((t) => mat({ map: t, roughness: 0.9 }));
  [-1, 1].forEach((side, i) => {
    const m = new THREE.Mesh(pageGeometry(L, W, side, B.block + 0.004), pageMats[i]);
    m.position.y = 0.012;
    parts.push(m);
  });
  for (const m of parts) {
    m.castShadow = true;
    m.receiveShadow = true;
    frame.add(m);
  }
  lectern.add(frame);
  // until the faces arrive the pages are blank parchment
  canvases.forEach((c, i) => drawGround(c.getContext("2d"), c.width, c.height, style, 11 + i));
  textures.forEach((t) => (t.needsUpdate = true));

  let drawn = null;
  async function setContent(content) {
    drawn = content;
    const l = LETTERING[periodId];
    await fontsReady([l?.display, l?.body, style.face], content.title + content.paras.join(" ").slice(0, 400));
    if (drawn !== content) return;
    drawPages(canvases, style, periodId, content);
    textures.forEach((t) => (t.needsUpdate = true));
  }

  function pose(dist) {
    frame.updateWorldMatrix(true, false);
    const c = new THREE.Vector3(0, 0.012 + B.block, 0).applyMatrix4(frame.matrixWorld);
    return readingPose([c.x, c.y, c.z], desk.tilt, dist);
  }
  return { group: frame, style, pose, setContent, gold: GOLD_CSS };
}
