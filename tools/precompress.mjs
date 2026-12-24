// Brotli copies of the glb models for the Worker (worker/index.js) to serve.
//
// Cloudflare compresses text (js, json, html) by content type, but not model/gltf-binary, and the
// meshopt glbs still shrink by about a quarter at brotli quality 11 (2026-12-09: churches 44.8 to
// 34.6 MB, clerics 18.0 to 12.9 MB). publish.mjs writes <file>.glb.br next to each glb in dist/; the
// Worker sends it with Content-Encoding: br to a browser that accepts br, which unpacks it itself.
//
// Quality 11 takes about 2 s per MB (72 MB of glbs, over two minutes a publish), so a copy is kept
// in a cache folder (.cache/brotli/, persisted by CI between deploys) under a key made of the file's
// sha256, the brotli settings and the brotli library's version. A cached copy is used only when it
// unpacks to exactly the file; otherwise it is made again (after arhitekt, which reuses verified
// brotli copies of its models, 2026-12-17).
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { brotliCompressSync, brotliDecompressSync, constants } from "node:zlib";

export const COMPRESSED = [".glb"]; // shipped files that get a .br copy
export const BR = ".br";

// The brotli bytes of `buf`: quality 11, a 16 MiB window (the glbs are megabytes), generic mode.
// Deterministic: the same input gives the same bytes on every machine.
const SETTINGS = { quality: 11, lgwin: 24, mode: "generic" };
export function brotli(buf) {
  return brotliCompressSync(buf, {
    params: {
      [constants.BROTLI_PARAM_QUALITY]: SETTINGS.quality,
      [constants.BROTLI_PARAM_LGWIN]: SETTINGS.lgwin,
      [constants.BROTLI_PARAM_MODE]: constants.BROTLI_MODE_GENERIC,
      [constants.BROTLI_PARAM_SIZE_HINT]: buf.length,
    },
  });
}

// The cache key of `buf`'s brotli copy: its sha256 with the settings and the library version.
export function cacheKey(buf) {
  const h = createHash("sha256");
  h.update(JSON.stringify({ ...SETTINGS, brotli: process.versions.brotli }));
  h.update(buf);
  return h.digest("hex");
}

// The brotli copy of `buf`, from `cache` (a folder, or null for none) when a stored copy unpacks to
// exactly `buf`, else made and stored. hit: whether the cache served it.
export function cachedBrotli(buf, cache) {
  if (!cache) return { br: brotli(buf), hit: false, key: null };
  const key = cacheKey(buf);
  const path = join(cache, `${key}${BR}`);
  if (existsSync(path)) {
    const br = readFileSync(path);
    let same = false;
    try { same = brotliDecompressSync(br).equals(buf); } catch { /* damaged: made again */ }
    if (same) return { br, hit: true, key };
  }
  const br = brotli(buf);
  mkdirSync(cache, { recursive: true });
  writeFileSync(path, br);
  return { br, hit: false, key };
}

// Writes <file>.br beside each shipped file of a COMPRESSED type under `dir` when it is smaller.
// With `cache` (a folder) copies are taken from and kept there (cachedBrotli), and entries no file
// used this time are removed, so the folder holds only the current models. Returns
// [{ file, bytes, br, hit }] for the files given a copy.
export function precompress(dir, files, { cache = null } = {}) {
  const out = [];
  const used = new Set();
  for (const f of files) {
    if (!COMPRESSED.some((ext) => f.endsWith(ext))) continue;
    const buf = readFileSync(join(dir, f));
    const { br, hit, key } = cachedBrotli(buf, cache);
    if (key) used.add(`${key}${BR}`);
    if (br.length >= buf.length) continue;
    writeFileSync(join(dir, f + BR), br);
    out.push({ file: f, bytes: buf.length, br: br.length, hit });
  }
  if (cache && existsSync(cache)) {
    for (const name of readdirSync(cache)) {
      if (name.endsWith(BR) && !used.has(name)) rmSync(join(cache, name));
    }
  }
  return out;
}
