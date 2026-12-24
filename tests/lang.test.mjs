import { test } from "node:test";
import assert from "node:assert/strict";
import { pickLang, nextLang } from "../src/sim/lang.js";
import { LANGS, LANG_CODES } from "../src/text/index.js";
import { readdirSync } from "node:fs";

const CODES = ["en", "hr"];
const ALL = ["en", "hr", "de", "it", "fr"];

test("?lang= wins, then the stored choice, then the browser, then English", () => {
  assert.equal(pickLang({ url: "hr", stored: "en", browser: ["en-GB"] }, CODES), "hr");
  assert.equal(pickLang({ stored: "hr", browser: ["en-GB"] }, CODES), "hr");
  assert.equal(pickLang({ browser: ["de-DE", "hr-HR", "en"] }, CODES), "hr");
  assert.equal(pickLang({ browser: ["de-DE"] }, CODES), "en");
  assert.equal(pickLang({}, CODES), "en");
});
test("unknown or malformed codes are skipped; case does not matter", () => {
  assert.equal(pickLang({ url: "xx", stored: "HR" }, CODES), "hr");
  assert.equal(pickLang({ url: "", stored: null, browser: [undefined, 3] }, CODES), "en");
});
test("nextLang cycles through the codes", () => {
  assert.equal(nextLang("en", CODES), "hr");
  assert.equal(nextLang("hr", CODES), "en");
  assert.equal(nextLang("xx", CODES), "en");
});
test("the game offers English, Croatian, German, Italian and French, in that order", () => {
  assert.deepEqual(LANG_CODES, ALL);
  for (const c of ALL) {
    assert.equal(LANGS[c].META.code, c);
    assert.equal(LANGS[c].META.label, c.toUpperCase());
    if (c !== "en") assert.equal(LANGS[c].META.translationOf, "en");
  }
});
test("German, Italian and French: ?lang=, stored choice and browser region subtags", () => {
  for (const c of ["de", "it", "fr"]) assert.equal(pickLang({ url: c, stored: "hr" }, ALL), c);
  assert.equal(pickLang({ stored: "FR" }, ALL), "fr");
  assert.equal(pickLang({ browser: ["de-CH", "fr-CH"] }, ALL), "de");
  assert.equal(pickLang({ browser: ["es-ES", "it-IT"] }, ALL), "it");
  assert.equal(pickLang({ browser: ["fr-CA"] }, ALL), "fr");
  assert.equal(pickLang({ browser: ["es-ES"] }, ALL), "en");
});
test("L cycles en, hr, de, it, fr and back to en", () => {
  let c = "en";
  const seen = [c];
  for (let i = 0; i < 5; i++) seen.push((c = nextLang(c, ALL)));
  assert.deepEqual(seen, [...ALL, "en"]);
});
test("every language file in src/text is listed in index.js (so it is checked and shipped)", () => {
  const files = readdirSync(new URL("../src/text/", import.meta.url)).filter((f) => f.endsWith(".js") && f !== "index.js");
  assert.deepEqual(files.map((f) => f.slice(0, -3)).sort(), [...LANG_CODES].sort());
});
