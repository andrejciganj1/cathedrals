# Pre-Romanesque period: design (2026-12-05)

Research: `research/periods/pre-romanesque.md`. Backlog: "Branched period timeline" and "More periods".
Owner's choice (2026-12-05, asked in the Pre-Romanesque session): the **palace chapel** type.

## Choice and reasons
The period gets one idealised, era-representative church: a **central-plan palace chapel of c. 800**,
the type of the Palatine Chapel in Aachen and its copies (Nijmegen, Essen's west choir, Ottmarsheim),
with St Donatus in Zadar as the round relative on the eastern Adriatic. Real buildings appear only as
information (panel, quiz).

Reasons:
- It is the period's best-documented and most influential building type (Porter 1909: Aachen was
  "extensively copied throughout the North"), and it shows the Carolingian return to late antique models
  (San Vitale in Ravenna; columns and marbles brought from Rome and Ravenna).
- It differs clearly from the five churches already built: the Early Christian basilica, the Byzantine
  cross-in-square, the Romanesque basilica (which already has alternating supports and two west towers,
  so a westwork basilica would look much like it), the Gothic cathedral and the Renaissance crossing dome.
- It adds a second walkable upper level (the gallery, after the Gothic upper levels) reached by stair
  turrets, with the ruler's place in the west gallery facing the altar.
- The basilica with westwork (Centula, Corvey, St Michael's Hildesheim) stays in the panel text and quiz.

## The building (Blender axes: x east, y north, z up; origin at the west door threshold)
- **Octagon**: eight piers around a central space 14 m across the flats, round arches on the ground
  floor (into the ambulatory), tall gallery openings above, each screened by two tiers of reused marble
  columns with a bronze railing between the lower columns; a windowed clerestory above the gallery roof;
  an eight-sided cloister (domical) vault lined with gold mosaic; an eight-sided tent roof.
- **Ambulatory**: a sixteen-sided outer wall; transverse arches from each pier to the outer wall divide
  the ring into alternately (nearly) square and triangular bays, each with a groin vault (Porter's
  "alternately square and triangular compartments"). Arches in two colours of stone (to be confirmed by
  the research file; otherwise one stone).
- **Gallery**: the same ring above the ambulatory, floor about 8 m; groin vaults over its bays (a
  simplification: Aachen's gallery has sloping barrel vaults over the square bays); windows in the outer
  wall; a stone seat for the ruler in the west bay facing east (if the research supports it).
- **West block**: a tall block before the west side with a deep round-headed entrance niche, the door at
  its back, a vestibule below and a room above that opens into the gallery; two round stair turrets with
  spiral stairs from the vestibule to the gallery level.
- **Chancel**: a small barrel-vaulted rectangular chancel off the east side; the altar in it; a stone
  chancel screen across its entrance with interlace-carved panels (plutei), pilasters, columns and a beam
  with a gable over the opening (the Early Croatian and Carolingian screen type).
- **Finishes**: stone outside, plaster inside, marble columns, a stone-flagged floor with marble in the
  octagon, lead roofs on the octagon and the ambulatory, tile on the west block and chancel. Clear glass.
- **Lights**: hanging lamps (flame only) in the octagon and before the altar.

Rough size: 26 m across the sixteen-sided wall, about 48 m from the west niche to the chancel's east
wall, vault crown about 29 m, roof top about 33 m.

## Materials
Only existing `textures.py` recipes (a new recipe would make all five churches stale): `stone_romanesque`
(walls outside), `stone_romanesque_pier`, `plaster_early_christian` (inside), `marble_column`,
`mosaic_gold`, `floor_flag`, `floor_marble`, `roof_lead`, `roof_tile`, `wood_door`, `metal_brass`
(railings, lamps), `altar`, `transenna` (the carved screen, its own small lightmap so the interlace gets
texels), `brick_early_christian` (dark voussoirs, if two-colour arches are kept).

## Surroundings
A Carolingian palace or monastery setting (`src/sim/surroundings.js`): a hall and timber buildings,
a walled court, fields and orchards, horizon hills; details after the research pass.

## Music and sound
Only recordings already in `audio/`: Gregorian chant on texts sung in the period (Puer natus est,
Rorate caeli; Te Deum). Reverb like the other stone churches of similar volume.

## Simplifications to state in the docs
- Gallery vaults are groin vaults, not sloping barrel vaults.
- One door (west); no north and south doors.
- Spiral stairs as stone steps on box colliders (gameplay).
