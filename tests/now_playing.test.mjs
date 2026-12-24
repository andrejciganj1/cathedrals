import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { nowPlayingText } from "../src/ui/hud.js";
import { LANGS, LANG_CODES } from "../src/text/index.js";

const lock = JSON.parse(readFileSync(new URL("../audio/LOCK.json", import.meta.url), "utf8"));

test("nowPlayingText names the track and its performer", () => {
  assert.equal(nowPlayingText({ title: "Te Deum", performer: "Bautsch" }), "♪ Te Deum · Bautsch");
  assert.equal(nowPlayingText({ title: "Te Deum" }), "♪ Te Deum");
  assert.equal(nowPlayingText(null), "");
  assert.equal(nowPlayingText({}), "");
});

test("every track in the music lock has a title and a performer to show", () => {
  for (const [period, tracks] of Object.entries(lock.tracks)) {
    for (const t of tracks) {
      assert.ok(t.title, `${period}: ${t.file}`);
      assert.ok(t.performer, `${period}: ${t.file}`);
      assert.doesNotMatch(nowPlayingText(t), /—/, `${period}: ${t.file} (no em dashes)`);
    }
  }
});

test("every language has the now-playing label", () => {
  for (const code of LANG_CODES) assert.ok(LANGS[code].TEXT.ui.nowPlaying, code);
});
