---
name: bake
description: Run and watch a Cathedrals church build (Blender, --quick or --full-light) through the GPU queue, and read its log to see which stage it is in before guessing why it is slow or failed. Use before queuing a build, when a build seems stuck, and when checking a finished one.
---

# Church builds: queue, log, check

Rules and commands are in `AGENTS.md` ("GPU jobs", "Commands", "Lessons from builds"). This adds what
they do not say: how to tell where a running build is.

## Queue a build
- Always in the background, output to a file: `tools/gpu-run "cathedrals:<id> quick (<why>)" blender ... > <log> 2>&1`.
- Iterating on looks: build `--quick --full-light` into a scratch folder, never into `models/`. To see it in
  the page, serve a folder of links to the repo in which `models/<id>` points at the scratch build
  (`python3 -I tools/serve.py <port> <folder>`), and screenshot with `tools/page_check.cjs`.
- Stop a server you started by its pid (`kill $pid`), never `pkill -f <pattern>`: the pattern also matches
  the shell of any other command of yours that mentions it.
- One build at a time per output folder and per log file.
- A `--quick` Gothic build can end with `ERROR manifest: interiorAmbient must be a positive number` (the dark interior at quick samples measures 0). Everything is written before that check: for screenshots, copy `interiorAmbient` from the committed `models/gothic/manifest.json` into the scratch manifest. Judge brightness on the full bake, as the quick one is much darker.

## Where is it? Read the log first
`pueue status --group gpu` gives the task id and start time; `pueue log <id> --full | grep "^\[build\]"`
(or the log file) gives the stage. The stages, in order, each end with the line shown:

| Stage | Line that ends it | Usual time |
|---|---|---|
| Geometry | `object <name>: ... tris` per material, then `zero-area triangles removed` | seconds |
| Window glass textures | `window textures: N in S s` | Gothic (85 stained windows): minutes; the chapel windows with painted panels take a minute or more each. Every build keeps them in `.cache/glass` (git-ignored, per worktree) and reuses them: about 22 minutes for the first Gothic build in a new worktree, a fraction of a second afterwards. `--no-glass-cache` draws them all again. The first preview build in a new worktree can pass `tools/preview.py`'s 600 s limit: run it again, the cache keeps what was drawn |
| Bake panes, sky probe, apron | `bake-only stained panes`, `bake sky probe`, `full light`, `apron` | seconds |
| Never-visible faces | `hidden-face test S s` (and one line per object) | about 10 s (Baroque) |
| Lightmap unwrap | `lightmap <name>: <px>, visible ... hidden ...` per object | seconds each |
| Bakes | `bake indirect <name>`, `bake sky direct <name>`, sun passes, per object | most of a full-light build |
| Encode, export, check | `lightmap <name>: intensity ...`, then `[build] OK` | under a minute |

A build is in the stage after the last line printed. If the last line is `zero-area triangles removed`
it is making glass textures, not testing faces. Say which stage it is in, with the line, before
changing code; a guess cost an hour on 2026-12-06.

- CPU contention: `tools/cpu-run` jobs (cleric cloth) run beside a build and slow its Python stages.
  `ps -Ao pcpu,etime,command | grep -i "[b]lender"` shows who is busy.
- Kill only a job you queued (`pueue kill <id>`); a wrapper script that died does not stop its job.

## After it ends
- Exit code and the last `[build]` line; `[build] OK` means the build's own checks passed.
- A Python traceback names the stage by its function (`window_textures`, `hidden_faces`, `unwrap_lightmap`,
  `bake_lightmaps`, `clean_geometry`).
- `python3 -I tools/blender/check_build.py <dir> <id>` (`--allow-quick` for a quick build).
- Open every screenshot before reporting. Black or missing faces: raycast first (`AGENTS.md`, last lesson).
