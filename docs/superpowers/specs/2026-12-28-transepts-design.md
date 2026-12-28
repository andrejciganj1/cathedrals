# Transepts for the Romanesque and Gothic churches: design (2026-12-28)

Status: draft, waiting for the owner to pick an option per church. Nothing in `models/` or on the live site has changed, and no bake is approved.
Rough 3D models of all four options: `tools/blender/designs/` (`preview.py <romanesque|gothic> <short|long|now> <out dir>`). They have no colliders in the new parts and no baked light.
"Ours" marks a choice that no source supports.

## Why
- Romanesque abbey and cathedral churches generally follow a Latin cross plan with transepts (`research/periods/03-romanesque.md` F12).
- Gothic: Chartres has a transept 64 m long (Chartres tourist office, dimensions page); Amiens and Reims also have one, Bourges does not (Wikipedia, "Cathedral Architecture: Development of the Eastern End in England and France"). So it is the usual form, not a rule.
- Walkway round the choir with chapels: Amiens has one (Columbia University, Amiens site), Chartres too (`research/churches/chartres-cathedral.md` F13). That it was the standard for great French cathedrals is our judgement.
- Crypt: "often present" under a substantial Romanesque church, usually with short stout columns carrying groin vaults (Wikipedia, "Romanesque architecture"). A crypt meant a raised choir with flights of steps (Catholic Encyclopedia, "Crypt"). Wikipedia is weak support: find a stronger source before any text says so.

## Romanesque
| | Now | Short | Long (recommended) |
|---|---|---|---|
| Length outside, with the west towers | 58 m | 59 m | 78 m |
| Width over the transept | 26 m | 38 m | 38 m |
| Nave | 8 bays | 6 bays | 8 bays |
| Crossing | none | 10 m square, tower 34 m high over it | same |
| East of the crossing | apse | apse | choir bay and apse, raised 3.3 m over a crypt |

- Both: arms as wide and high as the nave, two nave bays beyond it (as at Autun; Wikipedia, "Romanesque architecture"), each with a small chapel apse. The monks' stalls stand in the crossing (the "chorus major" was there at Alpirsbach; kloster-alpirsbach.de). Tower height, windows and chapels are ours.
- Long: 15 steps of 0.22 m go up to the high altar. On each side of them a way leads into the crypt. The crypt floor is level with the nave, because the game cannot yet walk below the ground (see the cathedral pilot's design). Real crypts usually lay a little deeper.
- Around it: the cloister and its ranges stay. In the long option the south arm stands right beside the monks' east range, the usual monastic layout. The precinct's east wall moves 25 m east (long only); the tree-free box grows.
- Open: a door from the cloister into the church, and night stairs from the dormitory, are not drawn.

## Gothic
| | Now | Short | Long (recommended) |
|---|---|---|---|
| Length outside | 81 m | 81 m | 118 m |
| Width over the transept | 38 m | 50 m | 50 m |
| Nave, west of the crossing | 8 bays, choir included | 4 bays | 6 bays |
| Choir | in the nave's last 2 bays | 2 bays | 3 bays |
| East end | plain apse | plain apse, as now | arcade, walkway and five chapels round the apse |

- Chartres is 130 m long, so the long option is still the smaller church.
- Both: a crossing of 15 by 14 m, arms one bay beyond the aisles, a front on each arm with a portal, lancets and a rose, and a lead spire over the crossing. The arms have no aisles, unlike Chartres, Reims and Amiens: a simplification of ours. The arm portals are drawn shut.
- Short: the choir screen, stalls and altar stay where they are. The nave is only four bays, and the south portal faces the canons' wall 3.5 m away. The two carved figures from Bamberg need another pier.
- Long: the screen and stalls move 15 m east, the altar 22.5 m.
- Around it: the canons' court (x 15 to 46) stays in both. In the long option the transept stands east of it (x 54 to 69), the houses behind the apse and the town's east wall move 36 m east, and more houses fill the gap.

## Cost
Surface, triangles and windows are counted on the rough models. The rest is estimated from them and from the committed files.

| | Romanesque now | short | long | Gothic now | short | long |
|---|---|---|---|---|---|---|
| Surface, m2 | 21,500 | +30% | +60% | 66,500 | +13% | +49% |
| Triangles | 94,000 | +31% | +54% | 211,000 | +2% | +35% |
| Church files, first visit by day | 7.8 MiB | about 9 | about 10 | about 16 | about 17 | about 21 to 22 |

- Largest file: 6.5 MiB (Romanesque) and 11.8 MiB (Gothic) now. The long options should stay under 9 and 16, below Cloudflare's 25 MiB.
- Baked light: most large materials already use the largest map allowed (2,048 px). Left as they are, the long options' light gets about 20% coarser and memory hardly grows. Kept as sharp as now, the maps must be split: the table assumes that. It would add about 240 MB of texture memory to the Gothic church, which has the most of any live church (1,086 MB measured in December), so there the high and outside surfaces should get the coarser light.
- Speed: not measured. The paused 134 m trial ran at about 6 ms a frame on the MacBook against a budget of 20, so no trouble is expected.
- Bakes: 20 to 50 minutes a church now, so roughly 1 to 1.5 hours each for the long options, at least one bake per church.

## After the choice
1. Build the chosen option in the church's own script, with colliders, tests and labels.
2. Move the surroundings (`src/sim/surroundings.js`), check the lectern and the priest, and update facts and texts in five languages.
3. Quick builds and pictures, then ask before the full bakes on the MacBook.
4. Review, then ask before merging.
