import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync, readFileSync, existsSync, rmSync, mkdirSync, readdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { brotliDecompressSync } from "node:zlib";
import worker, { accepts, brotliGlb } from "../worker/index.js";
import { brotli, precompress, cachedBrotli, cacheKey } from "../tools/precompress.mjs";

// Static assets stand-in: path -> [status, body]; records the paths asked for.
function assets(files) {
  const asked = [];
  return {
    asked,
    ASSETS: {
      async fetch(req) {
        const path = new URL(req.url).pathname;
        asked.push(path);
        if (!files[path]) return new Response("nope", { status: 404 });
        if (req.headers.get("if-none-match") === `"${path}"`) return new Response(null, { status: 304, headers: { etag: `"${path}"` } });
        return new Response(files[path], { status: 200, headers: { etag: `"${path}"`, "content-type": "application/octet-stream" } });
      },
    },
  };
}
const GLB = "/models/gothic/gothic.glb";
const req = (path, headers = {}, cf = undefined, method = "GET") => {
  const r = new Request(`https://cathedrals.example${path}`, { method, headers });
  if (cf) Object.defineProperty(r, "cf", { value: cf });
  return r;
};

test("accepts reads Accept-Encoding with q values", () => {
  assert.ok(accepts("gzip, deflate, br, zstd", "br"));
  assert.ok(accepts("BR;q=0.5", "br"));
  assert.ok(!accepts("br;q=0, gzip", "br"));
  assert.ok(!accepts("gzip", "br"));
  assert.ok(!accepts(null, "br"));
});

test("a glb goes out as its brotli copy to a browser that accepts br", async () => {
  const env = assets({ [GLB]: "raw", [`${GLB}.br`]: "packed" });
  const res = await worker.fetch(req(GLB, {}, { clientAcceptEncoding: "gzip, br" }), env);
  assert.equal(res.status, 200);
  assert.equal(await res.text(), "packed");
  assert.equal(res.headers.get("content-encoding"), "br");
  assert.equal(res.headers.get("content-type"), "model/gltf-binary");
  assert.match(res.headers.get("vary"), /Accept-Encoding/);
  assert.deepEqual(env.asked, [`${GLB}.br`]);
});

test("the browser's own Accept-Encoding (request.cf) wins over the rewritten header", async () => {
  const env = assets({ [GLB]: "raw", [`${GLB}.br`]: "packed" });
  const res = await worker.fetch(req(GLB, { "accept-encoding": "br" }, { clientAcceptEncoding: "gzip" }), env);
  assert.equal(await res.text(), "raw");
  assert.equal(res.headers.get("content-encoding"), null);
});

test("revalidation of the copy answers 304 with the encoding", async () => {
  const env = assets({ [GLB]: "raw", [`${GLB}.br`]: "packed" });
  const res = await worker.fetch(req(GLB, { "if-none-match": `"${GLB}.br"` }, { clientAcceptEncoding: "br" }), env);
  assert.equal(res.status, 304);
  assert.equal(res.headers.get("content-encoding"), "br");
});

test("byte ranges, HEAD bodies, other files and glbs without a copy pass through", async () => {
  const files = { [GLB]: "raw", [`${GLB}.br`]: "packed", "/models/gothic/manifest.json": "{}", "/models/x/x.glb": "rawx" };
  let env = assets(files);
  assert.equal(await brotliGlb(req(GLB, { range: "bytes=0-9" }, { clientAcceptEncoding: "br" }), env), null);
  assert.equal(await brotliGlb(req("/models/gothic/manifest.json", {}, { clientAcceptEncoding: "br" }), env), null);
  assert.equal(await brotliGlb(req(GLB, {}, { clientAcceptEncoding: "br" }, "POST"), env), null);
  const head = await brotliGlb(req(GLB, {}, { clientAcceptEncoding: "br" }, "HEAD"), env);
  assert.equal(head.headers.get("content-encoding"), "br");
  assert.equal(head.body, null);
  env = assets(files);
  const res = await worker.fetch(req("/models/x/x.glb", {}, { clientAcceptEncoding: "br" }), env);
  assert.equal(await res.text(), "rawx");
  assert.equal(res.headers.get("content-encoding"), null);
});

test("precompress writes a .br beside each glb only, and it unpacks to the file", () => {
  const dir = mkdtempSync(join(tmpdir(), "precompress-"));
  try {
    mkdirSync(join(dir, "models/a"), { recursive: true });
    const glb = Buffer.from("glTF".repeat(5000));
    writeFileSync(join(dir, "models/a/a.glb"), glb);
    writeFileSync(join(dir, "models/a/manifest.json"), "{}".repeat(5000));
    const out = precompress(dir, ["models/a/a.glb", "models/a/manifest.json"]);
    assert.deepEqual(out.map((p) => p.file), ["models/a/a.glb"]);
    assert.ok(!existsSync(join(dir, "models/a/manifest.json.br")));
    const br = readFileSync(join(dir, "models/a/a.glb.br"));
    assert.ok(br.length < glb.length);
    assert.deepEqual(brotliDecompressSync(br), glb);
    assert.deepEqual(brotli(glb), br); // deterministic
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("cachedBrotli makes a copy on a miss, serves it on a hit and remakes a damaged one", () => {
  const cache = mkdtempSync(join(tmpdir(), "brcache-"));
  try {
    const glb = Buffer.from("glTF meshopt ".repeat(4000));
    const miss = cachedBrotli(glb, cache);
    assert.equal(miss.hit, false);
    assert.deepEqual(miss.br, brotli(glb));
    const path = join(cache, `${cacheKey(glb)}.br`);
    assert.deepEqual(readFileSync(path), miss.br);
    const hit = cachedBrotli(glb, cache);
    assert.equal(hit.hit, true);
    assert.deepEqual(hit.br, miss.br);
    // a damaged entry, and one that unpacks to other bytes, are both made again
    for (const bad of [Buffer.from("not brotli at all"), brotli(Buffer.from("another file"))]) {
      writeFileSync(path, bad);
      const again = cachedBrotli(glb, cache);
      assert.equal(again.hit, false);
      assert.deepEqual(again.br, miss.br);
      assert.deepEqual(readFileSync(path), miss.br);
    }
    // the key follows the content
    assert.notEqual(cacheKey(glb), cacheKey(Buffer.concat([glb, Buffer.from("x")])));
    // without a cache folder it just compresses
    assert.deepEqual(cachedBrotli(glb, null), { br: miss.br, hit: false, key: null });
  } finally {
    rmSync(cache, { recursive: true, force: true });
  }
});

test("precompress with a cache gives the same copies and keeps only the current models", () => {
  const dir = mkdtempSync(join(tmpdir(), "precompress-"));
  const cache = join(dir, "cache");
  try {
    mkdirSync(join(dir, "models/a"), { recursive: true });
    const a = Buffer.from("glTF A ".repeat(5000));
    const b = Buffer.from("glTF B ".repeat(5000));
    writeFileSync(join(dir, "models/a/a.glb"), a);
    writeFileSync(join(dir, "models/a/b.glb"), b);
    const files = ["models/a/a.glb", "models/a/b.glb"];
    assert.deepEqual(precompress(dir, files, { cache }).map((p) => p.hit), [false, false]);
    assert.deepEqual(precompress(dir, files, { cache }).map((p) => p.hit), [true, true]);
    assert.deepEqual(readFileSync(join(dir, "models/a/a.glb.br")), brotli(a));
    // b.glb changes: a comes from the cache, b is made again, and b's old entry is removed
    const b2 = Buffer.from("glTF B2 ".repeat(5000));
    writeFileSync(join(dir, "models/a/b.glb"), b2);
    assert.deepEqual(precompress(dir, files, { cache }).map((p) => p.hit), [true, false]);
    assert.deepEqual(readFileSync(join(dir, "models/a/b.glb.br")), brotli(b2));
    assert.deepEqual(readdirSync(cache).sort(), [`${cacheKey(a)}.br`, `${cacheKey(b2)}.br`].sort());
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
