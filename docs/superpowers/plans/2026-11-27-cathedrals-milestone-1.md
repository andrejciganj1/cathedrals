# Cathedrals Milestone 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A browser page where you walk along a road on flat ground to a Romanesque and a Gothic church,
circle them, enter them, and see baked soft light plus a live moving sun with stained-glass light, with one
info panel per church, a handful of quiz points and a timeline bar, all text sourced from a reviewed
`research/` folder.

**Architecture:** Each church is defined in pure Python (geometry kit + church definition, testable without
Blender). A headless Blender script turns a definition into meshes, generates textures, bakes indirect
light into lightmaps, and exports `models/<id>/<id>.glb` plus `manifest.json` (colliders, interiors,
windows, quiz targets, panel, candles, lightmaps, all in three.js coordinates). The page (plain ES modules,
three@0.160.0) reads `src/world/layout.json`, streams churches by distance, and runs pure, Node-tested
logic from `src/sim/` (walking, collision, sun, exposure, glass projection, picking, quiz, timeline).

**Tech Stack:** three@0.160.0 via import map (GLTFLoader, MeshoptDecoder, Sky), plain ES modules, no
bundler; Node 22 `node --test`; Blender 5.3 headless Python (Cycles on Metal GPU), numpy in Blender's
Python for textures; system Python 3 `unittest` for pure geometry; Playwright via `npx` for page checks.

**Spec:** `docs/superpowers/specs/2026-11-27-cathedrals-design.md`

## Global Constraints

- Desktop browser from a link, no install; keyboard and mouse. Static web host (not a claude.ai artifact).
- Plain ES modules; three@0.160.0 from the import map in `index.html`; no bundler, no npm dependencies in the page.
- Models only from Blender Python scripts run headless, deterministic; no hand-placed geometry, no third-party models, textures or photos.
- Churches are idealised and era-representative; real buildings appear only as information.
- Imagery: geometric and abstract ornament and glass; no figures (no statues, carved figures, crucifixes, pictorial glass, frescoes, icons).
- Terrain is flat and empty: ground, one road, sky. Nothing else.
- Daytime only: the sun moves between hour 8 and hour 18. No dusk or night.
- Lighting: Blender bakes indirect light only; the sun is a live three.js directional light with real-time shadows.
- All player-facing text lives in `src/text/en.js`; every fact in it cites a fact id in a `research/` file; English only.
- Research files carry `status: draft | reviewed | approved`; only the user sets `approved`; `--publish` checks require `approved`.
- Churches always face east (altar east, door west, as real churches traditionally do): a placement is a translation only.
- Every gameplay number lives in `src/tuning.js`.
- `src/sim/` imports nothing from three.js or the DOM.
- Budgets: each church's `.glb` plus its lightmaps and textures at most 8 MB; median frame time at most 20 ms at 1920x1080 inside the Gothic nave on the dev Mac.
- Do not use em dashes in any text the player sees.

## Review Focus

1. **AZERTY and other layouts:** a French user presses the keys in the WASD position and must walk. Movement keys are read from `KeyboardEvent.code`, never `key` (test in Task 8).
2. **Sun on the wrong side of a stained-glass window, or very low:** no coloured patch, no patch projected backwards or stretched to infinity (test in Task 11).
3. **Walking through the west door and out again at any hour:** exposure changes smoothly, with no blown-out or black frames, and stays within the outside/inside range (test in Task 9).
4. **Getting stuck:** the player fits through every door and between every pair of arcade piers, and can walk from the road to the altar of each church (tests in Tasks 5 and 10, Python flood fill over colliders; Task 8 for the JS circle mover in a doorway).
5. **A church model fails to load or is stale:** the page keeps running, the church shows as a placeholder block, colliders still work, and the rest of the world is unaffected (test in Task 7).

---

## File Structure

```
index.html                      page shell, import map, HUD markup, styles
src/tuning.js                   every number
src/main.js                     boot: renderer, scene, loop, ?debug / ?view / ?hour
src/world/layout.json           road points, church placements, start
src/world/ground.js             ground plane, road ribbon, Sky
src/world/churches.js           manifest + glb loading, lightmaps, placeholders
src/client/input.js             keyboard (by code), pointer lock, mouse look
src/fx/sunlight.js              directional light, shadow camera fitting, candles
src/fx/glasslight.js            stained-glass floor patches, light shafts, dust
src/ui/hud.js                   crosshair, prompts, score, hour readout
src/ui/panel.js                 info panel overlay
src/ui/timeline.js              timeline bar overlay
src/ui/quiz.js                  quiz overlay
src/text/en.js                  all player-facing text with sources
src/sim/place.js                local <-> world for placements
src/sim/collide.js              circle vs boxes mover
src/sim/player.js               walking step
src/sim/keys.js                 KeyboardEvent.code -> action
src/sim/sun.js                  hour -> sun direction
src/sim/exposure.js             exposure target + adaptation
src/sim/glass.js                window projection + quad clipping
src/sim/pick.js                 ray vs boxes
src/sim/quiz.js                 quiz state
src/sim/stream.js               which churches to load/unload
src/sim/timeline.js             timeline entries + approach points
tests/*.test.mjs                Node tests for src/sim and tools/content.mjs
tools/serve.py                  local static server (deep listen queue)
tools/page_check.cjs            loads page, fails on errors, optional screenshot
tools/look_check.cjs            named views -> PNGs, frame time, asset bytes
tools/content.mjs               checkContent() pure
tools/content_check.mjs         CLI around checkContent
tools/blender/geom.py           Mesh, transforms, to_three, uv, bounds (pure)
tools/blender/kit.py            geometry kit (pure)
tools/blender/church.py         Church/Window dataclasses, manifest() (pure)
tools/blender/churches/romanesque.py, gothic.py   build() -> Church (pure)
tools/blender/glass_pattern.py  abstract glass pattern generator (pure)
tools/blender/textures.py       stone/floor/roof textures (numpy, Blender Python)
tools/blender/build_church.py   bpy: objects, materials, bake, export, manifest
tools/blender/check_build.py    budgets + manifest/glb consistency (pure)
tools/blender/test_*.py         unittest files
models/<id>/                    build output (committed)
research/README.md, periods/*.md, churches/*.md
CLAUDE.md, README.md
```

Coordinates: Python definitions use Blender axes (x east, y north, z up, metres). Church-local origin is
the centre of the west door threshold at floor level; the nave runs toward +x. `geom.to_three((x, y, z))`
returns `(x, z, -y)`. Everything in a manifest is three.js church-local; the page adds the placement.

Commands used throughout:
- Python unit tests: `for f in tools/blender/test_*.py; do python3 -I "$f" || exit 1; done`
- Node tests: `node --test 'tests/*.test.mjs'`
- Build a church: `blender -b --factory-startup --python-exit-code 1 --python tools/blender/build_church.py -- <id> models/<id>`
- Serve: `python3 -I tools/serve.py 8200`
- Page check: `NODE_PATH=$(dirname $(find ~/.npm/_npx -maxdepth 3 -path '*node_modules/playwright' | head -1)) node tools/page_check.cjs "http://localhost:8200/?debug" shots/<name>.png` (run `npx -y playwright@1.56.1 --version` once first so the package is cached)

---

### Task 1: Page skeleton, flat world and page check

**Files:**
- Create: `index.html`, `src/main.js`, `src/tuning.js`, `src/world/ground.js`, `src/world/layout.json`, `tools/serve.py`, `tools/page_check.cjs`, `CLAUDE.md`, `README.md`
- Modify: `.gitignore` (add `shots/`, `models/*/plain/`)

**Interfaces:**
- Produces: `TUNING` (named export of `src/tuning.js`) with at least
  `TUNING.player = { eye: 1.65, radius: 0.3, walk: 1.4, run: 4.0, lookSensitivity: 0.0022 }`,
  `TUNING.sun = { minHour: 8, maxHour: 18, startHour: 10, secondsPerHour: 60, maxElevationDeg: 60, bakeElevationDeg: 50, bakeAzimuthDeg: 180, shadowMapSize: 4096 }`,
  `TUNING.exposure = { outside: 1.0, inside: 2.6, blendDistance: 4.0, tau: 1.2 }`,
  `TUNING.stream = { loadRadius: 250, keepRadius: 400 }`,
  `TUNING.pick = { range: 45 }`, `TUNING.glass = { minSunY: 0.05, patchIntensity: 1.4 }`.
- Produces: `layout.json` shape
  `{ "road": { "width": 6, "points": [[0,0],[-8,60],[0,120],[8,180],[0,250],[-6,320]] }, "churches": [ { "id": "romanesque", "era": 3, "pos": [14, 95] }, { "id": "gothic", "era": 4, "pos": [14, 235] } ], "start": { "pos": [0, 5], "yaw": 3.14159 } }`
  (`pos` is world `[x, z]` of the church-local origin; yaw 0 looks toward -z, positive yaw turns left.)
- Produces: `window.game = { scene, camera, renderer, state }` when `?debug` is in the URL;
  `?view=x,y,z,tx,ty,tz` fixes the camera; `?hour=H` fixes the sun hour (used from Task 9).
- Produces: `createGround(scene, layout) -> void` in `src/world/ground.js`.

- [ ] **Step 1:** Write `tools/serve.py`: `ThreadingHTTPServer` on 127.0.0.1 with `request_queue_size = 128`, args `[port=8000] [dir=.]`, serving `.glb` as `model/gltf-binary` and `.webp` as `image/webp`. (The default queue of 5 drops module requests on macOS.)
- [ ] **Step 2:** Write `index.html` with the import map (`three` -> `https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js`, `three/addons/` -> `.../examples/jsm/`), a full-window canvas, an empty `#hud` container, and `<script type="module" src="src/main.js">`.
- [ ] **Step 3:** Write `src/world/ground.js` `createGround(scene, layout)`: a 2 km flat ground plane (`MeshStandardMaterial`, muted earth colour, receives shadows), the road as a flat ribbon 6 m wide following `layout.road.points` with a Catmull-Rom curve, 2 cm above the ground, packed-earth colour, and three's `Sky` addon. Nothing else on the ground.
- [ ] **Step 4:** Write `src/main.js`: WebGLRenderer (antialias, `ACESFilmicToneMapping`, `SRGBColorSpace`, shadows on, `PCFSoftShadowMap`), perspective camera 70 degrees at `layout.start` and eye height, render loop, resize handling, `?view` and `?debug` handling.
- [ ] **Step 5:** Write `tools/page_check.cjs`: launch Chrome via Playwright (`channel: "chrome"`, `--use-angle=metal --enable-gpu`), viewport 1280x800, record page errors and console errors, wait for `window.game` (15 s), wait 3 s more, optional screenshot to argv[3], print `OK` and exit 0 only if no errors.
- [ ] **Step 6: Verify**
  Run: `python3 -I tools/serve.py 8200` (background), then the page check with `shots/task1.png`.
  Expected: `OK`. Open the screenshot: ground, road, sky visible.
- [ ] **Step 7:** Write `CLAUDE.md` (run, test, build commands from this plan's command list; the constraints from Global Constraints; the coordinate note above) and a short `README.md`.
- [ ] **Step 8: Commit**
  `git add -A && git commit -m "feat: page skeleton with flat ground, road and sky"`

---

### Task 2: Content check tool

**Files:**
- Create: `tools/content.mjs`, `tools/content_check.mjs`, `tests/content.test.mjs`, `src/text/en.js` (skeleton)

**Interfaces:**
- Produces: `parseResearch(markdown: string) -> { status: string|null, facts: Set<string> }`: status from front matter line `status: <value>` between the leading `---` lines; facts are ids from lines matching `/^- (F\d+):/`.
- Produces: `collectSources(text: object) -> Array<{ path: string, source: string }>`: walks the `TEXT` object recursively; every object with a `source` key (string or array of strings) yields one entry per source; `path` is the dotted key path.
- Produces: `checkContent(text: object, readFile: (relPath) => string|null, { publish: boolean, quizIds: string[] }) -> { errors: string[], warnings: string[] }`.
- Produces: `src/text/en.js` exports `TEXT = { ui: {}, eras: {}, quiz: {} }` (filled in Tasks 12 and 13).

- [ ] **Step 1: Write the failing tests** in `tests/content.test.mjs`:

```js
import { test } from "node:test";
import assert from "node:assert/strict";
import { parseResearch, collectSources, checkContent } from "../tools/content.mjs";

const FILE = "---\ntitle: X\nstatus: reviewed\n---\n## Facts\n- F1: one [S1]\n- F2: two [S1]\n";
const read = (p) => (p === "research/churches/x.md" ? FILE : null);

test("parses status and fact ids", () => {
  const r = parseResearch(FILE);
  assert.equal(r.status, "reviewed");
  assert.deepEqual([...r.facts], ["F1", "F2"]);
});
test("collects sources with their key paths", () => {
  const s = collectSources({ a: { b: { text: "t", source: "research/churches/x.md#F1" } }, c: [{ text: "u", source: ["r#F1", "r#F2"] }] });
  assert.deepEqual(s.map((e) => e.path), ["a.b", "c.0", "c.0"]);
});
test("missing file and missing fact are errors", () => {
  const t = { a: { text: "t", source: "research/churches/nope.md#F1" }, b: { text: "u", source: "research/churches/x.md#F9" } };
  assert.equal(checkContent(t, read, { publish: false, quizIds: [] }).errors.length, 2);
});
test("text without a source is an error unless it is under ui", () => {
  assert.equal(checkContent({ eras: { r: { text: "t" } } }, read, { publish: false, quizIds: [] }).errors.length, 1);
  assert.equal(checkContent({ ui: { read: "E  Read" } }, read, { publish: false, quizIds: [] }).errors.length, 0);
});
test("non-approved source warns in dev and fails in publish mode", () => {
  const t = { a: { text: "t", source: "research/churches/x.md#F1" } };
  assert.equal(checkContent(t, read, { publish: false, quizIds: [] }).warnings.length, 1);
  assert.equal(checkContent(t, read, { publish: true, quizIds: [] }).errors.length, 1);
});
test("quiz ids in manifests and text must match both ways", () => {
  const t = { quiz: { "gothic.rose-window": { question: "q", options: ["a", "b", "c"], answer: 0, explain: "e", source: "research/churches/x.md#F1" } } };
  const r = checkContent(t, read, { publish: false, quizIds: ["gothic.flying-buttress"] });
  assert.equal(r.errors.length, 2);
});
test("em dash in player-facing text is an error", () => {
  const t = { ui: { x: "a — b" } };
  assert.equal(checkContent(t, read, { publish: false, quizIds: [] }).errors.length, 1);
});
```

- [ ] **Step 2:** Run `node --test tests/content.test.mjs`. Expected: FAIL (module not found).
- [ ] **Step 3:** Implement `tools/content.mjs`. Rules: an object with a `text`, `question` or `explain` string outside `ui` must carry `source`; sources are `<relPath>#<factId>`; any string anywhere containing U+2014 is an error.
- [ ] **Step 4:** Implement `tools/content_check.mjs [--publish]`: imports `src/text/en.js`, reads `models/*/manifest.json` to collect quiz ids as `<church id>.<target id>` (no manifests yet means an empty list), prints each error and warning, prints `OK` and exits 0 when there are no errors.
- [ ] **Step 5:** Run `node --test tests/content.test.mjs` and `node tools/content_check.mjs`. Expected: PASS; `OK`.
- [ ] **Step 6: Commit** `git add -A && git commit -m "feat: content check linking game text to research facts"`

---

### Task 3: Research folder and first drafts

**Files:**
- Create: `research/README.md`, `research/periods/03-romanesque.md`, `research/periods/04-gothic.md`, `research/churches/speyer-cathedral.md`, `research/churches/durham-cathedral.md`, `research/churches/basilica-of-saint-denis.md`, `research/churches/chartres-cathedral.md`

**Interfaces:**
- Produces: the file format `tools/content.mjs` parses. Every file:

```markdown
---
title: Chartres Cathedral
status: draft
---
## Summary
(two or three sentences)

## Facts
- F1: <one checkable statement> [S1]
- F2: ... [S2, S3]

## Sources
- S1: <author, title, publisher, year, page> or <organisation, page title, URL, accessed YYYY-MM-DD>

## Open questions
- <disagreements between sources, uncertain dates>

## Review log
| Date | Reviewer | Result | Changes |
|------|----------|--------|---------|
```

- Period files' facts cover at least: approximate dates (marked "c."), defining structural elements (one fact per element used as a quiz target in Tasks 5 and 10: barrel vault, groin vault, round arch, apse, west towers; pointed arch, rib vault, flying buttress, rose window, triforium, clerestory, compound pier), how light was handled, regional variation across Europe (not framed as one nation's style), and what glass looked like.
- Church files' facts: location, main construction dates, why it matters for its era, two or three distinctive features.

- [ ] **Step 1:** Write `research/README.md`: purpose (single source of facts for the game), the format above, status meanings (`draft`: written, not reviewed; `reviewed`: at least one other model reviewed it and every point raised is resolved or listed under Open questions; `approved`: set by the user only), source rules (prefer standard architectural histories, official sites of the buildings, UNESCO World Heritage listings; no unsourced facts; record disagreements instead of picking one silently), and the review procedure (Step 3).
- [ ] **Step 2:** Research and draft the six files with web search, `status: draft`. Each fact carries at least one source; dates that sources give differently go under Open questions with both values.
- [ ] **Step 3:** Review each file with a different model: dispatch one subagent per file (Agent tool with `model: "sonnet"`, then a second pass with `model: "fable"` for the two period files), prompt: "Check every fact in this file against its cited source and your knowledge. List facts that are wrong, unsupported by the cited source, disputed, or framed in a politically, nationally or culturally partial way. Do not rewrite the file." Apply the corrections, add a row per review to the Review log (date, model, result, changes), and set `status: reviewed` when nothing raised is unresolved.
- [ ] **Step 4: Verify** `grep -L "^status: reviewed" research/*/*.md` prints nothing, and every file has at least one Review log row.
- [ ] **Step 5: Commit** `git add research && git commit -m "docs: research drafts for Romanesque and Gothic, reviewed"`

---

### Task 4: Geometry core and kit

**Files:**
- Create: `tools/blender/geom.py`, `tools/blender/kit.py`, `tools/blender/test_geom.py`, `tools/blender/test_kit.py`

**Interfaces:**
- Produces in `geom.py` (pure Python, stdlib only):
  - `@dataclass Mesh: verts: list[tuple[float,float,float]]; faces: list[tuple[int,...]]; material: str; tag: str | None = None; uvs: list[list[tuple[float,float]]] | None = None` (faces counter-clockwise seen from outside; `uvs` per face per corner)
  - `translate(m, dx, dy, dz) -> Mesh`, `rotate_z(m, deg, origin=(0,0,0)) -> Mesh`, `mirror_y(m) -> Mesh` (flips winding), `bounds(m) -> ((x0,y0,z0),(x1,y1,z1))`, `face_normal(m, i) -> (x,y,z)`, `area(m) -> float`
  - `box_uv(m, tile_m: float) -> Mesh`: each face takes the two world axes across its dominant normal axis, divided by `tile_m`
  - `to_three(p) -> (x, z, -y)`, `box_to_three(min, max) -> (min3, max3)`, `footprint_to_three((x0,x1,y0,y1)) -> {"x0","x1","z0","z1"}` with `z0=-y1, z1=-y0`
- Produces in `kit.py` (pure Python; arch kinds `"round"`, `"pointed"`, `"rect"`, `"circle"`):
  - `arch_shape(kind, u: float) -> float`: normalised height for `u` in [-1, 1], 0 at |u|=1, 1 at u=0; round `sqrt(1-u^2)`; pointed is the equilateral arch (each side an arc of radius = span centred on the opposite springing point), normalised to rise 1
  - `arch_curve(kind, span, rise=None, n=16) -> list[(u, z)]`: n+1 points from `-span/2` to `span/2`; default rise `span/2` (round) or `span*sqrt(3)/2` (pointed)
  - `@dataclass Opening: u0: float; width: float; sill: float; spring: float; kind: str; rise: float | None = None` (circle: centre height `spring`, radius `width/2`, `sill` ignored)
  - `box(x0,x1,y0,y1,z0,z1, material, tag=None) -> Mesh`
  - `lathe(profile: list[(r,z)], segments, material, center=(0,0)) -> Mesh`
  - `gable_roof(x0,x1,y0,y1,z_eave,z_ridge,overhang,material) -> Mesh` (ridge along x)
  - `wall(length, height, thickness, openings: list[Opening], material, n=12) -> Mesh` in x [0,length], y [0,thickness], z [0,height], with reveals through the thickness
  - `wall_footprint(length, thickness, openings) -> list[(x0,x1,y0,y1)]`: footprint boxes of the wall minus openings whose `sill == 0`
  - `barrel_vault(span, length, thickness, kind, material, n=24) -> Mesh` axis along x from 0 to length, centred on y=0, springing z=0
  - `cross_vault(span_y, length_x, rise, kind, material, n=16, rib=None) -> list[Mesh]`: intrados z = `rise * max(arch_shape(kind, 2y/span_y), arch_shape(kind, 2x/length_x - 1))` over x [0,length_x], y [-span_y/2, span_y/2]; shell thickness 0.4 m upward; if `rib = (width, depth, material)`, add diagonal ribs along the groins and one transverse rib at x=0, each hanging `depth` below the surface
  - `half_dome(radius, material, n=16) -> Mesh`: quarter sphere, open toward -x, centre at origin, springing z=0
  - `arc_beam(p0, p1, rise, width, depth, material, n=12) -> Mesh`: a beam following a quadratic Bezier from p0 to p1 with its control point raised by `rise` (flying buttress arch)
  - `compound_pier(core_r, shaft_r, height, material, shafts=4, segments=16) -> list[Mesh]`
  - `spire(half_width, height, material, sides=8) -> Mesh`

- [ ] **Step 1: Write the failing tests** in `test_geom.py` and `test_kit.py` (`unittest`, run as scripts). Assertions:
  - `to_three((1,2,3)) == (1,3,-2)`; `footprint_to_three((0,4,1,2)) == {"x0":0,"x1":4,"z0":-2,"z1":-1}`
  - `mirror_y` of a box keeps every face normal pointing away from the box centre
  - `box_uv` on a 4 m wall with `tile_m=2` gives u spanning 2.0
  - `arch_curve("round", 4)` ends at `(-2,0)` and `(2,0)`, apex `(0,2)`; `arch_curve("pointed", 4)` apex `(0, 4*sqrt(3)/2)` within 1e-6; heights rise monotonically to the apex
  - `wall(10, 8, 1.5, [Opening(4, 2, 0, 3, "round")], "stone")`: front-face area (faces with normal -y) within 1% of `10*8 - (2*3 + pi*1*1/2)`; a ray along +y through `(5, -1, 2)` hits no face
  - `wall_footprint(10, 1.5, [Opening(4, 2, 0, 3, "round")]) == [(0,4,0,1.5),(6,10,0,1.5)]`; an opening with `sill=2` does not split the footprint
  - `cross_vault(14, 7.5, 12, "pointed", "stone")`: surface z is 0 at the four corners, `12` at the centre (within 1e-6), symmetric in y, and non-decreasing from a corner along the diagonal to the centre
  - `half_dome(5, "stone")` (open toward -x, so it extends toward +x) has bounds x [0,5], y [-5,5], z [0,5]
  - `arc_beam((0,0,10),(6,0,14), 2, 0.6, 0.8, "stone")` has vertices within 0.5 m of both endpoints
  - every kit mesh has no degenerate faces (area > 1e-9) and indices in range
- [ ] **Step 2:** Run the Python tests. Expected: FAIL (modules missing).
- [ ] **Step 3:** Implement `geom.py`.
- [ ] **Step 4:** Implement `kit.py`. `wall` algorithm (the one choice the tests do not pin): cut the wall at every opening's `u0` and `u0+width` into vertical slices; a solid slice is one quad; an opening slice is a quad below the sill (if `sill > 0`) and a strip between the opening's top curve (`arch_curve` sampled at the slice's n points, raised by `spring`) and the wall top; a circle opening splits its slice into the strip below and the strip above the circle. Back face mirrors the front; reveals extrude the opening outline through the thickness.
- [ ] **Step 5:** Run the Python tests. Expected: PASS.
- [ ] **Step 6: Commit** `git add tools/blender && git commit -m "feat: pure geometry kit for church building"`

---

### Task 5: Church model and Romanesque definition

**Files:**
- Create: `tools/blender/church.py`, `tools/blender/churches/__init__.py`, `tools/blender/churches/romanesque.py`, `tools/blender/test_church.py`, `tools/blender/test_romanesque.py`, `tools/blender/reach.py`

**Interfaces:**
- Consumes: Task 4 `geom`, `kit`.
- Produces in `church.py`:
  - `@dataclass Window: id: str; corners: list[(x,y,z)]  # 4 corners on the inner face, counter-clockwise seen from inside; inward: (x,y,z); glass: "clear" | "stained"; seed: int; shape: str  # arch kind`
  - `@dataclass Church: id: str; era: int; meshes: list[Mesh]; colliders: list[(x0,x1,y0,y1)]; interiors: list[((x0,y0,z0),(x1,y1,z1))]; windows: list[Window]; door: (x, y, width); panel: (x, y, z); candles: list[(x,y,z)]` with method `add(mesh, collide=True)` (adds the mesh; if `collide` and the mesh's `z0 < 2.0`, adds its footprint as a collider) and property `quiz -> dict[tag, bounds]` (union of bounds of meshes with that tag)
  - `manifest(church) -> dict` with keys `id, era, door {x,z,width}, bounds {min,max}, colliders [{x0,x1,z0,z1}], interiors [{min,max}], windows [{id,corners,inward,glass,shape}], quiz [{id,min,max}], panel [x,y,z], candles [[x,y,z]]`, all three.js church-local
- Produces in `reach.py`: `reachable(colliders, start_xy, goal_xy, radius, cell=0.1, margin=20) -> bool` (4-connected flood fill over a grid; a cell is blocked if within `radius` of any collider box)
- Produces: `churches/romanesque.py` `build() -> Church` with `id="romanesque"`, `era=3`.
- Romanesque dimensions (plausible for a mid-sized abbey church, c. 1100; the builder may adjust within 10% if proportions look wrong in screenshots): 8 nave bays of 5 m (nave 40 m), nave clear width 10 m, nave walls 1.8 m thick, nave barrel vault with transverse arches springing at 13 m (crown 18 m), aisles 5 m clear on both sides with groin vaults (`cross_vault`, round, crown 9 m), arcade of round arches on alternating cylindrical columns (radius 0.7 m) and square piers (1.8 m), one small round-headed clerestory window (1.0 x 2.2 m) per bay per side, one aisle window (0.9 x 1.8 m) per bay per side, clear glass, semicircular apse radius 5 m with `half_dome` and three windows, two west towers 7 m square to 28 m with pyramid caps, west door 3 m wide x 5 m (round arch), stone floor, tile gable roofs, a stone altar block in the apse with two candles, panel at `(-12, 6, 0)` outside the door.
- Quiz tags: `barrel-vault`, `groin-vault`, `round-arch` (arcade arches), `apse`, `west-towers`.
- Interiors: nave plus aisles plus apse boxes.

- [ ] **Step 1: Write the failing tests:**
  - `test_church.py`: `manifest()` converts a collider `(0,4,1,2)` to `{"x0":0,"x1":4,"z0":-2,"z1":-1}` and a window corner `(1,2,3)` to `[1,3,-2]`; `add()` skips the collider for a mesh starting at z=5; `quiz` unions two meshes with the same tag
  - `test_romanesque.py`: `build()` has `id == "romanesque"`, era 3; the five quiz tags are present; overall bounds height between 25 and 32 m; door width 3; every window has `glass == "clear"`; `reachable(c.colliders, (-10, 0), (42, 0), 0.3)` is True (road side to the altar area); between every adjacent pair of arcade supports the gap is at least 1.2 m (`reachable` from the nave centre line to the aisle centre line at each bay); no collider overlaps the door gap `x in [-0.5, 0.5], y in [-1.5, 1.5]`
- [ ] **Step 2:** Run the Python tests. Expected: FAIL.
- [ ] **Step 3:** Implement `church.py`, `reach.py`, `churches/romanesque.py` (compose kit pieces; the west wall uses `collide=False` plus `wall_footprint` colliders; every stone surface uses `box_uv(m, 2.0)`).
- [ ] **Step 4:** Run the Python tests. Expected: PASS.
- [ ] **Step 5: Commit** `git add tools/blender && git commit -m "feat: Romanesque church definition and manifest"`

---

### Task 6: Blender build: textures, bake, export, checks

**Files:**
- Create: `tools/blender/glass_pattern.py`, `tools/blender/textures.py`, `tools/blender/build_church.py`, `tools/blender/check_build.py`, `tools/blender/test_glass_pattern.py`, `tools/blender/test_check_build.py`
- Output: `models/romanesque/romanesque.glb`, `models/romanesque/manifest.json`, `models/romanesque/lightmaps/*.webp`, `models/romanesque/glass/*.webp`

**Interfaces:**
- Consumes: Task 5 `Church`, `manifest()`.
- Produces in `glass_pattern.py`: `pattern(seed: int, w: int, h: int, shape: str, stained: bool) -> list[list[(r,g,b)]]` (rows of 0..255 tuples): stained glass is an abstract geometric pattern of lozenges and roundels in a fixed palette (deep blue, ruby red, gold, green, white) separated by dark lead lines 2 px wide; clear glass is pale green-grey with faint quarry (diamond) leading; pixels outside the arch shape are black (0,0,0).
- Produces in `check_build.py`: `check(out_dir: str, church_id: str, budget_mb=8.0) -> list[str]` (empty means pass): manifest has every required key; every `lightmaps` and `glass` file it names exists; total bytes of the `.glb`, lightmaps and glass at most budget; every mesh name in the glb JSON chunk that the manifest's `lightmaps` lists exists.
- Produces: final `manifest.json` = `church.manifest()` plus `model: "<id>.glb"`, `source: <sha256 of the church definition's manifest() JSON>`, `lightmaps: { "<mesh name>": { "file": "lightmaps/<mesh>.webp", "intensity": <float> } }`, and per window `texture: "glass/<window id>.webp"`.
- Materials (Blender names, also glTF material names): `stone_romanesque` (warm sandstone), `stone_gothic` (pale limestone), `floor_flag` (flagstones), `roof_tile`, `roof_lead`, `wood_door`, `glass_clear`, `glass_stained`, `altar`.

- [ ] **Step 1: Write the failing tests:** `test_glass_pattern.py`: same seed gives identical output; different seeds differ; every stained pixel inside the shape is a palette colour or lead; a corner pixel of a `"round"` window is black. `test_check_build.py`: builds a temp dir with a fake manifest and files; asserts an over-budget total, a missing lightmap file and a missing key each give one error, and a valid dir gives none.
- [ ] **Step 2:** Run the Python tests. Expected: FAIL.
- [ ] **Step 3:** Implement `glass_pattern.py` and `check_build.py`.
- [ ] **Step 4:** Implement `textures.py` (numpy, runs in Blender's Python): `ashlar(seed, size=1024, tone) -> ndarray`, `flagstones(seed, size=1024)`, `roof(seed, size=512, kind)`, each tileable, plus a matching normal map per texture from its height. Saved as WebP quality 85.
- [ ] **Step 5:** Implement `build_church.py <id> <out_dir>`:
  1. Import `churches.<id>.build()`; clear the scene.
  2. Merge meshes by material into one object per material (name `<id>_<material>`); stained and clear glass panes as their own objects per window (name `<id>_glass_<window id>`), excluded from the bake.
  3. Create materials with the generated textures (Principled BSDF, base colour + normal).
  4. For each non-glass object: add UV layer `Lightmap` (`lightmap_pack` or `smart_project` with margin), image size by surface area (1024 to 4096), bake `DIFFUSE` with only the indirect pass (no direct, no colour) using Cycles on the Metal GPU, a Nishita sky and a sun lamp at elevation `50` and azimuth `180` (same as `TUNING.sun.bake*`), 256 samples with denoising. Scale by a per-object factor so the brightest 99th-percentile texel maps to 0.9, store the inverse as `intensity`; save WebP.
  5. Export GLB (`export_yup=True`, meshopt compression, both UV layers, no lights, no cameras).
  6. Write `manifest.json`, run `check_build.check()`, exit 1 with the errors if any.
- [ ] **Step 6: Verify**
  Run: `blender -b --factory-startup --python-exit-code 1 --python tools/blender/build_church.py -- romanesque models/romanesque`
  Expected: exit 0, prints the total size (at most 8 MB). Run the Python tests: PASS.
- [ ] **Step 7: Commit** `git add tools/blender models/romanesque && git commit -m "feat: Blender build with baked indirect light for the Romanesque church"`

---

### Task 7: Loading churches into the page

**Files:**
- Create: `src/sim/place.js`, `src/sim/stream.js`, `src/world/churches.js`, `tests/place.test.mjs`, `tests/stream.test.mjs`
- Modify: `src/main.js`

**Interfaces:**
- Consumes: Task 1 `layout.json`, `TUNING.stream`; Task 6 manifest.
- Produces in `src/sim/place.js`: `toWorld(placement, [x,y,z]) -> [x,y,z]` (adds `pos[0]` to x and `pos[1]` to z), `toLocal(placement, [x,y,z])`, `boxToWorld(placement, {x0,x1,z0,z1}) -> {x0,x1,z0,z1}`, `aabbToWorld(placement, {min,max}) -> {min,max}`.
- Produces in `src/sim/stream.js`: `plan(player: {x,z}, churches: [{id, pos}], loaded: Set<string>, loadRadius, keepRadius) -> { load: string[], unload: string[] }` (load if within `loadRadius` and not loaded; unload if loaded and beyond `keepRadius`; sorted nearest first).
- Produces in `src/world/churches.js`: `createChurches(scene, layout) -> { update(player), all(): ChurchState[] }` where `ChurchState = { id, era, placement, manifest|null, colliders (world), interiors (world), windows (world), quiz (world), status: "pending"|"placeholder"|"loaded"|"failed" }`. Manifests are fetched for every church at start (they are small) so colliders, timeline and quiz work before models load. A church whose manifest or model fails to load, or whose model lacks a mesh the manifest names, logs one `console.warn` and keeps a placeholder: a grey box of its manifest `bounds` (or 20 x 20 x 15 m without a manifest).
- Lightmaps: for each mesh named in `manifest.lightmaps`, load the WebP, `colorSpace = SRGBColorSpace`, `channel = 1`, assign as `material.lightMap` with `lightMapIntensity = intensity`; all church meshes cast and receive shadows; glass meshes cast no shadow.

- [ ] **Step 1: Write the failing tests:**

```js
import { test } from "node:test";
import assert from "node:assert/strict";
import { toWorld, toLocal, boxToWorld } from "../src/sim/place.js";
import { plan } from "../src/sim/stream.js";
const P = { pos: [14, 95] };
test("place round-trips", () => {
  assert.deepEqual(toWorld(P, [1, 2, 3]), [15, 2, 98]);
  assert.deepEqual(toLocal(P, toWorld(P, [1, 2, 3])), [1, 2, 3]);
  assert.deepEqual(boxToWorld(P, { x0: 0, x1: 4, z0: -2, z1: -1 }), { x0: 14, x1: 18, z0: 93, z1: 94 });
});
const C = [{ id: "a", pos: [0, 100] }, { id: "b", pos: [0, 600] }];
test("loads near, keeps within hysteresis, unloads far", () => {
  assert.deepEqual(plan({ x: 0, z: 0 }, C, new Set(), 250, 400), { load: ["a"], unload: [] });
  assert.deepEqual(plan({ x: 0, z: 450 }, C, new Set(["a"]), 250, 400), { load: ["b"], unload: [] });
  assert.deepEqual(plan({ x: 0, z: 550 }, C, new Set(["a", "b"]), 250, 400), { load: [], unload: ["a"] });
});
```

  A model failure test (Review Focus 5): `tests/stream.test.mjs` also tests `resolveStatus({ manifest: true, model: "error" }) === "placeholder"` and `resolveStatus({ manifest: false }) === "placeholder"`, with `resolveStatus` exported from `src/sim/stream.js`.
- [ ] **Step 2:** Run `node --test 'tests/*.test.mjs'`. Expected: FAIL.
- [ ] **Step 3:** Implement `place.js`, `stream.js` (`resolveStatus(r: {manifest: boolean, model?: "ok"|"error"|"stale"}) -> "loaded"|"placeholder"`), and `churches.js` (GLTFLoader with `MeshoptDecoder` from `three/addons/libs/meshopt_decoder.module.js`).
- [ ] **Step 4:** Run the Node tests. Expected: PASS.
- [ ] **Step 5: Verify** page check with `?debug&view=-20,8,60,14,8,110` -> `shots/task7.png`. Expected: `OK`; the Romanesque church is visible with its textures. Then rename `models/romanesque/romanesque.glb` temporarily and rerun: `OK` (a warning, no error), placeholder box visible. Restore the file.
- [ ] **Step 6: Commit** `git add -A && git commit -m "feat: stream churches with lightmaps and placeholders"`

---

### Task 8: Walking: keys, player and collision

**Files:**
- Create: `src/sim/keys.js`, `src/sim/collide.js`, `src/sim/player.js`, `src/client/input.js`, `tests/keys.test.mjs`, `tests/collide.test.mjs`, `tests/player.test.mjs`
- Modify: `src/main.js`, `index.html` (click-to-start overlay text from `TEXT.ui`)

**Interfaces:**
- Consumes: `TUNING.player`; Task 7 `ChurchState.colliders` (world boxes).
- Produces in `keys.js`: `actionFor(code: string) -> "forward"|"back"|"left"|"right"|"run"|"interact"|"timeline"|"hourDown"|"hourUp"|null` mapping `KeyW, KeyS, KeyA, KeyD, ArrowUp, ArrowDown, ArrowLeft, ArrowRight, ShiftLeft, ShiftRight, KeyE, KeyT, BracketLeft, BracketRight`.
- Produces in `collide.js`: `moveCircle(pos: {x,z}, delta: {x,z}, radius: number, boxes: {x0,x1,z0,z1}[]) -> {x,z}`: moves in `ceil(|delta| / radius)` sub-steps (so a long step cannot tunnel through a wall); after each sub-step pushes the circle out of every overlapping box along the shortest axis, so it slides along walls.
- Produces in `player.js`: `stepPlayer(state: {x,z,yaw,pitch}, held: Set<action>, dt, boxes) -> state` (speed `walk`, or `run` with run held; diagonal normalised; yaw 0 faces -z) and `look(state, dx, dy, sensitivity) -> state` (pitch clamped to +-1.45 rad).
- Produces in `input.js`: `createInput(canvas) -> { held: Set, consume(): {dx, dy, pressed: action[]}, locked(): boolean, release(), onUnlock(cb) }` using `event.code` only.

- [ ] **Step 1: Write the failing tests:**

```js
// keys.test.mjs
test("AZERTY: physical W position reports code KeyW and walks forward", () => {
  assert.equal(actionFor("KeyW"), "forward");      // AZERTY key "z" sends code "KeyW"
  assert.equal(actionFor("KeyZ"), null);           // AZERTY key "w" must not walk
  assert.equal(actionFor("KeyA"), "left");         // AZERTY key "q"
});
// collide.test.mjs
const WALLS = [{ x0: -1.8, x1: 0, z0: -10, z1: -1.5 }, { x0: -1.8, x1: 0, z0: 1.5, z1: 10 }]; // west wall with 3 m door
test("passes through a 3 m door", () => {
  const p = moveCircle({ x: -5, z: 0 }, { x: 6, z: 0 }, 0.3, WALLS);
  assert.ok(Math.abs(p.x - 1) < 1e-9 && Math.abs(p.z) < 1e-9);
});
test("blocked by a wall and slides along it", () => {
  const p = moveCircle({ x: -5, z: 5 }, { x: 6, z: 1 }, 0.3, WALLS);
  assert.ok(p.x <= -1.8 - 0.3 + 1e-9);
  assert.ok(p.z > 5.5);
});
test("never ends inside a box, even when the step is long", () => {
  const p = moveCircle({ x: -5, z: 5 }, { x: 20, z: 0 }, 0.3, WALLS);
  assert.ok(p.x <= -2.1 + 1e-9);
});
// player.test.mjs
test("walks 1.4 m/s forward along -z at yaw 0; diagonal is not faster", () => {
  const s = stepPlayer({ x: 0, z: 0, yaw: 0, pitch: 0 }, new Set(["forward"]), 1, []);
  assert.ok(Math.abs(s.z + 1.4) < 1e-9);
  const d = stepPlayer({ x: 0, z: 0, yaw: 0, pitch: 0 }, new Set(["forward", "left"]), 1, []);
  assert.ok(Math.abs(Math.hypot(d.x, d.z) - 1.4) < 1e-9);
});
```
- [ ] **Step 2:** Run the Node tests. Expected: FAIL.
- [ ] **Step 3:** Implement `keys.js`, `collide.js`, `player.js`, `input.js`; wire into `main.js` (click to lock pointer; while unlocked the player does not move).
- [ ] **Step 4:** Run the Node tests. Expected: PASS.
- [ ] **Step 5: Verify** page check `?debug` -> `OK`. In the debug console, `window.game.state.player` moves when a scripted `KeyW` keydown is dispatched (add this to the page check as an optional `--walk` flag that presses `KeyW` for 1 s and asserts `z` changed by more than 1 m).
- [ ] **Step 6: Commit** `git add -A && git commit -m "feat: walking with physical-key controls and wall sliding"`

---

### Task 9: Live sun, shadows, exposure and candles

**Files:**
- Create: `src/sim/sun.js`, `src/sim/exposure.js`, `src/fx/sunlight.js`, `tests/sun.test.mjs`, `tests/exposure.test.mjs`
- Modify: `src/main.js`, `src/ui/hud.js` (create: hour readout)

**Interfaces:**
- Consumes: `TUNING.sun`, `TUNING.exposure`; Task 7 `ChurchState.interiors` (world AABBs), `manifest.candles`.
- Produces in `sun.js`: `sunAngles(hour) -> {azimuthDeg, elevationDeg}` with `azimuth = 90 + 15*(hour-6)` (east at 6, south at 12, west at 18) and `elevation = maxElevationDeg * sin(pi*(hour-6)/12)`; `sunDirection(hour) -> [x,y,z]` unit vector toward the sun with `x = cos(el)*sin(az)`, `y = sin(el)`, `z = -cos(el)*cos(az)` (north is -z); `advanceHour(hour, dt, secondsPerHour, minHour, maxHour) -> hour` (wraps from `maxHour` back to `minHour`); `clampHour(h)`.
- Produces in `exposure.js`: `exposureTarget(p: [x,y,z], interiors: {min,max}[], outside, inside, blend) -> number` (inside value when inside a box by at least `blend` metres, outside value when outside every box, linear by distance to the box boundary in between); `adapt(current, target, dt, tau) -> number` (`current + (target-current)*(1-exp(-dt/tau))`).
- Produces in `sunlight.js`: `createSunlight(scene, renderer) -> { update(hour, playerPos, nearestChurch) }`: one DirectionalLight (intensity scaled by `sin(elevation)`), shadow map `shadowMapSize`, shadow camera fitted around the nearest church's world bounds; Sky addon's sun position matched; a dim HemisphereLight for outdoors; candle PointLights (warm, radius 6 m, no shadows) with a gentle flicker at each `manifest.candles` position. `?hour=H` fixes the hour; `[` and `]` step it by 0.5.

- [ ] **Step 1: Write the failing tests:**

```js
test("noon is due south at max elevation; 6 h is due east on the horizon", () => {
  const n = sunDirection(12);
  assert.ok(Math.abs(n[0]) < 1e-9 && Math.abs(n[1] - Math.sin(Math.PI / 3)) < 1e-9 && Math.abs(n[2] - 0.5) < 1e-9);
  const e = sunDirection(6);
  assert.ok(Math.abs(e[0] - 1) < 1e-9 && Math.abs(e[1]) < 1e-9);
});
test("hour wraps within the daytime range", () => {
  assert.ok(Math.abs(advanceHour(17.9, 12, 60, 8, 18) - 8.1) < 1e-9);
});
test("exposure blends across a doorway and stays in range (Review Focus 3)", () => {
  const I = [{ min: [0, 0, -5], max: [40, 18, 5] }];
  assert.equal(exposureTarget([-10, 1.6, 0], I, 1, 2.6, 4), 1);
  assert.equal(exposureTarget([10, 1.6, 0], I, 1, 2.6, 4), 2.6);
  let prev = exposureTarget([-6, 1.6, 0], I, 1, 2.6, 4);
  for (let x = -6; x <= 6; x += 0.1) {
    const v = exposureTarget([x, 1.6, 0], I, 1, 2.6, 4);
    assert.ok(v >= 1 && v <= 2.6 && Math.abs(v - prev) < 0.06);
    prev = v;
  }
});
test("adaptation moves toward the target without overshoot", () => {
  const v = adapt(1, 2.6, 0.5, 1.2);
  assert.ok(v > 1 && v < 2.6);
});
```
- [ ] **Step 2:** Run the Node tests. Expected: FAIL.
- [ ] **Step 3:** Implement `sun.js`, `exposure.js`, `sunlight.js`; in `main.js` drive `renderer.toneMappingExposure` with `adapt(exposureTarget(eye))`.
- [ ] **Step 4:** Run the Node tests. Expected: PASS.
- [ ] **Step 5: Verify** page check screenshots inside the Romanesque nave at `?hour=9`, `?hour=13`, `?hour=17` (views: `?view=5,1.65,0,35,4,0`). Open them: sun patches from the south windows move with the hour; the interior is neither black nor blown out; baked bounce light visible in the vault.
- [ ] **Step 6: Commit** `git add -A && git commit -m "feat: live sun with shadows, exposure adaptation and candles"`

---

### Task 10: Gothic church

**Files:**
- Create: `tools/blender/churches/gothic.py`, `tools/blender/test_gothic.py`
- Output: `models/gothic/*`

**Interfaces:**
- Consumes: Tasks 4 to 6.
- Produces: `churches/gothic.py` `build() -> Church` with `id="gothic"`, `era=4`.
- Gothic dimensions (a High Gothic cathedral, c. 1250, scaled to stay within budget; the builder may adjust within 10%): 8 nave bays of 7.5 m (nave 60 m), nave clear width 14 m, nave walls (clerestory level) 0.9 m, quadripartite pointed rib vaults (`cross_vault` with ribs) crowned at 32 m springing at 22 m, aisles 7 m clear, rib-vaulted, crown 14 m; compound piers (core 0.9 m, four shafts 0.25 m) with pointed arcade arches; a triforium band (small pointed arcade, 17 to 21 m); clerestory windows 4 x 11 m with stained glass, aisle windows 3 x 7 m stained, one per bay per side; flying buttresses on both sides at every bay (outer pier 1.5 x 3 m to 24 m, two `arc_beam` flyers to the clerestory wall at 21 m and 27 m); polygonal apse (half decagon, radius 7 m) with five tall stained windows; west facade with three pointed portals (central 4 x 9 m, sides 3 x 7 m), a rose window 10 m diameter at 24 m, two towers 10 m square to 50 m with octagonal spires to 75 m; lead roofs; stone altar with four candles; panel at `(-14, 9, 0)`.
- Quiz tags: `flying-buttress`, `rib-vault`, `rose-window`, `triforium`, `clerestory`, `compound-pier`, `pointed-arch`.

- [ ] **Step 1: Write the failing tests** `test_gothic.py`: id and era; the seven tags present; height between 70 and 80 m; at least 40 windows with `glass == "stained"`; nave crown at least 1.6 times the Romanesque nave crown (`romanesque.build()` bounds of tag `barrel-vault` vs `rib-vault`); `reachable` from `(-15, 0)` through the central portal to `(62, 0)`; every pair of adjacent compound piers leaves the aisle reachable from the nave; the total window area on the south wall is at least 3 times the Romanesque's (the "walls turn to glass" story).
- [ ] **Step 2:** Run the Python tests. Expected: FAIL.
- [ ] **Step 3:** Implement `gothic.py`.
- [ ] **Step 4:** Run the Python tests. Expected: PASS.
- [ ] **Step 5:** Build: `blender ... build_church.py -- gothic models/gothic`. Expected: exit 0, at most 8 MB.
- [ ] **Step 6: Verify** page check views outside (`?view=-40,10,235,30,25,235`) and inside the nave (`?view=4,1.65,235,50,10,235`, `?hour=13`). Expected: `OK`; the Gothic church reads as taller, lighter and more glazed than the Romanesque.
- [ ] **Step 7: Commit** `git add -A && git commit -m "feat: Gothic cathedral"`

---

### Task 11: Stained-glass light, shafts and dust

**Files:**
- Create: `src/sim/glass.js`, `src/fx/glasslight.js`, `tests/glass.test.mjs`
- Modify: `src/main.js`

**Interfaces:**
- Consumes: Task 7 `ChurchState.windows` (world corners, `inward`, `glass`, `texture`), `ChurchState.interiors`; Task 9 `sunDirection`.
- Produces in `glass.js`:
  - `projectWindow(corners: [x,y,z][4], inward: [x,y,z], sunDir: [x,y,z], floorY: number, minSunY: number) -> [x,z][4] | null`: null when `sunDir[1] < minSunY` or when `dot(sunDir, inward) >= 0` (sunlight travels along `-sunDir`; it enters only if it moves inward); otherwise each corner `c` maps to `c - sunDir * ((c[1]-floorY)/sunDir[1])`, returned as `[x, z]`.
  - `clipToRect(poly: [x,z][], rect: {x0,x1,z0,z1}) -> [x,z][]` (Sutherland-Hodgman; empty when fully outside).
- Produces in `glasslight.js`: `createGlassLight(scene) -> { update(church, sunDir, sunStrength) }`: for each stained window of the nearest loaded church, a floor patch mesh (the clipped polygon 1 cm above the floor, additive blending, the window's glass texture mapped by projecting back along the sun, intensity `patchIntensity * sunStrength`), a light shaft (the prism between window and patch, additive, soft falloff along its length and toward its edges, faint), and a few hundred slow dust motes inside the shafts. Clear windows get no patch (the shadow map already draws their sunlight). Stained window openings carry an invisible shadow caster so white sun does not pass through them.

- [ ] **Step 1: Write the failing tests:**

```js
const S = Math.SQRT1_2;
const WIN = [[0, 10, 5], [4, 10, 5], [4, 14, 5], [0, 14, 5]];   // south wall, glass at z=5, inward is -z
test("projects a south window onto the floor toward the north", () => {
  const q = projectWindow(WIN, [0, 0, -1], [0, S, S], 0, 0.05);
  assert.deepEqual(q.map(([x, z]) => [x, Math.round(z * 1e6) / 1e6]), [[0, -5], [4, -5], [4, -9], [0, -9]]);
});
test("no patch when the sun is behind the window (Review Focus 2)", () => {
  assert.equal(projectWindow(WIN, [0, 0, -1], [0, S, -S], 0, 0.05), null);
});
test("no patch when the sun is too low", () => {
  assert.equal(projectWindow(WIN, [0, 0, -1], [0, 0.01, 0.9999], 0, 0.05), null);
});
test("clips a patch to the interior floor", () => {
  const c = clipToRect([[0, -5], [4, -5], [4, -9], [0, -9]], { x0: 1, x1: 3, z0: -7, z1: 0 });
  assert.equal(c.length, 4);
  for (const [x, z] of c) assert.ok(x >= 1 && x <= 3 && z >= -7 && z <= 0);
  assert.deepEqual(clipToRect([[10, 10], [11, 10], [11, 11]], { x0: 0, x1: 1, z0: 0, z1: 1 }), []);
});
```
- [ ] **Step 2:** Run the Node tests. Expected: FAIL.
- [ ] **Step 3:** Implement `glass.js` and `glasslight.js`.
- [ ] **Step 4:** Run the Node tests. Expected: PASS.
- [ ] **Step 5: Verify** Gothic nave screenshots at `?hour=9`, `?hour=13`, `?hour=17`. Open them: coloured patches on the floor move between the three; faint shafts visible; no patch on the north side's windows at noon.
- [ ] **Step 6: Commit** `git add -A && git commit -m "feat: stained-glass light patches, shafts and dust"`

---

### Task 12: Info panels and timeline bar

**Files:**
- Create: `src/sim/timeline.js`, `src/ui/panel.js`, `src/ui/timeline.js`, `tests/timeline.test.mjs`
- Modify: `src/text/en.js`, `src/main.js`, `src/ui/hud.js`, `index.html` (styles)

**Interfaces:**
- Consumes: Task 3 research facts; Task 7 `ChurchState` (manifest `panel`, `door`); Task 8 input (`interact`, `timeline`, `release()`).
- Produces in `timeline.js`: `entries(churches: [{id, era, placement, manifest}], text) -> [{ id, era, name, dates, approach: {x, z, yaw} }]` sorted by era; `approach` is 12 m west of the door in world space, yaw `-Math.PI/2` (facing east, toward the door).
- Produces in `en.js`:
  - `TEXT.ui`: `start` ("Click to walk"), `read` ("E  Read"), `ask` ("E  What is this?"), `timeline` ("T  Timeline"), `hour` ("[ ]  Time of day"), `close` ("E or Esc  Close"), `score` (template "Quiz {correct}/{total}").
  - `TEXT.eras.<id> = { name, dates: { text, source }, panel: [{ text, source }], examples: [{ name, place: { text, source }, facts: [{ text, source }] }] }` for `romanesque` (examples Speyer Cathedral, Durham Cathedral) and `gothic` (Basilica of Saint-Denis, Chartres Cathedral), written only from facts in the Task 3 files, citing them (`research/periods/04-gothic.md#F3`).
- Panel: a simple stone lectern drawn in JS at `manifest.panel`; looking at it within 4 m shows `TEXT.ui.read`; pressing E releases the pointer and opens an HTML overlay (era name, dates, panel paragraphs, the real examples). E or Esc closes; click resumes walking.
- Timeline bar: T releases the pointer and shows a bar of all entries in era order with the current one highlighted; clicking one moves the player to its `approach` and closes the bar.

- [ ] **Step 1: Write the failing test:**

```js
test("timeline lists churches in era order with approach points west of the door", () => {
  const cs = [
    { id: "gothic", era: 4, placement: { pos: [14, 235] }, manifest: { door: { x: 0, z: 0, width: 4 } } },
    { id: "romanesque", era: 3, placement: { pos: [14, 95] }, manifest: { door: { x: 0, z: 0, width: 3 } } },
  ];
  const t = { eras: { romanesque: { name: "Romanesque", dates: { text: "c. 1000 to 1200" } }, gothic: { name: "Gothic", dates: { text: "c. 1140 to 1500" } } } };
  const e = entries(cs, t);
  assert.deepEqual(e.map((x) => x.id), ["romanesque", "gothic"]);
  assert.deepEqual(e[0].approach, { x: 2, z: 95, yaw: -Math.PI / 2 });
});
```
- [ ] **Step 2:** Run the Node tests. Expected: FAIL.
- [ ] **Step 3:** Implement `timeline.js`, fill `en.js` eras from research, implement `panel.js`, `ui/timeline.js`, HUD prompts.
- [ ] **Step 4:** Run the Node tests and `node tools/content_check.mjs`. Expected: PASS; `OK` (warnings for non-approved sources are expected).
- [ ] **Step 5: Verify** page check screenshot with the panel open (`?debug&panel=gothic` opens it directly) and with the timeline open (`?debug&timeline`). Expected: `OK`; text readable, no em dashes.
- [ ] **Step 6: Commit** `git add -A && git commit -m "feat: info panels and timeline bar"`

---

### Task 13: In-world quiz

**Files:**
- Create: `src/sim/pick.js`, `src/sim/quiz.js`, `src/ui/quiz.js`, `tests/pick.test.mjs`, `tests/quiz.test.mjs`
- Modify: `src/text/en.js`, `src/main.js`, `src/ui/hud.js`, `src/ui/panel.js` (context questions button)

**Interfaces:**
- Consumes: Task 7 `ChurchState.quiz` (world AABBs `{id, min, max}`); Task 8 input; Task 12 overlays.
- Produces in `pick.js`: `pickTarget(origin: [x,y,z], dir: [x,y,z], targets: {id,min,max}[], maxDist: number) -> {id, dist} | null` (slab method; nearest hit with `dist <= maxDist`). The page passes `maxDist = min(TUNING.pick.range, distance to the first church-mesh hit + 0.5)` from a three.js Raycaster, so targets behind walls are not picked.
- Produces in `quiz.js`: `createQuiz(ids: string[], saved?: object) -> state`; `answer(state, id, choice: number, correctIndex: number) -> { state, correct: boolean }` (first answer counts; later answers do not change the score); `score(state) -> { answered, correct, total }`; `serialize(state) -> object`. The page saves `serialize()` to `localStorage["cathedrals.quiz.v1"]` inside try/catch and works without it.
- Produces in `en.js`: `TEXT.quiz["<church>.<tag>"] = { question, options: [3 strings], answer: <index>, explain, source }` for all 12 tags (5 Romanesque, 7 Gothic), and `TEXT.eras.<id>.context = [{ id: "<church>.context-1", question, options, answer, explain, source }, ...]` with 2 context questions per church (placing the style in time and in Europe). Context question ids count toward the total.
- Interaction: looking at a target shows `TEXT.ui.ask`; E opens the question overlay; after answering, the explanation shows; the HUD shows the score.

- [ ] **Step 1: Write the failing tests:**

```js
const T = [{ id: "near", min: [-1, 9, 4], max: [1, 11, 6] }, { id: "far", min: [-1, 9, 19], max: [1, 11, 21] }];
test("picks the nearest target along the ray within range", () => {
  assert.equal(pickTarget([0, 10, 0], [0, 0, 1], T, 45).id, "near");
  assert.equal(pickTarget([0, 10, 0], [0, 0, 1], T, 3), null);
  assert.equal(pickTarget([0, 10, 0], [0, 0, -1], T, 45), null);
});
test("first answer counts, score totals", () => {
  let s = createQuiz(["a", "b"]);
  ({ state: s } = answer(s, "a", 1, 1));
  ({ state: s } = answer(s, "a", 0, 1));
  assert.deepEqual(score(s), { answered: 1, correct: 1, total: 2 });
  assert.deepEqual(score(createQuiz(["a", "b"], serialize(s))), { answered: 1, correct: 1, total: 2 });
});
test("a corrupt save is ignored", () => {
  assert.deepEqual(score(createQuiz(["a"], { nonsense: true })), { answered: 0, correct: 0, total: 1 });
});
```
- [ ] **Step 2:** Run the Node tests. Expected: FAIL.
- [ ] **Step 3:** Implement `pick.js`, `quiz.js`, `ui/quiz.js`; write the quiz text in `en.js` from research facts.
- [ ] **Step 4:** Run the Node tests and `node tools/content_check.mjs`. Expected: PASS; `OK` (quiz ids in both manifests and the text match).
- [ ] **Step 5: Verify** page check looking at the Gothic flying buttress from outside (`?debug&view=-5,1.65,250,8,20,262`) with the prompt visible, and with `?debug&quiz=gothic.flying-buttress` open. Expected: `OK`.
- [ ] **Step 6: Commit** `git add -A && git commit -m "feat: in-world quiz on structural elements and context"`

---

### Task 14: Look check, budgets and docs

**Files:**
- Create: `tools/look_check.cjs`
- Modify: `CLAUDE.md`, `README.md`

**Interfaces:**
- Consumes: everything above; `?view`, `?hour`, `?debug`; `window.game.renderer.info`.

- [ ] **Step 1:** Write `tools/look_check.cjs <base url> <out dir> [view pattern]`: a fixed list of named views (road start; each church outside from the south-west; each nave from the door at hours 9, 13, 17; Gothic apse; Romanesque apse with candles; panel open; timeline open; quiz open), one PNG each at 1920x1080; frame time measured over 5 s inside the Gothic nave at hour 13 (median must be at most 20 ms); total bytes of each `models/<id>/` (at most 8 MB); prints the numbers and `OK` when all pass.
- [ ] **Step 2: Verify** Run it. Expected: `OK`. Open every PNG and check against the spec's anti-goals: interiors not flat or plasticky, Romanesque reads dark and heavy, Gothic tall and glazed with coloured light; nothing on the ground except road and churches; no figurative imagery. Fix and rebuild until they hold.
- [ ] **Step 3:** Update `CLAUDE.md` with every check command, the `?` URL parameters, the research workflow (`research/README.md`), and the rule that only the user sets `status: approved`; `README.md` with controls (WASD or arrows by physical position, Shift to run, E interact, T timeline, [ and ] time of day).
- [ ] **Step 4: Verify** all checks: Python tests, Node tests, `node tools/content_check.mjs` (`OK`), both Blender builds exit 0, page check `OK`, look check `OK`.
- [ ] **Step 5: Commit** `git add -A && git commit -m "chore: look check, budgets and docs for milestone 1"`
