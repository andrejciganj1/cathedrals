// Period lettering: the typefaces of the overlays (settings menu, info panel, period menu, quiz) in
// each period, so the menus read like the lettering of the time (research/topics/lettering.md).
// The font files are subsets of free-licence fonts, renamed "Cathedrals <Name>" (tools/fonts.py);
// fonts/LOCK.json records each one's original, authors, licence and source. A new period adds one
// entry to LETTERING (and, for a new face, one to FACES and a recipe to the lock); a period without
// an entry keeps the plain default. Pure: no DOM.

// Face key (fonts/<key>.woff2, the key in fonts/LOCK.json) -> CSS family.
export const FACES = {
  capitalis: "Cathedrals Capitalis", // Cinzel: Roman inscriptional (square) capitals
  majuscula: "Cathedrals Majuscula", // Uncial Antiqua: uncial and half-uncial book hands
  romanica: "Cathedrals Romanica", // Metamorphous: Romanesque and Gothic letter shapes mixed
  textura: "Cathedrals Textura", // Pirata One: a textura-like blackletter
  florentina: "Cathedrals Florentina", // Marcellus: flared capitals after Roman inscriptions
  humanist: "Cathedrals Humanist", // EB Garamond: a roman descended from the humanist book hand
};

// The plain face for long text and the per-glyph fallback behind every period face (a glyph a face
// lacks is drawn in the next font of the stack).
export const PLAIN = 'Georgia, "Times New Roman", serif';

// Period id -> display: headings and short labels (titles, setting names, section titles, period
// and building names); body: long text and buttons with sentences (absent: PLAIN). scale and
// bodyScale: size factors against the default sizes (the faces differ in width and x-height);
// tracking: letter spacing of the display face in em.
export const LETTERING = {
  early_christian: { display: "capitalis", scale: 0.9, tracking: 0.03 },
  byzantine: { display: "majuscula", scale: 0.92, tracking: 0.01 },
  pre_romanesque: { display: "majuscula", scale: 0.92, tracking: 0.02 },
  romanesque: { display: "romanica", scale: 0.98, tracking: 0.01 },
  gothic: { display: "textura", scale: 1.12, tracking: 0.02 },
  renaissance: { display: "florentina", scale: 1, tracking: 0.03, body: "humanist", bodyScale: 1.1 },
  // Interim (research/topics/lettering.md): Garamond-style roman throughout, until a Baroque face is chosen.
  baroque: { display: "humanist", scale: 1.08, tracking: 0.02, body: "humanist", bodyScale: 1.1 },
  // Protestant: the same Garamond roman, the letter of the printed Bibles and psalm books (a reuse)
  protestant: { display: "humanist", scale: 1.06, tracking: 0.02, body: "humanist", bodyScale: 1.1 },
  // Neoclassical: inscriptions went back to Roman capitals; a transitional or modern roman would suit the text better (open)
  neoclassical: { display: "capitalis", scale: 0.9, tracking: 0.04, body: "humanist", bodyScale: 1.1 },
  // Rus' and Muscovy: the uncial face for now (closest of the faces we have to the Slavonic ustav);
  // research/topics/lettering.md names better candidates (Cormorant Unicase, Forum)
  russian_orthodox: { display: "majuscula", scale: 0.92, tracking: 0.02 },
  // Interim: the period's own sans serifs (Futura, Gill Sans) are not among the faces; the plain roman capitals
  modern: { display: "florentina", scale: 1, tracking: 0.05, body: "humanist", bodyScale: 1.1 },
};

export const fontFile = (key) => `fonts/${key}.woff2`;
const stack = (key) => `"${FACES[key]}", ${PLAIN}`;

// The text face of a period's book (the lectern's pages and the menus opened in the book): its body
// face, else its display face, so all of a book is lettered in the period (owner, 2026-12-17). size: a
// factor against the default body size (the blackletter runs small). Unknown period: null.
export function bookLettering(periodId) {
  const e = LETTERING[periodId];
  if (!e) return null;
  const face = e.body ?? e.display;
  return { face, family: stack(face), size: (e.body ? e.bodyScale ?? 1 : 1) * (face === "textura" ? 1.1 : 1) };
}

// The lettering of a period: the face keys it uses and the CSS custom properties that apply it
// (index.html reads them, with the plain defaults when they are absent). Unknown or no period: null.
export function lettering(periodId) {
  const e = LETTERING[periodId];
  if (!e) return null;
  const faces = [e.display, e.body].filter(Boolean);
  for (const k of faces) if (!FACES[k]) throw new Error(`lettering ${periodId}: unknown face ${k}`);
  return {
    faces,
    vars: {
      "--display-font": stack(e.display),
      "--display-scale": String(e.scale ?? 1),
      "--display-tracking": `${e.tracking ?? 0}em`,
      "--body-font": e.body ? stack(e.body) : PLAIN,
      "--body-scale": String(e.bodyScale ?? 1),
    },
  };
}

// @font-face rules for every face (the browser downloads a file only when text uses its family).
export function fontFaceCss(base = "") {
  return Object.entries(FACES).map(([key, family]) =>
    `@font-face { font-family: "${family}"; src: url("${base}${fontFile(key)}") format("woff2"); ` +
    "font-weight: 400; font-style: normal; font-display: swap; }").join("\n");
}

// Credit lines for a period's faces from fonts/LOCK.json: [{ name, authors, licence, licenceUrl, source }].
const LICENCE_NAMES = { "OFL-1.1": "SIL Open Font License 1.1" };
export function letteringCredits(periodId, lock) {
  const l = lettering(periodId);
  if (!l || !lock?.fonts) return [];
  return l.faces.map((k) => lock.fonts[k]).filter(Boolean).map((f) => ({
    name: f.based_on,
    authors: f.authors,
    licence: LICENCE_NAMES[f.licence] ?? f.licence,
    licenceUrl: f.licence_file,
    source: f.source_page,
  }));
}
