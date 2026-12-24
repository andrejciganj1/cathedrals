# Cathedrals: a walkable history of European church architecture

Design, 2026-11-27, approved; revised 2026-11-30 to match the owner's later decisions (see Revisions
at the end). The body describes the game as it is now; superseded choices are marked.

## Intent

A game-like 3D experience in the browser where a general audience walks through the history of European
church architecture. Each period has its own small map: you pick a period from a menu, walk up to its
church, circle it to see the outside, go in, look around the lit and furnished interior, come out, and
jump to another period whenever you like. Later each period's map will hold several regional churches,
placed roughly where they stand on a compressed map of Europe, so regional differences can be walked.

The story we want people to *feel*, not read, is mostly a story of structure and light: heavy dark
Romanesque walls, Gothic walls opened up into glass held by buttresses, Renaissance and Baroque domes
flooding the crossing with light. Lighting is therefore central, not decoration.

A quiz sits alongside the walk: recognising structural elements in the world (flying buttress, rib
vault, apse, rose window...) and placing buildings or features in their historical context.

## Goals

- Walkable first-person world: one flat map per period, chosen from a start screen and a period menu
  (T). Free walking; a short path leads from the start point to the church door.
- Each church is an idealised, representative building of its era with a detailed exterior *and* a
  detailed, enterable interior.
- Lighting that makes each interior feel like a real church: soft bounced light on stone, a live sun
  with real shadows (fixed at 14:30), light shafts and coloured patches from stained glass.
- Interiors furnished as used churches of their era (altars, choir stalls, screens or beams, fonts,
  lights), from sourced research, without figures.
- Each era has 2 or 3 real example buildings (for example Durham, Chartres, St Peter's) shown as
  information panels with short, verified facts.
- An in-world quiz: identify elements by looking at them; guess the era or context of a feature.
- Grows one church at a time. The first milestone is Romanesque and Gothic, fully playable, one map
  each. Later: more periods, then several regional churches per period.

## Eras (proposed, to verify against a reference before publishing)

1. Early Christian basilica (c. 300 to 600)
2. Byzantine (c. 500 to 1450)
3. Romanesque (c. 1000 to 1200)
4. Gothic (c. 1140 to 1500)
5. Renaissance (c. 1400 to 1600)
6. Baroque (c. 1600 to 1750)
7. Neoclassical and Gothic Revival (c. 1750 to 1900)
8. Modern (20th century)

Period boundaries vary by region and source. They are shown as approximate ("c.") and checked against
a primary reference before anything is public.

## Non-goals (for now)

- Landscape detail. The terrain is flat and empty at the start: no trees, villages or scenery.
- Phones and tablets. Desktop browser, keyboard and mouse first; touch controls may come later.
- Faithful replicas of real buildings. The walkable churches are idealised; real buildings appear as
  information only.
- Geographic placement within a period (a compressed Europe map with regional churches). Planned
  next after more periods; the per-period layout files already allow several churches.
- A day cycle or time-of-day control: the sun stands still (owner, 2026-11-29).
- Multiplayer, accounts, saving progress across devices.

## Anti-goals (failure even if it technically works)

- It feels like a textbook or slideshow with 3D attached, rather than a place you want to wander.
- Interiors look flat or plasticky, so the "walking into a cathedral" moment does not land.
- Facts presented confidently that are wrong or disputed, or a style framed as belonging to one nation.
- Downloads so heavy that a casual visitor gives up before the first church loads.

## Constraints

- Runs in a desktop browser from a link, no install.
- Stack (borrowed from the sibling projects `bg2` and `planet-arena` because it works well, not because
  it is required): plain ES modules, three@0.160.0 via an import map in `index.html`, no bundler, no npm
  dependencies in the page.
- Models are built by Blender Python scripts run headless (`blender -b -P ...`), deterministic, exported
  as `.glb`. No hand-placed geometry in Blender, no third-party models or photos (no licensing
  questions). *(Revised 2026-12-02: CC0 material scans are allowed; 2026-12-05: CC BY, CC BY-SA and
  public-domain artwork reproductions too, see Revisions.)*
- Content is politically and culturally neutral; facts are checked against primary sources.
- Two languages, English and Croatian, switchable at any time; every fact cites the same research in
  both.
- Published on a normal static web host (like `planet-arena`), not as a claude.ai artifact, so `.glb`
  files with meshopt/KTX2 compression can be served as-is.

## Approaches considered

1. **Code only (Three.js builds geometry at load).** Simplest toolchain, tiny downloads. Rejected:
   convincing soft interior light is hard in real time in a browser, and the interiors would look flat.
2. **Blender driven by Python scripts, with baked lighting. Picked.** Each church is generated from a
   kit of reusable parts; Blender bakes the soft light into textures; the browser adds live effects.
   Matches the `bg2` pipeline. Trade-offs: larger downloads, minutes-long builds.
3. **Hand-modelled or ready-made models.** Highest organic detail, but needs a 3D artist or licence
   checks, and quality would be uneven across eras. Kept for later, for individual hero details only.

Lighting within approach 2:

- *Bake everything*: most beautiful, but the sun is frozen. Rejected at the time; since the sun now
  stands still (2026-11-29), this is open again as a later quality step (see Revisions).
- *Bake several moments and blend*: moving light, but about three times the download. Rejected.
- **Bake only indirect light and ambient occlusion; keep the sun live. Picked.** Blender bakes soft
  bounce and corner shadowing. The sun is a real-time directional light with real shadows, so shafts and
  stained-glass patches move with it and a day cycle is possible. Bounce light will not follow the sun
  exactly; accepted.

## Decided

- **World:** one flat, empty map per period (`src/world/periods/<id>.json`, listed in
  `src/world/periods.json` in era order), each with a short path from the start point to its church.
  A start screen picks the period; T opens the period menu (switching reloads the page with
  `?period=`); the last choice is remembered. *(Superseded 2026-11-29: one shared road with all
  churches in date order.)*
- **Layout is data:** church positions and orientations live in the period layout files. Each church
  model is self-contained (its own origin, entrance, colliders, info and quiz points), so a different
  layout (for example a Europe map per period) is a new data file, not a rebuild.
- **Churches:** idealised, era-representative, both exterior and interior, enterable through the main
  door. Built in Blender by script from a shared kit (column, pier, arch, bay, vault, window, tower,
  dome, apse...) with per-era variants.
- **Lighting:** baked indirect and ambient occlusion per church; one live sun (fixed at 14:30) with
  real-time shadows;
  stained-glass coloured light on floors; light shafts and dust in the air; candle light where it fits
  the era.
- **Real examples:** 2 or 3 per era as information panels near or inside each church.
- **Quiz:** in the world. Look at an element to identify it; questions placing features or buildings in
  time and context.
- **First milestone:** Romanesque and Gothic churches, both walkable inside and out, each on its own
  map, furnished, with the full lighting approach working. Other eras follow one by one.
- **Imagery:** ornament and stained glass are geometric and abstract; altar and furnishings without
  figures. Neither modelled figures (portal statues, carved capitals, crucifixes) nor figurative images
  (pictorial glass, frescoes, icons) for now. Images are the easier later step; sculpture the harder one.
- **Research folder as the fact source.** All facts in the game come from a `research/` folder in the
  project, filled over time with research and reviewed by other models before use:
  - `research/periods/<nn>-<era>.md`, one per era (for example `03-romanesque.md`): dates, defining
    structural elements, how light was handled, regional variation, sources.
  - `research/churches/<slug>.md`, one per church (for example `durham-cathedral.md`): the facts shown
    on its panel or used in the quiz, each with its source.
  - Each file carries a status (draft, reviewed, approved), the sources used, open questions, and a
    review log (which model reviewed it, when, what changed).
  - Panel and quiz text is written only from facts in these files. The user approves files before their
    content is published.

## My calls (proposed, not yet discussed)

- "Each church" in `research/churches/` means each real example building. The idealised walkable
  churches draw their facts from their era's period file.
- Daytime only. *(Superseded 2026-11-29: the sun no longer moves; it stands at 14:30, no time
  control. `?hour=` remains for checks.)*
- The first milestone is a thin slice through every system: the two churches lit inside and out on the
  road, one info panel each, a handful of quiz points, the timeline bar and loading on approach. Quiz
  targets are tagged in the Blender kit from the start.
- English text only for the first version. *(Superseded 2026-11-29: English and Croatian, L or the
  EN | HR switch; `src/text/hr.js` mirrors `en.js` and needs the owner's approval to publish.)*
- A timeline bar on screen shows where you are and lets you jump. *(Now the period menu, T.)*
- Controls follow `planet-arena`: click to capture the mouse, mouse look, WASD to move.
- Churches load as you approach them, so the first one is quick to reach.
- Budget: each church download should stay in the single-digit megabytes, and the page should hold a
  smooth frame rate on a mid-range laptop at 1080p. The builder sets exact numbers and checks.
- The project lives in a local folder. It is not yet a git repository.

## Left to the builder

- The kit of parts and how era variants are parameterised.
- Real-world dimensions per church (plausible for the era) and the paths on each period map.
- Materials: procedural stone, wood, glass and how they combine with the baked light.
- How stained-glass colour and light shafts are produced in real time.
- Colliders, the walking model, and door behaviour.
- Info panel and quiz interface design, and the question set.
- Loading, level of detail, performance budgets and the automated checks (screenshots, frame time,
  asset size), in the style of the sibling projects.

## Revisions (decisions after the first approval)

All by the owner unless marked; details in `docs/superpowers/2026-11-28-milestone-1-followups.md`
(rulings R1 to R24) and the plans in `docs/superpowers/plans/`.

- **2026-11-29, drag to look.** Where the browser refuses mouse capture (embedded panes), clicking
  starts drag-to-look instead; normal Chrome keeps mouse capture.
- **2026-11-29, fixed sun.** No day cycle and no time keys; the sun stands at 14:30 (west fronts lit
  from the south-west). With a fixed sun, baking all light in Blender (sun included) becomes a possible
  later quality step: softer, consistent light, no live shadow map; to try on one church first.
- **2026-11-29, preview mode.** Unbaked builds in seconds (`tools/preview.py`, `?preview`), lit live,
  reloading on save, for iterating on shapes; the full bake comes once a shape is settled.
- **2026-11-29, shadows.** Every church in view casts a shadow (now one church per map).
- **2026-11-29, English and Croatian.** All player text in both; a sourced Croatian glossary
  (`research/glossary-hr.md`); the Croatian is reviewed by a second model and approved by the owner.
- **2026-11-29, furnished interiors.** Research file `research/topics/furnishings.md`; plan
  `docs/superpowers/plans/2026-11-29-interior-furnishings.md`. Romanesque: altar with painted frontal
  and relic chest, floor candlesticks, choir stalls, side altars, tub font, a beam with a veiled cross
  and lights, a Holy Cross altar. Gothic: stone choir screen with loft and open door, veiled rood,
  lay altars, two rows of stalls with canopies and misericords, sedilia and piscina, hanging lamp,
  side altars, pedestal font, a few loose benches. The rood, historically a crucifix, is shown veiled
  (figures stay out). Furniture is excluded from the exposure calibration (ruling R24).
- **2026-11-29, one map per period, with a menu.** Replaces the shared road. Each period gets one
  general church for now; later several regional churches per period, placed geographically.
- **2026-11-30, highlight.** What E acts on (a quiz element or a lectern) is outlined while aimed at;
  H toggles it, on by default.
- **2026-11-29 and 30, research.** A local, git-ignored library of open-access and public-domain texts
  (`library/`) backs the research with page citations; reviews read it first. Research files are
  `reviewed`; publishing waits for the owner's approval of each.
- **2026-11-30, all light baked (both churches).** With the sun fixed, Blender bakes sun and sky,
  direct and indirect (ruling R25): sunlight on piers and vaults, baked coloured glass patches that
  piers block, the church's shadow on a baked ground apron, no live shadow map (faster frames).
  Comparison screenshots were judged by the owner before adoption.
- **2026-11-30, periods are styles, not time slices.** Late Gothic is not a period of its own: its
  churches join the Gothic map (for example English Perpendicular, French Flamboyant, a German hall
  church, Italian Gothic, each dated, c. 1400 to 1500), beside the cathedral of c. 1250, so one map
  shows region and time and the late medieval furnishings (pews, pulpits, winged altarpieces,
  sacrament houses). Each church shows its date on its panel and in the period menu. Split into a
  period only if the map grows past five or six churches. Periods may overlap in time (Renaissance
  with northern late Gothic).
- **2026-11-30, stone wall benches.** Both churches have a fixed stone bench on a low step along
  the inner face of each aisle wall, one per bay between the responds (F156: Poitiers, Reims), with
  gaps at the hall arches (Gothic) and the side altars; no rows of pews (`furnish.wall_bench`).
- **2026-12-02, realistic materials and CC0 scans.** The exterior and surroundings looked bare. The
  owner chose a three-part plan (church materials, then surroundings for one period, then the other
  two) and approach B: geometry and patterns stay procedural, surfaces take CC0 photo-scanned
  material grain (Poly Haven), recorded in `assets/cc0/LOCK.json`. Third-party assets only under CC0,
  for now only material scans. Weathering is light, as at the church's own date. Download size is not
  gated until an optimisation pass, and deploys wait for it when a file passes Cloudflare's 25 MiB.
  Design: `docs/superpowers/specs/2026-12-02-realistic-materials-design.md`.
- **2026-12-05, wider asset licences.** Besides CC0: CC BY and CC BY-SA (3.0 or 4.0) for material
  scans and images, with a credit in the game (asset credits are built with the first such asset; the
  publish gate `cc0.py verify --publish` refuses one until then), and public domain, including faithful
  photos of two-dimensional public-domain artworks (EU DSM Directive Art. 14), so real icons, frescoes,
  altarpieces and paintings may be shown as reproductions among the furnishings, dated and cited. Photos
  of statues and reliefs need their own licence. Still no NC or ND (we convert and modify every asset,
  and NC is vague), nothing without a named licence, and no third-party 3D models. Real buildings still
  appear only as information.
- **2026-12-14, NC allowed.** CC BY-NC and CC BY-NC-SA (3.0 or 4.0) join the allowed asset licences
  (`tools/cc0.py` `LICENCES`), credited like CC BY: the game is a non-commercial hobby project, and it
  has to stay one while it holds an NC asset. Reason: laser scans of real churches are often NC only.
  ND stays refused (every asset is converted and modified). Music keeps its rule (no NC).
