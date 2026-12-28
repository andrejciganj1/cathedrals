# Licences of the content

This repository holds three kinds of material, each under its own terms.

## 1. Code: MIT

The programs: `src/` (except `src/text/`), `tools/`, `tests/`, `worker/`, `sw.js`, `index.html`,
`.claude/`, `.github/` and the configuration files. See `LICENSE`.

## 2. The project's own content: CC BY-SA 4.0

Copyright (c) 2026 Andrej Ciganj. Licensed under the Creative Commons Attribution-ShareAlike 4.0
International licence (SPDX: `CC-BY-SA-4.0`): https://creativecommons.org/licenses/by-sa/4.0/legalcode

You may copy, share and adapt it, also commercially, if you give credit, link to the licence, say what
you changed, and share what you make from it under the same licence.

It covers:
- the player-facing text and its translations (`src/text/`);
- the research files (`research/`) and the documentation (`docs/`, `README.md`, `AGENTS.md`);
- the church models and their baked light (`models/`), the drawn wall paintings (`assets/murals/`) and
  the app icons (`icons/`), as far as they are the project's own work.

## 3. Works by others: their own licences

Third-party works are not relicensed. Each keeps the licence recorded in its lock file, with its
source and authors:

| Material | Lock file |
|---|---|
| Material scans, photographs of artworks, stained-glass panels | `assets/cc0/LOCK.json` |
| Icons | `assets/icons/LOCK.json` |
| Scanned sculpture | `assets/sculpture/LOCK.json` |
| Inputs of the clergy figures | `assets/people/LOCK.json` |
| Music recordings | `audio/LOCK.json` |
| Fonts (SIL OFL 1.1, texts in `fonts/licences/`) | `fonts/LOCK.json` |

The same works appear in derived form elsewhere: baked into the textures and atlases of `models/`, in
`assets/altarpieces/`, and in `src/world/credits.json`, which the game shows on its Credits page. There
too they stay under their own licences. A model that contains a CC BY-SA work is a derivative of it and
is shared under CC BY-SA, as section 2 already provides.

Works under a non-commercial licence (CC BY-NC, CC BY-NC-SA), if the lock files list any, may not be
used commercially, whatever sections 1 and 2 allow for the rest. Check the lock files before reusing
anything from this repository in a commercial product. One church model holds works
under both licences: the Baroque church (`models/baroque`) has four scanned figures on its front under
CC BY-NC-SA (`assets/sculpture/LOCK.json`) and vault paintings from photographs under CC BY-SA
(`assets/cc0/LOCK.json`). It is a collection of these works: each keeps its own licence, the model as a
whole may not be used commercially, and nothing here puts either work under the other's licence.

Reproductions of public-domain artworks are recorded as public domain with the reason (`pd_basis`);
the law on such reproductions differs between countries.
