// Installable app, page side: registers the service worker (sw.js). The worker caches every models/
// and audio/ file the page fetches, so a period visited once opens again without a connection.

const ROOT = new URL("../../", import.meta.url);

// The published site registers the worker; a local server only with ?sw (test a dist/ build with
// `python3 -I tools/serve.py 8201 dist` and http://localhost:8201/?sw), so development never runs
// from a cache.
export function registerWorker(force = false) {
  if (!("serviceWorker" in navigator)) return;
  const local = ["localhost", "127.0.0.1", "[::1]"].includes(location.hostname);
  if (local && !force) return;
  navigator.serviceWorker.register(new URL("sw.js", ROOT), { scope: ROOT.href }).catch((e) => {
    console.warn("service worker not registered:", e.message);
  });
}
