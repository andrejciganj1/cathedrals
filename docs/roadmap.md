# Roadmap

What to do next and why, ranked. Written 2026-12-22 after an audit of the code, the backlog, the live site
and 23 look-check views. Detail is in `docs/superpowers/backlog.md` (section names in brackets). Remove an
item when it is done.

**The idea:** let anyone walk into a church of each period from a link and understand why it looks as it
does, with every fact sourced.

**Where it stands:** the interiors carry the game (Gothic nave, iconostasis, Byzantine naos). The Gothic
nave takes 5.2 ms of its 20 ms frame budget on an M1 Pro, so there is room for better pictures. The
weakest part is what a visitor sees first: the outside.

## 1. Outside: the first impression
Seen in every `*_outside_*` view: chalk-white or evenly tinted facades, bare grey ground between the grass,
box houses with one flat wall pattern, a hard dark-blue sky. In order of effort:
1. Done without a bake (2026-12-22): worn earth, softer sky with haze and
   clouds, weathered walls and roofs in every period, light streaks on church stone, and gabled houses
   with three framings in the Gothic town; houses with real windows, doors and roofs, varied by recipe,
   in every other period (`sim/houses.js`). Left: the Gothic houses are still textured boxes.
2. In the scripts since 2026-12-23, seen when the bake of item 2 is done: facade stone with stronger tone and
   weathering, streaks under ledges.
   Changing `textures.py` or `weather.py` makes all eleven churches stale, so it belongs in the same batch.

Ideas: `docs/superpowers/2026-12-12-realism-tsl-sky-learnings.md`, `2026-12-13-tokyo-vivarium-cloudlab-learnings.md`.

## 2. One batch of rebakes
Done and live since 2026-12-24: all eleven churches fully baked with day and night (the older eight took five hours),
the interiors, clergy, facade stone and the three new periods (Protestant, Neoclassical, Modern). Bake rarely:
collect changes first, speed-ups before the run. [The next bake; Lectern book]
Seen after the bake, older than it, for the next one: Early Christian atrium, dark notches between the arches' crowns and
the eaves; Rus', a strip of bare stone beside the porch on the plastered west wall, and the side apses' half domes end in
a zigzag where they meet the wall. Neoclassical, the far ends of the passages from
the stairs to the gallery are almost black.

## 3. Cathedral versions, one period at a time (owner, 2026-12-23)
Idea: replace the period churches with cathedral versions, not keep both. A cathedral is the bishop's church,
not just a bigger one. First a pilot, **the Romanesque, next now that item 2 is live**:
1. Research: what a Romanesque cathedral had that ours lacks (bishop's seat, choir for the chapter, crypt,
   size, towers) and what goes or needs a new reason (it stands in an abbey with a cloister now).
2. A design with size, frame time and download estimates (25 MB per file at the host), shown to the owner.
3. A quick build beside the present church, no full bake. The owner decides: replace it, and go on, or not.
Later periods: Gothic is close already; Byzantine, Rus' (monasteries) and Pre-Romanesque (palace) would need other
surroundings; Protestant stays (Dutch Reformed churches had no bishops). Only changed churches are baked again.

## 4. Reflections indoors
Done without a bake (2026-12-22): marble floors and columns, brass and gold mosaic reflect the interior.
Left: Gothic and Romanesque have almost no polished surfaces, so they look as before.

## 5. Say why, not only what
The labels and quiz name things; the aim is why they are so. "Why it stands" (a cut through the Gothic
church with the thrust lines, and an arch to build and let go) serves that best and needs no new church.
Needs research, a design and the owner's yes. [Ambitious ideas 2; then 1, How it was built]

## 6. First visit
- Download: the Gothic's folder is 24 MB, day and night together. Find what a day visit really fetches,
  then shrink the largest files. [Download size and performance]
- A picture for shared links (`og:image`): the owner picks the view.
- Never measured: Safari, Firefox, Windows, a weak graphics chip.

## 7. Text
Terms no source confirmed, for native art historians; strings added since 2026-12-08 without a second
review. [Translation terms; Smaller items]

## 8. Code
- `src/main.js` (about 900 lines) holds boot, overlays, quiz, lectern and loop: split it when next working
  there, not for its own sake.
- `tools/look_check.cjs`: most views at 9, 13 and 17 h show the same baked light; keep one hour each.

## The owner decides
- A real church (Hagia Sophia in 562 is the candidate) against more depth in the eight. Recommendation:
  items 1 to 5 first. [A real church]
- Opening the repository: on hold (2026-12-14).
