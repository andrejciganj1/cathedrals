// Service worker of the installable app (manifest.webmanifest; registered by src/client/offline.js).
// tools/publish.mjs stamps the three values below for each build (tools/pwa.mjs); unstamped ("dev",
// the repository copy) it handles nothing and every request goes to the network.
//
// Shell (page, src/, icons, fonts, offline.json, three.js from the CDN): precached on install in a cache
// named after the build, served cache first, dropped when a newer build activates.
// Data (models/, audio/): cached per file when first fetched, served cache first, kept across builds while the file's git blob hash is unchanged. Audio
// elements ask for byte ranges: a cached file answers them with 206 slices; an uncached one passes
// the range request to the network and fetches the whole file into the cache alongside.
const BUILD = /*BUILD*/"dev";
const SHELL = /*SHELL*/[];
const DATA = /*DATA*/{};

const SHELL_CACHE = `cathedrals-shell-${BUILD}`;
const DATA_CACHE = "cathedrals-data";
const CDN = "https://cdn.jsdelivr.net/";
const scope = new URL(self.registration.scope);
const shellSet = new Set(SHELL);
const stamped = BUILD !== "dev";

// Path relative to the scope, without the query; null outside it.
function pathOf(url) {
  if (url.origin !== scope.origin || !url.pathname.startsWith(scope.pathname)) return null;
  return decodeURI(url.pathname.slice(scope.pathname.length));
}
const urlOf = (path) => new URL(path, scope).href;

self.addEventListener("install", (event) => {
  self.skipWaiting();
  if (!stamped) return;
  event.waitUntil((async () => {
    const cache = await caches.open(SHELL_CACHE);
    await cache.addAll(SHELL.map((p) => new Request(urlOf(p), { cache: "reload" })));
    await precacheCdn(cache);
  })());
});

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) {
      if (key.startsWith("cathedrals-shell-") && key !== SHELL_CACHE) await caches.delete(key);
    }
    if (stamped) {
      // Drop data files that changed or left the build.
      const cache = await caches.open(DATA_CACHE);
      for (const req of await cache.keys()) {
        const path = pathOf(new URL(req.url));
        const res = await cache.match(req);
        if (!path || !DATA[path] || res?.headers.get("x-blob") !== DATA[path][0]) await cache.delete(req);
      }
    }
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (!stamped || req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.href.startsWith(CDN)) return event.respondWith(fromCdn(req));
  const path = pathOf(url);
  if (path === null) return;
  if (req.mode === "navigate") {
    if (path === "" || path === "index.html") event.respondWith(shellFirst(urlOf("./"), req));
    return;
  }
  if (DATA[path]) return event.respondWith(fromData(req, path, event));
  if (shellSet.has(path)) return event.respondWith(shellFirst(urlOf(path), req));
});

async function shellFirst(key, req) {
  const hit = await (await caches.open(SHELL_CACHE)).match(key, { ignoreSearch: true });
  return hit || fetch(req);
}

// three.js modules: versioned URLs that never change, so cache first.
async function fromCdn(req) {
  const cache = await caches.open(SHELL_CACHE);
  const hit = await cache.match(req.url);
  if (hit) return hit;
  const res = await fetch(req);
  if (res.ok) await cache.put(req.url, res.clone());
  return res;
}

const storing = new Map(); // path -> promise of the whole file being cached
async function fromData(req, path, event) {
  const cache = await caches.open(DATA_CACHE);
  const hit = await cache.match(urlOf(path));
  if (hit && hit.headers.get("x-blob") === DATA[path][0]) return ranged(req, hit);
  if (req.headers.has("range")) {
    event.waitUntil(store(cache, path).catch(() => {}));
    return fetch(req);
  }
  const res = await fetch(req);
  if (res.status !== 200) return res;
  await put(cache, path, res);
  return ranged(req, await cache.match(urlOf(path)));
}

function store(cache, path) {
  if (!storing.has(path)) {
    storing.set(path, (async () => {
      const res = await fetch(urlOf(path), { cache: "no-cache" });
      if (res.status === 200) await put(cache, path, res);
    })().finally(() => storing.delete(path)));
  }
  return storing.get(path);
}

async function put(cache, path, res) {
  const body = await res.blob();
  const headers = { "content-type": res.headers.get("content-type") || body.type || "application/octet-stream",
    "content-length": String(body.size), "x-blob": DATA[path][0] };
  await cache.put(urlOf(path), new Response(body, { status: 200, headers }));
}

// A cached whole file answers a byte-range request (audio) with the slice asked for.
async function ranged(req, res) {
  const range = req.headers.get("range");
  if (!range) return res;
  const body = await res.blob();
  const m = /^bytes=(\d*)-(\d*)$/.exec(range.trim());
  let start = m && m[1] !== "" ? Number(m[1]) : NaN;
  let end = m && m[2] !== "" ? Number(m[2]) : body.size - 1;
  if (m && m[1] === "" && m[2] !== "") { start = Math.max(0, body.size - Number(m[2])); end = body.size - 1; }
  if (!(start >= 0 && start < body.size && end >= start)) {
    return new Response(null, { status: 416, headers: { "content-range": `bytes */${body.size}` } });
  }
  end = Math.min(end, body.size - 1);
  return new Response(body.slice(start, end + 1), { status: 206, headers: {
    "content-type": res.headers.get("content-type") || "application/octet-stream",
    "content-length": String(end - start + 1),
    "content-range": `bytes ${start}-${end}/${body.size}`,
    "accept-ranges": "bytes",
  } });
}

// The three.js modules the code imports (bare specifiers through the page's import map) and the
// modules they import in turn, so the first launch offline finds them all.
async function precacheCdn(cache) {
  const page = await (await cache.match(urlOf("./"))).text();
  const mapText = /<script type="importmap">([\s\S]*?)<\/script>/.exec(page)?.[1];
  const imports = mapText ? JSON.parse(mapText).imports || {} : {};
  const bare = (spec) => {
    if (imports[spec]) return imports[spec];
    const key = Object.keys(imports).find((k) => k.endsWith("/") && spec.startsWith(k));
    return key ? imports[key] + spec.slice(key.length) : null;
  };
  const specs = (text) => [...text.matchAll(/(?:\bfrom\s*|\bimport\s*\(?\s*)["']([^"']+)["']/g)].map((m) => m[1]);
  const queue = [];
  for (const p of SHELL.filter((p) => p.endsWith(".js"))) {
    const res = await cache.match(urlOf(p));
    if (res) for (const s of specs(await res.text())) { const u = bare(s); if (u) queue.push(u); }
  }
  const seen = new Set();
  while (queue.length) {
    const url = queue.shift();
    if (seen.has(url) || !url.startsWith(CDN)) continue;
    seen.add(url);
    try {
      const res = await fetch(url);
      if (!res.ok) continue;
      await cache.put(url, res.clone());
      for (const s of specs(await res.text())) {
        const u = s.startsWith(".") ? new URL(s, url).href : bare(s);
        if (u) queue.push(u);
      }
    } catch { /* offline during install: fetched and cached on first use instead */ }
  }
}
