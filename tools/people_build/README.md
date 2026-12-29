# The townspeople: how they are built

Lay people in the churches (so far five in the Gothic one). Kept apart from the church code so that they can move to a
project of their own if a second one ever needs them.

- `build_people.py`: one function per garment and `PEOPLE`, the list of who wears and does what.
- Output: `models/people/<church>-<person>.glb`, placed by `TUNING.people` (`src/tuning.js`), drawn by `src/world/clergy.js`.
- What they wear and why: `research/topics/lay-people.md`.

## Build

    python3 -I tools/people.py fetch                  # the pinned inputs, into .cache/ (checked by hash)
    tools/cpu-run "cathedrals:<name>" blender -b --factory-startup --python-exit-code 1 \
      --python tools/people_build/build_people.py -- gothic-widow models/people [--shots shots/people]
    python3 -I tools/people.py stamp gothic-widow     # records its inputs in assets/people/LOCK.json

Under a minute to two minutes each on a CPU, no baking. Without a Blender (a cloud machine): `pip install bpy` of the
same version, `sys.argv` set as above, and the script run in that Python. `fetch` needs `extensions.blender.org` and
`files.makehumancommunity.org`.

**Depends on `tools/blender/build_cleric.py`**: its source is run up to `main()` for the body, cloth, texture, shading and
export helpers. A change there marks every person stale too (`people.py verify`). Moving this folder out means taking
those helpers along.

## Licences

| Part | Licence | Note |
|---|---|---|
| MPFB 2 (Blender add-on that makes the bodies) | GPL-3.0-or-later | a tool only, not shipped |
| MakeHuman / MPFB body, skins, eyes, hair cards | CC0 | what is in the glb |
| Clothes, veil, beads, stick | this repository | made by the script |

Looked at and not to be used: scans of hands or bodies with unclear or non-commercial terms (NIMBLE, SMPL and SMPL-X,
which some open body models include in part). If people should ever walk: the 100STYLE motion set is CC BY 4.0; the
bodies here are exported without a skeleton, so the rig would have to be kept.

## What went wrong, and what works

- **One fused robe** (as the clergy wear) glued the forearms to the chest and let the body poke through. Now the cote is a
  tube on the trunk alone and the sleeves are the arm's own surface, lifted.
- **A veil in cloth simulation** crumpled, slid off the brow or ran for many minutes with self-collision. Now it is shaped:
  over the skull, straight down from the widest place, folds that open downwards.
- **A hood in cloth simulation** works, if it falls on a slightly inflated body; on the sleeves it catches on their open
  ends, and the collision margin must stay small or it floats.
- **MakeHuman's shoes** are modern. The turnshoes are hulls round the feet, and the feet are deleted, or toes show.
- **MakeHuman stands with legs apart**; under a gown both legs show as bumps. `stand` closes them.
- **Close-fitting linen** needs few triangles: capping each piece (`LIMIT`) took about a third off the files.
