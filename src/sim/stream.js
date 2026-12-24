// Which church models to load or unload, and what a church shows. Pure: no three.js, no DOM.

const dist = (player, c) => Math.hypot(c.pos[0] - player.x, c.pos[1] - player.z);

// Load if within loadRadius and not loaded; unload if loaded and beyond keepRadius (hysteresis).
// Both lists are sorted nearest first.
export function plan(player, churches, loaded, loadRadius, keepRadius) {
  const byDist = churches.map((c) => ({ id: c.id, d: dist(player, c) })).sort((a, b) => a.d - b.d);
  return {
    load: byDist.filter((c) => c.d <= loadRadius && !loaded.has(c.id)).map((c) => c.id),
    unload: byDist.filter((c) => c.d > keepRadius && loaded.has(c.id)).map((c) => c.id),
  };
}

// r.manifest: the manifest loaded; r.model: "ok" (model loaded and has every mesh the manifest
// names), "error" (fetch or parse failed), "stale" (a named mesh is missing), or absent (not loaded).
// "pending": the manifest is there and the model is not loaded (yet); nothing is drawn, so a church
// does not show as a grey block while its model streams in. "placeholder" (the grey block) is only
// for a church that cannot be shown: no manifest, or its model failed.
export function resolveStatus(r) {
  if (r.manifest && r.model === "ok") return "loaded";
  if (r.manifest && !r.model) return "pending";
  return "placeholder";
}

// The start veil (index.html #veil) lifts once every church within loadRadius of the start has its
// model shown or has failed, or after maxWait seconds; until then the page shows black instead of
// bare ground. churches: [{ pos: [x, z], status }]; t: seconds since boot.
export function veilReady(start, churches, loadRadius, t, maxWait) {
  if (t >= maxWait) return true;
  return churches.every((c) => dist(start, c) > loadRadius || c.status === "loaded" || c.status === "failed" || c.status === "placeholder");
}

// The line under the veil while churches load, or null: nothing before `noteAfter` seconds (a warm cache
// needs no note) and nothing without a count yet. progress: [{ done, total }] files per church.
export function loadingNote(progress, t, noteAfter, label) {
  const total = progress.reduce((a, p) => a + p.total, 0);
  if (t < noteAfter || !total) return null;
  return `${label} ${progress.reduce((a, p) => a + p.done, 0)} / ${total}`;
}

// How many frames in a row have been drawn behind the veil with nothing left to warm up (shaders
// compiled by the first draw, the candle wax and clergy light captures): 0 while `busy`, else one
// more. The veil lifts at TUNING.veil.settle, so that work never shows as a stutter in its fade.
export function settledFrames(count, busy) {
  return busy ? 0 : count + 1;
}

// Names the manifest relies on that the loaded model lacks (empty: the model is current).
// hasMesh(name) -> { isMesh, hasUv1 }. Lightmapped meshes need a second UV set (uv1, the lightmap
// layout); window panes only need to exist. A missing uv1 is reported as "<name> (no uv1)".
export function missingMeshes(manifest, hasMesh) {
  const out = [];
  for (const name of Object.keys(manifest.lightmaps || {})) {
    const m = hasMesh(name);
    if (!m || !m.isMesh) out.push(name);
    else if (!m.hasUv1) out.push(`${name} (no uv1)`);
  }
  for (const w of manifest.windows || []) {
    const m = hasMesh(w.mesh);
    if (!m || !m.isMesh) out.push(w.mesh);
  }
  return out;
}
