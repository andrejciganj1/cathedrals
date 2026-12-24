// The overlay as the open book of the lectern (sim/book.js, ui/illuminate.js): a two-page spread
// in the period's manner, silk ribbons as the tabs between its parts (this church, periods,
// settings), the headpiece and coloured title over the first page and a decorated initial at the
// head of the first paragraph. Long text flows from page to page (CSS columns, one per page) and
// the corners turn the pages (also the arrow keys and Page Up / Page Down, when the page has no
// buttons to move between). The text stays text: the initial's letter is kept for screen readers.
import { el } from "./overlay.js";
import { splitInitial } from "../sim/book.js";
import { drawGround, drawHead, drawInitial, fontsReady, makeCanvas, titleBox, titleColour, GOLD_CSS } from "./illuminate.js";

// One ground tile per period's book (a data URL for the page background).
const grounds = new Map();
function groundUrl(style) {
  const key = style.page + style.paper;
  if (!grounds.has(key)) {
    const c = makeCanvas(512, 512);
    drawGround(c.getContext("2d"), 512, 512, style, 7);
    grounds.set(key, c.toDataURL("image/jpeg", 0.86));
  }
  return grounds.get(key);
}

// The CSS custom properties of the card for a period's book.
export function bookVars(style) {
  return {
    "--page": style.page,
    "--ink": style.ink,
    "--rubric": style.rubric,
    "--accent": style.accents[0] ?? style.rubric,
    "--accent2": style.accents[1] ?? style.rubric,
    "--versal": style.versal ?? style.accents[0] ?? style.rubric,
    "--cover": style.cover,
    "--edge": style.edge,
    "--gold": GOLD_CSS,
    "--ground": `url("${groundUrl(style)}")`,
  };
}

// content: the overlay node (panel, settings, period menu, credits, quiz). opts: { style, faces
// (sim/lettering.js face keys to load before drawing), tabs: [{ id, label, active, onClick }],
// flow (text flows over the pages; else one spread, as the period menu's timeline across both),
// ui (TEXT.ui: turn labels) }. Returns the node; its `ready` promise resolves once drawn.
export function bookSpread(content, { style, faces = [], tabs = [], flow = true, ui = {} }) {
  const root = el("div", "book");
  root.dataset.head = style.head;
  root.dataset.initial = style.kind;
  root.classList.toggle("firstLine", !!style.firstLine);
  root.classList.toggle("endDot", !!style.endDot);
  root.classList.toggle("ruled", !!style.ruled);
  if (tabs.length) {
    const nav = el("nav", "ribbons");
    for (const t of tabs) {
      const b = el("button", t.active ? "ribbon on" : "ribbon", t.label);
      b.type = "button";
      b.setAttribute("aria-pressed", String(!!t.active));
      if (!t.active) b.addEventListener("click", t.onClick);
      nav.appendChild(b);
    }
    root.appendChild(nav);
  }
  const pages = el("div", flow ? "pages flow" : "pages spread");
  pages.appendChild(content);
  root.appendChild(pages);
  root.appendChild(el("div", "gutter"));
  const prev = el("button", "turn prev", "‹");
  const next = el("button", "turn next", "›");
  prev.type = next.type = "button";
  prev.setAttribute("aria-label", ui.pagePrev ?? "Previous page");
  next.setAttribute("aria-label", ui.pageNext ?? "Next page");
  root.append(prev, next);

  // page turning (flow): each step is one spread (the pages' width plus the column gap)
  let spread = 0;
  const step = () => pages.clientWidth + parseFloat(getComputedStyle(pages).columnGap || "0");
  const count = () => Math.max(1, Math.round(pages.scrollWidth / Math.max(1, step())));
  const sync = () => {
    const n = flow ? count() : 1;
    spread = Math.min(spread, n - 1);
    prev.hidden = spread <= 0;
    next.hidden = spread >= n - 1;
  };
  const turn = (d) => {
    if (!flow) return;
    spread = Math.max(0, Math.min(count() - 1, spread + d));
    pages.scrollTo({ left: spread * step(), behavior: "smooth" });
    sync();
  };
  prev.addEventListener("click", (e) => { e.stopPropagation(); turn(-1); });
  next.addEventListener("click", (e) => { e.stopPropagation(); turn(1); });
  const keys = { ArrowLeft: -1, ArrowRight: 1, PageUp: -1, PageDown: 1 };
  const onKey = (e) => {
    if (!root.isConnected) return window.removeEventListener("keydown", onKey);
    if (!(e.code in keys) || (e.code.startsWith("Arrow") && content.querySelector("button.nav"))) return;
    e.preventDefault();
    turn(keys[e.code]);
  };
  window.addEventListener("keydown", onKey);
  // a focused button on a page further on turns there
  pages.addEventListener("focusin", (e) => {
    if (!flow) return;
    const s = Math.floor((e.target.offsetLeft ?? 0) / Math.max(1, step()));
    if (s !== spread) {
      spread = s;
      pages.scrollLeft = s * step();
      sync();
    }
  });

  root.ready = fontsReady([...faces, style.face], content.textContent.slice(0, 300)).then(() => new Promise((res) => {
    requestAnimationFrame(() => {
      illuminate(content, style);
      sync();
      res();
    });
  }));
  window.addEventListener("resize", sync, { once: true });
  return root;
}

// The headpiece and title over the first heading, and the initial of the first paragraph.
function illuminate(content, style) {
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const h1 = content.querySelector("h1");
  if (h1) {
    const colour = titleColour(style);
    h1.classList.add(`title-${colour}`);
    if (colour === "alternate") {
      const text = h1.textContent;
      h1.textContent = "";
      const sr = el("span", "sr", text);
      h1.appendChild(sr);
      [...text].forEach((ch, i) => {
        const s = el("span", `alt${i % 2}`, ch);
        s.setAttribute("aria-hidden", "true");
        h1.appendChild(s);
      });
    }
    const framed = ["ansata", "pi", "knot", "zastavka", "fleuron"].includes(style.head);
    if (framed) {
      const w = h1.parentElement.clientWidth || 400;
      const hh = Math.round(Math.max(90, Math.min(150, w * 0.2)));
      const head = el("div", "bookHead");
      head.style.height = `${hh}px`;
      const c = makeCanvas(w * dpr, hh * dpr);
      c.setAttribute("aria-hidden", "true");
      const g = c.getContext("2d");
      g.scale(dpr, dpr);
      drawHead(g, w, hh, style);
      head.appendChild(c);
      const t = titleBox(style.head, w, hh);
      h1.replaceWith(head);
      head.appendChild(h1);
      Object.assign(h1.style, { position: "absolute", left: `${t.x}px`, top: `${t.y}px`, width: `${t.w}px`, height: `${t.h}px` });
      h1.classList.add("framed");
    }
  }
  const p = content.querySelector("p.body, .quiz h1 + p, p.intro");
  if (!p || p.dataset.initial) return;
  const sp = splitInitial(p.textContent);
  if (!sp) return;
  p.dataset.initial = "1";
  const lh = parseFloat(getComputedStyle(p).lineHeight) || 22;
  const S = Math.round(lh * style.lines + lh * 0.15);
  const box = el("span", "initial");
  box.style.width = box.style.height = `${S}px`;
  box.setAttribute("aria-hidden", "true");
  const c = makeCanvas(S * dpr, S * dpr);
  const g = c.getContext("2d");
  g.scale(dpr, dpr);
  drawInitial(g, sp.letter, S, style);
  box.appendChild(c);
  p.textContent = "";
  p.append(box, document.createTextNode(sp.lead), el("span", "sr", sp.letter), document.createTextNode(sp.rest));
  p.classList.add("opening");
}
