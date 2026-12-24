// The Worker in front of the published game's models (wrangler.jsonc: run first for /models/*;
// everything else is served by Cloudflare's static assets without it).
//
// Cloudflare does not compress model/gltf-binary, so tools/publish.mjs writes a brotli copy
// <file>.glb.br beside each glb in dist/ (tools/precompress.mjs). A whole-file GET or HEAD of a glb
// from a browser that accepts br gets that copy, sent as is (encodeBody "manual") with
// Content-Encoding: br; the browser unpacks it, so the page and the service worker see the glb itself.
// Everything else, a byte-range request and a glb without a copy, passes to the static assets.
// After the approach in the arhitekt project's worker (2026-12-09).

// Whether an Accept-Encoding value accepts `coding` (a q=0 refuses it).
export function accepts(header, coding) {
  return (header || "").toLowerCase().split(",").some((part) => {
    const [name, ...params] = part.trim().split(";").map((s) => s.trim());
    const q = params.find((p) => p.startsWith("q="));
    return name === coding && !(q && Number(q.slice(2)) === 0);
  });
}

// The brotli copy's response for `request`, or null when the static asset answers as it is.
export async function brotliGlb(request, env) {
  const url = new URL(request.url);
  if (!url.pathname.endsWith(".glb") || !["GET", "HEAD"].includes(request.method) || request.headers.has("range")) return null;
  // Cloudflare rewrites Accept-Encoding before the Worker; what the browser sent is in request.cf
  const ae = request.cf?.clientAcceptEncoding ?? request.headers.get("accept-encoding");
  if (!accepts(ae, "br")) return null;
  const copy = new URL(url);
  copy.pathname += ".br";
  const res = await env.ASSETS.fetch(new Request(copy, request));
  if (res.status !== 200 && res.status !== 304) return null; // no copy in dist/
  const out = new Response(res.status === 304 || request.method === "HEAD" ? null : res.body,
    { status: res.status, headers: res.headers, encodeBody: "manual" });
  out.headers.set("content-type", "model/gltf-binary");
  out.headers.set("content-encoding", "br");
  out.headers.append("vary", "Accept-Encoding");
  return out;
}

export default {
  async fetch(request, env) {
    return (await brotliGlb(request, env)) ?? env.ASSETS.fetch(request);
  },
};
