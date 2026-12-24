# Interior furnishings plan (Romanesque and Gothic)

Date 2026-11-29. Status: approved by the owner (2026-11-29: "go with your recommendations"), with the
Romanesque screen revised after research pass 3 (see Decisions). Fact ids follow `research/topics/furnishings.md`
after pass 3 (F1 to F189).

**Goal:** furnish both walkable interiors so they read as used churches of their era, not empty stone
halls, while keeping the rules: idealised buildings, no figures, every player fact cited, budgets held.

**Basis:** `research/topics/furnishings.md` (status `reviewed`, not yet approved). Fact ids below (F..)
refer to that file. Anything marked **(proposal)** is a design choice not supported by a fact there.
Facts resting only on the Catholic Encyclopedia (F57 to F62, F77 to F79, F88 to F90) may shape geometry,
but player text should attribute them or wait for corroboration (the file's own caution).

**Ground rules from the code:**
- The floor is flat (2D footprint colliders, `Church.add` collides anything starting below 2 m). No steps,
  no stairs, no reachable loft.
- A tagged element starting below 2 m must have its footprint as a collider (ruling R9 tests
  `test_quiz_boxes_hold_no_player`, `test_tagged_elements_above_head_or_solid`).
- Every opaque material is one object with its own lightmap (1024 to 2048 px, plus a `_dim` split), so
  each new material costs a texture pair in the glb and one or two lightmaps.
- Today: Romanesque 2.17 MB and 37k triangles; Gothic 4.54 MB and 72k triangles (`check_build.total_bytes`,
  glb accessors). Candle PointLights: Romanesque 2, Gothic 4.

## 1. Inventory per church

Coordinates are church-local Blender axes (x east from the west door threshold, y north, z up, metres).

### Romanesque abbey church, c. 1100

Nave x 0.9 to 40.9, clear half width 5 (pilasters at |y| 4.6); apse centre x 42.7, radius 5; no transept.
The monks' choir takes the two eastern nave bays (x 30.9 to 40.9) **(proposal: choir in the nave's east
end, as no transept exists)**.

| Item | Position and size | Basis |
|---|---|---|
| High altar, block form: stipes plus mensa slab 0.12 thick, 8 cm overhang | existing footprint x 44.9 to 46.1, y ±1.1, top 1.05 | F48, F49, F50 |
| Painted frontal on its west face (geometric diaper) | x 44.88 to 44.9, z 0.05 to 0.9 | F54, F55; pattern (proposal) |
| Small relic chest on the mensa, nothing else | (45.5, 0), 0.5 x 0.3 x 0.3 | F56 |
| Two tall floor candlesticks beside the altar; the existing two candle lights move to their tops | (44.7, ±1.5), 1.2 high | F57, F58 (no candles on the altar c. 1100) |
| Choir stalls: one plain row per side with a desk in front, no canopy, no misericords | x 31.6 to 40.2, desk y 3.2 to 3.5, seats y 3.5 to 4.2, back to 2.0 m; 12 seats a side | F5, F8, F12, F13; single-row form (proposal) |
| Two side altars against the aisle east walls, abstract painted panel above each | x 39.85 to 40.85, y ±8.4 to ±10.2, top 1.0 | F73, F74 (adapted: the apse arch spans the nave, so no nave east wall) |
| Tub font with a wooden lid, near the door, south of the axis | (3.8, -3.2), radius 0.6, 0.85 high | F77, F79, F80, F81; tub shape (proposal) |
| Choir beam (rood beam) across the nave at the choir entrance, carrying a veiled cross and three lights | beam on the pilasters at x 30.9, y ±4.6, z about 7.0, 0.3 x 0.35; cross about 3 m tall on the beam's centre | F135, F137, F138, F33 (Decision 2, revised) |
| Holy Cross altar (lay altar) on the nave axis in front of the choir, block form, plain frontal | x 29.4 to 30.4, y ±0.8, top 1.0 | F131, F133, F139 |
| Seating, sedilia, pulpit, sanctuary lamp | none | F2, F7; F22, F23; F84 Italy only; F88 |

From the nave the player sees an open floor, the Holy Cross altar on the axis with the beam and its veiled
cross above, then the two rows of stalls framing the choir, the high altar with its frontal and the two tall
lights in the apse. The player walks round the lay altar (nave half width 5 m).

### Gothic cathedral, c. 1250

Nave x 9 to 69 in eight 7.5 m bays, clear half width 7 (pier plinths reach |y| 6.2); apse centre x 69,
radius 7. Choir in bays 7 and 8 (x 55.5 to 69) **(proposal, no transept)**.

| Item | Position and size | Basis |
|---|---|---|
| Choir screen (pulpitum / jubé) with loft, on pier line 6 | x 52.5 to 55.5, y ±6.3; solid blocks z 0 to 2.5 at \|y\| 1.2 to 6.3; upper wall z 2.5 to 5.0 with a pointed door 2.4 wide (head about 4.6); loft parapet with an open arcade z 5.0 to 6.1 | F25, F26, F27, F38 |
| Rood on the loft, veiled (Decision 3) with three rood lights on the parapet | (54, 0), cross about 5 m tall, top about 11 m | F28, F29, F32, F33 |
| Two lay altars against the screen's west face, either side of the door, abstract painted panels behind | x 51.5 to 52.5, y ±2.6 to ±4.6, top 1.05; panels z 1.2 to 3.4 | F35, F36, F37 |
| Choir stalls: two rows per side; back row raised in height (not in floor) with high back and flat canopy; tip-up seats, every third shown up with a plain misericord ledge | x 56.0 to 66.3 (built); front row with desk y 3.9 to 5.0; back row y 5.0 to 6.1, back up to the canopy at 3.6 (built; plan had 2.8), canopy 3.6 to 3.9; 15 seats per row, 60 in all | F12, F13, F14, F15, F17; canopies (proposal, the research notes them as a Gothic choice) |
| High altar, table form, freestanding, cloth frontal | existing x 70.6 to 71.8, y ±1.3, top 1.05 | F49, F54, F55, F72 |
| Two candlesticks and a plain cross between them (4 candles become 2) | candles (71.2, ±0.9), base z 1.4; cross (71.4, 0), 0.7 high | F57, F59, F61, F62 |
| Sedilia, three seats under arches, against apse facet 0 (south of the altar) | centre about (70.9, -5.95), 2.4 long, 0.7 deep, 3.0 high | F21, F23; Decision 5 |
| Piscina niche, beside the sedilia on facet 1 | about (73.6, -5.0) | F24 |
| Hanging sanctuary lamp before the altar | (69.5, 0), bowl bottom z 3.0; built hanging from the vault (about z 32) on a thin rod | F88, F89 |
| Two side altars against the aisle east walls | x 67.9 to 68.9, y ±10.4 to ±12.4 | F73 |
| Optional: two altars on the west side of arcade piers 4, abstract panels on the piers | x 37.0 to 37.75, y ±6.55 to ±8.35 | F75, F76 |
| Pedestal font (bowl on a shaft and four colonettes) with wooden lid, tower bay, south of the axis | (5.0, -4.5), radius 0.5, 0.95 high | F78, F79, F80 |
| Loose seating: two plain benches and three stools in front of the screen (Decision 4) | x 46 to 50, \|y\| 3.5 to 5.5 | F3, F6 (English parish evidence) |
| Choir desk (plain, no eagle) at the choir centre, optional | (61, 0), 0.6 square, 1.3 high | F85 (eagle form replaced, proposal) |
| Pulpit | none: readings from the loft | F26, F27; F84 Italy only |

**What the screen does to the view.** From the west door (eye 1.65 m, x about 5) the door in the screen
frames the high altar along the axis (door half width 1.2 m at 47 m subtends more than the altar), the loft
and rood stand against the apse, and the apse windows stay visible above the loft (the sightline over a
6.1 m parapet reaches the apse at about 8.3 m; sills are at 10 m). The choir floor, stalls and sedilia are
hidden until the player walks through. Options:

- A. Solid pulpitum with an open central door (**recommended**): historically right for a great church
  c. 1250, keeps the glass and a framed glimpse of the altar, and makes walking into the choir an event.
- B. Open screen, solid only to waist height: shows more, but that form is English parish practice and
  only uncited in the research (Open questions).
- C. No screen: the post-1550 look (F42, F43); wrong for 1250.
- D. A later key to "remove the screen" with a panel line on removals (F42 to F47): good teaching, but new
  UI; not in this plan.

## 2. Kit changes

New pure-Python module `tools/blender/furnish.py` (stdlib only, like `kit.py`), building in a local frame
(row along +x, front facing -y, floor at z 0) and placed with `church.place`. Returns closed, outward
meshes; colliders follow from `Church.add`. Reuses `kit.box`, `kit.lathe`, `kit.wall` (doors and arcade
openings), `kit.arch_curve`, `church.extrude`, `geom.merge` (one mesh per row or unit, to keep objects and
lightmap islands few).

| Function | Returns | Triangles (about) |
|---|---|---|
| `stall_row(length, seats, depth, seat_h=0.45, back_h, desk=False, canopy=None, tipped=(), wood)` | one merged Mesh | 30 per seat + 150 |
| `altar(kind, x0, x1, y0, y1, top, stone, frontal=None)` kind `block`, `table` or `chest` (F49) | list[Mesh] (stone, frontal) | 60 to 120 |
| `relic_chest(w, d, h, wood)` gabled lid | Mesh | 30 |
| `candlestick(height, metal, segments=12)` | (Mesh, candle point) | 150 |
| `altar_cross(height, metal)` | Mesh | 40 |
| `font(kind, radius, height, stone, lid_wood, segments=16)` kind `tub` or `pedestal` | list[Mesh] | 300 to 600 |
| `sedilia(seats, seat_w, depth, height, kind, stone)` arcade front from `kit.wall` | Mesh | 400 |
| `piscina(width, height, stone)` | Mesh | 60 |
| `screen(span, depth, door_w, door_spring, loft_z, parapet_h, kind, stone)` | (lower blocks, upper wall, loft, parapet) | 1500 |
| `veiled_rood(height, arm, cloth)` | Mesh | 100 |
| `bench(length, height, depth, wood)`, `stool(...)` | Mesh | 40 each |
| `hanging_lamp(z_bottom, z_top, metal)` | (Mesh, flame point) | 100 |
| `panel(w, h, paint)` thin painted backdrop | Mesh | 12 |

Budgets: furnishings at most 6k triangles in the Romanesque and 15k in the Gothic (+16% and +21%).

The screen is built in two height bands, as the Romanesque apse wall already is (split at 2.5 m): the
lower blocks are plain boxes outside the door (tagged, footprint colliders, so the door stays clear and R9
holds); the upper wall from 2.5 m carries the door's pointed head through the full 3 m depth (a short
pointed tunnel) and gets no collider. Stall rows and sedilia are each one mesh with `collide=True`, so the
box is the collider. Lamp, rood, canopies above 2 m: no collider.

Materials (new `textures.RECIPES` entries; stone furnishings reuse the existing `altar` smooth stone):

| Material | Recipe | Used for |
|---|---|---|
| `wood_furniture` | `planks` with new optional `boards`, `tone`, `gap` arguments (defaults keep `wood_door` byte-identical); darker oak, 4 boards per 2 m, 512 px | stalls, benches, lids, chest, desk |
| `frontal_romanesque` | new `diaper(seed, size, field, motif, accent, cells, shape)`: tileable lozenge grid; red ochre field, yellow ochre and lime white motifs, 512 px | frontals, backdrop panels |
| `frontal_gothic` | `diaper` with roundels and bands; azurite blue field, vermilion and ochre, 512 px | frontals, screen panels, pier panels |
| `metal_brass` | new `metal(seed, size, tone)`: soft noise, roughness 0.35, 256 px (no metalness in the pipeline; it reads as polished paint) | candlesticks, cross, lamp |
| `cloth_linen` (Gothic) | new `cloth(seed, size, tone)`: fine weave noise, 256 px | rood veil |

Palettes follow F108 and F109 (English evidence) as a design choice. The patterns must tile at 2 m
(`box_uv(m, 2.0)`), so no borders that depend on object size.

## 3. Lighting

- **Bake.** Furniture is lightmapped like the rest; it gains soft occlusion from the floor and walls, and
  the floor gains contact shadows under stalls and altars. Many small boxes mean many lightmap islands:
  keep each row one merged mesh and drop faces that touch (the hidden-face test already gives them no
  texels), or the build can fail `check_island_gaps`. Estimated lightmaps: `wood_furniture` 1024 (about
  260 m2 in the Gothic), the small materials 1024 minimum and mostly empty (cheap as WebP).
- **interiorAmbient.** The exposure follows the area-weighted median irradiance of interior faces. Shaded
  furniture faces would pull that median down and so brighten the architecture. Proposal (a new ruling,
  next after R23): `interior_face_samples` skips the furnishing materials (`altar`, `wood_furniture`,
  `frontal_*`, `metal_brass`, `cloth_linen`). The floor still changes a little, so after the rebuild set
  `TUNING.exposure.refAmbient` to the new Romanesque value (`tests/exposure.test.mjs` requires 0.5%).
- **Candles.** PointLights stay the only non-sun lights: Romanesque 2 (moved to the floor candlesticks),
  Gothic 2 (was 4), so the shader cost goes down. Rood lights and the sanctuary lamp become a new manifest
  list `lamps`: flame and halo only, no PointLight (`sunlight.js` `candlesFor`, sizes in `TUNING.candles`).
- **Glass patches.** Floor patches are projected onto the floor and ignore occluders (`glasslight.js`):
  stalls and the screen will not cut a coloured patch, and patches will not land on seats. Check
  `got_choir` at 13 and 17; if it reads wrong, mask patch cells by furnishing footprints (`sim/glass.js`
  `disjointRects`) as a follow-up. Record it under Known limitations either way.
- **Look check.** Doorway gates (15% black, 2% blown) see the font; re-run all views. Add views
  `rom_choir_h13`, `got_screen_h13` (nave looking east), `got_choir_h13`, `got_choir_h17`.
- **Frame time.** The gated view (Gothic nave, x 20, hour 13) will now include the screen. Expect +5 to 8
  draw calls, at most 15k triangles also in the shadow pass, 2 fewer PointLights: small. Measure before
  and after; gate stays 20 ms.
- **Download.** Per new material about 0.1 to 0.3 MB (texture pair plus lightmaps). Estimate Romanesque
  2.2 to about 3.0 MB, Gothic 4.5 to about 5.6 MB; budget 8 MB.

## 4. Gameplay

- **Walkability (`reach.py`, radius 0.3).** The player must still reach both apses: the Romanesque choir
  axis is open (stalls at |y| ≥ 3.2); the Gothic route runs through the screen door (2.4 m) and the choir
  (|y| < 3.9). Stall rows end at x 66.3 (built) so a 1.45 m gap to pier 8's plinth links the aisles to the
  sanctuary. Stall backs at |y| ≤ 4.2 (Romanesque) leave the aisle side passable.
- **Tests to update.** `test_arcade_gaps` requires every bay open from nave to aisle at radius 0.6; the
  choir bays closed by stalls and screen (built: bay 6 in both churches; bay 7 stays open east of the stall ends) are exempt
  them and add: road to sanctuary through the screen door; aisle to sanctuary; altar standing point;
  font clear of the door; loft not reachable. Extend the R9 test's allowed low tags from
  `compound-pier` to the new low tags, each footprint in the collider list.
- **Lecterns and panels.** Unchanged outside the west fronts (Romanesque (-12, 6), Gothic (-14, 9)). Each
  era panel gains one paragraph on how the interior was used.
- **New quiz targets** (`<church>.<tag>`; drafts, English; Croatian needed in `hr.js` with glossary terms
  added to `research/glossary-hr.md` first; nothing publishes until the owner approves the research):

| Id | Question | Options (answer first here; keep the order varied in the file) | Cites |
|---|---|---|---|
| `romanesque.choir-stalls` | These wooden seats stand in the choir. Who usually sat in a medieval church? | The clergy, while most lay people stood / Everyone, on fixed benches / Only pilgrims | F8, F5, F7, F9 |
| `romanesque.font` | Why does this stone font stand near the west door? | The unbaptised were not to come far into the church / It held water to wash the altar vessels / It was a drinking well | F80, F81, F24 |
| `romanesque.side-altar` | Which statement about medieval altars is true? | Altars generally contained relics / Every church had only one altar / Altars were wooden until 1400 | F50, F51, F74, F53 (attributed) |
| `gothic.choir-screen` | This stone wall with a gallery separates the nave from the choir. What is it called? | A pulpitum, or jubé in France / A triforium / A retable | F25, F26, F42, F43 |
| `gothic.choir-stalls` | Some seats are tipped up. What was the ledge underneath, the misericord, for? | Leaning on while seeming to stand through long services / Storing books / Kneeling | F14, F15, F12, F17 |
| `gothic.sedilia` | Who sat in these three stone seats south of the altar? | The priest, deacon and subdeacon / Visiting bishops / The choir boys | F21, F22, F23, F24 |
| `gothic.side-altar` | Where did side altars usually stand in a large church with aisles? | Against the west side of the piers or the screen / In the middle of the nave / Outside the west door | F75, F73, F36 |
| `gothic.loose-seating` (if Decision 4 is yes) | Most of this nave is open floor. Where was the congregation during Mass? | Mostly standing or kneeling / In pews removed later / In the galleries | F2, F7, F1, F3 |

Text lands after the rebuild: `content_check` errors on text without a manifest target (the reverse is a
dev warning).

## 5. Iteration

1. `python3 -I tools/serve.py 8200` and `python3 -I tools/preview.py romanesque gothic`; open
   `http://localhost:8200/?preview`. A save to `churches/<id>.py` rebuilds that church in seconds; a save
   to `furnish.py` rebuilds both. The page reloads in place.
2. Block out with plain boxes first (positions, heights, sightlines, the screen door), walking with the
   real colliders; `?preview&view=...` gives repeatable frames. Run the Python tests (with `reach.py`)
   after each step.
3. Once shapes settle: one `--quick` bake per church to judge light (never committed), then the full
   build, `check_build`, look check. Preview light is live and approximate: judge space there, light
   only after a bake.

## 6. Tasks

1. **Baseline.** Run the look check; note frame time, bytes and per-view luma (in the task report).
   Done: numbers recorded.
2. **Textures** (`tools/blender/textures.py`). New generators and recipes; `planks` arguments with
   unchanged defaults. Done: Python tests pass; `wood_door` texture bytes unchanged.
3. **Builders** (`tools/blender/furnish.py`, new `test_furnish.py`). Done: every builder returns closed,
   outward, problem-free meshes (`geom.mesh_problems`), dimensions as specified, triangle counts within
   budget.
4. **Romanesque** (`churches/romanesque.py`, `test_romanesque.py`). Inventory above, blocked out in preview.
   Done: Python tests pass (materials, tags, reach, R9, adjusted arcade test).
5. **Gothic** (`churches/gothic.py`, `test_gothic.py`). Same. Done: as above, plus screen door and
   aisle-to-sanctuary reach.
6. **Page and bake** (`church.py` manifest `lamps`, `check_build.py`, `build_church.py` ambient skip,
   `src/fx/sunlight.js`, `src/tuning.js`, `tests/`). Done: Node tests pass; `?preview` shows flames.
7. **Build** both churches (full bake), update `refAmbient`, add the four look-check views. Done:
   `check_build` passes for both, `test_models_fresh.py` passes, look check prints `OK`, every PNG judged
   against the anti-goals, frame time and bytes compared with the baseline.
8. **Text** (`src/text/en.js`, `src/text/hr.js`, `research/glossary-hr.md`). Quiz entries and two panel
   paragraphs, then a second-model review of the Croatian. Done: `node tools/content_check.mjs` prints
   `OK` (warnings for the unapproved file are expected); `--publish` waits for the owner.
9. **Docs** (`CLAUDE.md`: file layout, `lamps`, the new ruling, the patch limitation).

## 7. Decisions for the owner (all decided 2026-11-29: the recommendations below)

1. **Gothic screen.** A solid with open door / B waist-height open / C none. **Recommend A.**
2. **Romanesque screen.** Revised after research pass 3: Canterbury had a screen by the early 12th century
   (F189, height unknown), a beam above it with a great cross (F138), and the Holy Cross altar on its nave
   side (F139); triumphal crosses on beams spread from the 12th century (F135). **Decided: a beam across the
   choir entrance with a veiled cross and lights, and a Holy Cross altar on the axis in front; no high
   screen** (no screen of that date survives; a loft is not attested).
3. **Figurative elements.** Rood: veiled cross as in Lent (F33) / plain cross / empty loft. **Recommend
   the veiled cross**, with panel text saying the rood was a crucifix. Altarpieces, pier paintings and the
   painted Romanesque apse (F114): abstract painted panels only, apse unchanged. **Recommend so.**
4. **Gothic nave seating.** None / a few loose benches and stools. **Recommend a few**, as the anchor for
   the seating question; the evidence is English and undated (F3), so the text says so.
5. **Sedilia** (more common in England, F23). Include / leave out. **Recommend include** (Gothic only).
6. **Croatian status.** New strings enter a file marked `approved`. **Recommend** setting `hr.js`
   `META.status` to `draft` in the text commit until you re-approve.
7. **Approve `research/topics/furnishings.md`** when satisfied; publishing waits for it.
