# Rendering Learnings from Afterlight (Piscine des Ormes)

Date: 2026-12-12  
Reference: `https://afterlight-piscine-des-ormes.openai.chatgpt.site/` (Three.js r185, custom WebGL 2 pipeline, offline C++ baker, procedural geometry, zero external GLB models).

## 1. Why Afterlight looks photorealistic

Like Cathedrals, Afterlight relies on **baked diffuse global illumination** rather than real-time path tracing. The gap between a clean lightmap bake and a photograph is closed by six layered real-time techniques:

### 1.1 Local baked indirect specular IBL + cavity masking
- Diffuse lightmaps alone make every material read as matte chalk or plaster, regardless of roughness.
- Afterlight bakes **20 local octahedral reflection probes** (`/light/specular.webp`, packed with guard bands and explicit mip LODs) and evaluates GGX Fresnel IBL (`f0 * dfg.x + dfg.y`).
- Grazing reflections are attenuated by **cavity masking** (`1 - cavity * (0.94 - 0.22 * N·V)`) and horizon clamping so dark corners and chipped edges do not pick up bright reflections.
- Standing water and wet floors add a **planar reflection pass** (`mirrorMap`, `mirrorVP`, `mirrorRegion`) with roughness-driven mip lookup (`log2(radius)`) and interactive ripples.

### 1.2 World-space continuous patina and micro-roughness contrast
- A ~300-line world-space shader (evaluated in metres) drives grime, dampness, peeled paint, glaze scuffing, and roughness continuously across adjacent walls so contiguous architecture never restarts its pattern at mesh or 2 m UV boundaries.
- Roughness varies sharply at small scales (matte grout vs. IOR 1.52 glazed ceramic vs. IOR 1.33 wet film) paired with tiled micro-normal maps, breaking up grazing highlights naturally.

### 1.3 Contact occlusion + screen-space AO
- Lightmaps at practical texel densities soften where objects meet floors and walls.
- Afterlight pairs baked prop contact factors (`/light/contact.bin.gz`) and 6-directional 3D irradiance volumes (`/light/volume.bin.gz`, `/light/garden.bin.gz`) with a **screen-space AO** term (`ao`) in the depth/atmosphere pass, tightening crevices and contact seams.

### 1.4 Floating-point HDR pipeline, 5-mip bloom, GPU metering, and filmic grading
- The scene renders into a **floating-point HDR buffer** (`EXT_color_buffer_float` / `half_float`) before tone mapping.
- A **5-mip bloom** pyramid (subtly modulated by a dirty-lens smear map) lets bright windows, sun shafts, and specular glints bleed organically over dark mullions and stone edges.
- A **GPU metering pass** (`meter`) tracks scene luminance, temporal adaptation, overshoot, and sun-disc visibility (driving subtle lens flare).
- The filmic tone mapper adds a slight **cool white-balance toe** in deep shadows (preserving warm sunlight contrast), subtle vignette, and fine **film grain / dither** (eliminating 8-bit banding in dark interiors).

### 1.5 Shadow-occluded volumetric light shafts (temporally reprojected)
- An atmosphere pass raymarches sun shafts against the **sun shadow map + 3D noise** within analytic room bounds, then **temporally reprojects** (`previousVP` + `history`) across frames.
- Because the march samples the shadow map, piers, frames, and mullions carve crisp shadows through the air at low per-frame sample cost.

### 1.6 Extended Dynamic Range (EDR) output from WebGL 2
- To achieve true HDR highlights from a WebGL 2 renderer, the WebGL post-pass compresses output by `pow(3.4, 1/2.2)` into the 8-bit swap chain, and a thin **WebGPU overlay canvas** (`<canvas id="edr">`, `format: "rgba16float"`, `toneMapping: { mode: "extended" }`) copies the WebGL canvas each frame via `copyExternalImageToTexture` and expands highlights back above 1.0 on HDR displays.

---

## 2. Actionable learnings for Cathedrals

Ordered by **visual payoff vs. implementation effort**, respecting Cathedrals' constraints (plain ES modules, static web host, Blender `--full-light` bakes, <= 20 ms median frame at 1080p in the Gothic nave).

### Priority 1: Local baked specular IBL for full-light interiors
- **Current state:** In `src/world/bakedsun.js` (`BakedSunMaterial`, a `MeshStandardNodeMaterial`) and `src/world/churches.js`, `NoSunLightingModel` skips the live directional light and meshes have no `envMap`. Interior stone, polished marble (Byzantine, Renaissance, Baroque), gold mosaics, brass railings, and varnished wood are therefore **100% pure Lambertian diffuse** outside candle reach.
- **Proposed change:**
  1. During `tools/blender/build_church.py --full-light`, render 1–4 small equirectangular or octahedral radiance probes per church (e.g. nave, crossing/apse, exterior) and ship them alongside the lightmaps.
  2. Wire PMREM / octahedral IBL in `src/world/churches.js` and `src/world/bakedsun.js`, scaling indirect specular by roughness-driven Fresnel and baked lightmap luminance (preventing dark recesses from reflecting bright windows).
- **Expected impact:** Polished marble floors, Byzantine gold domes, Baroque gilding, and worn stone immediately gain directional reflections of stained glass and clerestory openings.

### Priority 2: Half-float HDR post-processing + 4–5 mip bloom + filmic grading
- **Current state:** `src/main.js` renders directly without a bloom/post-processing pipeline. Bright stained glass (`src/fx/glasslight.js`) and sunlit clerestories have hard edges against dark stone, and dark interiors can show subtle 8-bit banding.
- **Proposed change:**
  1. Introduce a TSL `PostProcessing` graph (or half-float HDR render target) with a lightweight 4–5 mip bloom pass (~0.5–1 ms at 1080p).
  2. Composite bloom, tone mapping, optional subtle cool-shadow / warm-sun white-balance toe, and fine dither/grain in a single fullscreen pass.
- **Expected impact:** Stained glass windows, altar candles, and sunlit floor patches softly halate over dark mullions and stone tracery, dramatically lifting interior atmosphere.

### Priority 3: World-space macro variation and roughness breakup
- **Current state:** Procedural materials with CC0 scan grain still tile every 2 m (`box_uv(m, 2.0)`), which can become visible across long Romanesque, Gothic, and Baroque naves and floors.
- **Proposed change:**
  - Add a small TSL world-position node (`positionWorld` in metres) in `src/world/bakedsun.js` to drive subtle low-frequency albedo variation (e.g. slight dampness near floor plinths, gentle tonal drift across bays) and **macro roughness breakup** (worn walkways slightly glossier than edges, mortar/recesses matte).
- **Expected impact:** Breaks up visible tiling on large stone walls and floors and gives Priority 1's specular reflections natural surface variation.

### Priority 4: Half-resolution screen-space contact AO
- **Current state:** Baked lightmaps (~6.5–20 texels/m) inevitably soften small contact shadows around column bases, plinths, steps, pews, lecterns, and clergy.
- **Proposed change:**
  - Add a half-res depth-buffer GTAO/SSAO pass (4–6 samples + bilateral blur, ~1–1.5 ms) applied strictly to indirect lighting (`lightMapIrradiance` + specular IBL), never to direct sunlight.
- **Expected impact:** Tighter grounding for carved reliefs, column plinths, stairs, and unbaked props (`src/world/lectern.js`, `src/world/clergy.js`).

### Priority 5: View-aware exposure refinement and optional HDR/EDR output
- **Exposure:** Keep `src/sim/exposure.js` zone-based exposure as the stable baseline, optionally adding a small bounded view-luminance nudge when looking straight up at bright stained glass vs. into dark side chapels.
- **HDR / EDR:** On WebGPU, `toneMapping: { mode: "extended" }` on an `rgba16float` context can be enabled directly (or via Afterlight's ~60-line WebGPU overlay bridge when falling back to WebGL 2) so stained glass and sunlit clerestories genuinely glow on HDR displays with zero impact on SDR devices.

### Priority 6: Shadow-occluded volumetric shafts (later phase)
- **Current state:** `src/fx/glasslight.js` renders fast analytic additive prisms tinted by each stained window.
- **Proposed change:** Once HDR + bloom is live, evaluate whether a half-res depth-aware raymarch against a baked static sun-depth map (feasible because the sun is fixed at 14:30) is worth the frame budget so Gothic piers and tracery slice real shadows through the beams.
