// The book on each lectern (world/book.js) and the book-styled overlay (ui/book.js): the look of a
// period's book and the camera's lean over it. Each period's book is drawn in the manner of its
// time (research/topics/book-illumination.md): page, ink and rubric colours, the kind of decorated
// initial (ui/illuminate.js draws it), the headpiece over the first page, the letter face of the
// initial (a key of sim/lettering.js FACES) and its height in lines, and the number of text
// columns. Pure: no three.js, no DOM.

// kind (initial): rubric (a plain red capital, late antique), gilded (gold with coloured fillings,
// Byzantine), interlace (an outlined letter filled with knotwork and ringed with red dots,
// Insular and Carolingian), foliate (a letter over clambering vine scrolls on a coloured ground,
// Romanesque), flourished (a red and blue split letter with pen flourishing, Gothic), whitevine (a
// gold capital on white vine stems and coloured ground, Italian humanist), woodcut (a white
// letter on a black block with foliage, printed), cinnabar (a red letter sprouting foliage, Rus').
// head: ansata (a tabula ansata round the title), pi (a gold-framed panel of flowers), knot (a
// band of knotwork), alternate (the title's letters in alternating colours), rubric (a red
// title), gold (gold capitals), fleuron (a printed band of flowers and rules), zastavka (a Rus'
// headpiece of knotwork). paper: parchment, purple (a purple-dyed page, written in gold and
// silver) or paper. cover: the binding's colour; edge: the colour of the page edges.
export const BOOKS = {
  early_christian: {
    kind: "rubric", head: "ansata", face: "majuscula", lines: 2, columns: 2, paper: "parchment", firstLine: true,
    page: "#efe3c8", ink: "#2e2419", rubric: "#b8452e", accents: ["#3f5e3a"], cover: "#5b3a22", edge: "#e3d6b4",
  },
  // the middle Byzantine book (a cream page under a floral-and-petal headpiece), not the purple codex
  byzantine: {
    kind: "gilded", head: "pi", face: "majuscula", lines: 3, columns: 2, paper: "parchment",
    page: "#f1e6cf", ink: "#2a1f17", rubric: "#a8322d", accents: ["#2f4f9a", "#3c7a5a", "#a8322d"], cover: "#6b1f2a", edge: "#e6d7b0",
  },
  // knot: the knotwork's strands (gold and silver) and ground (a purple band); outline: the letter's
  pre_romanesque: {
    kind: "interlace", head: "knot", face: "majuscula", lines: 5, columns: 2, paper: "parchment",
    page: "#eee2c6", ink: "#2b2118", rubric: "#c0392b", accents: ["#d1a83a", "#c4c7cc"], knotGround: "#4e2238", outline: "#c0392b",
    dots: "#d4572a", cover: "#4a2f1d", edge: "#e0d0a8",
  },
  // accents: pale blue inner ground, pale green outer ground; versal: the second colour of the small capitals
  romanesque: {
    kind: "foliate", head: "alternate", face: "romanica", lines: 6, columns: 2, paper: "parchment",
    page: "#efe2c4", ink: "#2a2017", rubric: "#b23a2a", accents: ["#8fa9c9", "#9cb79a", "#2f4f9a"], versal: "#3f7d4f",
    cover: "#5a2c1c", edge: "#e4d4ad",
  },
  gothic: {
    kind: "flourished", head: "rubric", face: "majuscula", lines: 3, columns: 2, paper: "parchment", redRuling: true,
    page: "#f2e8d2", ink: "#1f1a16", rubric: "#c0392b", accents: ["#2b4fa0", "#c0392b"], cover: "#6a2418", edge: "#e9dcbc",
  },
  renaissance: {
    kind: "whitevine", head: "gold", face: "florentina", lines: 5, columns: 1, paper: "parchment", firstLine: true,
    page: "#f5ecd9", ink: "#2a211a", rubric: "#b8402f", accents: ["#2e56a6", "#3f7d4f", "#b83a32"], cover: "#7a3b1e", edge: "#ece0c2",
  },
  // ruled: the page's text within a ruled frame (a printed missal)
  baroque: {
    kind: "woodcut", head: "fleuron", face: "humanist", lines: 4, columns: 2, paper: "paper", ruled: true,
    page: "#efe8d8", ink: "#151312", rubric: "#b3261e", accents: [], cover: "#3c2a1e", edge: "#d9a22e",
  },
  // a printed book in black only, as the Bible or psalm book on the precentor's desk
  protestant: {
    kind: "woodcut", head: "fleuron", face: "humanist", lines: 4, columns: 2, paper: "paper", ruled: true,
    page: "#efe9db", ink: "#151312", rubric: "#151312", accents: [], cover: "#2c211a", edge: "#d8cbb0",
  },
  // a plain printed book: the Baroque missal's page without its colours (the look is ours, no source yet)
  neoclassical: {
    kind: "rubric", head: "ansata", face: "capitalis", lines: 2, columns: 1, paper: "paper", ruled: true,
    page: "#f3eee2", ink: "#161514", rubric: "#7a2a22", accents: ["#5b6b58"], cover: "#2f4236", edge: "#d9c48a",
  },
  // endDot: a large red dot at the end of each paragraph (verse ends)
  russian_orthodox: {
    kind: "cinnabar", head: "zastavka", face: "majuscula", lines: 4, columns: 2, paper: "parchment", endDot: true,
    page: "#efe4c9", ink: "#231b15", rubric: "#d0452b", accents: ["#3c7a5a", "#d0452b", "#e2c35a"], cover: "#4e2218", edge: "#e2d2aa",
  },
  // a printed missal of about 1965: black and red on white paper, no ornament
  modern: {
    kind: "rubric", head: "rubric", face: "florentina", lines: 2, columns: 2, paper: "paper",
    page: "#f4f1e8", ink: "#171615", rubric: "#b8281e", accents: ["#b8281e"], cover: "#7c1f1c", edge: "#b8281e",
  },
};

// The book of a period; a period without one gets the plain parchment book of the Romanesque.
export function bookStyle(periodId) {
  return BOOKS[periodId] ?? BOOKS.romanesque;
}

// The first letter of a text that an initial can carry (a letter or digit, after any opening
// quotes or brackets), the text before it and the rest after it: { lead, letter, rest }, or null.
export function splitInitial(text) {
  const m = /^([^\p{L}\p{N}]*)([\p{L}\p{N}])([\s\S]*)$/u.exec(text ?? "");
  if (!m) return null;
  return { lead: m[1], letter: m[2], rest: m[3] };
}

// Small deterministic random numbers (mulberry32): the same initial is drawn the same every time.
export function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export function seedOf(text) {
  let h = 2166136261;
  for (const ch of text) h = Math.imul(h ^ ch.codePointAt(0), 16777619);
  return h >>> 0;
}

// Where the eye goes to read the book: `dist` metres out along the desk's normal from the book's
// centre, looking straight at it. The desk slopes up toward +x (east) by `tilt` radians, so the
// reader stands on its west side facing east (yaw -pi/2; yaw 0 faces -z). Returns {x, y, z, yaw, pitch}.
export function readingPose(center, tilt, dist) {
  const [cx, cy, cz] = center;
  const nx = -Math.sin(tilt);
  const ny = Math.cos(tilt);
  return { x: cx + nx * dist, y: cy + ny * dist, z: cz, yaw: -Math.PI / 2, pitch: -Math.atan2(ny, -nx) };
}

// Smoothstep easing of t in [0, 1].
export const ease = (t) => {
  const c = Math.min(1, Math.max(0, t));
  return c * c * (3 - 2 * c);
};

// A pose between a and b ({x, y, z, yaw, pitch}) at eased fraction t; yaw turns the short way.
export function lerpPose(a, b, t) {
  const k = ease(t);
  let dy = (b.yaw - a.yaw) % (2 * Math.PI);
  if (dy > Math.PI) dy -= 2 * Math.PI;
  if (dy < -Math.PI) dy += 2 * Math.PI;
  const mix = (p, q) => p + (q - p) * k;
  return { x: mix(a.x, b.x), y: mix(a.y, b.y), z: mix(a.z, b.z), yaw: a.yaw + dy * k, pitch: mix(a.pitch, b.pitch) };
}

// The open book's size on screen when leaned in: the overlay's book is laid over it. A spread of
// aspect `aspect` (width / height) fills `cover` of the screen's width, unless that would be taller
// than `tall` of its height. Returns { w, h, frac } (CSS pixels, frac = w / vw).
export function bookFrame(vw, vh, aspect, cover, tall = 0.86) {
  const w = Math.min(cover * vw, tall * vh * aspect);
  return { w, h: w / aspect, frac: w / vw };
}

// The eye's distance from a book `width` metres wide so that it fills `frac` of a view `hfov`
// radians wide, kept within [min, max].
export function fitDistance(width, hfov, frac, min, max) {
  const d = width / 2 / (Math.tan(hfov / 2) * Math.max(1e-3, frac));
  return Math.min(max, Math.max(min, d));
}
