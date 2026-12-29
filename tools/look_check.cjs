// Look check: a fixed list of named views -> one 1920x1080 PNG each, the frame time inside the
// Gothic nave, and the download size of each church. Prints `OK` only when the budgets pass.
// Usage: NODE_PATH=... node tools/look_check.cjs <base url> <out dir> [view pattern]
//   <base url>: the served page, e.g. http://localhost:8200/ (the views add ?debug&... themselves;
//     parameters in it are kept, e.g. http://localhost:8200/?preview shoots the --preview builds)
//   [view pattern]: a regular expression; only views whose name matches are shot (the budgets are
//   always measured).
//
// Budgets (global constraints):
// - Each church's download (models/<id>/: glb, lightmaps, glass textures, manifest) at most 8 MB.
//   Counted as the files git would ship: tracked plus untracked-but-not-ignored files under
//   models/<id>/ (`git ls-files -co --exclude-standard`), so build leftovers that .gitignore
//   excludes (models/*/plain/, .textures/, .exr) are not counted.
// - Median frame time at most 20 ms at 1920x1080 (device pixel ratio 1) inside the Gothic nave at
//   hour 13. Method: a second Chrome with vsync and the frame-rate limit off
//   (--disable-gpu-vsync --disable-frame-rate-limit), so requestAnimationFrame runs as fast as the
//   GPU and the compositor allow instead of at the 60 Hz display rate. The deltas between rAF
//   callbacks over 5 s (after a 2 s warm-up) are the frame times; their median is one of the three
//   numbers that are gated (below).
//   Chrome's GPU process applies back-pressure (at most a frame or two in flight), so a GPU-bound
//   frame shows up in the rAF interval. Two more measurements are gated: (a) the same with the
//   sun's shadow map re-rendered every frame (the worst case; normally it re-renders only when the
//   set of churches it covers changes, sim/shadow.js); (c) the GPU time of one frame from the
//   renderer's timestamp queries (?debug&gputime: WebGPURenderer's trackTimestamp) when the browser
//   exposes them. Printed only, not gated: (b) 30 back-to-back renders closed by waiting for the GPU
//   (WebGPU: queue.onSubmittedWorkDone; WebGL2: a 1x1 readPixels), divided by 30, with the page's
//   own loop stopped (the GPU timer then runs with it stopped too).
//   The gated number is the largest of the rAF median, the shadow-every-frame median and the GPU
//   timer median (when available): the rAF interval alone can under-report GPU time. A rAF median
//   at the 60 Hz interval means vsync was not disabled, and fails the check (no measurement).
//
// Pixel statistics: for every shot the fraction of crushed-black pixels (all channels below 8/255)
// and of blown pixels of the 3D view, and the mean luma. AgX rolls highlights off toward about
// 245/255 instead of clipping at 255, so "blown" is all channels above 230/255, the top of its
// shoulder where texture is gone (Task 14 fix round 1: the doorway looking out at exposure 56, with
// sky and road washed out, has 10.7% such pixels; at the outside exposure, 0%). Doorway
// frames (names *_door_*, looking in, and *_doorout_*, looking out at the sunlit road) fail the
// check when more than DOOR_MAX_BLOWN is blown or more than DOOR_MAX_BLACK is black (Review
// Focus 3, ruling R22).
// FRAME_CHURCH=romanesque (environment) measures the frame time in the Romanesque nave instead (same
// place as the rom_nave views, at the fixed sun), e.g. to compare its lighting modes; the budget is
// still gated. FRAME_CHURCH=renaissance measures it from the Renaissance crossing looking into the
// north transept, at its side altars' candles (the church with the most candle lights).
// macOS only (the Chrome flags use ANGLE on Metal); needs a git checkout (asset bytes via git ls-files).
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");
const { chromium } = require("playwright");

const [BASE, OUT, PATTERN] = process.argv.slice(2);
if (!BASE || !OUT) {
  console.error("usage: node tools/look_check.cjs <base url> <out dir> [view pattern]");
  process.exit(2);
}
const ROOT = path.resolve(__dirname, "..");
const W = 1920, H = 1080;
const FRAME_BUDGET_MS = 20;
const ASSET_BUDGET = 8 * 1024 * 1024;
const DOOR_MAX_BLACK = 0.15;
const DOOR_MAX_BLOWN = 0.02;
// --enable-unsafe-webgpu: WebGPU in a headless Chrome, with timestamp queries (the GPU time below)
const CHROME_ARGS = ["--use-angle=metal", "--enable-gpu", "--enable-unsafe-webgpu"];

// One map per period (src/world/periods.json, then src/world/periods/<id>.json). A church's view
// loads its period (?period=<id>) and uses that map's world coordinates:
// world = church-local + (pos[0], 0, pos[1]).
const world = (rel) => JSON.parse(fs.readFileSync(path.join(ROOT, "src/world", rel), "utf8"));
const PERIODS = world("periods.json").periods.filter((p) => !p.planned).map((p) => ({ ...p, layout: world(p.layout) }));
const CHURCHES = PERIODS.flatMap((p) => p.layout.churches.map((c) => ({ ...c, period: p.id })));
const church = (id) => {
  const c = CHURCHES.find((k) => k.id === id);
  if (!c) throw new Error(`no church "${id}" in any period layout`);
  return c;
};
const R = church("romanesque"), G = church("gothic"), E = church("early_christian");
const B = church("byzantine"), N = church("renaissance"), P = church("pre_romanesque"), K = church("baroque"), RU = church("russian_orthodox"), MO = church("modern");
const NC = church("neoclassical");
const v = (...n) => n.map((x) => Math.round(x * 100) / 100).join(",");
// Camera at church-local (x, y, z) looking at local (tx, ty, tz), in that church's period.
const local = (c, x, y, z, tx, ty, tz) =>
  `period=${c.period}&view=${v(x + c.pos[0], y, z + c.pos[1], tx + c.pos[0], ty, tz + c.pos[1])}`;
const EYE = 1.65;
// A period's start pose (its layout's start), looking at its first church's west front.
const fromStart = (p) => {
  const [sx, sz] = p.layout.start.pos;
  const [cx, cz] = p.layout.churches[0].pos;
  return `period=${p.id}&view=${v(sx, EYE, sz, cx + 10, 8, cz)}`;
};
const GOT_PERIOD = PERIODS.find((p) => p.id === G.period);
const FRAME_VIEW = process.env.FRAME_CHURCH === "romanesque" ? local(R, 5, EYE, 0, 35, 4, 0)
  : process.env.FRAME_CHURCH === "pre_romanesque" ? `${local(P, 13, EYE, 0, 40, 6, 0)}&hour=13`
  : process.env.FRAME_CHURCH === "renaissance" ? `${local(N, 36, EYE, -2, 36, 3, -18)}&hour=13`
  : `${local(G, 20, EYE, 0, 56, 10, 0)}&hour=13`;

const VIEWS = [
  // The start screen: no period chosen yet (a fresh browser profile, no ?period=).
  ["start_screen", "hour=13"],
  ...PERIODS.map((p) => [`${p.id}_road_start`, `${fromStart(p)}&hour=10`]),
  // South is +z (world); the sunny south-west side, from points clear of the surroundings' houses.
  ["rom_outside_sw", `${local(R, -26, EYE, 34, 22, 9, 0)}&hour=13`],
  ["got_outside_sw", `${local(G, -50, EYE, 42, 34, 24, 0)}&hour=13`],
  ["byz_outside_sw", `${local(B, -16, EYE, 26, 14, 8, 0)}&hour=13`],
  ["ren_outside_sw", `${local(N, -16, EYE, 52, 25, 12, 0)}&hour=13`],
  // The Byzantine naos from the narthex door, the dome from under its south-west pendentive, the
  // templon; the Renaissance nave from the west door, its crossing dome and the sanctuary.
  ["byz_naos", `${local(B, 7, EYE, 0, 30, 4, 0)}&hour=13`],
  ["byz_dome", `${local(B, 10, EYE, 3, 17, 14, 0)}&hour=13`],
  ["byz_templon", `${local(B, 14, EYE, -6, 26, 2, 0)}&hour=13`],
  ["byz_apse", `${local(B, 23, 0.36 + EYE, 1.5, 31, 1.2, 0)}&hour=13`],
  ["byz_outside_ne", `${local(B, 44, EYE, -20, 18, 10, 0)}&hour=13`],
  // Rus' and Muscovy (inside its monastery wall; local z = -Blender y, so the bell tower is at z -17.5):
  // the south-west and north-west from inside the precinct, the east end, the naos from the porch
  // door, the iconostasis, the central drum and dome, the sanctuary through the deacon door, the belfry.
  ["rus_outside_sw", `${local(RU, -24, EYE, 14, 14, 10, 0)}&hour=13`],
  ["rus_outside_nw", `${local(RU, -12, EYE, -30, 12, 10, -6)}&hour=13`],
  ["rus_outside_se", `${local(RU, 48, EYE, 22, 15, 10, 0)}&hour=13`],
  ["rus_naos", `${local(RU, 6.5, EYE, 0, 20, 4, 0)}&hour=13`],
  ["rus_iconostasis", `${local(RU, 9, EYE, 0, 18, 5.5, 0)}&hour=13`],
  ["rus_dome", `${local(RU, 12.5, EYE, 2.5, 15.05, 20, 0)}&hour=13`],
  ["rus_sanctuary", `${local(RU, 20.5, 0.36 + EYE, -3.5, 23, 1.2, 0)}&hour=13`],
  ["rus_belfry", `${local(RU, -10, EYE, -6, 1.5, 12, -17.5)}&hour=13`],
  ["modern_outside_sw", `${local(MO, -26, EYE, 20, 10, 7, 0)}&hour=14.5`],
  ["modern_outside_se", `${local(MO, 50, EYE, 26, 16, 6, 0)}&hour=14.5`],
  ["modern_nave", `${local(MO, 6, EYE, 1.6, 26, 3.4, 0)}&hour=14.5`],
  ["modern_west", `${local(MO, 22, EYE, 1.5, 0, 5, -0.5)}&hour=14.5`],
  ["modern_gallery", `${local(MO, 4.7, 3.8 + EYE, -2, 26, 2, 1)}&hour=14.5`],
  ["modern_sanctuary", `${local(MO, 20, EYE, 0, 30, 3.5, -0.5)}&hour=14.5`],
  ["modern_aisle", `${local(MO, 6, EYE, -11.4, 17, 1.6, -11.6)}&hour=14.5`],
  ...[9, 13, 17].map((h) => [`ren_nave_h${h}`, `${local(N, 1.5, EYE, 0, 50, 5, 0)}&hour=${h}`]),
  ["ren_dome", `${local(N, 30, EYE, -4, 37, 20, 0)}&hour=13`],
  ["ren_sanctuary", `${local(N, 33, EYE, 0, 54, 3, 0)}&hour=13`],
  // The side altars (local z = -Blender y): the north transept's east wall, one altar close up, and the
  // south transept's west wall.
  ["ren_altars_n", `${local(N, 35.0, EYE, -12.4, 42, 2.2, -12.4)}&hour=13`],
  ["ren_altar_close", `${local(N, 39.2, EYE, -9.6, 42, 1.4, -9.6)}&hour=13`],
  ["ren_altar_west_s", `${local(N, 33.6, EYE, 15.0, 30, 1.6, 15.0)}&hour=13`],
  // The Baroque front from the piazza, its south-west side, the nave from the west door, the dome,
  // a chapel, the transept and the sanctuary, and the brick east end.
  ["bar_front", `${local(K, -34, EYE + 8, 0, 0, 14, 0)}&hour=13`],
  ["bar_outside_sw", `${local(K, -24, EYE, 22, 22, 12, -4)}&hour=13`],
  ["bar_outside_ne", `${local(K, 68, EYE, -18, 36, 14, 0)}&hour=13`],
  ...[9, 13, 17].map((h) => [`bar_nave_h${h}`, `${local(K, -0.5, EYE, 0, 40, 8, 0)}&hour=${h}`]),
  ["bar_dome", `${local(K, 30, EYE, 4, 32, 30, 0)}&hour=13`],
  ["bar_chapel", `${local(K, 10.5, EYE, -6, 10.5, 4, -13)}&hour=13`],
  ["bar_transept", `${local(K, 32, EYE, -2, 32, 6, 13)}&hour=13`],
  ["bar_sanctuary", `${local(K, 30, EYE, 0, 55, 5, 0)}&hour=13`],
  // Neoclassical: the front from its square, the side, the rotunda from the door, the dome, the chancel.
  ["neo_front", `${local(NC, -45, EYE, 0, 0, 10, 0)}&hour=13`],
  ["neo_outside_sw", `${local(NC, -32, EYE, 26, 12, 9, 0)}&hour=13`],
  ["neo_rotunda", `${local(NC, 8.5, 0.75 + EYE, 0, 34, 8, 0)}&hour=13`],
  ["neo_dome", `${local(NC, 14, 0.75 + EYE, 4, 21.2, 25, 0)}&hour=13`],
  ["neo_chancel", `${local(NC, 26, 0.75 + EYE, 0, 43, 4, 0)}&hour=13`],
  ...[9, 13, 17].map((h) => [`rom_nave_h${h}`, `${local(R, 5, EYE, 0, 35, 4, 0)}&hour=${h}`]),
  ...[9, 13, 17].map((h) => [`got_nave_h${h}`, `${local(G, 5, EYE, 0, 56, 12, 0)}&hour=${h}`]),
  ["got_apse", `${local(G, 82, EYE, 0, 98, 5, 0)}&hour=13`],
  ["got_transept", `${local(G, 61.5, EYE, 14, 61.5, 14, -22)}&hour=13`],
  ["got_transept_w", `${local(G, 64, EYE, -13, 54, 9, -13)}&hour=13`],
  ["got_transept_e", `${local(G, 59, EYE, 13, 69, 9, 13)}&hour=13`],
  ["got_ambulatory", `${local(G, 90, EYE, -11.4, 102, 5, -7)}&hour=13`],
  ["rom_transept", `${local(R, 47.7, EYE, 12, 47.7, 6, -18)}&hour=13`],
  ["rom_choir_stair", `${local(R, 42, EYE, 0, 64, 6, 0)}&hour=13`],
  ["rom_crypt_in", `${local(R, 50, EYE, 3.9, 58, 2.2, 3.9)}&hour=13`],
  ["rom_transept_chapel", `${local(R, 50.5, EYE, -12.4, 57, 3.6, -12.4)}&hour=13`],
  ["rom_crypt", `${local(R, 55.5, EYE, 3.5, 65, 1.2, -1)}&hour=13`],
  // The Early Christian: from the south-west beyond the atrium, inside the court looking at the
  // front, the nave, the apse, from the sanctuary floor (0.43 m up) looking west and from the ambo
  // platform (1.5 m up, north side) looking across the nave.
  ["ec_outside_sw", `${local(E, -12, EYE, 28, 20, 8, 0)}&hour=13`],
  ["ec_atrium", `${local(E, -22, EYE, 7, 0, 6, 0)}&hour=13`],
  ...[9, 13, 17].map((h) => [`ec_nave_h${h}`, `${local(E, 4, EYE, 0, 52, 6, 0)}&hour=${h}`]),
  ["ec_apse", `${local(E, 40, EYE, 0, 52, 5, 0)}&hour=13`],
  ["ec_sanctuary_west", `${local(E, 50.3, 0.43 + EYE, 0, 0, 3, 0)}&hour=13`],
  ["ec_ambo", `${local(E, 38.2, 1.5 + EYE, -3.6, 38.2, 1.0, 8)}&hour=13`],
  // The Pre-Romanesque palace chapel (octagon centre x 20; gallery floor 8, throne in the west gallery):
  // from the south-west, the octagon from its west arch, the dome from below, the ambulatory, the
  // gallery across the octagon, the chancel screen, from the throne looking east, the west block.
  ["pre_outside_sw", `${local(P, -44, EYE, 22, 18, 10, 0)}&hour=13`],
  ["pre_octagon", `${local(P, 13, EYE, 0, 40, 4, 0)}&hour=13`],
  ["pre_dome", `${local(P, 26, EYE, 2, 19, 20, 0)}&hour=13`],
  ["pre_ambulatory", `${local(P, 20, EYE, 11, 31, 3, 6)}&hour=13`],
  ["pre_gallery", `${local(P, 20, 8 + EYE, -11.2, 20, 7, 11)}&hour=13`],
  ["pre_chancel", `${local(P, 30, EYE, 0, 40, 2, 0)}&hour=13`],
  ["pre_throne", `${local(P, 10.2, 8.9 + EYE, 0, 40, 6, 0)}&hour=13`],
  ["pre_west_block", `${local(P, -14, EYE, -6, 0, 9, 0)}&hour=13`],
  ["rom_apse_candles", `${local(R, 57, 3.3 + EYE, 0, 66, 5.5, 0)}&hour=13`],
  ["got_flyers", `${local(G, 26, 24, 50, 42, 22, 0)}&hour=13`],
  // Gothic upper levels (church-local, three.js z = -Blender y; floor heights from gothic.py): the
  // west wall and its lancets from the nave, along the west gallery (16.6), the north triforium, the
  // north bridge from outside and from on it, down the turret stairwell from its top landing (36),
  // the loft stair from the north aisle.
  ["got_west_inside", `${local(G, 16, EYE, 0, 0, 14, 0)}&hour=13`],
  ["got_gallery", `${local(G, 1.7, 16.6 + EYE, 5.5, 1.7, 17.6, -7)}&hour=13`],
  ["got_triforium", `${local(G, 20, 16.6 + EYE, -8.2, 60, 18, -8.2)}&hour=13`],
  ["got_bridge_out", `${local(G, 26, 3, -27, 9.5, 14, -17.5)}&hour=13`],
  ["got_bridge", `${local(G, 9.8, 16.6 + EYE, -11.5, 9.8, 17.2, -18.8)}&hour=13`],
  ["got_turret_top", `${local(G, 7.6, 36 + EYE, -17.9, 6.8, 34.5, -20.5)}&hour=13`],
  ["got_loft_stair", `${local(G, 62, EYE, -11.5, 64.5, 3, -5.5)}&hour=13`],
  ["panel_open", `${local(G, -17, EYE, -9, 10, 6, 0)}&hour=13&panel=gothic`],
  ["menu_open", `${fromStart(GOT_PERIOD)}&hour=13&timeline`],
  ["quiz_open", `${local(G, 26, 24, 50, 42, 22, 0)}&hour=13&quiz=gothic.flying-buttress`],
];
// Doorway sequences: eye height on the door axis, looking down the nave, at hours 13 and 17 (the
// late sun shines in through the west door).
// x is measured from the church's door plane (manifest door.x; the Renaissance door is at -1.4).
// The Byzantine's last step stands in its naos (x 5 is inside the narthex-naos wall).
const DOOR_XS = [-4, -2, -1, 0, 0.45, 2, 5];
// (a church not built yet into models/ reads its --preview build's manifest)
const doorX = (id) => {
  const dir = ["models", "models-preview"].find((d) => fs.existsSync(path.join(ROOT, d, id, "manifest.json")));
  return JSON.parse(fs.readFileSync(path.join(ROOT, dir ?? "models", id, "manifest.json"), "utf8")).door.x;
};
for (const [id, c, tx, ty, xs] of [["rom", R, 40, 3], ["got", G, 68, 9], ["ec", E, 50, 5], ["byz", B, 30, 4, [-4, -2, -1, 0, 0.45, 2, 7]], ["ren", N, 50, 5], ["pre", P, 30, 3], ["bar", K, 40, 6],
                                 ["rus", RU, 30, 4, [-4, -2, -1, 0, 0.45, 2, 7]]]) {
  const d = doorX(c.id);
  for (const h of [13, 17]) {
    for (const x of xs || DOOR_XS) {
      VIEWS.push([`${id}_door_h${h}_x${x}`, `${local(c, d + x, EYE, 0, tx, ty, 0)}&hour=${h}`]);
    }
  }
  // Looking out of the door passage and the porch at the sunlit road (west), hour 13.
  for (const x of [0.45, -2]) {
    VIEWS.push([`${id}_doorout_h13_x${x}`, `${local(c, d + x, EYE, 0, -40, 1.2, 0)}&hour=13`]);
  }
}
// The Gothic's side portals (into the tower halls, local z = -12 north, +12 south): the same
// doorway sequences on each portal's axis, looking east through the hall and its arch down the
// aisle (the south one also at 17), and looking out; then the west front with all three portals
// from the path, each side portal close up, and the hall from the aisle looking out (not gated).
for (const [side, z, hours] of [["n", -12, [13]], ["s", 12, [13, 17]]]) {
  for (const h of hours) {
    for (const x of DOOR_XS) {
      VIEWS.push([`got_side_${side}_door_h${h}_x${x}`, `${local(G, x, EYE, z, 68, 5, z * 0.95)}&hour=${h}`]);
    }
  }
  for (const x of [0.45, -2]) {
    VIEWS.push([`got_side_${side}_doorout_h13_x${x}`, `${local(G, x, EYE, z, -40, 1.2, z)}&hour=13`]);
  }
  VIEWS.push([`got_side_${side}_close`, `${local(G, -8, EYE, z, 5, 3.5, z)}&hour=13`]);
  VIEWS.push([`got_side_${side}_hall_out`, `${local(G, 13, EYE, z * 0.95, -20, 2, z)}&hour=13`]);
}
VIEWS.push(["got_portals", `${local(G, -32, EYE, 0, 0, 7, 0)}&hour=13`]);

// Parameters already in the base URL (e.g. ?preview) are kept after the view's own.
function url(query) {
  const u = new URL(BASE);
  const extra = u.search.slice(1);
  u.search = `?debug&${query}${extra ? `&${extra}` : ""}`;
  return u.href;
}

// Wait until the page runs (the start screen has no churches) and every church within the stream load radius has settled
// (loaded, or failed / placeholder), then let the exposure, shadows and glass settle.
async function ready(page) {
  await page.waitForFunction(() => window.game && window.game.churches, null, { timeout: 20000 });
  await page.waitForFunction(() => {
    const g = window.game;
    const cam = g.camera.position;
    return g.churches.all().every((c) => {
      const d = Math.hypot(c.placement.pos[0] - cam.x, c.placement.pos[1] - cam.z);
      return d > 250 || ["loaded", "failed", "placeholder"].includes(c.status);
    });
  }, null, { timeout: 60000, polling: 200 });
  // The start veil lifts only after the shader warm-up, which can outlast the load (a shot taken while
  // it fades reads as a dark frame); the wait below covers its fade (TUNING.veil.fade).
  await page.waitForFunction(() => document.getElementById("veil")?.classList.contains("lifted") ?? true,
    null, { timeout: 30000, polling: 100 });
  await page.waitForTimeout(1500);
}

// Fraction of crushed-black and blown pixels, decoded in a blank page (2D canvas), on a 1/4 scale.
async function pixelStats(decoder, png) {
  return decoder.evaluate(async (b64) => {
    const img = new Image();
    img.src = `data:image/png;base64,${b64}`;
    await img.decode();
    const w = img.width >> 2, h = img.height >> 2;
    const c = document.createElement("canvas");
    c.width = w; c.height = h;
    const ctx = c.getContext("2d");
    ctx.drawImage(img, 0, 0, w, h);
    const d = ctx.getImageData(0, 0, w, h).data;
    let black = 0, blown = 0, sum = 0;
    for (let i = 0; i < d.length; i += 4) {
      const r = d[i], g = d[i + 1], bl = d[i + 2];
      if (r < 8 && g < 8 && bl < 8) black++;
      if (r > 230 && g > 230 && bl > 230) blown++;
      sum += 0.2126 * r + 0.7152 * g + 0.0722 * bl;
    }
    const n = d.length / 4;
    return { black: black / n, blown: blown / n, mean: sum / n / 255 };
  }, png.toString("base64"));
}

function assetBytes(id) {
  const out = execFileSync("git", ["ls-files", "-co", "--exclude-standard", "-z", `models/${id}`], { cwd: ROOT });
  const files = out.toString("utf8").split("\0").filter(Boolean);
  let total = 0;
  for (const f of files) {
    const full = path.join(ROOT, f);
    if (fs.existsSync(full)) total += fs.statSync(full).size;
  }
  return { files: files.length, total };
}

const median = (a) => {
  const s = [...a].sort((x, y) => x - y);
  return s.length % 2 ? s[(s.length - 1) / 2] : (s[s.length / 2 - 1] + s[s.length / 2]) / 2;
};
const pct = (a, q) => [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(q * a.length))];

async function frameTime() {
  const b = await chromium.launch({
    channel: "chrome",
    args: [...CHROME_ARGS, "--disable-gpu-vsync", "--disable-frame-rate-limit"],
  });
  try {
    const page = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto(url(`${FRAME_VIEW}&gputime`));
    await ready(page);
    const info = await page.evaluate(async () => {
      const THREE = await import("three");
      const r = window.game.renderer;
      const be = r.backend;
      const size = r.getDrawingBufferSize(new THREE.Vector2());
      let gpu, timer;
      if (be.isWebGPUBackend) {
        const a = be.device.adapterInfo || {};
        gpu = `WebGPU: ${[a.vendor, a.architecture, a.description].filter(Boolean).join(" ") || "adapter"}`;
        timer = be.trackTimestamp;
      } else {
        const gl = be.gl;
        const dbg = gl.getExtension("WEBGL_debug_renderer_info");
        gpu = `WebGL2: ${dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER)}`;
        timer = be.trackTimestamp;
      }
      return { gpu, size: [size.x, size.y], calls: r.info.render.drawCalls ?? r.info.render.calls, triangles: r.info.render.triangles, timer };
    });
    // rAF deltas over `ms` after `warm` ms; with `shadows`, the shadow map re-renders every frame.
    const rafDeltas = (shadows) => page.evaluate(({ warm, ms, shadows }) => new Promise((done) => {
      const t = [];
      const start = performance.now();
      const tick = (now) => {
        if (shadows) window.game.sunlight.light.shadow.needsUpdate = true;
        if (now - start > warm) t.push(now);
        if (now - start < warm + ms) requestAnimationFrame(tick);
        else done(t.slice(1).map((x, i) => x - t[i]));
      };
      requestAnimationFrame(tick);
    }), { warm: 2000, ms: 5000, shadows });
    const normal = await rafDeltas(false);
    const worst = await rafDeltas(true);
    // Back-to-back renders, closed by waiting until the GPU has finished them. The page's own loop
    // stops first (it does not start again): while it runs, WebGPU's onSubmittedWorkDone also waits
    // for the loop's frames (about 600 ms on an M1 Pro, 2026-12-10), and a WebGL timer or readPixels
    // can take in the page's frame as well.
    const sync = await page.evaluate(async () => {
      const { renderer, scene, camera } = window.game;
      renderer.setAnimationLoop(null);
      await new Promise((r) => setTimeout(r, 200));
      const be = renderer.backend;
      const finish = be.isWebGPUBackend ? () => be.device.queue.onSubmittedWorkDone()
        : () => be.gl.readPixels(0, 0, 1, 1, be.gl.RGBA, be.gl.UNSIGNED_BYTE, new Uint8Array(4));
      const run = async (n) => {
        const t0 = performance.now();
        for (let i = 0; i < n; i++) renderer.render(scene, camera);
        await finish();
        return (performance.now() - t0) / n;
      };
      await run(5);
      return [await run(30), await run(30), await run(30)];
    });
    // GPU time of one frame from the renderer's timestamp queries (?debug&gputime), if the browser
    // exposes them: every pass of the frame (shadow map when due, scene, tone mapping).
    let gpuMs = null;
    if (info.timer) {
      gpuMs = await page.evaluate(async () => {
        const { renderer, scene, camera } = window.game;
        const res = [];
        await renderer.resolveTimestampsAsync("render");
        for (let i = 0; i < 60; i++) {
          renderer.render(scene, camera);
          const ms = await renderer.resolveTimestampsAsync("render");
          if (ms > 0) res.push(ms);
        }
        return res.length ? res : null;
      });
    }
    return { info, normal, worst, sync, gpuMs, errors };
  } finally {
    await b.close();
  }
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  let bad = false;
  const re = PATTERN ? new RegExp(PATTERN) : null;
  const views = VIEWS.filter(([name]) => !re || re.test(name));

  const b = await chromium.launch({ channel: "chrome", args: CHROME_ARGS });
  const decoder = await b.newPage();
  for (const [name, query] of views) {
    const page = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
    page.on("console", (m) => { if (m.type() === "error") (bad = true), console.log(`  ${name} console error:`, m.text().slice(0, 300)); });
    page.on("pageerror", (e) => ((bad = true), console.log(`  ${name} pageerror:`, e.message)));
    try {
      await page.goto(url(query));
      await ready(page);
      const exposure = await page.evaluate(() => window.game.renderer.toneMappingExposure);
      const png = await page.screenshot({ path: path.join(OUT, `${name}.png`) });
      const s = await pixelStats(decoder, png);
      let flag = "";
      const door = name.includes("_door_") || name.includes("_doorout_");
      if (door && (s.black > DOOR_MAX_BLACK || s.blown > DOOR_MAX_BLOWN)) {
        bad = true;
        flag = "  <- doorway frame crushed or blown";
      }
      console.log(`${name.padEnd(24)} exposure ${exposure.toFixed(1).padStart(6)}  mean ${s.mean.toFixed(3)}  black ${(s.black * 100).toFixed(1).padStart(5)}%  blown ${(s.blown * 100).toFixed(1).padStart(5)}%${flag}`);
    } catch (e) {
      bad = true;
      console.log(`${name}: FAILED ${e.message.split("\n")[0]}`);
    }
    await page.close();
  }
  await b.close();

  for (const c of CHURCHES) {
    const a = assetBytes(c.id);
    // reported, not gated (owner, 2026-12-02: no size limit until an optimisation pass)
    console.log(`assets ${c.id}: ${a.total} bytes (${(a.total / 1048576).toFixed(2)} MB, ${a.files} files; ` +
      `${a.total <= ASSET_BUDGET ? "within" : "over"} the former 8 MB budget)`);
  }

  const f = await frameTime();
  if (f.errors.length) (bad = true), console.log("frame-time page errors:", f.errors.join("; "));
  console.log(`frame time view: ${FRAME_VIEW}`);
  console.log(`frame time: ${f.info.gpu}, drawing buffer ${f.info.size.join("x")}, ${f.info.calls} draw calls, ${f.info.triangles} triangles`);
  const med = median(f.normal);
  const capped = Math.abs(med - 1000 / 60) < 0.4;
  console.log(`frame time (rAF, vsync off, ${f.normal.length} frames): median ${med.toFixed(2)} ms, p95 ${pct(f.normal, 0.95).toFixed(2)} ms`);
  const worstMed = median(f.worst);
  console.log(`frame time, shadow map every frame: median ${worstMed.toFixed(2)} ms, p95 ${pct(f.worst, 0.95).toFixed(2)} ms`);
  console.log(`frame time, 30 renders + GPU sync (not gated): ${f.sync.map((x) => x.toFixed(2)).join(", ")} ms`);
  const gpuMed = f.gpuMs ? median(f.gpuMs) : null;
  console.log(`frame time, GPU timer query: ${gpuMed !== null ? `median ${gpuMed.toFixed(2)} ms` : "not available"}`);
  const gated = Math.max(med, worstMed, gpuMed ?? 0);
  console.log(`frame time (gated: largest of rAF, shadow-every-frame and GPU timer medians): ${gated.toFixed(2)} ms <= ${FRAME_BUDGET_MS} ms?`);
  if (capped) bad = true, console.log("frame time not measured: the rAF median sits at the 60 Hz interval (vsync was not disabled)");
  if (!(gated <= FRAME_BUDGET_MS)) bad = true, console.log(`frame time over budget: ${gated.toFixed(2)} > ${FRAME_BUDGET_MS} ms`);

  console.log(bad ? "FAIL" : "OK");
  process.exit(bad ? 1 : 0);
})().catch((e) => { console.error(e.message); process.exit(1); });
