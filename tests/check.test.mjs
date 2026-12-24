import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { SHARDS, shards, checks, builtChurches } from "../tools/check.mjs";

const source = (f) => readFileSync(new URL(`../tools/blender/${f}`, import.meta.url), "utf8");

test("a sharded test file still runs every test, once", () => {
  for (const [file, n] of Object.entries(SHARDS)) {
    const names = shards(source(file), n).flat();
    assert.equal(names.length, source(file).match(/^\s*def test/gm).length, file);
    assert.equal(new Set(names).size, names.length, file);
  }
});

test("the full check covers every church and the quick one is part of it", () => {
  const churches = builtChurches();
  assert.ok(churches.length >= 8 && churches.every((id) => existsSync(new URL(`../models/${id}/manifest.json`, import.meta.url))));
  const names = (quick) => checks({ quick, churches, pythonTests: [{ file: "test_kit.py", source: "" }] }).map((c) => c[0]);
  const full = names(false);
  assert.ok(names(true).every((n) => full.includes(n)));
  assert.ok(full.includes("test_kit.py") && churches.every((id) => full.includes(`build ${id}`)));
});
