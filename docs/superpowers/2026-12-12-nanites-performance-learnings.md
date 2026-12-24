# Performance Learnings from threejs-nanites

Date: 2026-12-12  
Reference: `https://github.com/VictorZakharov/threejs-nanites` (Three.js WebGPU + TSL, GPU-driven cluster LOD, TAA upscaling, WebGL 2 fallback).

## 1. Why threejs-nanites is so fast

`threejs-nanites` runs on the same **Three.js WebGPU + TSL** stack as Cathedrals (`three/webgpu`, `three/tsl`). While its headline machinery (128-triangle cluster DAGs and a compute software rasterizer for 1M trees) is built for planetary-scale instancing rather than single-hero architecture, its frame-pacing, foliage, grass, and temporal upscaling engineering translates directly:

- **Zero CPU round-trips per frame:** Culling, LOD cut selection, and grass filtering run in WebGPU compute shaders feeding indirect draws.
- **Pay for pixels, not geometry:** Renders the scene below native DPR into a 1-sample `HalfFloatType` target (no MSAA) and reconstructs native sharpness with a **~0.15 ms TSL TAA upscaler**.
- **Overdraw & distant-cost discipline:** Adaptive alpha-test depth prepass for dense leaf cards, 2-triangle relit impostors (albedo + normal atlas) for far trees, and two-phase HZB occlusion culling at eye level.
- **Real-world iGPU validation:** Caps in-flight GPU frames to eliminate input lag on integrated GPUs and steers quality from both GPU timestamps and wall-clock frame time.

---

## 2. Actionable learnings for Cathedrals

Ordered by **impact vs. effort** for Cathedrals' architecture and **<= 20 ms @ 1080p** budget:

### Priority 1: TSL TAA + Temporal Upscaling (`~0.15 ms`) in place of MSAA
- **Why it fits Cathedrals:** Cathedrals already uses dithered LOD cross-fades on card trees (`src/world/trees.js`) and has thin high-contrast Gothic tracery and mullions that shimmer in motion.
- **Key implementation details (`src/taa.ts`):**
  - Render into a 1-sample `HalfFloatType` target (0.7–1.0× scale on Retina/high-DPR screens or weak GPUs) with Halton sub-pixel jitter, then resolve and upscale to native DPR.
  - Blend history in **perceptual space (`sqrt(linear)`)** rather than linear light — prevents dark tree tips and thin mullions against bright sky from turning into pale ghosts.
  - Clip history in **YCoCg** over the 3×3 neighbourhood with a **wider still-camera box (`BOX_STILL = 3` vs. `1.25` moving)** so fine stone detail settles cleanly when standing still.
  - **Shadow-pass gotcha:** Keep alpha/LOD dither **stationary** (`steadyDither`) in shadow passes; frame-jittered dither makes shadows shimmer even with a stationary camera.

### Priority 2: Cap the WebGPU submission queue to 2 frames in flight + dual-signal auto-quality
- **Problem solved:** On integrated GPUs (laptops, iGPUs), Chrome keeps submitting frames when the GPU falls behind, causing multi-second input lag while GPU timestamp queries still look healthy (timers exclude browser compositing and thermal throttling).
- **Key implementation details (`src/slow-frames.ts`, `src/auto-quality.ts`):**
  - Track `device.queue.onSubmittedWorkDone()` and skip submitting a new frame while **2 frames are already in flight** (0% FPS cost on fast GPUs, eliminates lag spikes on laptops/phones).
  - If auto-resolution scaling is added, steer by **both** GPU timestamps and real wall-clock frame time, and classify slow frames by cause (`gpu queue`, `main thread`, `browser`).

### Priority 3: Multi-ring segment LOD for grass (`segs: 4 → 3 → 2 → 1`) + WebGPU compute culling
- **Current state:** `src/world/grass.js` uses `SEG = 3` (5 blades × 6 tris = 30 tris/tuft) across all distance rings.
- **Proposed change (`src/grass.ts`):**
  - Step down blade segments per ring (`4 → 3 → 2 → 1` segments); outer rings hold most blades yet each blade is only a few pixels tall and needs no curvature segments.
  - Optionally filter kept tufts/blades (excluding roads, buildings, dense cover) in a small WebGPU compute pass writing an indirect draw buffer, falling back to vertex-collapse on WebGL 2.

### Priority 4: Coverage-preserving leaf LODs, relit impostors, and adaptive leaf depth prepass
- **Coverage-preserving leaf LOD (`src/nanite-lib/dag/leaves.ts`):**
  - Growing simplified leaf cards by $\sqrt{2}$ (preserving total area) over-covers overlapping crowns and turns distant trees into bright carpets. Scaling to preserve **projected alpha coverage (~1.3× per level)** keeps LOD switches seamless.
- **Relit impostors:** For distant horizon trees (if surroundings grow denser), 2-triangle impostors baked as **albedo + normal atlases** take live sun lighting and cast shadows at negligible GPU cost.
- **Adaptive leaf depth prepass:** When looking across many overlapping leaf layers, an alpha-test-only depth prepass avoids fragment shading occluded cards (saved 2.4–7 ms on weak GPUs in `threejs-nanites`).

### Priority 5: Built-in "Profile GPU" A/B harness
- **Proposed change:** Add a lightweight per-feature GPU toggle profiler to `?debug` / `tools/look_check.cjs` that disables one subsystem at a time (trees, grass, shadows, shafts, post-processing) and reports exact GPU ms saved per feature.
- **Payoff:** Makes it trivial to verify that new visual upgrades (IBL, bloom, AO) stay within the 20 ms @ 1080p budget and catches regressions on weaker GPUs early.

---

## 3. What to skip (for now)
- **Full 128-tri cluster DAG + GPU compute software rasterizer:** Built for millions of high-poly instances; Cathedrals' baked church meshes and modest surroundings do not need this complexity.
- **Two-phase HZB occlusion culling:** Only pays off when heavy geometry hides other heavy geometry at eye level; revisit only if dense exterior towns or high-poly carved interiors push draw cost past budget.
