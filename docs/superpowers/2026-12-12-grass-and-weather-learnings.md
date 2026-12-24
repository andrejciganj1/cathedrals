# Grass & Weather Learnings (Inspired by Three.js Grassworks' Public Feature Set)

Date: 2026-12-12  
Reference: `https://grassworks.techredux.co/demo` (publicly visible demo UI & documentation only).

> **Licensing note:** Three.js Grassworks is a commercial, proprietary product (\$100, All Rights Reserved). None of its code or shaders were downloaded or inspected. The notes below cover only standard, original WebGPU/TSL graphics techniques inspired by its publicly visible feature set and adapted to Cathedrals' architecture.

---

## 1. Grass improvements for Cathedrals (`src/world/grass.js`, `src/fx/wind.js`)

Cathedrals already renders instanced five-bladed grass tufts in tiles around the eye, lit by the baked apron / open-ground shadow map, with shared wind sway (`src/world/grass.js`). Four standard techniques would make it feel much richer:

### Priority 1: Player foot interaction (displacement)
- **Technique:** Pass the player's world XZ position (and a small ring buffer of the last 4–8 footstep positions with fade timestamps) as uniforms into `src/world/grass.js`.
- **Effect:** Tufts within ~0.5–0.8 m of the player bend radially outward and downward, then spring back over ~1–2 s as you walk past. Costs ~15 lines of TSL vertex math and adds immediate tactile presence.

### Priority 2: Traveling wind gust waves (multi-layer wind)
- **Current state:** `src/fx/wind.js` provides a shared wind sway.
- **Technique:** Layer two wind scales in world space:
  1. **Traveling gust waves:** Low-frequency noise/sine bands scrolling across `positionWorld.xz - windDir * time` that push whole patches down in sweeping waves.
  2. **High-frequency tip flutter:** Per-tuft phase-offset micro-motion at the blade tips.
- **Visual payoff:** Because bent blades tilt their normals toward/away from the sun, traveling gust waves automatically create visible moving light-and-shadow ripples across the meadow.

### Priority 3: Period- and climate-appropriate grass presets (`src/tuning.js`)
- **Why:** A Mediterranean Roman piazza or Byzantine monastery courtyard shouldn't have the same turf as a northern French Gothic meadow or a Rus' monastery enclosure.
- **Technique:** Add per-period grass parameters in `src/tuning.js` (height, blade width, lean/bow curvature, tuft density, dry-tip tint, and patchiness):
  - **Mediterranean (Early Christian, Byzantine, Renaissance, Baroque):** Shorter, sparser, warmer olive/dry-straw tips around stone paving.
  - **Northern European (Pre-Romanesque, Romanesque, Gothic):** Lush, denser meadow tufts with medium bow.
  - **Rus' & Muscovy:** Slightly taller, wilder monastery-yard grass with stronger wind bend.

### Priority 4: Hybrid blade-to-billboard outer LOD
- **Technique:** Pair distance-based blade segment reduction (`segs: 4 → 3 → 2 → 1`, see `2026-12-12-nanites-performance-learnings.md`) with an optional far billboard/cross-card ring blending smoothly into the ground's turf tint, extending meadow coverage without spiking triangle count.

---

## 2. Weather & moods: what fits Cathedrals' `--full-light` constraint

Grassworks' demo exposes moods such as *Sunny, Golden Hour, Rain, Windy, Calm, Moonlight, Storm*. Before adding weather/mood toggles to Cathedrals, one architectural constraint matters:

> **Cathedrals bakes every church with `--full-light` for a fixed 14:30 sunny sky (`TUNING.sun.hour = 14.5`).** Direct sunlight and stained-glass floor patches are baked into the lightmaps.

### Works cleanly today (no re-bake required)
- **Wind presets (Calm / Breezy / Windy):** Purely dynamic — scales traveling gust waves in grass, tree sway/flutter (`src/world/trees.js`), cloud drift speed (`src/world/ground.js`), and wind ambience in `src/fx/sound.js`.
- **Subtle drifting cloud cover:** Faster/denser clouds in the sky dome with gentle exterior shadow/haze variation while keeping the 14:30 sun consistent with the church's baked lightmaps.

### Conflicts with `--full-light` (defer unless lighting architecture changes)
- **Golden Hour / Moonlight:** Would clash with the 14:30 baked sun angle, exterior shadows, and bright interior floor patches unless churches were re-baked per time of day (impractical for 8 churches).
- **Rain / Storm:** Convincing rain requires overcast diffuse lighting (no crisp sun patches inside or on the apron), wet-surface roughness reduction in `bakedsun.js`, rain streaks, and rain audio. Because `--full-light` merges sun + sky into one lightmap, true overcast/rain would require either separating direct sun from diffuse sky in the bake or keeping rain out of scope.
