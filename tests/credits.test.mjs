// Asset credits: sim/credits.js against the shape tools/cc0.py credits writes, and the committed
// src/world/credits.json (periods that exist, complete entries, no em dash in player-visible text).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { assetCredits, creditSections } from "../src/sim/credits.js";

const root = new URL("../", import.meta.url);
const read = (p) => JSON.parse(readFileSync(new URL(p, root), "utf8"));

const DATA = {
  periods: {
    romanesque: [
      { title: "Altar frontal", authors: ["A. Weaver", "B. Dyer"], licence: "CC BY-SA 4.0",
        licenceUrl: "https://creativecommons.org/licenses/by-sa/4.0/", source: "https://example.org/a", shareAlike: true },
      { title: "Wall hanging", authors: ["C. Scanner"], licence: "CC BY 4.0",
        licenceUrl: "https://creativecommons.org/licenses/by/4.0/", source: "https://example.org/b", shareAlike: false },
    ],
    gothic: [
      { title: "Wall hanging", authors: ["C. Scanner"], licence: "CC BY 4.0",
        licenceUrl: "https://creativecommons.org/licenses/by/4.0/", source: "https://example.org/b", shareAlike: false },
    ],
  },
};

test("a period's credits, authors joined, share-alike flagged", () => {
  const r = assetCredits("romanesque", DATA);
  assert.deepEqual(r.list.map((c) => c.title), ["Altar frontal", "Wall hanging"]);
  assert.equal(r.list[0].authors, "A. Weaver, B. Dyer");
  assert.equal(r.list[0].licence, "CC BY-SA 4.0");
  assert.equal(r.shareAlike, true);
  assert.equal(assetCredits("gothic", DATA).shareAlike, false);
});

test("no credits for a period without such assets, or without the file", () => {
  assert.deepEqual(assetCredits("baroque", DATA), { list: [], shareAlike: false });
  assert.deepEqual(assetCredits("baroque", null), { list: [], shareAlike: false });
  assert.deepEqual(assetCredits("baroque", {}), { list: [], shareAlike: false });
});

test("the committed credits name known periods and complete entries", () => {
  const data = read("src/world/credits.json");
  const ids = read("src/world/periods.json").periods.map((p) => p.id);
  for (const [id, list] of Object.entries(data.periods)) {
    assert.ok(ids.includes(id), `credits for unknown period ${id}`);
    assert.ok(list.length, `${id}: empty credit list`);
    for (const e of list) {
      for (const k of ["title", "licence", "licenceUrl", "source"]) assert.ok(typeof e[k] === "string" && e[k].length, `${id}: ${k} missing`);
      assert.ok(e.authors.length, `${id}: ${e.title} has no authors`);
      assert.match(e.source, /^https:\/\//);
      assert.match(e.licenceUrl, /^https:\/\/creativecommons\.org\/(licenses\/by(-nc)?(-sa)?|publicdomain\/(mark|zero))\//);
      assert.equal(e.shareAlike, /-SA/.test(e.licence));
      assert.ok(!/—/.test(e.title + e.authors.join("")), `${id}: em dash in player-visible credit`);
    }
  }
});

test("the credits page lists every kind of work, music per period, fonts sorted", () => {
  const works = {
    artworks: [{ title: "The Vision", authors: ["P. Painter"], date: "1620", licence: "Public domain",
      licenceUrl: "https://creativecommons.org/publicdomain/mark/1.0/", source: "https://example.org/v", provider: "Wikimedia Commons" }],
    sculpture: [],
    materials: [{ title: "Church Bricks 02", authors: ["R"], date: "", licence: "CC0 1.0", licenceUrl: "u", source: "s", provider: "Poly Haven" }],
    people: [],
  };
  const audio = { tracks: { gothic: [{ title: "Chant", performer: "Choir", license: "Public domain", licenseUrl: "l", source: "m" }] } };
  const fonts = { fonts: {
    b: { based_on: "Uncial", authors: "U", licence: "OFL-1.1", licence_file: "fonts/licences/U.txt", source_page: "p" },
    a: { based_on: "Cinzel", authors: "N", licence: "OFL-1.1", licence_file: "fonts/licences/C.txt", source_page: "q" },
  } };
  const s = creditSections(works, audio, fonts, (id) => id.toUpperCase());
  assert.deepEqual(s.map((x) => x.id), ["artworks", "music", "materials", "lettering"]);
  assert.equal(s[0].items[0].detail, "P. Painter, 1620, Wikimedia Commons");
  assert.equal(s[1].name, "GOTHIC");
  assert.equal(s[2].items[0].detail, "R, Poly Haven");
  assert.deepEqual(s[3].items.map((i) => i.title), ["Cinzel", "Uncial"]);
  assert.equal(s[3].items[0].licence, "SIL Open Font License 1.1");
});

test("the credits page without its data shows nothing rather than failing", () => {
  assert.deepEqual(creditSections(null, null, null), []);
});

test("the committed works and locks make a complete page", () => {
  const s = creditSections(read("src/world/credits.json").works, read("audio/LOCK.json"), read("fonts/LOCK.json"));
  for (const id of ["artworks", "sculpture", "music", "materials", "people", "lettering"]) {
    assert.ok(s.some((x) => x.id === id), id);
  }
  for (const sec of s) for (const i of sec.items) {
    assert.ok(i.title && i.source && i.licence, JSON.stringify(i));
    assert.ok(!JSON.stringify(i).includes("—"), JSON.stringify(i));
  }
});
