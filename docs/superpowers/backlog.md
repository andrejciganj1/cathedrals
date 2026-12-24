# Backlog

What to do next, ranked, is in `docs/roadmap.md`; this file holds the detail behind each item.

Open work the owner has agreed to keep on the list, newest first. Decisions already made are in the
design document (`docs/superpowers/specs/2026-11-27-cathedrals-design.md`, Revisions) and the rulings
(`docs/superpowers/2026-11-28-milestone-1-followups.md`). Finished work is removed from this list; its
record is the git history (merge commits name the branch) and `docs/architecture.md`.

## Modern period (`modern`): before it can go live (2026-12-23)
Built with `--quick` only (design: `docs/superpowers/specs/2026-12-23-modern-design.md`). Open:
- `research/periods/modern.md` is reviewed (2026-12-23); it still needs `approved`.
- First full bake into `models/modern/`; with it `NIGHT = True` in `churches/modern.py` and `"night": true` in
  `src/world/periods.json`. Until then `tests/check.test.mjs` misses its manifest.
- The ambo: `build_lectern.py -- modern models/lecterns` (without it a plain stone stand is drawn).
- Music of its own (the priest is done, 2026-12-23): the playlist
  holds one Gregorian chant shared with the Pre-Romanesque.
- Lettering: a sans serif face would suit it better than the roman capitals it borrows.

## Lectern book: follow-ups (2026-12-17)
Done 2026-12-17: the settings menu, info panel and period menu open in a period-styled book on a built
lectern (`tools/blender/lecterns.py`, `models/lecterns/`, `src/world/book.js`), the camera leans in, and
every book text is in the period's body face (`bookLettering` in `src/sim/lettering.js`). Each lectern now
stands inside its church at `TUNING.lectern.spots` (`src/sim/lectern.js`), lit like the cleric (baked
material, a capture of the interior); the manifests' `panel` points are no longer read for it. Offline
saving, the standing key hints and the coordinates readout (now `?coords`) were removed the same day.
Open:
- Early Christian: the new lectern is a second ambo across the nave from the church's own; the Gospel
  book's cover could be gold, jewelled or ivory, as the period's Gospel books were (it is a plain
  coloured board now).
- Leftovers from the outdoor lectern, harmless: the page still passes the lecterns' colliders to the
  grass, the book's meshes still cast into the sun's shadow map, and the narrower near shadow map inside a
  church (`TUNING.sun.openShadow.inside`) now only sharpens the view through the doors (`docs/architecture.md`,
  Lectern and book, written 2026-12-18).

## A real church (2026-12-14, owner's idea; literature gathered, nothing decided)
The owner asked which real church could be built first, preferably a big one, and shown as it stood in
its own period, not as it stands today. A real church changes the rule that churches are idealised and
real buildings appear only as information (AGENTS.md, Constraints): the owner's ruling to make. Two quick
source surveys, from search results and the library index, not from opened sources:
- **Period state, recommended: Hagia Sophia as rededicated in December 562.** The 6th-century fabric
  stands, the later changes are known, and Paul the Silentiary described the furnishings in 563 (ambo,
  sanctuary screen, altar, ciborium, lighting). The lost furnishings stay reconstructions from a poem.
  It would be an early Byzantine church, five centuries before the game's Byzantine one.
- Alternatives for a period state: Old St Peter's in Rome (lost; simple geometry; Alfarano's plan of 1590
  and Grimaldi's drawings; every view of it is a hypothesis) and Durham about 1133 (research file
  approved, Billings's drawings and the vault articles in `library/`). Weaker: Cluny III (plans differ,
  Conant's drawings in copyright), Chartres about 1260, San Vitale, St Michael's in Hildesheim.
- As it stands today, most sources: Notre-Dame de Paris (over 5,000 point clouds of the post-fire
  scientific project, released step by step under Etalab 2.0, which is not on the licence list yet), then
  English cathedrals with laser scans at the Archaeology Data Service (Gloucester CC BY 4.0; Lincoln,
  Wells, Exeter, Chester not checked; coverage of the scans unknown).
- Literature for Hagia Sophia is in `library/hagia-sophia/` (19 files, indexed in `library/INDEX.md`,
  not read in depth): Salzenberg's measured plates (1854), Choisy on Byzantine construction, Procopius,
  Evagrius, Ebersolt, Grelot, Fossati, Gurlitt, two Dumbarton Oaks articles. Missing: Antoniades (no
  scan found) and the modern works, not free (Van Nice's survey plates, Mainstone 1988, Xydis 1947 and
  Mathews 1971 on the furnishings).
- Next, if the owner goes on: a research file `research/churches/hagia-sophia.md` from the gathered
  sources, then the ruling on real churches, then a design.

## Ambitious ideas (2026-12-05, owner picked; not planned yet)
Larger directions that fit the game's aim (why church architecture looks as it does, walkable and
sourced). Each needs a research pass and a design before work starts.
1. **How it was built:** a construction time-lapse at each church. The models come from scripts, so a
   build can stop at each stage: foundations, the choir first (Gothic churches took decades or
   centuries), scaffolding, the timber centering that carried arches until the keystone, treadwheel
   cranes. A slider or a walk through the stages, each stage cited.
2. **Why it stands:** a structure view: a section cut through the church, lines showing the vaults'
   thrust travelling down into the buttresses, and a small arch game (set the voussoirs on centering,
   take it away: a round arch pushes outward more than a pointed one; what a flying buttress fixes).
3. **Dawn bake: the altar faces east.** One more baked hour at sunrise, the sun through the apse
   windows, to show why churches face east; a first step toward a moving sun (about 16 MB more
   lightmaps, not eight times as much). See the WebGPU entry for the longer path.
4. **A living liturgy:** at one moment per period the clergy celebrate: chant from the playlist at the
   altar, candles, incense, bells. Needs the furnishings and clergy items first.
5. **VR mode (WebXR):** three.js supports it; baked light is cheap to draw, so a headset should hold
   its frame rate (to be measured). A Gothic nave at full scale is the strongest way to show height.
6. **Floor plans at the same scale:** the idealised church overlaid with real buildings (Old St Peter's,
   Hagia Sophia, Chartres, Florence Cathedral), shown as information only.

## Bells and acoustics (2026-12-05)
A climb to the bell chamber with bell sounds (see Walkable upper levels: the roof space and bell
chamber), and a short demonstration of how the same chant sounds in each church (each church already
has its own reverb, `src/fx/sound.js`): e.g. Romanesque against Gothic. Bell recordings or synthesis
under a free licence only.

## Loose ends from the 2026-12-06 merges
- Done 2026-12-07: the second-model review (Claude Fable 5.2) of the German, Italian and French text added
  after the first pass (Pre-Romanesque, Baroque, Rus' and Muscovy, the cleric entries, the timeline block,
  the lettering credit keys, the Gothic portal labels and quiz); each file's header logs what changed and
  what stays open for a native art historian (see the next entry). Left as it is in English, for the owner:
  the biretta has "peaks" in `renaissance.cleric` and "ridges" in `baroque.cleric`; "stronger cement"
  (Newmarch's word) where mortar would be the usual term; Bathsheba without a hedge (Facade sculpture).
- Romanesque west portal, fixed 2026-12-07: the black in the doorway views was not exposure. The inner
  sides of the second and third portal orders had no lightmap: the never-visible test took them for hidden
  (each ran on behind the next order in a 2 cm slit, as wide as the test's ray offset). The jamb is now one
  stepped block a side (`romanesque_relief._stepped_jamb`), rebaked. Left, for the owner to judge on the new
  screenshots: the jamb shafts stand since the same day in the angles between the orders as detached nook
  shafts (two a side; `research/periods/03-romanesque.md` F42, Fletcher), each under an impost block of its
  own and a roll moulding in the same angle of the arch (`_arch_roll`); the rolls stand clear of the arch
  by 7 cm, like the shafts. The undersides that stayed black on the west front (soffits of the outer
  archivolts and of the hood at the crown, the outer impost, the blind arcade's colonnette bases, the
  Lombard bands' corbels) looked only at the ground, which the never-visible test took for hidden:
  fixed 2026-12-07 for every material and every church (`build_church.hidden_faces`: a ray that reaches
  open ground counts as seen; ground inside a sealed hollow such as a tower's shell does not, or the
  whole inside of the towers gets lightmap). The lowest string course is back at 0.22 m. The door frames of the
  look check were not re-measured (`tools/gpu-run "cathedrals:look check" node tools/look_check.cjs
  http://localhost:8200/ shots/look rom_door`).

## Translation terms for native art historians (2026-12-05)
German, Italian and French were added on 2026-12-05 (`src/text/de.js`, `it.js`, `fr.js`), translated
by Claude Opus 5.5 and reviewed by Claude Fable 5.2 (the later additions on 2026-12-07), with terms sourced in `research/glossary-de.md`,
`glossary-it.md` and `glossary-fr.md`. Each file's header lists the terms no source confirmed (e.g.
Proskynetarion, Hängewerk; piscina, pulvino; voûte en voile, bloc d'entablement) for a native-speaking
art historian to check, like the open Croatian terms in `research/glossary-hr.md`.

## WebGPU renderer (2026-12-05 idea; switched 2026-12-10)
Done 2026-12-10 (branch `feature/webgpu`): the page runs on `WebGPURenderer` with its WebGL2 fallback
(`?debug&webgl` forces it); how it was ported is in `docs/architecture.md` (Renderer). Look check over
all 237 views against WebGL: median difference 0.34/255; clear window panes read brighter from inside
(linear blending), and shafts were retuned (`shaftIntensity` 0.06 to 0.015). Gothic nave on an M1 Pro:
GPU timer 2.56 ms (3.70 on WebGL), rAF median 1.40 (2.85). Grass and wind done 2026-12-11
(`docs/architecture.md`, Grass and wind); card trees 2026-12-11 (`docs/architecture.md`, Card trees).
Next on this path: a moving sun and weather. Tree open points: the spruce's leaf atlas is about a third
as bright as the other species' (`TUNING.trees.leafGain` makes up for it; better fixed in
`tools/blender/trees.py`); the oak was reworked 2026-12-13 (`docs/architecture.md`, Card trees: sprays along twigs,
a forked top, twigs, folded cards; light through leaves for every species; the lime and birch could take the same `cards="spray"` settings, owner's call); the oak's crown is wide (about 11 m at
10 m high) for the 5.5 m spacing of `scatterTrees`; no impostors (the coarsest level is 400 to 700
triangles); not measured on touch screens. Grass open points: no touch-screen measurement yet (touchSpacing gives
about half the tufts), no settings toggle, and one apron per period (the nearest loaded full-light church's). The notes below are from before the switch. The sister
project arhitekt (private; live light with an hour and season slider, small scene) tried the move first.
- **arhitekt findings (2026-12-05, from that project's notes):** its walk now runs
  on `WebGPURenderer`. Measured on an M1 Pro, Chrome, 2520x1575:
  - The switch alone pays: one pass with a reversed depth buffer (0.1 m to 80 km, no z-fighting), the
    same picture, frames as fast or faster (living room 19.4 ms WebGL, 16.3 ms WebGPU); WebGL2 fallback
    works by itself.
  - VXGI (`three/addons/lighting/vxgi`) looks much better indoors and follows the sun live, but costs
    9 to 10 ms a frame (living room 25.2 ms) and works on the WebGPU backend only; it needs TRAA
    against noise, and is an opt-in switch, off by default. It injects sunlight only (sky light still
    from the environment map). 128 voxels on the longest axis of a 23 m house (about 18 cm a voxel),
    voxelised once at load in about 130 ms.
  - SSGI rejected: 40 to 62 ms a frame, washed out. A probe grid was not tried; nothing was compared
    with Cycles yet.
  - three.js 0.187 pitfalls solved there: `SkyMesh` writes `z = w`, which with a reversed depth buffer
    paints over the scene (fix: a `vertexNode` with `z = 0`); a nested render of the same scene and
    camera breaks the render list (fix: a separate camera copying the main one's matrices); rebuilding
    PMREM on sun moves stalled the frame (fix: reuse one render target); handle `onDeviceLost`.
  - Not checked there: Safari, a real phone, Windows or weaker graphics, TRAA smearing while walking.
- **What it means here:** the renderer switch looks cheap and low-risk, but arhitekt has no lightmaps or
  glass, so the TSL port effort for the files below is still unknown. VXGI at our scale is doubtful (not
  measured): 128 voxels across a Gothic church would be far coarser than in a house, and a finer grid costs
  more. A moving sun still points to baked sky light with a live sun, or a few low-resolution baked hours;
  the probe grid is untested on both sides.
- Gain here: small while all light is baked (the Gothic nave renders in 3.4 ms of 20). A moving sun
  needs live bounce light: live light alone loses most of the interiors' look (`?preview` builds shot
  with `tools/look_check.cjs http://localhost:8200/?preview ...`). Best fit: sky light and AO baked
  once, the sun live, its bounce from a probe grid (`LightProbeGrid` also has a WebGL version) or a
  few baked hours at low resolution.

## Open items from the 2026-12-04 review
- Gothic: the turret's square flights are a gameplay simplification (13th-century tower stairs were
  usually spiral vis stairs; to be sourced); the triforium arch heads above the passage ceiling
  (19.25 m) read as blind tympana because the aisle roof leaves no room; richer rose tracery (owner
  decision; medallions, borders and mosaic grounds are done). Glass figures: the five apse windows
  hold real 13th-century panels (Met photos, CC0, 2026-12-05; `research/topics/glass.md`, draft, the
  panels' original buildings still to be sourced); the nave, aisle and west windows keep the
  ornamental glass (more real panels, or narrative medallions from the same sources, would avoid
  repeating the five figures).
- Renaissance: the facade and drum still use the Gothic stone recipes (no opened source names the
  facade stone; a new recipe in `textures.py` means rebuilding all eight churches).
- Rus' and Muscovy, optional ornament: a white-stone perspective portal (stepped orders) round the
  porch door; not needed for exposure since the shaped approach ramp (2026-12-06), needs a rebuild.
- Owner to judge: the stone houses and the bifora in the surroundings; the music by ear (several
  recordings are solo amateur singers).
- Music: no free recordings found of Pérotin, Hildegard, Machaut or Dufay's "Nuper rosarum flores".
  `research/topics/music.md`: sources checked on 2026-12-07 (most facts now rest on Wikipedia or the 1912
  Catholic Encyclopedia, Britannica refuses automated reading); still open there: the Vivaldi dates, the
  manuscript of "Breves dies hominis", 1814 for the New Method, the print year of the Missa Papae Marcelli,
  and a review by another model before `reviewed`.

## Interior textiles, artworks, sculptures, candles & carpets (2026-12-04)
Owner idea: enrich the church interiors with historically accurate soft furnishings, artworks, sculptures and lighting appropriate to each era (most medieval and Renaissance churches were far more colourful and furnished than bare stone monuments today):
- **Early Christian:** woven curtains (*vela*) hanging between the ciborium columns and nave arcades, mosaic narrative bands on nave walls (no 3D statues).
  Curtains and procession band done 2026-12-10 (`research/topics/early-christian-textiles-mosaics.md`):
  white linen vela with red rosettes and a purple hem band hang from a rod in every nave arch, drawn up and
  knotted at mid-height after the palatium mosaic (end bays: one panel tied to the respond), and split
  linen pairs, drawn aside and tied, hang inside the three west doors (`tools/blender/early_christian_vela.py`;
  pattern drawn by `tools/murals.py`). The firm records of nave curtains are Roman and of the 8th century
  (said in the label; the charter of 471 may mean them). The wall over the arcade carries the procession
  band of Sant'Apollinare Nuovo (virgins north, martyrs south; two CC BY-SA panoramas, credited), straightened
  and evened into a square atlas, with drawn gold filling the western 9 to 11 m the photographs do not reach
  (`tools/blender/early_christian_mosaic.py`). No ciborium curtains (Rome only from about 700, said in the
  ciborium text); period file F147 restated. Open: the band's photo is about 230 px per metre (soft up
  close); the Magi of the north band are a later, clumsy remake (Diehl), kept as photographed; the curtains
  add about 51,000 triangles (budget raised to 120,000).
- **Byzantine:** painted icons on the templon and *proskynetaria* with embroidered cloths (*podea*), curtain (*katapetasma*) across the royal doors, hanging vigil lamps (*kandila*) and beeswax candle stands (no 3D statues).
  Proskynetaria icons done 2026-12-09 (`research/topics/byzantine-icons.md`, approved by the owner the same day):
  the Virgin Hodegetria of Kastoria (late 12th century) on the north pier and the mosaic icon of Christ the
  Merciful (Berlin, 1101 to 1125) on the south one, each with a label and quiz question. Open: a Deesis on
  the templon beam (no free reproduction of the 9th to 12th century found on Commons: only a small Sinai
  epistyle fragment, a 14th-century Veroia beam, late Cretan and Russian Deesis icons and the 13th-century
  Hagia Sophia mosaic); both icons are 12th century in a church of about 1000.
  Lamps and cloths done 2026-12-10 (`research/topics/byzantine-lamps-textiles.md`): a kandili hangs before
  each proskynetarion icon from a pier bracket and three before the templon's central opening from its
  beam; the large choros ring under the dome (attested only from about 1110) is replaced by a bronze
  polykandelon disc of thirteen glass lamps at 3.2 m; a podea cut from the Aachen elephant silk (about
  1000, public domain) hangs under each icon with a gilt band, each with a label and quiz question. The
  podea is attested from 1077, a little after the church's date (said in its label). No katapetasma: the
  research finds no templon curtain for about 1000 (curtains came in during the 11th century, said in the
  templon text). Open: the polykandelon's openwork is not modelled (glass cups in brass collars on a solid
  disc); the lamp heights and counts are the game's choice (the Pantokrator typikon of 1136 has seven
  before the templon's middle; Pakourianos's of 1083 is ambiguous).
  Apse half dome done 2026-12-09 (`research/topics/byzantine-apse-mosaic.md`): the Virgin and Child of the
  Hagia Sophia apse (photograph on a drawn gold ground). Open: the archangels of the bema arch; the figure's
  scale against the real conch is the game's (no measurement opened); it stretches seen from under the dome; Mango (1986) and Photios's homily
  not opened.
- **Romanesque:** painted frescoes (e.g. *Majestas Domini* in the apse), embroidered altar frontals (antependia), wheel chandelier (*corona lucis*), painted wooden crucifix and reliquaries/Madonna statues (*Sedes Sapientiae*).
  Started 2026-12-08: the apse half dome carries a photograph of a real painting, the Christ in Majesty
  of Sant Climent de Taüll (about 1123, MNAC Barcelona; `assets/cc0` `apse_taull_majesty`, public
  domain), thrown onto the dome from the photographer's viewpoint (`romanesque.apse_paint_uv`) on a thin
  plaster shell of its own (`apse_painting`); the lectern panel names it (a titled asset is listed in the
  credits whatever its licence). The apse quiz explanation names the painting in five languages since
  2026-12-08 (`furnishings.md` F190 to F197, from the museum's catalogue page). Open: text on the
  painted walls: done 2026-12-08, a paragraph in the Romanesque panel in five languages
  (`romanesque-upper-levels.md`, approved by the owner that day; the translations are not yet reviewed);
  corona lucis, crucifix and Virgin statue still lack library sources.
  Apostle band done 2026-12-09 (F193, F194; `docs/architecture.md`, Romanesque apostle band): Mary and the
  apostles of the same painting on the apse wall below the dome, from a second crop of the same
  photograph; the side windows moved to facets 1 and 7 so the figures keep their places, the painting
  shown lost round them, James and Thomas beyond them; the apse draperies run up to the band. Open:
  the band's top (the names) does not continue the dome where James and Thomas are turned; Thomas is a
  fragment and the photograph's museum light falls off toward the band's ends; the apse quiz names the
  band but not the figures.
  Painted walls, 2026-12-08 (`research/topics/romanesque-upper-levels.md` F133, F135, F137, F145): a
  Greek key frieze under the blind triforium, drawn masonry with a flower in each block round the
  arcade arches, painted draperies on the aisle walls and round the foot of the apse, and a hanging on
  a pole in each arcade arch of the choir. All four are strips of one image drawn by script
  (`tools/murals.py draw`, `assets/murals/romanesque.webp`; layout and panels in
  `tools/blender/romanesque_paint.py`), on thin panels of the material `paint_romanesque`, so
  `textures.py` and the other seven churches stay untouched. The patterns are generic period forms, not
  copies of a named painting. The wall panels have no back face (`romanesque_paint.without`): inside an
  interior box the never-visible test hides nothing, and the buried backs baked black and pulled
  `interiorAmbient` down. Open: the hangings are flat (no folds in the geometry) and hang in shade; no
  player-facing text mentions the painted walls yet; the never-visible test could learn to hide faces
  that lie inside a solid within an interior box (it would change every church's next bake).
- **Gothic:** polychrome saint statues on piers, winged gilded altarpieces (polyptychs) on high and side altars, choir tapestries hanging above the stalls against drafts, altar *riddell* curtains, sanctuary carpets on the altar steps, and clusters of votive candles.
  Retables done 2026-12-09: the real Crucifixion retable from Soest (about 1240) on the high altar and the
  Mercy Seat retable (about 1250/60) on the north side altar (`research/topics/gothic-retables.md`;
  `docs/architecture.md`). Winged altarpieces would be anachronistic for a church of c. 1250 (furnishings.md
  F69, F124), so none are planned. Statues and textiles done 2026-12-09 (`research/topics/gothic-statues-textiles.md`):
  the Bamberg smiling angel and St Kunigunde (scans of plaster casts) on pier consoles, riddels on four posts
  and a carpet on a two-step footpace at the high altar, the Halberstadt Charlemagne tapestry and a patterned
  cloth above the back stalls, and Margarito d'Arezzo's panel (about 1263-4) on the south side altar. Open:
  the figures are stone-coloured (no free scan of a painted figure found); no northern panel of c. 1250 with a
  free photograph was found, so the south panel is Italian and a little late; the riddels, carpet and south
  dorsal use the existing frontal cloth patterns and hang without folds in the geometry beyond the pleats;
  the lay altars against the screen keep their abstract panels; votive candles remain.
- **Renaissance:** marble/bronze statues in classical niches, woven carpets on the sanctuary steps, velvet antependia and tall bronze candlesticks.
  Altarpieces done 2026-12-08: six Florentine chapel altarpieces on side altars against the transept walls
  (`research/topics/renaissance-altarpieces.md`, approved by the owner the same day; `docs/architecture.md`).
  Open: Filippino Lippi's Nerli Altarpiece (Santo Spirito) was dropped for want of a large flat public-domain
  photograph; the high altar keeps no retable (none attested in the opened sources).
  Side altar frontals and candlesticks done 2026-12-09 (`research/topics/renaissance-altar-furnishings.md`):
  one velvet paliotto drawn from a CC0 photograph of a 15th-century velvet, two brass candlesticks with
  live candle lights on each; the high altar's six box candlesticks became two turned ones (F13), which
  keeps the church at fourteen candle lights (eighteen pushed the GPU timer past 20 ms before point lights were shaded only within their reach; since then eighteen cost about 1 ms at 1920x1080, but the owner keeps two on the high altar, the ordinary use of the period, F13; 2026-12-09). Open: the high
  altar has no frontal; one colour for every frontal; the candlesticks are brass,
  where the surviving Tuscan ones are carved and gilt wood (F14, F15).
Note: many of these (tapestries, curtains, carpets, framed paintings, candle stands, niche statues) can be added as lightweight Three.js / procedural assets or in a single batched bake pass.
Licences (owner, 2026-12-05): icons, frescoes, altarpieces and paintings may be faithful photos of real
public-domain artworks (dated and cited), and textiles may use CC BY or BY-SA scans. A CC BY or BY-SA
asset is credited in the lectern panel (asset credits, 2026-12-07: `title` and `used_by` in the lock, then
`tools/cc0.py credits`).

## Branched period timeline & Eastern/Pre-Romanesque styles (2026-12-04)
Owner idea: split the Periods menu (`src/ui/periods.js`) after Early Christian into two parallel historical streams instead of one misleading straight line:
- **Western stream:** Early Christian -> **Pre-Romanesque** (7th–10th c., Carolingian / Ottonian / Early Croatian — e.g. St Donatus in Zadar, Aachen Palatine Chapel, St Michael's Hildesheim) -> Romanesque -> Gothic -> Renaissance -> Baroque -> later styles.
- **Eastern stream:** Early Christian -> **Byzantine** (6th–15th c., shown running in parallel with Pre-Romanesque, Romanesque and Gothic) -> **Russian Orthodox** (11th–17th c.: onion domes, *kokoshnik* tiers, *shatyor* tent roofs, full multi-tier iconostasis; e.g. St Basil's, Dormition Cathedral in Moscow, St Sophia in Kyiv).

The branched menu and data are done (2026-12-05, `docs/architecture.md`, Branched period menu): Baroque was switched on 2026-12-06 (branch `claude/baroque-845518`), and Pre-Romanesque and Rus' and Muscovy (`russian_orthodox`) are built and live since (checked 2026-12-07: every period in `src/world/periods.json` has a layout and a full-light model). No period is planned at the moment, so the owner's choice between showing planned periods greyed or hiding them (`TUNING.timeline.showPlanned`) waits for the next planned one.

## Period clergy in authentic liturgical vestments (2026-12-04)
Done 2026-12-05 (branch `claude/clergy-b6830a`, `docs/architecture.md` Clergy): one procedural cleric per church with a label and quiz question, lit by a capture of the baked interior. Built models (2026-12-06, `docs/architecture.md` Clergy, Built models): all seven clerics are MakeHuman bodies under cloth-draped vestments (`tools/blender/build_cleric.py`, one `SPECS` entry and textures function each); the Rus' priest followed on 2026-12-23, with more realistic faces, hair, beards and textiles for all eight. The models grew from about 2.5 to 6 MB each: meshopt compression (as the churches use), a 1024 px skin normal map and lower WebP quality for the vestments would halve that. Open on the built figures: about 110,000 triangles each (decimate hidden layers under the chasuble if frame time needs it; frame time was measured with the Gothic bishop only), the Gothic damask barely reads in the dark choir, the six later figures share one relaxed arm pose (no gesture, no held book), the alb shoulders are puffy beside the narrow Renaissance and Baroque chasubles, the phelonion is short in front as if lifted while the hands hang low, gloves and ring not modelled. Still open on the procedural ones: the figures are deliberately simple (no fingers, a doll-like face); richer faces and hands, a gesture or two (a blessing, turning a page) and the Russian Orthodox period (a `VESTMENTS` entry and a spot) remain; the Baroque priest was added 2026-12-06. Braun's *Die liturgische Gewandung* would also date the Baroque forms (fiddleback, square biretta), which the opened sources describe only as later than the 16th century. The Byzantine facts rest on Wikipedia citing Woodfin (2012); a check against Woodfin or Braun's *Die liturgische Gewandung* (1907) would raise confidence (`research/topics/vestments.md`, Open questions). Colours are illustrative; the medieval cycle of liturgical colours is not researched.

Owner idea: place one standing cleric per period inside each church wearing historically accurate liturgical vestments for that era (e.g., Early Christian white tunic/paenula & pallium; Byzantine sticharion, epitrachelion & phelonion; Romanesque Benedictine habit or bell chasuble; Gothic pointed chasuble & mitre; Renaissance Roman "fiddleback" brocade chasuble & biretta). Procedural Three.js figure (no Blender bake needed) with a very subtle idle sway/breathing motion so it does not look like a statue, plus a collider and optional label/quiz target. Also gives immediate human scale inside the naves and domes.

## Installable app: open items (2026-12-05)
The app is done and live (`docs/architecture.md`, Installable app and offline). Phones are nice to
have, not a target to optimise for (owner, 2026-12-05). Still open:
- Owner, on the Android phone: offline launch of a visited period (there is no explicit save since
  2026-12-17), the landscape start, and an update after a
  deploy (a new build activates at once; an open page keeps its loaded code until a reload).
- Icon artwork is a default (the Gothic west front); the owner may want another.
- iOS: not tried (Safari's home-screen apps, storage limits, no orientation lock).

## Collisions against model triangles (2026-12-03)
Owner wants this considered. The sister project arhitekt (private; house walkthrough,
`jezgra/setnja_index.html`) finds the floor with rays against the model's own triangles, so stairs,
terraces and both storeys work without authored colliders; it looks for a floor under the whole foot
(`podStopala`) because of 5 cm gaps beside a stair opening. Here every walkable surface is an authored
box with `top` and an optional `bottom` (walk under lofts, galleries and stairs; the Gothic upper
levels are built this way). Weigh: triangle collisions scale to stair turrets, tribunes and belfries
without new boxes, but `tools/blender/reach.py` (reachability flood) and the collider tests are built on
boxes, and the ray tests need a triangle BVH in the page (frame budget).

## Three new periods (2026-12-23)
Protestant (about 1670), Neoclassical (about 1825) and Modern (about 1965) on `claude/new-periods`; chosen from what
`2026-12-22-periods-review.md` says the eight leave out. Quick builds only. Open:
- first full bake; then `"night": true` in `periods.json` for all three (their night light is in the scripts and seen on
  quick builds, 2026-12-23; Modern's is electric), the three ids in `test_models_fresh.py` `IDS`, and the
  "eight periods" counts in `AGENTS.md`, `README.md` and `docs/`
- music: Protestant plays Sweelinck's organ variations on "Mein junges Leben hat ein End" (2026-12-23, owner's
  go-ahead), a secular tune about 50 years older than the church. Still wanted: a Dutch organ psalm; no free recording
  of one was found on Commons or the Internet Archive; Modern borrows the Romanesque chant, Neoclassical the Baroque Allegri
- done 2026-12-23 (second round, quick builds): own lecterns for Protestant and Neoclassical, lighter oak and open
  bench backs under the organ gallery, the canal runs out of sight, windows under the Neoclassical gallery, larger
  stair windows, paved streets along its flanks
- frame time, 2026-12-23, quick builds at 1920x1080: Protestant and Neoclassical 16.7 ms median at the start and inside
  (the screen's own rate, so the real cost is at most that). Modern measured the same day only on battery with the GPU
  shared (everything read 50 ms then, Protestant too): against Protestant in the same run its GPU time is equal
  outside and about 15 to 20% higher inside. Measure it again on mains power with the GPU free
- Neoclassical: check dome coffers, entablature and stairs after the full bake (many small pieces share one light map)
- Modern: several facts rest on Wikipedia (F23, F25, F35, F40, F42)

## The next bake: one run, rarely (2026-12-22)
Owner, 2026-12-22: bake as rarely as possible and collect many changes first. Nothing is baked without the
owner's go-ahead. Add to this list whatever needs a bake:
- in the scripts since 2026-12-23: facade stone with stronger weathering (`weather.py`: ledge streaks, tone patches) and
  blocks of different beds (`textures.ashlar` `varied`: Romanesque 0.85, limestone 0.5, carved parts 0.3; at more, the
  2 m tile shows on long walls and the limestone reads as a checkerboard).
- in the scripts on `claude/church-changes` since 2026-12-23: `fix/indoor-zones` (with `fix/gothic-upper-levels`) and
  `fix/ambo-steps` merged; the second Gothic choir desk dropped; marble walls in the Baroque chapels; labels for the new
  furnishings (`content_check.mjs` lists them as "no manifest quiz target" until the bake)
- after the bake, look again at (quick builds of 2026-12-23): Pre-Romanesque, a black corner triangle of the ambulatory vault
  (`?view=22,1.65,1,31,1.5,0`, face near 32.8, 6.2, 2.2; its mirror twin is lit, nothing covers it); Rus', the south side
  apse (`?view=22.8,1.65,-7.2,27,1.2,-7.2`) is gloomy under its dark blue frescoes; Renaissance, how dark the pietra serena reads
- interior changes per church, from the reviewed research: `2026-12-22-interior-changes.md`
- Baroque: black specks at the foot of the first nave piers (seen from `?view=1,1.65,0,40,5,0`): the chapel floor's
  front lay in the nave wall's plane; it is set forward now. Check the view after the bake.

Where the time goes, from the logs of the last full batch with night light (2026-12-12/13, seven of the
churches in one night and the Romanesque before it): 208 minutes for all eight. Indirect passes 102, direct
passes 66, smoothing, encoding and the rest 40. Before the run, none of it built yet:
1. Moon and fires in one indirect pass. They are separate so several night looks could be mixed; one look is
   left (`NIGHT_LOOKS`). Saves up to about 36 minutes; fixes the moon-to-fire balance in the bake. Check the
   noise on one church first.
2. Done 2026-12-23, not yet in a full bake: smoothing in place, one thread per colour (`smoothing.py`), growing only
   the new texels, weathering in chunks over threads. Same results to the last bit on 12 smoothing inputs and 17
   weathering inputs taken from a Romanesque build (`test_smoothing.py` keeps the first version as the reference).
   Romanesque `--quick --full-light`, old and new run one after the other: 474 s to 356 s; smoothing 123 s to 13 s,
   weathering 22 s to 13 s, growing 4.2 s to 0.7 s. Saves an estimated 25 to 30 minutes for the eight churches (their
   maps equal about 70 of 2048 px, each smoothed three times). Two builds of the same code are not byte-identical:
   the GPU passes differ in places (10 of 56 maps, mostly night, median deviation 0), before and after this change.
3. Small objects at 512 px where 1024 px gives them 90 texels per metre or more (the target is 30): 25
   objects, at most 13 minutes. Check their unwrap and look.
4. Keep the raw passes in `.cache/` (after the bake, before weathering and encoding), keyed on geometry, glass,
   lights and textures. No gain in the first run; afterwards a change to `weather.py` alone needs no bake.
Together an estimated 2 h 15 min to 2 h 30 min instead of 3 h 30 min.

## Faster full-light bakes: retested through the queue, nothing adopted (2026-12-07)
Retest 2026-12-07, Romanesque full-light through `tools/gpu-run`, two runs each in mirrored order (wall
seconds; lightmaps against the first run of today's settings: median deviation / texels off by more than
one 8-bit code):
- today's settings: 501 s and 491 s; a second seed (noise floor) 2.0% / 40%.
- `--batched`: 574 s and 491 s; identical maps. No gain: dropped.
- `--sun-samples-scale=0.5` (sun pass only): 485 s and 477 s (3% faster); 0.06% / 12%. Not worth a flag in use.
- `--samples-scale=0.5`: 396 s and 369 s (23% faster); 4.1% / 55%, twice the noise floor. Not adopted
  (about two minutes a church); the owner can ask for look-check side-by-sides if bake time starts to hurt.
The flags stay in `build_church.py` as experiment flags. First test, for the record (owner, 2026-12-06:
repeat later, now that GPU jobs go through the pueue queue),
Romanesque full-light on the M1 Pro (build seconds; sampling seconds; lightmaps against the committed bake
with `tools/blender/compare_lightmaps.py`: median deviation / texels off by more than one 8-bit code):
- today's settings: 622 s; 484 s.
- `--batched`, two runs: 733 s and 592 s; 571 s and 457 s. Same quality as today's; run-to-run spread
  (about 20%, probably heat) is larger than any batching gain.
- `--batched --seed=7` (noise floor, two full bakes differing only in seed): 1.9% / 41%.
- `--batched --samples-scale=0.5`: 485 s; 332 s; 4.1% / 54% (3.5% / 52% against the seed-7 bake): the
  deviation roughly doubles, more than the expected 1.2x, so not adopted.

## Download size and performance (2026-12-02, updated 2026-12-05)
Not gated (owner, 2026-12-02: optimise later). Owner, 2026-12-05: the phone app is nice to have, but
the game is not to be optimised for phones; size matters for first visits and offline use. Deploys must wait for this pass when a file passes Cloudflare's 25 MiB. Measured 2026-12-07
(committed files under `models/` and `audio/`, eight churches): 104.7 MB in all, churches 60.9 MB
(Early Christian 7.2, Byzantine 4.0, Pre-Romanesque 5.6, Romanesque 7.5, Gothic 15.7, Renaissance 5.3,
Baroque 6.3, Rus' and Muscovy 9.3), built clerics 18.7 MB (seven), audio 25.0 MB; no file is over
15 MB. On 2026-12-05, with five churches: 53.8 MB in all, models 36.9 MB, audio 16.9 MB.
- **Gothic is the largest model**: glb, lightmaps and glass. Ideas: glass textures at a smaller size or
  one atlas, lightmap WebP quality and size per surface (the Romanesque pier lightmap alone is 1.1 MB),
  Draco or meshopt on the glb (the three.js examples decoders served as static files, same version as
  the import map's `three`), KTX2/Basis for textures (needs the transcoder, same note).
- **Serve compressed**: done 2026-12-09 (`docs/architecture.md`, Compression): `.js` and `.json` were
  already brotli; the glbs now go out as brotli copies through `worker/index.js` (62.8 to 47.6 MB).
  Brotli cache done 2026-12-17: `tools/precompress.mjs` keeps each copy in `.cache/brotli/` (CI keeps
  that folder with `actions/cache`), a warm local publish took 10 s instead of 187 s; the first CI deploy
  after it filled the cache (203 s), the next one is the first to reuse it (not yet seen).
  Open: long `max-age` with a build hash in file names for models and audio, so repeat visits cost
  nothing without the service worker (it already keeps them per git blob).
- **Frame budget at pixel ratio 2** (2026-12-09): the look check measures at pixel ratio 1, but Retina
  Macs render at 2. Before the point-light cull the Renaissance crossing timed 21.9 ms at 3840x2160 (GPU
  timer), after it 13.0 (5.4 with a blocking readPixels): within budget now, but worth measuring there
  too. A cap of 1.75 (arhitekt's) would change the look, so the owner decides.
- **Glare (bloom)**: on since 2026-12-13 (`src/fx/bloom.js`, `TUNING.bloom`, the owner chose the subtle
  setting). Light above a threshold after exposure glows, so windows and sun patches glow indoors and
  nothing does out of doors (the Gothic west front is pixel-identical). Cost: 0.3 to 0.4 ms a frame at
  1080p, about 1 ms at pixel ratio 2 (M1 Pro, GPU queue). Open: at night nothing passes the threshold
  (the flames are dim on screen by design); a fine dither against banding could ride on the same pass.
- **Depth-only shadow maps**: done 2026-12-13. three.js 0.187 gives each shadow map an unused colour
  texture beside its depth texture; both 4096 sun maps now have none (`DepthShadowNode` in
  `src/world/bakedsun.js`), about 64 MB of GPU memory each (4096 x 4096 x 4 bytes, computed, not
  measured). Pictures are pixel-identical on WebGPU and WebGL 2. Check it again on a three.js upgrade.
- **Shader warm-up**: rechecked 2026-12-17 (after the arhitekt survey): no pipeline is created after the veil lifts in the Gothic (63 in all) or the Baroque (67), and turning on the spot holds the display rate (about 8.3 ms a frame), so `compileAsync` stays unneeded. Fixed 2026-12-13 by holding the start veil until the warm-up is done (`docs/architecture.md`, veil; `TUNING.veil.settle`): the notes below said every such frame ended before the veil lifted, which was no longer so (measured with a hook on `createRenderPipeline` and rAF deltas, vsync off, old and new alternating: Gothic, Renaissance, Baroque). Walking into the nave compiles nothing new. `renderer.compileAsync` was not needed for this; it could still shorten the wait behind the veil. The measuring harness (headless Chrome, frame limit off) has frames of 40 to 80 ms all the time, so smaller hitches cannot be judged with it. Earlier notes: measured 2026-12-09, not needed now. The first render after a church loads takes
  0.6 to 1.05 s (about 19 shaders compiled, 34 to 46 textures uploaded; Pre-Romanesque, Romanesque,
  Gothic, Baroque, M1 Pro), and the cleric's interior capture compiles the rest; every such frame ends
  before the start veil lifts (the last about 150 ms before), so the veil hides it. Walking into the nave
  afterwards compiles at most one more shader; one frame of about 40 ms appeared on first sight of the
  Renaissance and Baroque interiors (cause not traced). `renderer.compileAsync(scene, camera)` (as
  arhitekt does) could only shorten the wait behind the veil.
  Wax captures (2026-12-10, `fx/sunlight.js` `captureWax`, timed with a blocking 1 px `readPixels`
  before and after): the first in each church takes 0.53 to 1.2 s, as it now compiles the shaders
  for drawing into a cube map without tone mapping, which the cleric's capture compiled before (it
  took 0.56 to 1.02 s then, 0.12 to 0.17 s now); each later group takes 11 to 14 ms, one per frame.
  Together they add 0.11 to 0.35 s to the church's load frame (Romanesque, Byzantine, Gothic,
  Baroque; Renaissance 0.16 s with seven groups). That frame still ends before the veil starts to
  fade in all eight periods (the veil now lifts on the next frame), so nothing shows.
  Possible improvement (later, not needed now): compile the cube-capture shaders ahead of the first
  capture, e.g. `renderer.compileAsync(scene, cubeCamera)` into a `HalfFloat` cube target as soon as
  the church's materials exist, or one warm-up capture spread over idle frames while the model's
  textures upload. It would only shorten the wait behind the veil (by up to about 1 s, most in the
  Gothic and Baroque), and would matter if a church ever loads without the veil, e.g. walking between
  several churches on one map.
- **Texture memory**: the Gothic holds about 98 megapixels of textures (about 520 MB on the GPU with
  mipmaps), mostly 2048 px lightmaps and their `_dim` twins; fine on an M1, heavy for weaker GPUs.
- **Indoor zones and the Gothic turret threshold: fixes wait for a rebake** (2026-12-13, owner: fix in
  the scripts, rebake later). The exposure reads `manifest.interiors`; a walkable roofed spot in no box
  is lit as out of doors. Branch `fix/indoor-zones` (pushed; it contains `fix/gothic-upper-levels`)
  covers: the Pre-Romanesque round plan (wedges between four boxes), its wall passages and stair
  turrets; the Byzantine and Rus' side apses and doorways; the Baroque chapel arches; the Gothic
  tower-bay passages (reported at `view=2.30,18.25,7.40,11.82,18.94,4.40`) and turret doorway. It also
  removes the Gothic slab that lay coplanar on the turret doorway's sill (flickers and is black at
  `view=6.91,17.65,-18.50,13.28,9.96,-19.05`), and adds `tools/blender/indoors_scan.py`, which lists such
  gaps. To land: merge the branch and rebuild `pre_romanesque`, `byzantine`, `russian_orthodox`, `baroque`
  and `gothic` with `--full-light` (the freshness test fails for those five until then); then check the two
  views and walk the Gothic west gallery. Left as they are: the Gothic belfry (daylight on purpose), the
  Early Christian atrium walks (open colonnades; owner's call), strips 0.2 m wide at the Romanesque
  and Early Christian apse chords. A `--quick` Gothic build cannot show exposure (its interior light
  level comes out near zero); the passage zones are covered by unit tests only.
- **Early Christian ambo flickers and bakes black: fix waits for a rebake** (owner, 2026-12-13: no full bake for this alone; do it with the next Early Christian rebuild). Seen at `?period=early_christian&view=37.52,1.65,-7.09,38.25,-2.18,2.12`. Cause (browser raycast): `furnish.ambo_parts` made each step a block from the floor running under the steps above, so two to four side faces lie on each other in the planes y = front and y = back of the ambo (z-fighting and black lightmap texels). Fix on branch `fix/ambo-steps` (commit d5619cf, not on main because the church would be stale): the steps are stacked slabs one rise thick; same colliders and tops. Checked on a `--quick` build: one face per ray, no black blocks. To land it: merge the branch, rebuild `early_christian` with `--full-light`, look at the view above (one step's side read dark on the quick build; judge it on the full bake).
- **WebGPU measurements** (2026-12-13, M1 Pro, GPU queue, page loop stopped; eight churches, day and
  night, west front and nave, 1920x1080 at pixel ratio 1 and 2; 64 views, no page errors):
  - Frame time is not a problem: GPU timer 2.4 to 5.3 ms at pixel ratio 1 and 4.8 to 11.7 ms at 2
    (3840x2160; worst the Rus' west front by day). Night is as fast as day or slightly faster.
  - One render costs 0.8 to 2.0 ms of CPU with 104 to 269 draw calls and 0.7 to 1.9 million
    triangles: render bundles (`BundleGroup`) and draw-call batching are not worth doing.
  - Textures on the GPU (estimate: pixels x bytes, plus mipmaps): Early Christian 670 MB, Byzantine
    443, Pre-Romanesque 357, Romanesque 416, Gothic 513, Renaissance 516, Baroque 673, Rus' 403;
    lightmaps are 60 to 70% of that. Night loads only its own lightmap set (about 3 MB more).
  - Not measured: the cost of MSAA at pixel ratio 2 (switching `samples` off in the running page
    did not take; it needs a debug URL flag) and async shader compilation (`compileAsync`).
- **GPU-compressed lightmaps, tried and left** (owner, 2026-12-13): the Romanesque's 22 day lightmaps
  (all but the apron) as ASTC 4x4 with mipmaps in KTX 1 files, encoded by macOS `sips -s format astc`
  (it stores rows bottom-up: flip the image first) and loaded with three's `KTXLoader` as
  `CompressedTexture`. Picture: mean difference 0.05 to 0.23 of 255 over six views, 99.9% of pixels
  within 3; nothing to see. GPU memory 261 to 65 MB. Download 3.5 MB (WebP) to 15.0 MB (brotli -q 9;
  65 MB raw), since ASTC is a fixed 8 bits a pixel and WebP needs 0.1 to 0.5 on smooth lightmaps:
  about 150 to 200 MB more over eight churches with day and night. Pitfalls: WebGPU refuses a
  compressed texture whose size is not a multiple of the block (the apron is 1736 x 1502: pad it or
  keep WebP); `interiorAmbient` reads the WebP images; devices without ASTC (most Windows desktops)
  would need a BC7 set. Not tested: night maps, other churches, the WebGL2 fallback. If memory ever
  matters (weaker GPUs, phones): keep shipping WebP and encode to ASTC or BC in the browser after
  download (a compute shader), and measure the encode time per church first.
- **Load only what is needed**: check the period menu does not prefetch every period; load the
  surroundings after the church; show a progress bar with sizes on slow connections.
- **Phone performance** (not a goal, owner 2026-12-05; the frame budget is measured on a Mac with Metal,
  1920x1080). Only if phones become a target: measure frame time on the Android phone in the Gothic nave; if it is
  over budget, add a touch quality level (lower pixel
  ratio cap `TUNING.touch.maxPixelRatio`, fewer surroundings instances, no shadows or fewer dust
  particles) in the settings menu, picked automatically from a frame-time probe at start. Check memory
  too (textures and lightmaps on a phone with 4 GB).
- Print a size budget in `tools/publish.mjs` (the total and the largest ten files) so growth is
  visible; decide gates after the pass.

## Walkable upper levels (2026-11-30, updated 2026-12-05)
The Gothic church has them (west gallery, triforium, north bridge, turret stair to the top landing, loft
stair), on colliders with `top` and `bottom`. Still open:
- Romanesque, decided 2026-12-07: the church stays without galleries (the Cluny, Autun, Vézelay kind;
  `research/topics/romanesque-upper-levels.md` F3, F13, F72, a draft awaiting a second-model review) and
  has a blind triforium instead: a relief band of round-headed niches between arcade and clerestory
  (`romanesque.blind_triforium`, `romanesque_relief.relief_arcade`). It is one welded panel per double
  bay with every edge splayed 45 degrees, so it unwraps as one lightmap island; the first design
  (colonnettes and separate arch prisms) made 17,745 point islands and turned the piers black. Its
  proportions (nine niches per double bay, 7.55 to 9.6 m) are a design choice, no source gives heights.
  It is in the wall plaster, not pier stone (owner): a stone band read stronger but took 12.5% of the
  interior's bounced light and pushed a doorway look-check view over its black limit (15.7%); plaster
  costs 7.5% and passes. The exposure reference `refAmbientFull` was frozen at the same time.
  Open: small dark flecks at some niche heads (not tracked down); a richer Autun-like version (fewer
  arches, pilaster strips); the west front's colonnette arcade still uses the many-island construction.
  A tower stair to walk up waits for Bells and acoustics; no walkable upper level otherwise.
- Spiral (vis) stairs in turrets instead of square flights (Gothic, see the review items above).
- The roof space above the vaults and a climb to the bell chamber (perhaps with the bells' sound).

## More periods
All eight periods of the two streams are done: Early Christian, Byzantine, Pre-Romanesque, Romanesque,
Gothic, Renaissance, Baroque (2026-12-06: a Roman church after Il Gesù, `research/periods/06-baroque.md`)
and Rus' and Muscovy (`russian_orthodox`). Baroque follow-ups (the cleric is done, 2026-12-06): a chosen lettering face (EB Garamond is interim), the owner's approval of the research file and a
Croatian review of the new terms (hr.js review log), ceiling frescoes as public-domain
reproductions, stucco ornament and twisted columns. Next: later periods, each a research file, a church
model, furnishings and quiz text in all five languages. Periods are styles and may overlap in time (design
Revisions 2026-11-30).

## Regional churches per period
Several churches per period map, placed roughly geographically on a compressed map of Europe.
Gothic: late Gothic variants join the Gothic map (English Perpendicular, French Flamboyant, a German
hall church, Italian Gothic), each dated, with late medieval furnishings (pews, pulpits, winged
altarpieces, sacrament houses).

## Pulpits
The Renaissance church has one (stone, on corbels from the south-west crossing pier, reached by a stair
inside the pier, F38). The Gothic nave pulpit was removed in the review (research/topics/furnishings.md:
none in northern churches before the later Middle Ages; Italy by the 13th century). The Baroque church has one
(wood, on the south side of the nave against a pilaster, with a sounding board, F42). Add them in late
Gothic churches and in Protestant interiors.

## Period lettering (done 2026-12-05; follow-ups)
- Done: the overlays (settings menu, info panel, period menu, quiz answers in the plain face) and the
  label subtitle are lettered per period (`src/sim/lettering.js`, fonts in `fonts/`, research in
  `research/topics/lettering.md`). Follow-ups: chosen faces where the entry is interim (Baroque:
  EB Garamond; Rus' and Muscovy: the uncial face, with Cormorant Unicase and Forum as candidates in the
  research note, whose headings still call Pre-Romanesque and Russian Orthodox planned); the owner judges the faces (Uncial Antiqua's
  uncial H reads like a D in "Highlight"); a 15th-century Florentine roman (Jenson-like) would be
  closer for the Renaissance body than EB Garamond if a free one turns up; the period menu could show
  each period's name in its own face.

## Smaller items
- Baroque altarpieces (done 2026-12-08, `docs/architecture.md` Artwork in a model; `research/topics/altarpieces.md`
  approved by the owner the same day; each painting has its own label and quiz question, 2026-12-08). The
  two Rubens paintings were made for the Antwerp Jesuit high altar (F11), not transepts; the grouping is the
  game's, and the Ignatius text says so. Lower-resolution sources:
  the Domenichino (1280 px) and the Sacchi (1142 px) are at about the atlas density, the KHM Ignatius
  (1539 px) is slightly upscaled; better photographs would help.
- Asset credits, follow-ups (the credits are done, 2026-12-07: `tools/cc0.py credits`,
  `src/world/credits.json`, the lectern panel): no CC BY or BY-SA asset exists yet, so the paragraph was
  only seen with a demo entry; the icon and sculpture locks (`tools/icons.py`, `tools/sculpture.py`) still
  refuse such assets (give them `title` and `used_by` and one credits file when the first one comes);
  `used_by` is written by hand and not checked against what a church really uses; the new strings in hr,
  de, it and fr are not reviewed by another model. Credits page (2026-12-08, settings menu, Credits): its
  strings in hr, de, it and fr are not reviewed by another model either; titles of works are in English only
  (icons and Commons images as their Commons pages give them).
- Research: Martin 2015 on the Chartres west bays was read on 2026-12-07
  (`research/churches/chartres-cathedral.md` F29 to F35, S11; not yet reviewed by another model, not cited
  by player text); other items in `library/FOUND2.md` "for the owner to fetch by hand".
- Croatian: terms for the misericord, Norman zigzag, nave tie beams and lancet window are not found in a Croatian source (research/glossary-hr.md); ask a Croatian art historian.

## Facade sculpture (after the Gothic pilot, 2026-12-07)
The Gothic west portal has scanned figures (tympanum, four jamb figures) and procedural gargoyles, live
on `main` (daf45e3). The path for more: `tools/sculpture.py`, `statuary.figure`, `Church.sculpture`,
the `sculpture` material. Left to do:
- The other facades (the owner's question that started this: gargoyles, saints' statues and the like
  on every church). Not started and not planned in detail; per period it needs research facts first
  (what stood where, and when), then free-licence scans (SMK's Royal Cast Collection was the source
  here) or procedural pieces, then text in five languages. Candidates: Romanesque portal tympanum and
  capitals, Baroque facade statues in niches and on the balustrade, Renaissance niche figures.
- Gothic look, for the owner to judge: the round-topped Bamberg relief leaves the point of the
  tympanum plain apart from a ring (a second register or tracery would fill it); the gargoyles are
  blocky boxes (a scan or a better procedural beast); the inner jamb figures and their plinth overhang
  the door opening by about 0.3 m a side from 1.9 m up (no collider).
- Black faces on the capitals of the portal's colonnettes (`stone_gothic_carved`): fixed 2026-12-07
  with the open-ground rule for every material (see the Romanesque west portal above); all eight
  churches were rebaked. `build_church.py` is not part of the freshness hash, so a change to the
  never-visible test makes no church stale by test: rebuild them all by hand.
- Look check, Baroque: `bar_door_h13_x0` and `bar_door_h13_x0.45` (and the same at 17 h) fail the
  doorway gate with 3.5 to 4.1% blown pixels against 2% (measured 2026-12-07; the bake before the
  ground rule had 3.9 and 4.2%, so it is older). Not looked into.
- Not verified: the hidden-face ray scan (scratch script, not in the repo: a grid of screen rays,
  counting hits on figure faces whose `uv1` is the map's corner) was run on the third full bake (4 to
  25 hits a view) and on a quick build with the fix (0), not on the final bake, which was judged from
  screenshots; `--no-glass-cache` was never run after the glass cache went in; `--quick` Gothic
  builds can fail with "interiorAmbient must be a positive number" (seen twice on 2026-12-06, taken
  for a quick-mode limit of the dark interior, not confirmed on a build from before the sculpture work).
- Facts: the identification of the Freiberg figure shown as Bathsheba is uncertain (SMK's record
  KAS52/6 says "Ecclesia eller Bathseba"; open question in `research/periods/04-gothic.md`), and the
  text says Bathsheba without a hedge. The portal combines two real portals (Bamberg's tympanum,
  Freiberg's jamb figures), and Bamberg's Ecclesia and Synagoga are left out.
- Text: the new Gothic labels and quiz (gargoyle, jamb statue, tympanum) in de, it and fr have had no
  native review.
- Housekeeping: `assets/sculpture/freiberg_daniel.mesh` is derived and locked but not placed (place it
  or drop it from the lock); the worktree `.claude/worktrees/church-facade-upgrades-31e0b0` and the
  branch `claude/church-facade-upgrades-31e0b0` (local and on `origin`) are merged and can be removed;
  the main checkout was at 636c3f7 on 2026-12-07 and needs a pull.

## Frames stop just after the start (2026-12-22, cause open)
On the live site the walk check sometimes finds no frames for 7 s or more, from about 0.3 s after the veil lifts: timers
and key presses still arrive, but `requestAnimationFrame` does not fire. Seen in the Gothic and the Byzantine, also before
the surroundings release. It came while the computer was busy (loading took 7 to 15 s); with loading at 3 to 5 s, 17 starts
in a row (8 local, old and new version; 9 live, with and without the service worker) had none. Next: repeat it under a
known GPU load, and see which pipeline or upload the GPU process is on.
