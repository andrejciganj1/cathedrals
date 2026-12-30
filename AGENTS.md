# Cathedrals

A walkable 3D history of European church architecture in the browser: eleven periods, one idealised church each, by day or by night, with sourced text in five languages. `three@0.187.0` (`WebGPURenderer`, node materials; WebGL2 fallback built in) from an import map, plain ES modules, no bundler. Live at https://cathedrals.gubitakvremena.com and https://cathedrals.andrejc.workers.dev.

This file is loaded into every session (`CLAUDE.md` imports it): keep it short, and put detail in the file it belongs to.

| Before you | read |
|---|---|
| pick what to do next | `docs/roadmap.md` (ranked), then its entry in `docs/superpowers/backlog.md` |
| change rendering, light, exposure, walking, the book, offline | the matching section of `docs/architecture.md` (`grep '^## '`) |
| change church geometry or materials, or bake | `docs/lessons.md`, and the `bake` skill |
| add an image, scan, 3D model, font or music | `docs/assets.md` (licence rules, tools) |
| change a fact or player-facing text | `research/README.md`, `research/glossary-<code>.md` |
| look for a file | `docs/files.md` |
| need a command or `?debug` parameter not below | `docs/commands.md` |

## How work goes
- Claude maintains this repository and picks the next step (owner, 2026-12-22); the owner judges looks and decides direction. Small reversible calls are yours (say what you chose); ask before large or irreversible steps.
- Private hobby project of one owner (not for any employer or organisation). General public audience.
- Chat language: Croatian or English (either is fine); code, comments, commits and docs stay in English.
- Remote: personal GitHub account, public repo https://github.com/andrejciganj1/cathedrals (`origin`). Commits use the GitHub noreply address in this repo's git config; never a work address.
- Git: one piece at a time on a feature branch in its own worktree (`git worktree add -b claude/<topic> .claude/worktrees/<topic> origin/main`); never switch or commit in the main checkout, other sessions share it. Start from `origin/main` after `git fetch`: the local `main` is often behind. Merge into `main` and push when `node tools/check.mjs` is green; a push to `main` deploys. Then remove the worktree and branch. Never commit `library/`, `.cache/`, `shots/`, `dist/` or `models-preview/`.
- Deploy (`node tools/publish.mjs --deploy` or GitHub Actions on `main`): deploys to Cloudflare Workers static assets (`cathedrals`), with a small Worker (`worker/index.js`) in front of `/models/*` that sends brotli copies of the glbs. Never touch other Workers on the Cloudflare account.
- Show visual changes before calling them done: screenshots (look check, `?view=`, preview) the owner can see. A visual change waits on its branch for the owner's word; fixes, tests, docs and tools do not.
- GPU jobs (owner, 2026-12-06): every Blender build (`--quick` and `--full-light`) and every timed look check runs through the shared pueue queue: `tools/gpu-run "cathedrals:<what>" <command...>` (group `gpu`, one job at a time, shared with the arhitekt project and other sessions). It waits, prints the job's output and exits with its exit code; run it in the background for long bakes. Never start Blender outside the queue, and don't kill or reorder jobs you did not queue (`pueue status --group gpu` shows them; the owner may pause the group). Preview builds (`tools/preview.py`) do not bake and stay outside the queue. Blender jobs that neither render nor bake (cleric bodies and cloth, `tools/blender/build_cleric.py`; the lecterns, `build_lectern.py`) go through `tools/cpu-run` instead (same usage, pueue group `cpu`, two at a time), so they do not wait behind a bake; never a church build or a look check. Both print the job's output as it comes.
- Hooks (owner, 2026-12-06): `.claude/settings.json` runs `.claude/hooks/guard.py` before every Bash, Edit and Write call. It blocks Blender outside `tools/gpu-run`, force-adding the ignored folders, commits with another address than the noreply one, touching any Cloudflare Worker but `cathedrals`, resetting the GPU queue or changing its groups, and hand edits to build output (`models/`, `models-preview/`, `dist/`); `tests/guard.test.mjs` checks it. A block is a rule, not a bug to work around: if it is wrong, fix the hook and its test.
- Facts & translations: feel free to improve or fix facts and translations directly when you find better information (keep `en.js` and every translation (`hr.js`, `de.js`, `it.js`, `fr.js`) mirrored and update `status: approved` as needed so publish stays green).
- Finished work leaves the roadmap and the backlog; what stays true goes to `docs/architecture.md`, what it taught to `docs/lessons.md`.

## Commands
- All checks CI runs: `node tools/check.mjs` (`--quick` while editing `src/` or text)
- Serve: `python3 -I tools/serve.py 8200` (the folder it runs in; the app's preview pane always serves the main checkout, not your worktree)
- One view: `node tools/page_check.cjs "http://localhost:8200/?debug&period=gothic&view=x,y,z,tx,ty,tz" shots/<name>.png --disk` (`--disk`: this folder's files, no server; `--walk` with `&walktest`; `NODE_PATH` as in `docs/commands.md`)
- Named views: `tools/gpu-run "cathedrals:look check" node tools/look_check.cjs http://localhost:8200/ shots/look '<view regex>'`
- Build a church: `tools/gpu-run "cathedrals:<id> full-light" blender -b --factory-startup --python-exit-code 1 --python tools/blender/build_church.py -- <id> models/<id> --full-light` (`--quick` to iterate, never committed)
- Period ids: `early_christian`, `byzantine`, `pre_romanesque`, `romanesque`, `gothic`, `renaissance`, `baroque`, `protestant`, `neoclassical`, `russian_orthodox`, `modern` (all eleven have a committed full-light model, day and night)

## Constraints
- Browser from a link (desktop mouse/keyboard or touch screen), static web host, plain ES modules, no bundler, no npm deps in the page.
- Models only from deterministic headless Blender Python scripts; no hand-placed geometry. Third-party assets only under the licences above: material scans (`textures.apply_scan` adds grain inside procedural patterns, never replaces the pattern) and flat images such as reproductions of public-domain artworks, and 3D models (owner, 2026-12-06: the "no third-party 3D models" rule is removed), each recorded in a lock file and brought in by a deterministic script.
- Churches are idealised and era-representative; real buildings appear only as information. Ornament and stained glass are currently geometric/abstract (richer ornament and glass are planned for a later phase); real public-domain artworks (icons, frescoes, altarpieces, paintings) may be shown as reproductions among the furnishings (owner, 2026-12-05), and scans of real public-domain sculpture on the building (Gothic west portal: jamb figures and tympanum, 2026-12-06), each dated and cited like any fact.
- One period at a time on its own flat map; sun fixed at 14:30; every church built with `--full-light` (all light baked; see `docs/architecture.md`); every church also carries a baked night chosen per visit (2026-12-12; one look, `moonlit`, chosen by the owner; no live or moving sun).
- All player-facing text lives in `src/text/en.js` and its translations (`src/text/hr.js`, `de.js`, `it.js`, `fr.js`, listed in `src/text/index.js`; terms in `research/glossary-<code>.md`). Every fact cites a `research/` fact id (`research/README.md`). Translations mirror English exactly (same keys, sources, answers, ids); change facts in English and all translations together. No em dashes in player-visible text.
- Research reviews read `library/` first (git-ignored, indexed in `library/INDEX.md` and `library/FOUND.md`); a different model reviews a file before `status: reviewed`.
- Churches face east (altar east, door west); placement is translation only.
- Every gameplay number lives in `src/tuning.js`.
- `src/sim/` imports nothing from three.js or the DOM.
- Keys are read from `KeyboardEvent.code`, never `key`.
- Budgets: median frame <= 20 ms at 1920x1080 in the Gothic nave. Download size is not gated for now (optimise later; Cloudflare enforces 25 MiB per file).
