# Realistic church materials (part 1 of 3): design

Status: approved by the owner (2026-12-02).

## Why

The exterior and the surroundings look bare and lack detail (owner, 2026-12-02). The main spec's first
anti-goal is a game that "feels like a textbook or slideshow with 3D attached, rather than a place you
want to wander". The owner wants churches and surroundings that look realistic, as atmosphere only
(no new player text).

The work is split into three parts, in this order (owner, 2026-12-02):

1. **Realistic church materials** (this document): photo-scanned CC0 surfaces and light weathering on the
   three existing churches, inside and out.
2. **Surroundings for one period**: the framework (environment build, textured ground, vegetation,
   buildings, light matched to the church's bake) and the Romanesque abbey's monastery setting.
3. **Surroundings for the other two periods**: a late Roman town (Early Christian) and a dense medieval
   town (Gothic).

Part 1 stands on its own (the churches look better without any surroundings) and lays the asset
pipeline that parts 2 and 3 reuse.

## Goals

- Church surfaces read as real materials at walking distance and close up: stone, brick, plaster,
  roof tile, lead, timber, marble, floors.
- Light weathering **as at the church's own date** (owner's choice of three options, 2026-12-02): a few
  years to a few decades of use, not centuries. The churches stand about 500 (Early Christian), 1100
  (Romanesque) and 1250 (Gothic).
- A pipeline for third-party CC0 assets: fetched once, pinned, recorded, built into the glb by the
  existing deterministic Blender build. Parts 2 and 3 use the same pipeline.

## Non-goals

- Surroundings (parts 2 and 3).
- Geometry changes to the churches (mouldings, chamfers, damage). Materials and weathering only.
- Heavy or modern weathering: black crusts, lichen and moss covering stone, eroded arrises, broken
  stone. Those are centuries of age, which the churches have not lived yet.
- New player text, research facts or quiz content.
- Download size (see Constraints).

## Anti-goals (failure even if it technically works)

- Visible tiling: the same stain or stone grain repeating every 2 m across a wall.
- Uniform "CG dirt": the same grime everywhere, or grime that does not follow where water, feet, hands
  and smoke actually go.
- A church that looks old, ruined or neglected.
- Glossy or plastic stone; wet-looking surfaces.
- An architectural pattern changed by a photo: ashlar courses, brick bonds, floor layouts, mosaics and
  glass are designed per era and must not be replaced by whatever pattern a scan happens to show.

## Constraints

- **Rule change (owner, 2026-12-02): third-party assets are allowed only under CC0**, and in part 1
  only material scans (textures). No photos of buildings, no third-party models in part 1 (part 2 may
  add CC0 plant models; it decides that). Poly Haven is CC0 by its licence page; ambientCG must be
  checked on its own site before use. Every asset is recorded (source URL, licence, author if given,
  download date, sha256) in a lock file next to the files.
- Update the main spec (`docs/superpowers/specs/2026-11-27-cathedrals-design.md`, its Constraints
  line and a Revisions entry) and `CLAUDE.md` (Constraints: "no third-party models, textures or
  photos") to the new rule.
- Downloads: the owner approved the first list, then authorised CC0 downloads for this work without
  asking each time ("download whatever you want, I trust you", 2026-12-02). Every download is still
  recorded in the lock file and reported afterwards.
- The build stays deterministic and offline: the build reads only pinned local files (checked against
  their sha256) and seeded procedural code. glb, manifest and glass stay byte-stable across rebuilds
  (lightmap bytes may differ by GPU bake noise, as today).
- `tools/blender/test_models_fresh.py` must notice a change in an asset or in the material and
  weathering code, as it does for church definitions today.
- Every church is still built with `--full-light`. *(Builder's call, 2026-12-02: the weathering is
  multiplied into each lightmap after the bake rather than placed in the albedo the bake sees. Sun
  patches and all light on a weathered surface still show it, since the page draws albedo x
  lightmap; only the light bounced off weathered surfaces misses a few per cent of darkening, which
  is far below what a viewer can see. It saves a second set of per-object textures in the bake.)*
- **Download size is not a gate for now (owner, 2026-12-02: "no matter how many megabytes it comes
  to, we can optimise later").** `check_build.py`'s 8 MB budget becomes a reported figure, not a
  failure, until an optimisation pass restores a limit; the look check keeps printing the bytes per
  church. The main spec's download anti-goal stands and comes back with that pass.
- **Deploys may pause until that pass (owner, 2026-12-02).** Textures stay embedded in each glb.
  Cloudflare Workers static assets take at most 25 MiB per file, so `publish.mjs` refuses, with a
  clear message naming the file and its size, any shipped file over 25 MiB instead of failing in
  `wrangler deploy`.
- Frame time stays gated: at most 20 ms median at 1920x1080 in the Gothic nave (look check).
- The rest of `CLAUDE.md` holds: plain ES modules, no npm dependencies in the page, three@0.160.0,
  `src/sim/` free of three.js and the DOM, every number in `src/tuning.js`, no figures.

## Approaches

Picked by the owner from three (2026-12-02):

- **A. All procedural** (keep the old rule): better generators and weathering in `textures.py`. Clean
  and fully ours, but a lower ceiling on realism and the most hand work.
- **B. Mixed. Picked.** Geometry and architectural patterns stay procedural; surfaces take CC0
  photo-scanned materials. The biggest gain in realism for the effort; a scan can later be swapped for
  a procedural texture without touching geometry.
- **C. Twinmotion's library.** Ruled out for the game: its licence limits that content to
  visualisation inside Epic's tools and exported images and videos. Usable only for promotional
  renders outside the game.

## Decided

- **Patterns stay ours, grain comes from scans.** Where the architecture fixes the pattern (ashlar
  courses and joints, brick bond, floor slabs and opus sectile, mosaics, roof tile courses, glass), the
  procedural layout stays and the scan supplies surface grain, colour variation and micro relief
  inside it. Where a material has no designed pattern (plaster, lime wash, lead, timber, marble), the
  scan may be used directly.
- **Weathering, as at the church's date.** At least these, each placed where its cause acts, never as
  a uniform overlay:
  - outside: soil splashed up by rain at the foot of the walls (about the lowest half metre, strongest
    near the ground and on the weather side); pale water stains running down below sills, string
    courses and cornices; a darker band where roofs drip; patina on lead and slight weathering of roof
    tiles; small colour differences between stone blocks (different beds of the quarry);
  - inside: candle and lamp soot above candles, lamps and the altar; wear and polish on the floor at
    the doors, along the main axis and before the altar steps; a little grime at hand height on door
    jambs and the lowest parts of piers and columns.
  The positions come from the church definitions the build already has (candles, lamps, doors,
  colliders, roofs, sills).
- **Assets live in the repository, in plain git** (no LFS; the repository has no remote), as
  derivatives cut to the build's resolution, under one folder with the lock file (path left to the
  builder). The lock file records the original download's URL and sha256 as well as each derivative's
  sha256 and the command that made it; the build checks the derivatives. They are build inputs, not
  shipped files: `publish.mjs` keeps shipping only `index.html`, `src/` and `models/`. *(Builder's
  call, 2026-12-02.)*
- **Relief is baked, not live.** A full-light church takes no live sun (`world/bakedsun.js`), and its
  lightmaps are about 3 cm per texel, so scan relief below that scale cannot answer to light in the
  page. The scans' cavity and occlusion go into the colour texture, and the bake renders with the
  normal maps so relief at lightmap scale is in the baked light. Directional lightmaps or another live
  relief term are a later step if the screenshots show stone that reads flat. *(Builder's call,
  2026-12-02.)*
- **Freshness covers everything that makes a church:** the Early Christian church too (today
  `test_models_fresh.py` checks only the Romanesque and the Gothic), and the texture, scan and
  weathering code and the asset lock, not only the church definition.
- **The owner judges the look.** Before and after screenshots of the look-check views go to the owner;
  the work is done when the owner accepts them and every existing check passes.

## Left to the builder

- Which scans for which material, and their resolution and texel density (today one tile covers 2 m x
  2 m at 512 or 1024 px).
- How scans and procedural layouts are combined (masks, per-block colour jitter, blending).
- How tiling is broken (per-object or per-face offsets and rotations, the weathering itself).
- How weathering is stored: in the lightmap texels (no extra textures; the bake sees the weathered
  albedo and the stored value multiplies it in), as separate maps in the lightmap uvs, or another way,
  chosen against the anti-goals and frame time. A preview build (`--preview`, no bake) may show
  weathering more simply or not at all.
- Roughness maps or per-material scalars (the full-light churches take no live sun specular except on
  the apron).
- The asset folder, the lock-file format and the fetch tool, and how freshness covers the assets.
- Which tests prove the pipeline (lock file and sha256 checks, recipe coverage, determinism).
