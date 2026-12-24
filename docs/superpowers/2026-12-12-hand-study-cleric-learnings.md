# Skin & Character Shading Learnings from Hand Study (for Cathedrals' Clergy)

Date: 2026-12-12  
Reference: `https://hand-lyart.vercel.app/` (Three.js r187, plain unbundled ES modules, custom WebGL 2 skin shader + procedural epidermis tile + screen-space diffusion).

## 1. Can we use it for Cathedrals' priests?

**Not as a drop-in shader, but several of its core skin tricks are a great fit.**

`hand-lyart` is a close-up hero study of a single hand under an orthographic studio camera. Several of its passes are overkill or unsuited for a standing cleric seen at 1.5–15 m inside a cathedral:
- **Skip:** 32-tap PCSS shadow maps per light (`castLight`), fullscreen 16-tap screen-space RGB diffusion (`optics.js`), hand-specific 2D anatomical crease/vein/fingerprint coordinates, and CPU-updated individual hair strands (`groom`).

**Keep:** Five cheap, material-level techniques from `skin.js` that fit directly onto Cathedrals' MakeHuman clerics (`src/world/clergy.js`, `tools/blender/build_cleric.py`) with minimal shader cost and **zero external third-party assets**:

---

## 2. Actionable learnings for Cathedrals' clergy

Cathedrals already renders a per-cleric baked-interior PMREM cube map from the cleric's chest (`src/world/clergy.js`) and builds all seven clerics offline in Blender (`tools/blender/build_cleric.py`). That gives us the exact foundation needed to adopt these five improvements:

### Priority 1: Chromatic AO & per-channel wrapped diffuse for candle light *(Tiny TSL patch, huge realism jump)*
- **Why:** Standard greyscale AO and Lambertian diffuse make skin crevices (eyelids, nostrils, ears, between fingers, under the collar) turn dead charcoal grey, making figures read like wax or plaster.
- **From `skin.js`:**
  - **Chromatic AO:** Raise ambient occlusion to per-channel exponents — `pow(vec3(ao), vec3(0.68, 0.79, 0.87))` — so shadowed skin folds warm slightly toward red (subsurface blood scatter) while specular still multiplies by linear `ao`.
  - **Wrapped RGB diffuse for direct lights (altar candles):** `width = vec3(0.55, 0.35, 0.26); pow(clamp((ndl + width) / (1.0 + width), 0.0, 1.0), vec3(1.33, 1.26, 1.2))` lets warm candlelight wrap softly around cheeks and fingers instead of cutting off sharply at `N·L = 0`.

### Priority 2: Skin-calibrated Fresnel (`F0 ≈ 0.027`) + subtle grazing vellus sheen
- **Why:** Default dielectric `F0 = 0.04` reads slightly plastic on skin under grazing window light.
- **From `skin.js`:**
  - Lower skin `F0` to ~`0.027` (or `ior ≈ 1.38–1.40` on `MeshPhysicalNodeMaterial`) with roughness around `0.42–0.50` so the existing interior PMREM probe gives soft, natural oil sheen instead of plastic gloss.
  - Add a subtle cool grazing rim (`~0.04 * pow(1 - N·V, 3) * ao * envTint`) to mimic fine facial/vellus hair catching bright clerestory windows.

### Priority 3: Procedural epidermis micro-detail tile (`epidermis()`) *(Zero download bytes)*
- **Why:** Uniform skin textures look airbrushed up close when the player walks right up to a cleric.
- **From `skin.js`:**
  - Generate one small deterministic tileable `DataTexture` at startup (Voronoi pores in R, interlocking skin polygons in G, multi-octave mottling in B, fine grain in A) — 100% procedural, no asset lock entry needed.
  - Sample in object space (`positionLocal`, triplanar to avoid UV seams) to add subtle warm/cool skin mottling, gentle micro-normal breakup, and **roughness variation (`±0.08`)** across the face and hands.

### Priority 4: Bake per-vertex cavity AO in `tools/blender/build_cleric.py`
- **Why:** Clerics are unbaked dynamic props lit by a single chest PMREM probe, so fine self-shadowing (eye sockets, nose wings, fingers, cloth pleats under the chasuble) is currently missing.
- **From `model.js` / `skin.js`:**
  - Bake a single `float cavity` vertex attribute in Blender during `build_cleric.py` (negligible GLB size impact, runs on CPU queue) and feed it into Priority 1's chromatic AO on skin and linear AO on vestments.

### Priority 5: Lightweight quantized vertex deltas for subtle liturgical gestures *(Optional, later)*
- **Current state:** `src/sim/clergy.js` only applies gentle idle breathing/head motion to a static mesh.
- **From `model.js` / `motion.js`:** If we later add small blessing or page-turning gestures without a full runtime skeletal animation system, `hand-lyart`'s `Int16` position offsets + `Int8` normal offsets show how compact baked pose deltas can be.
