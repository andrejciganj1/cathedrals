// audio/LOCK.json: every period has music, every track is recorded with its source and licence,
// every shipped file is listed, and the files stay small (mono AAC, see research/topics/music.md).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync, statSync } from "node:fs";
import { createHash } from "node:crypto";

const root = new URL("../", import.meta.url);
const lock = JSON.parse(readFileSync(new URL("audio/LOCK.json", root), "utf8"));
// Built periods only: a planned one (still being built) gets its playlist with its church.
const periods = JSON.parse(readFileSync(new URL("src/world/periods.json", root), "utf8")).periods.filter((p) => !p.planned);
const tracks = Object.values(lock.tracks).flat();

test("every period has a playlist and every playlist belongs to a period", () => {
  const ids = periods.map((p) => p.id);
  for (const id of ids) assert.ok(lock.tracks[id]?.length, `no music for ${id}`);
  for (const id of Object.keys(lock.tracks)) assert.ok(ids.includes(id), `music for unknown period ${id}`);
});

test("every track records title, performer, licence, source, conversion and checksum", () => {
  for (const t of tracks) {
    for (const k of ["file", "title", "performer", "license", "licenseUrl", "source", "conversion", "sha256"]) {
      assert.ok(typeof t[k] === "string" && t[k].length, `${t.file}: ${k} missing`);
    }
    assert.match(t.source, /^https:\/\//);
    assert.match(t.licenseUrl, /^https:\/\/creativecommons\.org\//);
    assert.ok(!/NC|ND/.test(t.license), `${t.file}: non-commercial or no-derivatives licence`);
    assert.ok(!/—/.test(t.title + t.performer), `${t.file}: em dash in player-visible credit`);
  }
});

test("shipped files match the lock: listed, present, unchanged and small", () => {
  const files = readdirSync(new URL("audio/", root)).filter((f) => f.endsWith(".m4a")).sort();
  // a recording shared by two periods is listed in both playlists with the same entry, shipped once
  const byFile = new Map();
  for (const t of tracks) {
    if (byFile.has(t.file)) assert.deepEqual(t, byFile.get(t.file), `${t.file}: entries differ between playlists`);
    byFile.set(t.file, t);
  }
  assert.deepEqual(files, [...byFile.keys()].sort());
  for (const t of byFile.values()) {
    const buf = readFileSync(new URL(`audio/${t.file}`, root));
    assert.equal(createHash("sha256").update(buf).digest("hex"), t.sha256, `${t.file}: sha256 differs from the lock`);
    // 48 kbps mono: about 6 kB per second; 8 minutes is the longest track
    assert.ok(statSync(new URL(`audio/${t.file}`, root)).size < 3.2e6, `${t.file}: over 3.2 MB`);
  }
});
