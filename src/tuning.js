// Every gameplay number lives here.
export const TUNING = {
  // maxMouseStep: a mouse event moving more than this many pixels on either axis is ignored (spikes).
  // lockWait: seconds to wait for a pointer lock that is neither granted nor refused before drag-look.
  // stepUp: the highest rise in metres the player steps up onto (a collider's top within this of the
  // floor stood on is walkable; stairs and raised floors); stepEase: the time constant in seconds of
  // the eye following the floor up or down a step. eye is above the floor stood on.
  player: { eye: 1.65, headroom: 1.8, radius: 0.3, walk: 1.4, run: 10.0, jumpSpeed: 4.2, gravity: 12.5, lookSensitivity: 0.0022, maxMouseStep: 300, pitchMax: 1.45, lockWait: 1, stepUp: 0.25, stepEase: 0.08 },
  // Camera vertical field of view in degrees; maxDt is the longest frame step in seconds the loop
  // simulates (a stalled tab must not jump the player).
  // On a portrait screen the vertical fov widens so the horizontal view is at least minHorizontalFov
  // degrees, up to maxFov (sim/touch.js fitFov).
  camera: { fov: 70, maxDt: 0.1, minHorizontalFov: 50, maxFov: 95 },
  // Touch screens (sim/touch.js), as in the arhitekt walks: a finger landing on the left stickShare of
  // the screen is the walking stick (pushed stickRadius CSS pixels at most; nothing within stickDead of
  // that), any other finger looks. walk: the speed in m/s with the stick pushed runFrom of the way;
  // from there it rises to player.run at the rim. A touch shorter than tapTime seconds that moved
  // less than slop CSS pixels is a tap (E). lookScale multiplies the finger's pixels before
  // player.lookSensitivity. maxPixelRatio caps the device pixel ratio on a touch screen.
  touch: { stickShare: 0.45, stickRadius: 50, stickDead: 0.05, runFrom: 0.75, tapTime: 0.25, slop: 10, lookScale: 2.5, maxPixelRatio: 1.5, walk: 2.5 },
  // Grey block shown for a church without a manifest: local bounds (x east of the door, y up, z
  // north-south, metres); its walking collider is the floor plan of the same box.
  placeholder: { min: [0, 0, -10], max: [20, 15, 10] },
  // strength: DirectionalLight intensity at the bake elevation (= manifest bakeSun.strength, keeps
  // the baked/live balance). A full-light church (manifest lighting "full") baked the sun itself, at
  // `hour` with sim/sun.js's angles and sunStrength (tools/blender/fulllight.py mirrors hour,
  // maxElevationDeg, bakeElevationDeg and sky.groundIrradiance/groundTint; test_fulllight.py checks). shadowBias is in shadow-depth units, shadowNormalBias and shadowMargin in metres;
  // the shadow map is refitted and re-rendered when the hour moves by more than shadowRefitHours (only
  // a different ?hour now; the sun does not move in play). shadowRange: outside a church, the shadow
  // map covers every church within this many metres (sim/shadow.js); inside, only that church.
  // openShadow: with no church covered (every full-light church), the sun's own (near) map covers a
  // square `half` metres around the eye and `height` high (trees and houses cast into it), `inside`
  // metres while the eye is within a church's bounds (made for the lectern's and cleric's shadows; nothing
  // inside casts one now, so it only sharpens what is seen through the doors); it moves
  // when the eye has crossed a `step` metre grid line. farShadow: a second map covers the whole ground
  // (`half` metres around the origin, where the surroundings are) at `mapSize`, drawn only when the
  // casters change; the near map's result gives way to it over `blend` of the near map's width at its
  // edge. Its coarser texels take a larger normalBias (metres); it is read with one hardware-filtered tap
  // (world/bakedsun.js).
  sun: {
    // The sun stands still at `hour` (14:30: the west fronts lit from the south-west); ?hour=H
    // (clamped to minHour..maxHour) overrides it for checks.
    hour: 14.5, minHour: 8, maxHour: 18,
    maxElevationDeg: 45, bakeElevationDeg: 50, bakeAzimuthDeg: 180, strength: 1.0, skyMinElevationDeg: 8,
    shadowMapSize: 4096, shadowBias: -0.0002, shadowNormalBias: 0.04, shadowMargin: 2, shadowRefitHours: 0.005,
    shadowRange: 250,
    openShadow: { half: 40, height: 30, inside: 30, step: 10 },
    farShadow: { half: 256, mapSize: 4096, normalBias: 0.15, blend: 0.12 },
  },
  // Tone-mapping exposure (AgX), calibrated from screenshots (Task 9): the interior is lit only by
  // its lightmaps, so inside is about 22 times outside. Blended in log space from approachDistance
  // metres outside the door threshold to blendDistance metres inside it (ruling R22: standing in the
  // doorway you are already partly adapted). Task 14 look check: with the blend from 2 m out to 5 m
  // in, the Romanesque doorway frames were 58 to 69% crushed black; the Romanesque porch between
  // its towers is 8 m deep, so the blend starts in its shade. The approach applies only while the
  // eye looks roughly into the church (horizontal view direction's cosine with east, the way in, at
  // least approachFacing[1]; none at or below approachFacing[0], smooth in between), so looking out
  // of the doorway at the sunlit road is not blown out (sim/exposure.js approachWeight).
  // The approach is shaped (sim/exposure.js ramp): it eases out (approachEase 3) to
  // approachDistance / (approachDistance + holdDistance) of the way, 0.4 in log, at approachLead metres
  // before the threshold, so the exposure rises early (about 18 at 4 m out) and holds before the door
  // (about 20 at 1 m out); from there it runs straight to blendDistance inside (about 35 at the
  // threshold, where the Romanesque's deep porch is in shade: 24% black at 20). With the straight ramp (5 m, hold = blendDistance, ease 1), dark interiors
  // (inside about 125) put 30 on the sunlit door frame at 1 m out: Gothic portals 4.5 to 10% and the
  // whitewashed Rus' porch door 14% blown, while the Romanesque at 4 m out (exposure 9) was 18.9%
  // black (look check, 2026-12-06).
  // tau is the eye-adaptation time constant in seconds.
  // Known limitation: sun patches through the Romanesque's clear windows read near-white (about
  // 250/255 on a pier at noon). The sun-patch to nave-ambient ratio (about 600:1) is physical; holding
  // it at the inside exposure would need 2 to 3 EV less, which darkens the nave (Task 14 report).
  // Per church (rulings R18, R18b; sim/exposure.js insideExposure): inside * (refAmbient / L)^ambientK,
  // clamped to [insideMin, insideMax], where L is the church's manifest.interiorAmbient (area-weighted
  // median irradiance of its visible interior faces, bake-sun units) and refAmbient is the Romanesque's
  // L, so the Romanesque keeps `inside`. ambientK < 1: a brighter interior gets less exposure but still
  // reads brighter: the Gothic (L 0.00425, 4.1x, stained glass baked as tinted transmitters) gets 51.6,
  // its nave about 1.5x the Romanesque's mean screen brightness (Task 10 fix round 1 screenshots).
  // refAmbientFull: the same reference for full-light churches (manifest lighting "full", all light
  // baked with the sun at `sun.hour`). Each lighting mode has its own reference; refAmbient is the
  // default-baked Romanesque's L (0.00102568, its manifest before the full-light build).
  // refAmbientFull is a fixed constant (owner, 2026-12-07): the full-light Romanesque's L before the
  // blind triforium (0.00171279). It no longer follows the Romanesque at each rebuild, so a change to
  // one church does not shift the exposure of the others; the Romanesque itself is exposed by its own
  // L like every church (0.00158389 with the triforium: about 137 instead of 130).
  exposure: {
    outside: 6.0, inside: 130, blendDistance: 2.5, approachDistance: 8.0, holdDistance: 12.0, approachEase: 3, approachLead: 1.0,
    approachFacing: [0, 0.5], tau: 1.2,
    refAmbient: 0.00102568, refAmbientFull: 0.00171279, ambientK: 0.65, insideMin: 20, insideMax: 200,
    roomMax: 420, // a room of its own (the crypt) may open the eye wider than a nave
  },
  // Sky: scale for the Sky addon's output; groundIrradiance is the bake's skylight on a level open
  // surface relative to the sun (about 9/123, Task 6 probe) divided by the tint's luminance (0.9).
  // Albedos are linear; groundAlbedo matches the bake-only ground plane. scale: the visible sky's light
  // on level open ground equals the bake's skylight, groundIrradiance * luminance(groundTint) = 0.0718;
  // the three 0.187 Sky (clear, sun at 14:30, skyScale 1) gives 5.674 there (measured 2026-12-05 by
  // rendering the upper hemisphere to a float target and summing L cos dw), so 0.0718 / 5.674.
  // depth: the sky's depth as a share of the far plane's (world/ground.js; 1 would be exactly on it).
  sky: {
    // mirrored by the bake (tools/blender/test_fulllight.py reads them here, before any nested block)
    groundIrradiance: 0.081, groundTint: [0.8, 0.9, 1.0], groundAlbedo: [0.16, 0.15, 0.11], roadAlbedo: [0.25, 0.2, 0.12],
    scale: 0.01266, depth: 0.99999,
    // the visible sky only (world/daysky.js), no lighting: grey: share of the blue taken out; lift:
    // brightness; haze: the horizon's colour as the screen shows it, fading by 1/e every hazeHeight
    // (sine of the elevation), hazeShare of it at the horizon
    look: { grey: 0.22, lift: 1.7, haze: [0.70, 0.75, 0.80], hazeHeight: 0.13, hazeShare: 0.95 },
    // cloud layer: noise tiles per unit of the layer (scale), how flat it lies (curve), where in the
    // noise a cloud starts and is full (from, to), frayed edges, self-shading, and fading in above the
    // horizon; colours linear, in the scene's light; speed: tiles per second
    clouds: {
      scale: 0.16, curve: 0.12, offset: [0.13, 0.42], from: 0.6, to: 0.86, density: 0.85, fray: 0.12, shade: 3.2, shadeStep: 0.02,
      horizon: [0.02, 0.16], bright: [0.24, 0.235, 0.225], dark: [0.115, 0.12, 0.13], speed: 0.00025,
    },
  },
  // Wear and weather outdoors (world/ageing.js): colour factors over the plain materials, each with
  // a mean of about 1 so the calibrated brightness holds. tiles: metres per noise tile, broad first.
  ageing: {
    // damp to dry: bare soil; lush to straw: turf; grit, grain, mottle: finest, fine and medium contrast;
    // stones: noise from, to and brightness added
    ground: { tiles: [61, 17, 2.7, 0.7], damp: [0.66, 0.58, 0.47], dry: [1.32, 1.12, 0.86], lush: [0.8, 0.9, 0.75], straw: [1.25, 1.1, 1.05], grain: 0.28, grit: 0.22, mottle: 0.2, stones: [0.5, 0.8, 0.22] },
    // metres: gauge between the wheel ruts, rutWidth, wander, edge (fade) and ragged (how far it breaks up)
    road: { tiles: [13, 2.3], damp: [0.72, 0.68, 0.62], dry: [1.12, 1.06, 0.98], grain: 0.24, gauge: 1.5, rutWidth: 0.32, rut: 0.26, wander: 0.35, edge: 0.5, ragged: 0.55 },
    // stone squares: a little darker than 1 on average, the plain stone was glaring
    paving: { tiles: [23, 3.7], clean: [0.98, 0.95, 0.89], dirty: [0.6, 0.56, 0.49], grain: 0.14 },
    // damp: strength at the foot, gone at dampHeight metres; stretch: streaks run 1/stretch longer than wide;
    // eaves: shade in the top eavesDepth of the wall
    wall: { tiles: [9, 5], stretch: 0.12, blotch: [0.1, 0.12, 0.15], streak: 0.16, damp: 0.8, dampHeight: 1.5, dampTint: [0.56, 0.55, 0.48], eaves: 0.4, eavesDepth: 0.16 },
    roof: { tiles: [14, 3.1], blotch: 0.22, grain: 0.16, moss: [0.15, 0.7], mossShare: 0.55, mossTint: [0.72, 0.8, 0.52] },
    // open: irradiance between which stone counts as out of doors (bake units; level open ground in
    // the shade has about 0.07, interiors a few thousandths)
    stone: { tiles: [19, 7], stretch: 0.1, open: [0.012, 0.035], clean: [1.03, 1.01, 0.97], stained: [0.66, 0.64, 0.6], damp: 0.3, dampHeight: 2.2 },
  },
  // Shine on polished surfaces indoors (world/reflections.js): size: pixels per cube face; height: the
  // capture point above the floor; shade: the shine follows the baked light on the spot, as a share of
  // the room's ambient, between these limits. materials: by name; strength: of the shine; roughness of
  // the reflection; metal: share of the surface's colour that reflects instead of scattering;
  // curved: a vault or dome, where correcting the ray to the room's flat box drew hard edges.
  reflections: {
    size: 128, height: 2.2, shade: [0.15, 1.6],
    materials: {
      floor_marble: { strength: 0.85, roughness: 0.32, metal: 0 }, floor_sectile: { strength: 0.85, roughness: 0.32, metal: 0 },
      marble_column: { strength: 0.9, roughness: 0.3, metal: 0 }, marble_revetment: { strength: 1, roughness: 0.26, metal: 0 },
      metal_brass: { strength: 1, roughness: 0.3, metal: 0.75 }, metal_tin: { strength: 1, roughness: 0.3, metal: 0.75 }, mosaic_gold: { strength: 1.2, roughness: 0.5, metal: 0.35, curved: true },
      mosaics: { strength: 1.0, roughness: 0.5, metal: 0.25, curved: true }, dome_mosaic: { strength: 1.0, roughness: 0.5, metal: 0.25, curved: true },
      wall_marble: { strength: 0.9, roughness: 0.28, metal: 0 }, marble_red: { strength: 0.9, roughness: 0.3, metal: 0 },
    },
  },
  // Preview churches (?preview, world/preview.js): no bake, so the sky light is approximated. inside:
  // share of the open-ground sky light on surfaces facing into an interior box (baked interiors
  // measure about 0.013 Romanesque and 0.054 Gothic); offset and fade in metres (how a surface is
  // judged to face inside); bounce: ground albedo for the share of an open surface that faces the
  // ground. grow: metres the interior boxes are grown by (arcade walls between nave and aisle boxes).
  // pollSeconds: how often the page checks for a new preview build (it then reloads).
  preview: { inside: 0.15, offset: 0.5, fade: 0.5, grow: 0.8, bounce: 0.15, pollSeconds: 1 },
  // Altar candles: PointLight intensity in candela at the bake-sun scale; distance in metres;
  // colours linear; sizes in metres. waxColor: beeswax; waxGlow: the flame's light through the wax
  // at its top (emitted, linear), fading by 1/e every waxGlowDepth metres down the candle.
  candles: {
    intensity: 0.004, distance: 6, flicker: 0.08,
    lightColor: [1.0, 0.5, 0.2], flameColor: [0.03, 0.013, 0.003], glowColor: [0.006, 0.0025, 0.0006], glowSize: 0.22,
    flameRadius: 0.01, flameHeight: 0.045, waxRadius: 0.025, waxHeight: 0.22, waxColor: [0.72, 0.55, 0.3],
    waxGlow: [0.006, 0.0028, 0.0008], waxGlowDepth: 0.02,
    // the wax is lit by a cube map of the baked church around each group of candles (those within
    // envGroup metres share one): envSize px per face, taken envHeight metres above the candles' foot
    envGroup: 3, envSize: 32, envHeight: 0.12,
  },
  // Night (owner, 2026-12-12): a second, fully baked light state of a church whose manifest has
  // `lightSets` (build_church.py's night section; periods.json marks the period `night`). It is chosen
  // per visit in the period menu or on the start screen (?light=night), never switched or faded in
  // play: the page then loads that set's lightmaps. All of the night's light is baked: the moon
  // through the windows, the candles and lamps, the portal lanterns. The live "sun" (which lights only
  // what has no lightmap: the open ground, the surroundings, trees, grass) stands where
  // the moon stands, with the moon's colour and strength, and the constant sky light is the night sky's.
  // tools/blender/fulllight.py mirrors moon, skyTint, skyShare, fireColor, lamp, lantern and each
  // look's moonLux (test_fulllight.py checks). Units: candles.intensity is one candela, so one lux is
  // candles.intensity in the lightmaps' unit.
  // moon: where it stands (degrees, azimuth clockwise from north) and its colour (linear).
  // skyShare: the night sky's light on open level ground as a share of the moon's there (luminance),
  // tinted skyTint. fireColor: candles, lamps and lanterns (linear; the live flicker uses it at night);
  // lamp, lantern: candelas of an oil lamp and a portal lantern.
  // look: the look loaded when ?night= names none. looks: one, "moonlit" (owner, 2026-12-12: of the
  // two first built, "dark" at 0.15 lux and "readable" at 1.2 lux, 0.4 of the way from dark to
  // readable, every number interpolated geometrically):
  //   moonLux: the moon's perpendicular illuminance (a real full moon low in the sky gives about 0.15);
  //   outside: the exposure in the open; inside, refAmbient, insideMin, insideMax: the inside exposure,
  //   as exposure.inside and refAmbientFull by day (inside * (refAmbient / L)^ambientK, L the night
  //   set's interiorAmbient; refAmbient is the Romanesque's L in that look, a fixed constant);
  //   flame: the candle flames', halos' and wax glow's brightness against the day's (the eye is far
  //   more open at night); windows: radiance of a lit window of the surroundings (times fireColor);
  //   fog: the fog's colour on screen (sRGB values, as the surroundings' fogColor by day).
  // sky (world/nightsky.js): zenith and horizon radiance as multiples of the sky light's mean radiance
  // (sky irradiance / pi); stars: the brightest star's radiance times the outside exposure (what the
  // screen shows before tone mapping), `starCells` cells across a unit direction (more: more and
  // smaller stars), a star in `starShare` of the cells, `starSize` of a cell;
  // moonDeg: the moon's drawn diameter (the real one is 0.52; drawn larger, as the eye remembers it);
  // moon: a white disc's radiance times the outside exposure (its image darkens it); halo: the glow
  // round it, as a share of the disc's, falling to 1/e every haloDeg degrees.
  // lanterns (fx/sunlight.js): an iron bracket from the wall with a cresset; cup radius and height,
  // bar thickness, flame radius and height, halo size (metres); sway: how much the flame's height
  // flickers.
  night: {
    moon: { azimuthDeg: 200, elevationDeg: 24, color: [0.62, 0.76, 1.0] },
    skyTint: [0.5, 0.68, 1.0], skyShare: 0.2,
    fireColor: [1.0, 0.58, 0.28], lamp: 1, lantern: 12,
    // electric: a church with electric light (manifest `electric`, the modern period): the light its lamps'
    // glass gives off inside (exposed units, about 1 is white), and its round door lamps (radius, exposed glow outside);
    // area: a lamp's glass seen from the side (m2), envSize: cube face of the clergy's and lectern's capture
    // (world/lampglow.js); pane: exposed glow of its stained glass seen from outside
    electric: { glass: 1.6, globe: 0.13, globeGlow: 2.2, area: 0.29, envSize: 128, pane: 0.9 },
    look: "moonlit",
    looks: {
      moonlit: { moonLux: 0.345, outside: 265, inside: 1680, refAmbient: 0.00000877589, insideMin: 300, insideMax: 6000, flame: 0.163, windows: 0.0034, fog: [0.014, 0.02, 0.036] },
    },
    sky: { zenith: 0.6, horizon: 1.7, stars: 1.2, starCells: 110, starShare: 0.06, starSize: 0.09, moonDeg: 2.6, moon: 9, halo: 0.05, haloDeg: 3.5 },
    lanterns: { cup: 0.09, cupHeight: 0.12, bar: 0.03, reach: 0.5, iron: 0.08, flameRadius: 0.05, flameHeight: 0.2, flame: 6, glowSize: 0.9, glow: 0.5, sway: 0.12 },
  },
  // approach: metres west of a church door that the period menu (T) walks you to. showPlanned: list the
  // periods still being built (planned in src/world/periods.json) greyed as "in preparation", or hide
  // them (?debug&planned=0|1 overrides it).
  // Period menu labels (sim/period.js nameFit), px: names shrink to keep `gap` between them, but not
  // below minName; when that is not enough the menu becomes a list.
  timeline: { approach: 12, showPlanned: true, minName: 14, gap: 6 },
  // The start screen's backdrop camera (no period loaded yet): yaw and pitch in radians, at the origin.
  startScreen: { yaw: -0.8, pitch: 0.12 },
  stream: { loadRadius: 250, keepRadius: 400 },
  // Start veil (index.html #veil, sim/stream.js veilReady): black over the scene until the churches
  // near the start are shown (or failed), at most maxWait seconds; then it fades out over `fade` s.
  // maxWait only guards against a download that hangs: a slow one must not end in a town without its
  // church (10 s did, on a first visit). After noteAfter seconds a loading line shows the files' count.
  // settle: frames drawn behind it after the last warm-up work (sim/stream.js settledFrames), waited
  // for at most settleWait seconds once the churches are there.
  veil: { maxWait: 120, noteAfter: 1.5, fade: 0.6, settle: 3, settleWait: 10 },
  // Glare (fx/bloom.js; the owner chose the subtle setting, 2026-12-13). In exposed units (scene light times the eye's
  // exposure, where about 1 is white on screen): light above `threshold` (over `knee`) glows, counted
  // up to `cap`; strength and radius are three.js BloomNode's.
  bloom: { threshold: 2, knee: 2, cap: 12, strength: 0.06, radius: 0.6 },
  // Quiz pick ray (main.js): targets within `range` metres and at most `behindHit` metres past the
  // first church surface the ray hits (`behindPane` when that surface is a glass pane). The pick is
  // redone when the eye moves more than moveEpsilon metres or turns by more than the angle whose
  // cosine is turnCos (about 0.1 degree).
  // Highlight of the aimed E target (fx/highlight.js): colour linear, unaffected by exposure; fill and
  // edge opacity; pad in metres around the box; edge bars barPerMetre thick per metre of distance
  // (about 3 px at 1080p), at least barMin metres. Toggled with H (main.js), on by default.
  highlight: { color: [1.0, 0.78, 0.35], fillOpacity: 0.12, edgeOpacity: 0.9, pad: 0.05, barPerMetre: 0.0035, barMin: 0.012 },
  pick: { range: 45, behindHit: 0.5, behindPane: 0, moveEpsilon: 0.005, turnCos: 0.999998 },
  // Lectern (world/lectern.js) and the E prompt: the player must be within `range` metres (3D, to
  // `aimHeight`) and look within the cone whose cosine is `lookCos` (about 28 degrees). plinth: the side of
  // the plain stand drawn when a period's lectern model cannot be loaded.
  // spots (owner, 2026-12-17: inside, as every historical lectern stood; research/topics/lecterns.md):
  // church id -> { at: [x, z] church-local, yaw } (yaw 0: the reader stands west of the desk, facing
  // east). Early Christian: a second ambo across the nave from the church's own (paired ambos);
  // Byzantine: on the south kliros before the templon; Pre-Romanesque: before the choir (St Gall);
  // Romanesque: in the monks' choir between the stalls; Gothic: the eagle at the west end of the
  // choir, inside the screen; Renaissance: a choir lectern under the dome; Baroque: in the sanctuary
  // behind the communion rail; Rus': in the middle of the nave before the iconostasis. maxFloor: the
  // highest floor (a raised choir, a step) it may stand on; envSize, envHeight: the cube capture of
  // the baked church that lights it (as the clergy's).
  lectern: {
    range: 4, lookCos: 0.88, aimHeight: 1.0, plinth: 0.9,
    spots: {
      early_christian: { at: [38.5, 3.6], yaw: 0 },
      byzantine: { at: [18.8, 3.2], yaw: 0 },
      pre_romanesque: { at: [29.6, 2.0], yaw: 0 },
      romanesque: { at: [44.0, 0], yaw: 0 },
      gothic: { at: [72.6, 0], yaw: 0 },
      renaissance: { at: [36.0, 0], yaw: 0 },
      baroque: { at: [47.0, 2.8], yaw: 0 },
      neoclassical: { at: [29.4, 2.6], yaw: 0 },
      russian_orthodox: { at: [12.5, 0], yaw: 0 },
      protestant: { at: [20.2, -1.5], yaw: 0 }, // the precentor's desk in the dooptuin
      // on the platform's south corner; the reader stands behind it and faces the people (modern.md F20)
      modern: { at: [24.6, 3.0], yaw: Math.PI },
    },
    maxFloor: 0.8, envSize: 32, envHeight: 1.2,
  },
  // The book on each lectern (world/book.js, sim/book.js) and the camera's lean over it. page: one
  // page in metres [along the desk's slope, across]; block: the page block's thickness. lean: seconds
  // the camera takes to lean in or back. cover: the share of the screen's width the open book fills
  // when leaned in (the overlay's book is laid over it); minDist and maxDist bound the eye's distance.
  book: { page: [0.34, 0.25], block: 0.022, lean: 0.75, cover: 0.62, minDist: 0.32, maxDist: 0.9 },
  // Period surroundings (sim/surroundings.js, world/surroundings.js). trunkRadius: base trunk radius in
  // metres per tree species (drawn and collided; scaled by each tree's scale), so a tree's collider
  // is a square of half-width trunkRadius * scale around the trunk. columnRadius: drawn radius of a
  // portico or loggia column (the column collider's half-width); colonnetteRadius: a cloister
  // colonnette's. cloisterParapet: the cloister's low garth wall, height and thickness in metres.
  surroundings: {
    trunkRadius: { cypress: 0.24, pine: 0.34, olive: 0.32, lime: 0.34, oak: 0.44, birch: 0.2, spruce: 0.3, apple: 0.18, pear: 0.18, quince: 0.16, medlar: 0.16, walnut: 0.36 },
    columnRadius: 0.2,
    colonnetteRadius: 0.16,
    cloisterParapet: { height: 1.0, thickness: 0.5 },
    // the Renaissance canons' cloister: walk: its width; wall, parapet: the low wall's thickness and height;
    // span: a bay; spring: where the arches start; floor, eaves: of the upper loggia, above the ground;
    // rangeH: the houses round it; door: the way in
    canonsCloister: { walk: 3.3, wall: 0.5, parapet: 0.7, columnRadius: 0.17, arch: 0.42, span: 2.9, spring: 3.05, floor: 5.0, eaves: 8.0, rangeH: 9.4, door: { w: 2.4, h: 2.7 } },
    cloisterArch: { span: 2.15, spring: 2.3, outerSpring: 3.2, eaves: 3.5, thickness: 0.36 },
  },
  // Grass (sim/grass.js, world/grass.js): five-bladed tufts on the open ground. half, cell: the
  // blocked-ground grid, metres from the origin and per cell; margin: metres added round buildings,
  // walls, props, the piazza and the road; churchLift: a church surface higher than this above the
  // ground (a floor, a step, a roof seen from above) keeps grass off the cell below it (the Early
  // Christian atrium paving lies 2 cm up; no floor lies flush with the apron, which would bake
  // black); clear: grass starts this many metres from what blocks it and is full from the second.
  // tile: metres per square tile; radius: tiles whose centre is within this of the eye are drawn;
  // near, minShare: a tile draws all its tufts within `near` metres, then a share falling as
  // (near / d)^2, at least minShare (sim/grass.js tileShare); buildPerFrame: tiles built in one
  // frame at most, nearest first; spacing: metres between candidate tufts (touch screens:
  // touchSpacing, about half as many). Per theme (sim/surroundings.js `theme`): cover (0 to 1),
  // clearing: patchiness thresholds (bare below the first), height (metres, typical), dry (share of
  // straw), and linear albedos of a green tuft's foot and tip, a dry tuft's tip, and the turf: the
  // ground's albedo where grass grows fully (the ground and the church aprons are tinted toward it by
  // how grassy each cell is, so a meadow reads beyond the tufts' radius). bladeWidth: metres at a
  // blade's foot. ao: the sky a
  // tuft's foot and tip see (the blades shade each other). translucency: sunlight through a blade
  // seen against the sun, per unit of sun and albedo.
  grass: {
    half: 256, cell: 0.5, margin: 0.3, churchLift: 0.01, clear: [0.4, 1.6],
    tile: 16, radius: 60, near: 16, minShare: 0.08, spacing: 0.18, touchSpacing: 0.28, buildPerFrame: 4,
    ao: [0.35, 0.85], translucency: 0.15, bladeWidth: 0.016,
    themes: {
      temperate: { cover: 0.85, clearing: [0.22, 0.5], height: 0.34, dry: 0.2, foot: [0.02, 0.03, 0.012], tip: [0.085, 0.12, 0.04], dryTip: [0.2, 0.17, 0.085], turf: [0.07, 0.085, 0.038], seed: 1 },
      mediterranean: { cover: 0.65, clearing: [0.3, 0.6], height: 0.28, dry: 0.55, foot: [0.03, 0.034, 0.015], tip: [0.12, 0.135, 0.055], dryTip: [0.26, 0.21, 0.11], turf: [0.115, 0.11, 0.062], seed: 2 },
      northern: { cover: 0.9, clearing: [0.2, 0.45], height: 0.38, dry: 0.15, foot: [0.018, 0.03, 0.012], tip: [0.08, 0.115, 0.04], dryTip: [0.18, 0.16, 0.085], turf: [0.066, 0.082, 0.038], seed: 3 },
    },
  },
  // Wind (fx/wind.js): grass and leaves sway along `direction` (x, z) in waves `wavelength` metres
  // long at `speed`; a grass tip moves up to `grassSway` times its height. Trees sway at `treeRate`
  // of the grass's speed, their top up to `treeBend` times the tree's height (less lower down, with
  // the square of the height); leaves flutter up to `flutter` metres at `flutterSpeed` (radians/s).
  wind: {
    direction: [0.8, 0.5], speed: 1.6, wavelength: 25, grassSway: 0.18,
    treeRate: 0.55, treeBend: 0.012, flutter: 0.013, flutterSpeed: 4.2,
  },
  // Card trees (world/trees.js; models/trees/, built by tools/blender/trees.py) in place of the
  // procedural ones. height: metres of each species at a placement's scale 1 (the models are drawn
  // at their own size, models/trees/manifest.json). lod: distances (m) from the eye where a tree
  // switches to its next, coarser model (the levels differ in leaf size, brightness and outline, so
  // full detail reaches far: all of it costs about 1 ms on an M1 Pro); fade: metres over which a
  // switch dissolves one model into the other; moved: metres the eye moves before the trees pick again.
  // Leaves (after arhitekt's walk): their normal is half the card's and half the crown's, a
  // direction out of the crown ellipsoid (manifest `crown`), so a crown shades as one round body;
  // ao: sky light on the crown's underside / inside (0) up to its top / outside (1), [min, 1];
  // skyFill: the leaves' sky light against the open ground's (a crown takes sky from every side);
  // leafGain: leaf colour factor per species (the spruce's atlas is about a third as bright as the
  // others, linear green 0.02);
  // translucency: share of the sun that glows through a leaf seen against it; tint: [min, max] of
  // a tree's random brightness; alphaMip: how much a card's cut-out alpha grows per mip level, so
  // far crowns do not thin out (the mips average the alpha down below the cut); edge: a card fades
  // out as it turns edge-on to the eye, between these cosines of the angle between its normal and the
  // eye (gone below the first): edge-on cards are bright slivers; through: share of its lit side's
  // sun a leaf shows when seen from its shaded side; shadowLift: metres toward the sun where a leaf
  // looks up its shadow (see world/trees.js).
  trees: {
    height: { oak: 10, lime: 11, cypress: 10, pine: 11, olive: 5.5, spruce: 14, birch: 12, apple: 4.8, pear: 6.5, quince: 3.8, medlar: 4.2, walnut: 9 },
    card: { apple: "oak", pear: "lime", quince: "oak", medlar: "oak", walnut: "oak" },
    lod: [150, 300],
    fade: 30,
    moved: 1,
    ao: { underside: 0.6, inside: 0.7 },
    skyFill: 1.6,
    leafGain: { spruce: 2.2 },
    translucency: 0.25,
    tint: [0.86, 1.14],
    alphaMip: 0.25,
    edge: [0.1, 0.3],
    through: 0.6, shadowLift: 0.3,
  },
  // Stained glass (fx/glasslight.js). Radiances are linear, in bake-sun units like the lightmaps, and
  // are seen through the tone-mapping exposure (Gothic inside 51.6, outside 6).
  // minSunY: no patch or shaft below this sun height (sunDir.y), so nothing runs off toward infinity.
  // patchIntensity: floor patch radiance per unit of glass colour (linear texture), sun strength and
  // cos(incidence on the floor). The physical value would be about floor albedo / pi times the
  // glass's transmittance scaled to luminance 0.3 (the bake's), about 0.2; it is lower so the patches
  // stay coloured at the inside exposure instead of clipping to white (Task 11 report). patchBlur:
  // radians of blur along the beam (the sun's disc is 0.0093; the rest is the glass's scatter).
  // A patch scales the floor's shaded colour by (1 + light), then adds patchAdd times the light.
  // paneGlow: inside, a pane's radiance per unit of glass colour from the sky behind it;
  // paneSunGlow adds this times sun strength and the cosine of the sun on the glass, for the share of
  // the opening the reveal lets the sun through. outsideGlow, outsideSunGlow: the same seen from
  // outside (deep glass in daylight looks dark), plus a Fresnel reflection (reflectF0 at normal
  // incidence) of skyReflect above the horizon and groundReflect below it.
  // Shafts: shaftIntensity per unit of mean glass colour and sun strength, linear light added before
  // tone mapping (fx/glasslight.js; 0.06 as a display-space increment under WebGL, 0.015 matched it in
  // the Gothic nave under WebGPU, 2026-12-10); they fade over
  // shaftFadeLength metres from the glass, are at most shaftMaxLength long, are inset by shaftInset of
  // the window rectangle toward its centre, and stop shaftBoxMargin metres outside the interior boxes.
  // Windows narrower than shaftMinWidth (metres, per church) cast none: in the Gothic's small slanted chapels (1.3 m windows) the
  // interior boxes cut the beams into hard-edged sheets.
  // shaftNearFade, dustNearFade: shafts and dust fade in between these distances from the eye
  // (metres); the shafts' wide range keeps a beam you stand in, or a row of beams beside you, from
  // hazing the view. Shafts also thin out with distance d as exp(-d / shaftFarFade).
  // Dust: dustCount motes, at most dustPerShaft per lit shaft, within dustReach metres of the glass;
  // dustSize metres (drawn at least dustMinPx pixels, dimmer when smaller), drifting dustDrift metres.
  // casterMargin: the invisible shadow caster in each stained opening overlaps the wall by this much;
  // patchLift: patches float this far above the interiors' floor level (the floor flags stand up to
  // about 2 cm proud of it).
  glass: {
    minSunY: 0.05, patchIntensity: 0.015, patchBlur: 0.01, patchAdd: 0.5,
    paneGlow: 0.03, paneSunGlow: 0.03, outsideGlow: 0.003, outsideSunGlow: 0.006,
    skyReflect: [0.06, 0.08, 0.11], groundReflect: [0.012, 0.011, 0.009], reflectF0: 0.06,
    shaftSlabShare: 0.4, shaftSlabNeutral: 0.8, // windows of slab glass (modern): share of the beam, and how far to grey
    shaftIntensity: 0.015, shaftMinWidth: { gothic: 1.4 }, shaftFadeLength: 45, shaftFarFade: 25, shaftMaxLength: 120, shaftInset: 0.12, shaftBoxMargin: 0.05,
    shaftNearFade: [1, 10], dustNearFade: [0.3, 2],
    dustCount: 400, dustPerShaft: 30, dustReach: 40, dustSize: 0.012, dustMinPx: 1.5, dustDrift: 0.3, dustIntensity: 0.08,
    casterMargin: 0.15, patchLift: 0.03,
  },
  // Procedural soundscape (sim/audio.js, fx/sound.js): Web Audio ambience and footsteps, no audio
  // files. interiorMix blends 0 outside -> 1 inside across blendDistance / outsideFade metres and
  // eases with tau seconds. Reverb RT60 scales with the church's interior volume^(1/3).
  audio: {
    masterGain: 0.75,
    windGain: 0.09, windFreq: 340, windQ: 1.4, windLfoHz: 0.14, windLfoDepth: 110,
    roomGain: 0.055, roomFreq: 135, roomQ: 0.9,
    // night crickets outside (fx/sound.js): tone, pulses per second inside a chirp, chirps per second
    cricketGain: 0.012, cricketFreq: 4300, cricketPulseHz: 31, cricketChirpHz: 1.3,
    // landImpact: the least downward speed (m/s) at a landing that plays the landing step (a jump
    // lands at about 4.2; a fall of 0.25 m at 2.5).
    stepGain: 0.24, stepRunBoost: 1.35, landImpact: 2.6, walkStride: 0.75, runStride: 1.55, minMoveSpeed: 0.2,
    blendDistance: 3.0, outsideFade: 1.5, tau: 0.6,
    reverbMin: 1.6, reverbMax: 4.2, reverbWetInside: 0.72, reverbWetOutside: 0.04, reverbK: 0.12,
    musicGainInside: 0.28, musicGainOutside: 0.045, musicFilterOutside: 520, musicFilterInside: 18000, musicGapSeconds: 4.5,
  },
  // Clergy: one standing cleric per church in his period's vestments (world/clergy.js, sim/clergy.js,
  // research/topics/vestments.md). spots: per church id, `at` [x, z] church-local metres and `yaw`
  // (radians; pi/2 faces west, down the nave); the figure stands on the highest collider top of at
  // most maxFloor under that point (a raised sanctuary). radius: half-width of his square walking
  // collider; aimHalfWidth and aimHeight: his label and quiz box. envSize: cube-map face size of the
  // one-time capture of the baked interior around him that lights the figure (no live sun, as the
  // church); envHeight: capture height above his floor. Idle motion (sim/clergy.js idlePose):
  // breathPeriod seconds, breathDepth (chest scale), weight shift every swayPeriod seconds by swayAngle
  // radians and swayShift metres (swaySettle: how long the weight rests on one leg), head turning by
  // headYaw and nodding by headPitch radians over headPeriods seconds.
  // floorDepth: how far his collider reaches into an upper floor he stands on.
  clergy: {
    spots: {
      early_christian: { at: [46.6, -2.3], yaw: Math.PI / 2 },
      byzantine: { at: [23.5, -0.95], yaw: Math.PI / 2 },
      pre_romanesque: { at: [31.6, -1.75], yaw: Math.PI / 2 },
      romanesque: { at: [63.6, -1.9], yaw: Math.PI / 2, maxFloor: 3.5 }, // in the choir over the crypt
      gothic: { at: [91.7, -2.1], yaw: Math.PI / 2 },
      renaissance: { at: [44.1, -3.0], yaw: Math.PI / 2 },
      baroque: { at: [48.6, -2.0], yaw: Math.PI / 2 },
      russian_orthodox: { at: [16.5, -2.75], yaw: Math.PI / 2 },
      protestant: { at: [19.9, 1.4], yaw: Math.PI / 2 },
      modern: { at: [27.6, 2.6], yaw: Math.PI / 2 }, // on the window side: the north side left his face dark
      neoclassical: { at: [30.6, -2.2], yaw: Math.PI / 2 },
    },
    // models: period id -> a built figure (tools/blender/build_cleric.py) used instead of the procedural one
    models: {
      early_christian: "models/clergy/early_christian.glb", byzantine: "models/clergy/byzantine.glb",
      pre_romanesque: "models/clergy/pre_romanesque.glb", romanesque: "models/clergy/romanesque.glb",
      gothic: "models/clergy/gothic.glb", renaissance: "models/clergy/renaissance.glb", baroque: "models/clergy/baroque.glb",
      russian_orthodox: "models/clergy/russian_orthodox.glb", protestant: "models/clergy/protestant.glb",
      modern: "models/clergy/modern.glb", neoclassical: "models/clergy/neoclassical.glb",
    },
    maxFloor: 0.8, radius: 0.32, aimHalfWidth: 0.36, aimHeight: 1.9, floorDepth: 0.2,
    envSize: 32, envHeight: 1.2,
    idle: {
      breathPeriod: 4.8, breathDepth: 0.012,
      swayPeriod: 13, swayAngle: 0.012, swayShift: 0.014, swaySettle: 2.5,
      headYaw: 0.07, headPitch: 0.025, headPeriods: [17, 7.3],
    },
  },
  // Lay people (sim/people.js, world/clergy.js createPerson): per church, a built model
  // (tools/people_build/build_people.py) at a church-local [x, z]; yaw -PI/2 faces east, to the altar. In the Gothic nave
  // the men are in front and the women behind (research/topics/lay-people.md F9); the middle stays open to walk.
  people: {
    spots: {
      gothic: [
        { id: "kneeling-man", at: [65.35, -2.75], yaw: -1.6, kneels: true },
        { id: "old-man", at: [45.6, 2.5], yaw: -1.5 },
        { id: "craftsman", at: [43.6, -2.4], yaw: -1.68 },
        { id: "widow", at: [37.2, -3.1], yaw: -1.62 },
        { id: "kneeling-woman", at: [36.1, 2.3], yaw: -1.5, kneels: true },
      ],
    },
    folder: "models/people",
    maxFloor: 0.8, radius: 0.3, aimHalfWidth: 0.34, aimHeight: 1.8, floorDepth: 0.2,
    light: 1.5, // on the captured light: dyed wool and faces turned from the windows read too dark without it
    kneelBack: 0.4, kneelHeight: 1.35,
    paving: 0.02, // the flags lie this far above the floor the colliders know
    shadow: 0.7, shadowWidth: 1.3,
    idle: { breathDepth: 0.01, headYaw: 0.04, swayShift: 0.008, swayAngle: 0.007 },
  },
};
