// Installable app: what tools/publish.mjs stamps into sw.js (tools/pwa.mjs), and the manifest.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import { shellPaths, parseLsTree, stampWorker, isData } from "../tools/pwa.mjs";
import { surroundingsFor } from "../src/sim/surroundings.js";
import { TUNING } from "../src/tuning.js";

const root = new URL("../", import.meta.url);

test("the shell is the page and code, never the data or the worker", () => {
  const files = ["index.html", "sw.js", "src/main.js", "icons/icon-192.png", "models/gothic/gothic.glb", "audio/LOCK.json"];
  assert.deepEqual(shellPaths(files, ["offline.json"]), ["./", "icons/icon-192.png", "index.html", "offline.json", "src/main.js"]);
  assert.ok(isData("models/x/y.webp") && isData("audio/a.m4a") && !isData("src/models/x.js"));
});

test("git ls-tree -l lines give each data file's blob hash and size", () => {
  const h = "a".repeat(40);
  const text = [
    `100644 blob ${h}  123456\tmodels/gothic/gothic.glb`,
    `100644 blob ${"b".repeat(40)}     789\taudio/gothic_dies_irae.m4a`,
    `100644 blob ${"c".repeat(40)}      12\tsrc/main.js`,
    "",
  ].join("\n");
  assert.deepEqual(parseLsTree(text), {
    "models/gothic/gothic.glb": [h, 123456],
    "audio/gothic_dies_irae.m4a": ["b".repeat(40), 789],
  });
});

test("the repository sw.js carries each placeholder once and stamps cleanly", () => {
  const src = readFileSync(new URL("sw.js", root), "utf8");
  const out = stampWorker(src, { build: "abc1234", shell: ["./", "src/main.js"], data: { "audio/x.m4a": ["d".repeat(40), 5] } });
  assert.match(out, /const BUILD = "abc1234";/);
  assert.match(out, /const SHELL = \["\.\/","src\/main\.js"\];/);
  assert.match(out, /const DATA = \{"audio\/x\.m4a":\["d{40}",5\]\};/);
  assert.throws(() => stampWorker(out, { build: "abc1234", shell: [], data: {} }), /exactly once/);
  assert.throws(() => stampWorker(src, { build: "not a hash", shell: [], data: {} }), /bad build/);
});

test("the card trees each period's surroundings use exist", () => {
  const manifest = JSON.parse(readFileSync(new URL("models/trees/manifest.json", root), "utf8"));
  const periods = JSON.parse(readFileSync(new URL("src/world/periods.json", root), "utf8"));
  const list = (periods.periods ?? periods).filter((p) => p.layout);
  assert.ok(list.length >= 8);
  for (const p of list) {
    const layout = JSON.parse(readFileSync(new URL(`src/world/${p.layout}`, root), "utf8"));
    const trees = surroundingsFor(p.id, layout)?.trees ?? [];
    for (const kind of new Set(trees.map((t) => t.kind))) {
      const file = manifest.species[TUNING.trees.card[kind] ?? kind]?.file;
      assert.ok(file && existsSync(new URL(`models/trees/${file}`, root)), `${p.id}: ${kind}`);
      assert.ok(TUNING.trees.height[kind] > 0, `${kind}: no height in TUNING.trees`);
    }
  }
});

test("the manifest installs fullscreen without an orientation lock, with its icons present", () => {
  const m = JSON.parse(readFileSync(new URL("manifest.webmanifest", root), "utf8"));
  assert.equal(m.display, "fullscreen");
  // No orientation in the manifest: device.js locks landscape (docs/architecture.md).
  assert.equal(m.orientation, undefined);
  assert.equal(m.start_url, "./");
  const sizes = m.icons.map((i) => `${i.sizes} ${i.purpose}`);
  for (const want of ["192x192 any", "512x512 any", "512x512 maskable"]) assert.ok(sizes.includes(want), want);
  for (const i of m.icons) assert.ok(existsSync(new URL(i.src, root)), i.src);
  const page = readFileSync(new URL("index.html", root), "utf8");
  assert.match(page, /<link rel="manifest" href="manifest\.webmanifest">/);
});
