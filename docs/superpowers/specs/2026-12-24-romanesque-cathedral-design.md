# Romanesque cathedral pilot: design (2026-12-24)

Status: draft for the owner. No trial build before the owner's yes; no full bake before the decision to replace the present church.
Facts: `research/topics/romanesque-cathedral.md` (RC), `research/churches/speyer-cathedral.md` (SP), `research/periods/03-romanesque.md` (R). "Ours" marks a choice no source supports.
Owner, 2026-12-24: Speyer as the main model, a walkable crypt, close to a real cathedral's size, the precinct wall may move; save download size by optimising, not by a smaller church.

## In short
An idealised bishop's church of about 1100 at Speyer's real size: **134 m long** (now 58), nave 14 m wide and 33 m high (now 10 and 18). A broad stair climbs from the nave to a raised east part with the canons' stalls, the high altar and the bishop's throne; stairs in the aisles go down into a columned crypt under all of it.

Nothing measured rules out the full length. With the savings below, the church's files on a first visit are estimated at 10 to 15 MiB (now 7.8; the Gothic church about 16). The tightest limit is graphics memory for baked light, not download: at today's sharpness everywhere it would pass 1.5 GB, so walls far from the eye get coarser light, which brings it to about 1 GB.

## Plan (metres, Blender axes: x east, y north, origin at the west door threshold)
| Part | Position | Basis |
|---|---|---|
| West steps | x -3.5 to 0 | Speyer's length counts its entrance steps (RC F34) |
| West block | vestibule x 0 to 16, a tower on each side | two pairs of towers: SP F8. Speyer's own west block is of 1854 to 1858 (SP F22), so ours is plain |
| Nave | x 16 to 94, clear width 14, six double bays of 13 m, stronger and weaker piers by turns | width RC F35, six vaults RC F65; alternation R F11 |
| Aisles | clear width 7.5, outer face at y 18 | vaulted, SP F4 (with its caveat) |
| Crossing | x 94 to 108, octagonal tower | SP F8 (octagonal domes) |
| Transept | arms to y 23 inside, 25.5 outside, a side altar in each | a transept at Speyer: RC F23; its size is ours |
| Choir and apse | choir x 108 to 121, apse radius 7, outer face at x 130.5 | R F5; lengths ours |
| East towers | in the corners between transept and choir | SP F8; square shape ours |

Total: 3.5 + 130.5 = 134 m. The walk from door to altar takes about 85 s, or 12 s running.

## Levels: how the crypt becomes walkable
The game's lowest floor is the ground (`floorUnder` in `src/sim/collide.js`), so a crypt dug below it would need new walking code. Instead the church stands higher and the crypt floor lies at ground level:

| Floor | Height | Reached by |
|---|---|---|
| Crypt | 0 | 9 steps down at the east end of each aisle, 3 m wide, x 91.3 to 94 |
| Nave, aisles | 1.98 | 9 steps at the west door |
| Crossing, transept, choir, apse | 5.72 | one stair of 17 steps, 8 m wide, x 88.9 to 94 |

- Every step is 0.22 m (the player climbs at most 0.25).
- The crypt lies under the choir, the crossing and the transept, as at Speyer (RC F23), so the whole east part is raised as one floor. The transept is therefore reached from the choir, not from the aisles.
- Crypt: groin vaults on round columns with cushion capitals (SP F23), 5 m clear at the crown (Speyer about 7, RC F24), transverse arches of alternating yellow and red stone (RC F27), a main altar and three side altars in each arm (RC F25), small windows in the apse and transept walls.
- Beside each crypt stair, 4.5 m of the aisle ends at the wall under the transept (3.74 m high); an aisle altar stands against it. The transept and choir edges get parapets.
- The stair layout is ours: how stairs ran about 1100 is not settled (RC, Open questions).
- Walking down, up and under the choir was simulated with the game's own code on a smaller version of this plan (one stair down, one up): it works. Everything above the crypt needs a collider with a `bottom`, and crypt columns one with a `top`, or they block the player on the other floor.

## Elevation, light, furnishing
- Arcade, plain wall, clerestory; groin vaults over the nave (SP F5, whose file leaves the date of today's vaults open). The present church has a barrel vault, so this is a visible change.
- Towers about 66 m in the west and 71 m in the east (RC F63). A dwarf gallery outside under the roof (RC F64), not walkable.
- The east towers stand against the choir's side walls, so the choir is lit from the apse and the crossing tower.
- Clear glass, painted plaster and existing materials only, so no other church needs a new bake.

| Item | Where | Basis |
|---|---|---|
| Bishop's throne, stone, facing west | centre of the apse, behind the high altar | Vic and Norwich (RC F2 to F5). Not attested at Speyer, not a general rule (RC F55) |
| Canons' stalls, two rows a side | crossing | RC F12, F13, F19 |
| High altar, frontal, relic chest, candlesticks | choir | as now |
| Altar for lay people, with the cross above | nave, x about 82, west of the stair | as now; RC F14 |
| Font, benches, painted walls, apse painting | refitted | as now |

The Romanesque priest stands in for a bishop or canon until the design is accepted.

## Surroundings
- The cloister and its ranges stay where they are, beside the nave (from 22 m south; the aisle wall ends at 18), and become the canons' (RC F49, F52).
- The precinct grows both ways: its east wall moves from x 71 to about 150, the gatehouse and west wall from about -57 to -100, and the north and south walls follow.
- `KEEP_OUT.romanesque`, the box kept free of trees, grows from x -16 to 56 and 18 m each side to x -16 to 135 and 28 m.
- North side: guest house and barn give way to a bishop's residence (RC F49, F51; no source dates it to 1100 or shows how it looked, so a plain stone hall).
- The start point moves from x -45 to about -90 and the road grows with it: a 66 m tower fits a level view only from about 92 m away.

## Download: what the files are made of now
Measured on the committed Romanesque, 2026-12-24. The host sends the model brotli-packed; images do not shrink by it.

The cleric (4.7 MiB before packing), the music and the page itself come on top, and do not change with the church.

| Part | First visit by day | Grows with a larger church? |
|---|---|---|
| Images (paintings, stone, plaster) | 3.3 MiB | no |
| Baked light, day (night has its own set, 2.8) | 2.9 MiB | yes, with the surface |
| Shapes (0.10 of it names and tables) | 1.4 MiB | partly: more parts, not larger ones |
| Window glass | 0.15 MiB | a little |
| **Total** | **7.8 MiB** | |

Already in use: packed geometry (meshopt), brotli, WebP images, and day or night light fetched alone.

### Savings, best first
| Saving | Effect | Visible cost |
|---|---|---|
| A. Coarser baked light where the eye is far: outside walls and towers 10 texels a metre, inside above 8 m 12, near the eye 18 (stone and plaster have 16 to 19 everywhere now) | cuts light, bake time and memory by nearly half at 134 m (estimate, from a rough split of the surface: 45% outside, 30% high, 25% near) | shadow edges outside about 10 cm soft (now about 6) |
| B. Baked light at WebP quality 80 instead of 90 | 34% smaller (measured, 2.92 to 1.93 MiB) | mean error 0.7 of 255; to be judged in the trial, above all in dark corners |
| C. Images at WebP quality 80 | about 1.4 MiB less (measured); the apse photograph alone goes from 975 to 129 KiB | mean error 1 to 3.5 of 255; compare the apse painting close up |
| D. Load the crypt when the player comes near it | about 1 MiB later instead of first (estimate) | none, if it loads by the time the stairs are reached; needs a second model file per church |
| E. Reuse repeated bays, columns and capitals | at most about 1.5 MiB (estimate): shapes are already small, and every copy keeps its own light coordinates, which are over a third of them | none; the most page and build work |
| Not worth it: AVIF for light | 18% at quality 80, less than B | |
| Not worth it: GPU-compressed light (ASTC) | saves memory, but was 4 times larger to download (backlog, 2026-12-13) | |

Recommended: A, B and C from the start, D next, E only if the trial shows a need. None of them should make frames noticeably slower.

- C has to happen when this church is built: its large images are passed through unchanged from `assets/`. Recompressing or adding files in `assets/cc0` changes the lock file and makes all eleven churches need a new bake.
- Each material now gets at most one light map of 2048 pixels (`MAX_SIZE` in `build_church.py`). Without a change, the cathedral's files would hardly grow, but its light would drop to about 7 texels a metre and look smeared. So large materials must be split into several maps by zone; that is what A needs, and what makes the light part grow.
- If memory is still too high: keep WebP for the download and compress in the browser afterwards (an untested idea in the backlog).

## Costs at 134 m (estimates; the trial build measures them)
Surface: about 5.7 times the present church's, worked out by hand from the plan. Shapes: about 3 times.

| | Now | 134 m, no savings | 134 m with A to D |
|---|---|---|---|
| Church files, first visit by day | 7.8 MiB | about 25 | **10 to 15** |
| All files, day and night | 12.4 MiB | about 45 | 22 to 30 |
| Largest file (hard limit 25 MiB) | 6.5 MiB | about 13 | 10 to 13 |
| Texture memory | about 416 MB | about 1.7 GB | about 1 GB (0.9 to 1.2; most now: 673 MB, Baroque) |
| Full bake on the MacBook | about half an hour | 2.5 to 3 hours | 1.5 to 2 hours |
| GPU time per frame, 1920x1080, M1 Pro | 2.4 to 5.3 ms over eight churches | | expected under 8 (budget 20) |

For comparison, 98 m (three quarters of Speyer) would save roughly 4 to 5 MiB of a first visit and about 400 MB of memory. It stays the fallback if the trial shows that memory is a problem.

## Page work this needs
1. Light adaptation: a church has one inside brightness. The crypt needs its own, by day and night, blended on the stairs and aware of height, so that the choir above is not affected. The west door test (`exposure.js` `doorway`) assumes a nave floor below 0.5 m and must follow the new floor.
2. Cleric and lectern: both look for a floor of at most 0.8 m, and their colliders have no height. Both need a floor height per spot.
3. Light maps split by zone with their own sharpness, and quality per church, in `build_church.py` (A to C).
4. Loading a church in two parts (D).
5. A debug-only way to open the trial church: `?preview` accepts registered periods only.

## Trial build
1. A new script, `tools/blender/churches/romanesque_cathedral.py`, reusing the present church's parts. The present church is not touched.
2. A `--quick` build through the GPU queue on the MacBook, opened by a debug address. Not committed, not live. Items 1, 2 and 5 above in a first version.
3. Pictures: west front, nave looking east, the stair, choir and throne, transept, crypt, outside from the south-east. Measured: size, memory, frame time, and a walk through all three levels (9 and 17 steps).
4. The owner decides: replace the present church, change the design, or stop. Texts in five languages, quiz, labels, night and the full bake come only after a yes.

## Risks
- Memory: about 1 GB is half as much again as any church now, and weak graphics chips were never tested. If the trial shows trouble, coarser light or compression in the browser comes before a shorter church. A `--quick` build has small light maps, so memory must be measured on a test bake with full-size maps.
- The raised choir hides the high altar from the nave. The 8 m stair keeps a view of it; the trial has to show whether that is enough.
- Large plain walls can look empty at 33 m. Speyer's proportions help, and paint can follow the present church.
- Mixing regions: the building is Rhenish, the throne's place comes from Catalonia and England, the apse painting from Catalonia. The text has to say so.
- The research file is still a draft: it needs a review by a different model before any of it is shown to players.
