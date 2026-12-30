# Commands and URL parameters

The everyday ones are in `AGENTS.md`; asset tools are in `docs/assets.md`. Moved out of `AGENTS.md` on 2026-12-22.

## Commands
- All checks CI runs: `node tools/check.mjs` (under a minute on the M1 Pro) | `--quick` (no Python geometry tests or church builds, a few seconds)
- Serve: `python3 -I tools/serve.py 8200`
- Node tests: `node --test 'tests/*.test.mjs'`
- Python unit tests (includes model freshness): `for f in tools/blender/test_*.py; do python3 -I "$f" || exit 1; done` (needs `numpy` and `Pillow`)
- Build a cleric (three to four minutes, CPU queue; `python3 -I tools/people.py fetch` once for the inputs): `tools/cpu-run "cathedrals:cleric <period>" blender -b --factory-startup --python-exit-code 1 --python tools/blender/build_cleric.py -- <period> models/clergy [--shots shots/cleric]`, then `python3 -I tools/people.py stamp <period>`; `python3 -I tools/people.py verify` must print `OK` (a publish and CI gate). Built: all eight live periods, `protestant`, `modern` and `neoclassical`. Builds may run in parallel (textures are painted per period under `.cache/cleric_tex/<period>/`).
- Build a townsperson (one to two minutes, same queue and inputs): see `tools/people_build/README.md`; then `python3 -I tools/people.py stamp gothic-<person>`
- Build the lecterns (seconds, CPU queue; geometry in `tools/blender/lecterns.py`, one design per period, after `research/topics/lecterns.md`): `tools/cpu-run "cathedrals:lecterns" blender -b --factory-startup --python-exit-code 1 --python tools/blender/build_lectern.py -- <period|all> models/lecterns`; writes `models/lecterns/<period>.glb` and `.json` (desk centre and tilt, collider footprint, `source` hash). `tools/blender/test_lecterns.py` (CI and a publish gate) fails when a lectern is stale: after changing `lecterns.py`, `build_lectern.py`, `textures.py` or `scanload.py`, rebuild them. Their materials are their own (`lecterns.MATERIALS`, not `textures.RECIPES`), so a lectern change never makes a church stale.
- Content check: `node tools/content_check.mjs` (must print `OK`); `--publish` also requires every cited research file and every translation's `META.status` to be `approved`.
- Build a church (Blender 5.3, deterministic, Metal GPU or `--cpu`, always `--full-light`; `--quick` for iteration only, never commit):
  `tools/gpu-run "cathedrals:<id> full-light" blender -b --factory-startup --python-exit-code 1 --python tools/blender/build_church.py -- <id> models/<id> --full-light`
  where `<id>` is a built period's id (`early_christian`, `byzantine`, `pre_romanesque`, `romanesque`, `gothic`, `renaissance`, `baroque`, `protestant`, `neoclassical`, `russian_orthodox`, `modern`).
- Preview watch loop: `python3 -I tools/preview.py [id ...]` (`--once` to build and exit); open `http://localhost:8200/?preview`.
- Indoor zones: `python3 -I tools/blender/indoors_scan.py <id> ...` lists reachable roofed spots that are in no interior box (the exposure lights them as out of doors); run it after changing a church's plan or its `interiors` (about two minutes a church, no Blender).
- Check a build: `python3 -I tools/blender/check_build.py models/<id> <id>` (`--allow-quick` for `--quick`).
- Playwright checks (cache once with `npx -y playwright@1.56.1 --version`, prefix with `NODE_PATH=$(dirname $(find ~/.npm/_npx -maxdepth 3 -path '*node_modules/playwright' | head -1))`):
  - Page check: `node tools/page_check.cjs "http://localhost:8200/?debug&period=gothic" shots/<name>.png`; add `--disk` in a worktree (its own files, no server)
  - Walk check: `node tools/page_check.cjs "http://localhost:8200/?debug&walktest&period=romanesque" --walk`
  - Look check (macOS, Metal GPU; frame time is only valid with the GPU to itself, so queue it): `tools/gpu-run "cathedrals:look check" node tools/look_check.cjs http://localhost:8200/ shots/look [view regex]` (see `docs/architecture.md`)
- Publish (Cloudflare Workers static assets, `wrangler.jsonc`, `cathedrals.gubitakvremena.com` and `cathedrals.andrejc.workers.dev`): `node tools/publish.mjs` builds `dist/` from `HEAD` after running all gates (and writes a brotli copy beside each glb, `tools/precompress.mjs`; copies of unchanged glbs come verified from `.cache/brotli/`, which CI keeps between deploys, so a warm publish takes seconds instead of three minutes); test with `python3 -I tools/serve.py 8201 dist`; add `--deploy` to upload (also runs in CI on push to `main`, or manually with `gh workflow run CI --ref main`; secrets `CLOUDFLARE_API_TOKEN` (expires 2027-12-03) and `CLOUDFLARE_ACCOUNT_ID` are set).

## URL parameters
All but `period`, `light`, `night`, `view`, `hour`, `preview`, `lang`, `sw` and `coords` need `?debug`.
- `?period=<id>`: a built period's id, e.g. `early_christian`, `pre_romanesque`, `gothic`, `baroque`, `protestant`, `neoclassical`, `russian_orthodox` (overrides stored choice).
- `?lang=en|hr|de|it|fr`: language (overrides stored choice; `L` or the settings menu (O, gear) changes it live).
- `?sw`: register the service worker on a local server (the published site always does); test a `dist/` build with `python3 -I tools/serve.py 8201 dist` and `http://localhost:8201/?sw` (the repository `sw.js` is unstamped and caches nothing). Unregister it afterwards in the browser.
- `?preview`: load `--preview` builds from `models-preview/` with live reload.
- `?view=x,y,z,tx,ty,tz`: fixed camera, no pointer lock or walking. Three.js axes (y up, z = -Blender y): a Blender point (x, y, z) is `x,z,-y` here.
- `?light=night`: the visit is by night, for a period with a baked night (`periods.json` `"night": true`; all eleven); `&night=<look>` picks a look of `TUNING.night.looks` (one for now, `moonlit`). The period menu's Day / Night buttons set it.
- `?coords`: show the view readout (period, light and a `view=` value of where the eye is and looks; also K or the settings menu, remembered). A screenshot with it on says where it was taken: open `?debug&freeze&period=<id>&light=<day|night>&view=<value>`.
- `?hour=H`: sun hour 8–18 for checks (in play fixed at `TUNING.sun.hour`, 14:30; full-light churches bake 14:30).
- `?debug`: exposes `window.game`. With `&panel=<era>`, `&timeline`, `&quiz=<id>`, `&walktest`, `&tonemap=aces`, `&exposure=N`, `&freeze` (animation stands still, for pixel comparisons), `&read[=menu|settings|credits]` (lean over the first lectern's book and open that part, for screenshots), `&webgl` (WebGPURenderer's WebGL2 backend), `&gputime` (timestamp queries, for the look check), `&bloom=off` (no glare) or `&bloom=threshold,knee,cap,strength,radius` (other numbers than `TUNING.bloom`), `&nograss`, `&notrees` (procedural trees in place of the card trees).
