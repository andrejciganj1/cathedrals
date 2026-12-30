# File layout

What each file and folder is for. Update it when you add or remove one.

```
index.html                     page shell, import map, HUD markup, styles
manifest.webmanifest, icons/   installable app (fullscreen; see architecture.md before changing `id` or `orientation`); icons from the Gothic west front
sw.js                          service worker: shell per build, models/audio per file (stamped by publish)
worker/index.js                Cloudflare Worker, run first for /models/* only: brotli copies of the glbs (wrangler.jsonc)
fonts/                         period lettering: <name>.woff2 subsets, LOCK.json (source, licence, sha256), licences/ (OFL texts)
src/main.js                    boot: renderer, scene, loop, URL parameters, overlays, quiz, colliders
src/tuning.js                  every number
src/text/en.js, hr.js, de.js, it.js, fr.js, index.js   player-facing text with fact citations (English + Croatian, German, Italian, French)
src/world/periods.json         periods per stream (id, era, stream, layout file; planned ones without layout)
src/world/periods/<id>.json    one map per period: ground, road points, church placements, start pose
src/world/credits.json         asset credits: per period (CC BY and BY-SA) and every work for the credits page (tools/cc0.py credits)
src/world/ground.js            ground plane, road ribbon, sky (SkyMesh), constant sky lightmap (applySkyLight)
src/world/daysky.js            the day's visible sky: SkyMesh softened, haze at the horizon, the page's own clouds; fog colour
src/world/ageing.js            wear outdoors as colour factors: worn earth, road, house walls and roofs, streaks on church stone
src/world/reflections.js       shine on marble, brass and gold: one capture of each loaded church's interior (sim/reflections.js)
src/world/nightsky.js          the night's sky: gradient, stars, the moon (moon.webp, tools/sky.py)
src/world/surroundings.js      period surroundings (squares, vegetation, horizon hills)
src/world/houses.js            every house and the precinct walls as merged geometry from sim/houses.js: recessed windows and doors, trim, roofs; finish textures in metres
src/world/grass.js             grass tufts in tiles around the eye, lit like the ground under them, turf tint of the ground
src/world/trees.js             card trees (models/trees/) by distance level, crown-rounded leaf shading, wind; procedural trees until loaded
src/world/churches.js          manifest + glb loading, lightmaps, placeholders, occlusion BVHs
src/world/bakedsun.js          materials of full-light churches (node material): no live sun, log lightmap decode, apron
src/world/preview.js           live light for --preview builds (no lightmaps)
src/world/lectern.js           the period's lectern (models/lecterns/) inside its church (TUNING.lectern.spots, sim/lectern.js; with collider), lit by a baked-interior capture, the book on its desk
src/world/book.js              the open book on a lectern in its period's manner: curved pages with the era's text, headpiece, initial (canvas textures)
src/world/lampglow.js          electric lamps at night (Modern): real brightness while the clergy's and lectern's light is captured
src/world/clergy.js            one cleric per church in period vestments: a built model (TUNING.clergy.models, models/clergy/) or the procedural figure (VESTMENTS registry), lit by a baked-interior capture; also draws the townspeople (createPerson)
src/client/input.js            keyboard (by code), pointer lock, drag-look fallback, touch mode
src/client/offline.js          service worker registration
src/client/device.js           touch screens: fullscreen and landscape on first tap, wake lock
src/fx/sunlight.js             sun light, shadow fitting, sky sun, altar candles
src/fx/wind.js                 shared wind clock and sway (grass, trees)
src/fx/bloom.js                glare (bloom) around what is far brighter than the eye's exposure: windows and sun patches indoors
src/fx/glasslight.js           stained panes, coloured floor patches, light shafts, dust
src/fx/highlight.js            outline of the aimed E target (quiz box or lectern bounds), off by default, H toggles it
src/fx/pointcull.js            point lights (candles) shaded only within their reach: a PointLight node class registered before the first frame
src/fx/sound.js                procedural Web Audio ambience, footsteps and cathedral reverb, M toggles it
src/ui/hud.js                  crosshair, prompts, score, key hints, settings (gear) button, touch menu button, the playing music track (bottom right)
src/ui/overlay.js              shared HTML overlay (panel, period menu, start screen, quiz)
src/ui/panel.js, periods.js, quiz.js, settings.js, credits.js   overlay contents (credits.js: the credits page)
src/ui/book.js                 the menus as the lectern's open book: page spread, ribbons as tabs, page turning, initial and headpiece
src/ui/illuminate.js           canvas drawing of a period's book: page ground, decorated initials, headpieces (research/topics/book-illumination.md)
src/ui/lettering.js            period lettering in the page (@font-face, CSS custom properties on <html>)
src/sim/                       pure logic (no three.js, no DOM):
  place.js collide.js player.js keys.js sun.js exposure.js glass.js pick.js labels.js quiz.js stream.js agx.js
  light.js (day or night per visit: pick, night light state, manifest as that light sees it)
  timeline.js period.js aim.js ambient.js shadow.js preview.js lang.js touch.js fulllight.js audio.js surroundings.js houses.js settings.js clergy.js people.js lectern.js credits.js candles.js grass.js noise.js reflections.js coords.js
  lettering.js (period -> typefaces registry)
  book.js (period -> book style, reading pose and lean)
tests/*.test.mjs               Node tests for src/sim and tools/content.mjs
tools/check.mjs                every check CI runs, in parallel (--quick: without the Python geometry tests)
tools/serve.py                 local static server (Cache-Control: no-cache)
.claude/settings.json, hooks/guard.py   Claude Code hook enforcing the rules above (tests/guard.test.mjs)
.claude/skills/bake/SKILL.md   build stages, their log lines and what to check when a build is slow or fails
tools/gpu-run, cpu-run         shared pueue queues (gpu: bakes and look checks; cpu: other Blender jobs): queue a job, wait, print its output live, return its exit code
tools/preview.py               preview builds and watch-and-rebuild loop
tools/page_check.cjs           page errors, optional screenshot, --walk
tools/look_check.cjs           named views -> PNGs, pixel stats, frame time, asset bytes
tools/content.mjs, content_check.mjs   text vs research check
tools/cc0.py                   third-party assets: licence rules, fetch (Poly Haven, NASA SVS), derive, verify
tools/sky.py                   the night sky's moon image (src/world/moon.webp): moon, verify
assets/sculpture/              scans of public-domain sculpture: LOCK.json, <name>.mesh (statuary.py's format), stone.webp
assets/people/                 LOCK.json of the built clerics' inputs and models (the inputs themselves live in .cache/mpfb/)
assets/icons/                  public-domain icons (LOCK.json, derivatives, atlas.webp embedded in the Rus' glb)
assets/altarpieces/            <church>.webp (+ <church>.json): one atlas of each church's altarpieces (Baroque, Renaissance, Gothic) or icons (Byzantine), embedded in its glb
audio/                         period music (m4a) and LOCK.json (source, licence, conversion, sha256)
models/<id>/                   build output (committed): <id>.glb, manifest.json, lightmaps/, glass/
models/clergy/<period>.glb     built clerics (committed; build_cleric.py)
models/people/<church>-<person>.glb  built townspeople (committed; tools/people_build/build_people.py)
models/lecterns/<period>.glb   built lecterns and their .json (committed; build_lectern.py)
models-preview/                preview builds (git-ignored)
.cache/                        git-ignored: downloads (models, sculpture, fonts, mpfb) and glass/ (stained-glass images every build reuses; `--no-glass-cache` redraws)
tools/murals.py                wall paintings drawn by script (assets/murals/<church>.webp and .json): draw, verify
tools/murals_byzantine.py, murals_carolingian.py, murals_early_christian.py, murals_protestant.py, murals_photos.py   painters murals.py calls for the wall atlases
tools/altarpieces.py           altarpiece atlases per church (paintings from the CC0 lock, layouts in tools/blender/altarpiece_layout.py): atlas, verify
tools/icons.py                 iconostasis icons (assets/icons/LOCK.json, cc0.py's licence rules): derive, atlas, verify
tools/fonts.py, fonts_check.mjs   lettering fonts: build (subset, rename) / check (licences, hashes, WOFF2 glyph coverage)
tools/music.py                 period music: decode, trim, loudness, mono AAC
tools/music_cut.py             period music: end a shipped file earlier with a fade (applause)
tools/publish.mjs              publish gates, dist/ from HEAD (offline.json, stamped sw.js), optional Cloudflare deploy
tools/pwa.mjs                  service worker shell list, data hashes and stamping (pure)
tools/precompress.mjs          brotli copies <file>.glb.br in dist/ for worker/index.js
tools/blender/                 geom.py kit.py church.py churches/{early_christian,byzantine,pre_romanesque,romanesque,gothic,renaissance,baroque,protestant,neoclassical,russian_orthodox,modern}.py
                               furnish.py glass_pattern.py slab_glass.py gothic_relief.py romanesque_relief.py romanesque_paint.py fulllight.py iconostasis.py statuary.py derive_sculpture.py belltower.py
                               textures.py scanload.py weather.py smoothing.py inputs.py
                               build_cleric.py (clerics: MakeHuman body, cloth-draped vestments)
                               lecterns.py build_lectern.py (the lectern of each period)
                               build_church.py check_build.py reach.py compare_lightmaps.py test_*.py
tools/people_build/            townspeople: build_people.py and a README (use, licences, what went wrong)
assets/cc0/                    committed third-party asset derivatives and LOCK.json (build inputs, not shipped)
research/                      README.md, periods/*.md, churches/*.md, topics/*.md
docs/                          architecture.md, superpowers/{backlog.md, specs/, plans/}
```
