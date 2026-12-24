# Learnings from Kōenji Station (tokyo-platform), Vivarium Case N° 12 & Cloud Lab

Date: 2026-12-13  
References:
- `https://github.com/norio/tokyo-platform` (`https://norio.github.io/tokyo-platform/`, MIT, Three.js **r187 WebGPU + TSL** — exact same stack as Cathedrals)
- `https://vivarium-12.vercel.app/` (MIT Three.js, miniature montane rainforest terrarium)
- `https://cloud-lab-lovis.vercel.app/` (WebGL 2 volumetric cloud lab, unbundled ES modules)
- `https://www.astrocade.com/games/halcyon-reach` *(closed Astrocade platform shell; no public source or static bundle exposed, skipped)*

---

## 1. From `norio/tokyo-platform` (Highest direct value — exact Three.js r187 WebGPU/TSL match)

Because `tokyo-platform` runs on **Three.js r187 WebGPU + TSL**, several of its files are nearly drop-in engineering patterns for Cathedrals:

### 1.1 Depth-only shadow maps (`src/illumination.ts`)
- In Three.js r187 WebGPU, `ShadowNode` allocates an unused RGBA8 color attachment alongside the depth texture by default.
- Overriding `setupRenderTarget` with `{ count: 0 }` (depth-only) eliminates that wasted color target (saving significant VRAM and render-pass bandwidth on Cathedrals' near and far directional shadow maps in `src/world/bakedsun.js` / `src/fx/sunlight.js`).

### 1.2 Shared R32F linear-depth pass + `rg11b10ufloat` HDR + bilateral-upsampled AO & shafts (`src/optics.ts`)
- **Half-bandwidth HDR targets:** Checks `renderer.hasFeature('rg11b10ufloat-renderable')` and uses `UnsignedInt101111Type` (4 bytes/px instead of `HalfFloatType`'s 8 bytes/px) for color-only HDR passes (bloom mips, TAA history).
- **Resolve linear depth once:** Converts hardware depth into a single `1× R32F` linear view-depth buffer (`linearZ`), so AO, volumetric shafts, and TAA all read linear Z directly without repeating matrix unprojections per tap.
- **Packed bilateral upsampling:**
  - Half-res AO stored in `RG16F` as `[ao, linearZ]`.
  - Quarter-res volumetric light shafts stored in `RGBA16F` as `[shaftRGB, linearZ]`.
  - Both upsample cleanly across sharp architectural edges (stone piers, window mullions) without halos, alongside a 5-mip bloom and 8-sample Halton TAA — all written in pure r187 TSL.

### 1.3 Async procedural patina + vertical water-run streaks (`src/patina.ts`)
- Builds a seamless 1024×1024 procedural `decayMap` at startup (branching cracks in G, 8-octave fBm stains in R, fine grain in B), yielding periodically (`yieldPage()`) so startup stays responsive.
- Projects in world space (`agedSurfaceTSL`) using **anisotropically stretched vertical streaks** (`q.mul(vec2(2.64, 0.149))`) for rainwater runoff — a great lightweight TSL trick for Cathedrals' exterior buttresses, parapets, and Romanesque/Gothic stonework.

### 1.4 Clean r187 WebGPU PMREM probe setup (`reflectionTarget()` in `src/illumination.ts`)
- Shows the exact Three.js r187 WebGPU `CubeRenderTarget` + `PMREMGenerator` configuration (`HalfFloatType`, `LinearSRGBColorSpace`, explicit mip chain down to 8 px) for capturing and prefiltering interior reflection probes.

---

## 2. From `Vivarium · Case N° 12` (3D SH probe grids & micro-atmosphere)

- **3D Spherical-Harmonics Light Probe Grid (`sampler3D probesSH`):** Instead of a single cube probe, dynamic/unbaked objects sample a small 3D grid of SH probes spanning the interior volume. For Cathedrals, if we ever add walking clerics, moving props, or richer interior furnishings, a tiny 3D SH grid baked in Blender would light them continuously anywhere in the nave/aisles without per-object cube captures.
- **Shadow-mapped 3D volumetric haze + localized occlusion (`sunDepth`, `air` `sampler3D`, `localOcclusion`):** Combines shadow-mapped sunbeams with a 3D density/haze field and distance-capped local occlusion — relevant if Cathedrals upgrades interior incense/dust shafts beyond analytic prisms.

---

## 3. From `Cloud Lab` (Volumetric skies & pixel-budget scaling)

- **Pixel-budget resolution scaling (`src/lab.mjs`):** Sizes the canvas dynamically from a target pixel count (`scale = min(dpr, sqrt(budget / (w * h)))`), dropping the budget slightly during camera motion and ramping up when still. Simple, predictable way to keep high-DPR laptops and phones within frame budget.
- **Temporal accumulation for expensive volumetric skies:** Full multi-scattering volumetric clouds are too expensive to march at full quality every frame alongside a cathedral; `Cloud Lab` stays smooth by lowering march quality while moving and accumulating temporally over frames. If Cathedrals ever upgrades its sky clouds (`src/world/ground.js`), a low-res temporally reprojected cloud layer (or `@pmndrs/sky`'s bake-once sky cube) is far more suitable than per-frame full-res raymarching.
