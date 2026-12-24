import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { FACES, LETTERING, PLAIN, lettering, fontFaceCss, letteringCredits, fontFile } from "../src/sim/lettering.js";
import { checkFonts, woff2Tables, cmapCodepoints, inRanges, requiredChars } from "../tools/fonts_check.mjs";
import { shellPaths } from "../tools/pwa.mjs";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const lock = JSON.parse(readFileSync(join(root, "fonts/LOCK.json"), "utf8"));

test("the font lock passes its check (licences, hashes, licence files, glyph coverage)", () => {
  assert.deepEqual(checkFonts(root), []);
});

test("every built period of the game has a lettering entry", () => {
  // Planned periods (periods.json "planned": true) get their entry when their church is switched on.
  const periods = JSON.parse(readFileSync(join(root, "src/world/periods.json"), "utf8")).periods;
  for (const p of periods.filter((q) => !q.planned)) assert.ok(LETTERING[p.id], `no lettering for ${p.id}`);
});

test("lettering: faces and CSS properties of a period, null for none", () => {
  const g = lettering("gothic");
  assert.deepEqual(g.faces, ["textura"]);
  assert.equal(g.vars["--display-font"], `"Cathedrals Textura", ${PLAIN}`);
  assert.equal(g.vars["--body-font"], PLAIN);
  assert.equal(g.vars["--display-scale"], "1.12");
  const r = lettering("renaissance");
  assert.deepEqual(r.faces, ["florentina", "humanist"]);
  assert.equal(r.vars["--body-font"], `"Cathedrals Humanist", ${PLAIN}`);
  assert.equal(lettering(null), null);
  assert.equal(lettering("no_such_period"), null);
});

test("fontFaceCss declares every face once, lazily (font-display: swap)", () => {
  const css = fontFaceCss("./");
  for (const [k, family] of Object.entries(FACES)) {
    assert.equal(css.split(`font-family: "${family}"`).length, 2);
    assert.ok(css.includes(`url("./${fontFile(k)}")`));
  }
  assert.equal(css.split("font-display: swap").length - 1, Object.keys(FACES).length);
});

test("letteringCredits names the originals of a period's faces", () => {
  const c = letteringCredits("renaissance", lock);
  assert.deepEqual(c.map((x) => x.name), ["Marcellus", "EB Garamond"]);
  assert.equal(c[0].licence, "SIL Open Font License 1.1");
  assert.equal(c[0].licenceUrl, "fonts/licences/Marcellus-OFL.txt");
  assert.deepEqual(letteringCredits("gothic", null), []);
  assert.deepEqual(letteringCredits(null, lock), []);
});

test("WOFF2 cmap: the subset covers Croatian, German, Italian and French letters", () => {
  const cps = cmapCodepoints(woff2Tables(readFileSync(join(root, "fonts/textura.woff2"))).cmap);
  for (const ch of "čćđšžĐäöüßàèéìòùçœ«»") assert.ok(cps.has(ch.codePointAt(0)), ch);
  assert.ok(!cps.has(0x0416)); // Ж: Cyrillic is not in the subset
  assert.throws(() => woff2Tables(Buffer.from("not a font at all, not even close to 48 bytes long....")), /WOFF2/);
});

test("required characters: the fixed set plus the text files' characters inside the subset", () => {
  const need = requiredChars(root, lock.subset);
  for (const ch of "Đđ«»ß ") assert.ok(need.has(ch.codePointAt(0)), ch);
  assert.ok(!need.has(0x2715)); // ✕ of a hint: outside the subset, drawn by the system font
  const r = inRanges("U+0020-007E,U+00A0");
  assert.ok(r(0x41) && r(0xa0) && !r(0xa1));
});

test("the fonts are part of the service worker shell (precached, offline)", () => {
  const files = ["index.html", ...Object.keys(FACES).map(fontFile), "fonts/LOCK.json", "fonts/licences/Cinzel-OFL.txt"];
  const shell = shellPaths(files);
  for (const f of files) assert.ok(shell.includes(f), f);
});
