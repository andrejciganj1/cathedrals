import { test } from "node:test";
import assert from "node:assert/strict";
import { splitKey, settingsRows, TOGGLES } from "../src/sim/settings.js";
import { LANGS, LANG_CODES } from "../src/text/index.js";

test("splitKey separates the key from the words at the double space", () => {
  assert.deepEqual(splitKey("H  Highlight: on"), { key: "H", text: "Highlight: on" });
  assert.deepEqual(splitKey("E or Esc  Close"), { key: "E or Esc", text: "Close" });
  assert.deepEqual(splitKey("Language"), { key: "", text: "Language" });
});

test("settingsRows follows the state, in menu order", () => {
  const ui = LANGS.en.TEXT.ui;
  const rows = settingsRows(ui, { highlight: true, labels: false, quiz: false, sound: true, coords: false });
  assert.deepEqual(rows.map((r) => r.id), ["highlight", "labels", "quiz", "sound", "coords"]);
  assert.deepEqual(rows[4], { id: "coords", on: false, key: "K", text: "Coordinates: off" });
  assert.deepEqual(rows[0], { id: "highlight", on: true, key: "H", text: "Highlight: on" });
  assert.deepEqual(rows[1], { id: "labels", on: false, key: "N", text: "Labels: off" });
});

test("every language has the settings texts, each toggle with a one-letter key", () => {
  for (const code of LANG_CODES) {
    const ui = LANGS[code].TEXT.ui;
    for (const k of ["settingsTitle", "settings", "languageTitle"]) assert.ok(ui[k], `${code}: ${k}`);
    assert.equal(splitKey(ui.settings).key, "O", code);
    assert.equal(splitKey(ui.language).key, "L", code);
    for (const [, on, off] of TOGGLES) {
      for (const s of [ui[on], ui[off]]) assert.match(splitKey(s).key, /^[A-Z]$/, `${code}: ${s}`);
    }
  }
});
