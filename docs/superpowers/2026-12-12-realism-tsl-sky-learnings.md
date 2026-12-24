# Learnings from threejs-conference, @pmndrs/sky & realism-effects

Date: 2026-12-12  
References:
- `https://github.com/ektogamat/threejs-conference` (Three.js r185+ WebGPU + TSL walkthrough, co-authored with Sunag)
- `https://github.com/pmndrs/sky` (Three.js r186/r187 WebGPU + TSL physically based sky, IBL & fog)
- `https://github.com/0beqz/realism-effects` (WebGL 2 `postprocessing` SSGI / SSR / HBAO / TRAA)

---

## 1. From `ektogamat/threejs-conference` (Best TSL `RenderPipeline` blueprint)

Directly matches Cathedrals' **Three.js WebGPU + TSL** stack and shows how to keep a rich post-processing pipeline fast on laptops and phones:

### 1.1 Layer-isolated half-res GTAO (`src/post/postprocessing.js`)
- Uses Three.js built-in `RenderPipeline`, `pass()`, `mrt()`, and `ao()` (`three/addons/tsl/display/GTAONode.js`).
- Runs an `aoPrePass` into an `UnsignedByteType` MRT packing `normalView` (`packNormalToRGB`), with `aoPass.resolutionScale = 0.5`.
- **Crucial trick — render layers:** Translucent effects (rain, smoke) live on separate Three.js layers disabled on `aoCamera` so they never corrupt the depth/normal buffer used by GTAO. In Cathedrals, putting **stained-glass light shafts and dust motes** (`src/fx/glasslight.js`) on a non-AO layer prevents shafts from casting bogus dark occlusion halos onto walls and piers.

### 1.2 Selective bloom via an `emissive` MRT
- `scenePass` outputs `{ output, emissive }` in MRT (`UnsignedByteType` or half-float), letting `BloomNode` bloom genuinely emissive surfaces without blowing out bright sunlit stone or whitewashed Rus' walls.
- **Cathedrals fit:** Driving bloom primarily from stained-glass panes (`stainedPaneMaterial`) and altar candle flames keeps exteriors crisp while giving interiors soft window halation.

### 1.3 Why they dropped SSR for planar reflections (commit `ea84fd7`)
- Screen-space reflections were removed for cost and stability inside TSL `PassNode` graphs; a half-resolution, frame-skipped planar reflection render target gave cleaner reflections on laptops/phones.
- **Cathedrals fit:** Confirms that **baked local specular probes** (for marble floors, gold domes, brass) — plus optional planar reflection only if we ever add standing water/fountain basins — beats SSR on our 20 ms budget.

### 1.4 Split shader warmup & device policy (`src/runtime/warmup.js`, `performanceProfile.js`)
- Compiles critical-path materials (main architecture, ground, sky) before the first visible frame, deferring secondary effects to eliminate the first-frame hitch.
- Explicit per-platform policy (disabling GTAO on mobile, capping DPR on Safari).

---

## 2. From `@pmndrs/sky` (Best exterior sky, IBL & horizon fog upgrade)

Built for **Three.js WebGPU r186–187** (Cathedrals' exact version) and designed around tight frame budgets:

### 2.1 Bake-once physical sky cube + 1 ms compute PMREM
- Implements Sébastien Hillaire's EGSR 2020 atmosphere model, baked into a cube **only when sun parameters change**.
- Because Cathedrals' sun is fixed at **14:30**, runtime sky cost is essentially **zero** (a single cube sample per sky pixel), and it provides a physically accurate exterior IBL environment (`scene.environment`) for outdoor stonework, lead/copper roofs, and surroundings.

### 2.2 Sky-coloured exponential height fog (`src/applyFog.ts`)
- Instead of flat single-colour `THREE.Fog`, distant horizon hills, trees, and church silhouettes fade toward the **baked sky cube sampled along the view ray** (warm horizon haze toward the sun, cool blue away from it).
- Costs **one cube lookup per pixel** with no per-frame aerial-perspective LUT update (`enableAerialPerspective: false`). Much more natural outdoor depth for all eight period maps.

### 2.3 Sky-dome dithering (`src/dither.ts`)
- Applies lightweight screen-space dithering to eliminate 8-bit banding across smooth sky gradients.

---

## 3. From `0beqz/realism-effects` (What to borrow vs. skip)

- **Skip as a dependency:** Built for WebGL 2 + `postprocessing.js` (`EffectComposer`), incompatible with Cathedrals' WebGPU TSL pipeline; real-time SSGI would also double-count Cathedrals' `--full-light` baked GI and exceed the 20 ms budget.
- **Borrow conceptually:**
  - **Blue-noise sampling + edge-aware Poisson bilateral denoising** (`depthPhi`, `normalPhi`, `roughnessPhi` weights) if we tune or build a custom half-res contact AO pass so dark halos don't bleed across sharp stone edges.
  - **Velocity-depth-normal reprojection** patterns (though `threejs-nanites`'s ~0.15 ms native TSL TAA is a cleaner direct fit for WebGPU).
