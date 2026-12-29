import * as THREE from "three";
// Point lights (candles) shaded only where they reach: registers its light node before the first frame.
import "./fx/pointcull.js";
import { TUNING } from "./tuning.js";
import { createGround } from "./world/ground.js";
import { createSurroundings } from "./world/surroundings.js";
import { createGrass } from "./world/grass.js";
import { createTrees } from "./world/trees.js";
import { advanceWind } from "./fx/wind.js";
import { groundHoles } from "./sim/fulllight.js";
import { createChurches } from "./world/churches.js";
import { LANGS, LANG_CODES } from "./text/index.js";
import { pickLang, nextLang } from "./sim/lang.js";
import { createInput } from "./client/input.js";
import { stepPlayer, look, eyeHeight } from "./sim/player.js";
import { clampHour } from "./sim/sun.js";
import { adapt, approachWeight, exposureZones, eyeZoneKey, zonesKey, zonesTarget } from "./sim/exposure.js";
import { createSunlight, nearestChurch } from "./fx/sunlight.js";
import { createBloom } from "./fx/bloom.js";
import { createGlassLight } from "./fx/glasslight.js";
import { createSound } from "./fx/sound.js";
import { interiorMix, surfaceFor, reverbDecay, createStepTracker, advanceSteps } from "./sim/audio.js";
import { createHud } from "./ui/hud.js";
import { createOverlay } from "./ui/overlay.js";
import { panelContent } from "./ui/panel.js";
import { periodMenu } from "./ui/periods.js";
import { createLectern, lecternReady } from "./world/lectern.js";
import { createReflections } from "./world/reflections.js";
import { createCleric, createPerson } from "./world/clergy.js";
import { clericPlacement, clericId } from "./sim/clergy.js";
import { personPlacement, personId } from "./sim/people.js";
import { createHighlight } from "./fx/highlight.js";
import { entries } from "./sim/timeline.js";
import { pickPeriod, menuEntries, periodSearch, startPose, builtPeriods } from "./sim/period.js";
import { aimedAt } from "./sim/aim.js";
import { pickTarget, raycastBVH, TRI_PANE } from "./sim/pick.js";
import { LABEL_BOXES } from "./sim/labels.js";
import { aabbToWorld } from "./sim/place.js";
import { veilReady, settledFrames, loadingNote } from "./sim/stream.js";
import { fitFov } from "./sim/touch.js";
import { coordsText } from "./sim/coords.js";
import { createQuiz, answer, score, serialize, isAnswered } from "./sim/quiz.js";
import { quizContent } from "./ui/quiz.js";
import { settingsContent } from "./ui/settings.js";
import { creditsContent } from "./ui/credits.js";
import { formatScore } from "./ui/hud.js";
import { registerWorker } from "./client/offline.js";
import { fullscreenOnTap, keepAwake } from "./client/device.js";
import { surroundingsFor } from "./sim/surroundings.js";
import { pickLight, nightState, nightExposure, applyNight, lightSearch } from "./sim/light.js";
import { letteringCredits, LETTERING, bookLettering } from "./sim/lettering.js";
import { bookStyle, bookFrame, fitDistance, lerpPose } from "./sim/book.js";
import { bookSpread, bookVars } from "./ui/book.js";
import { assetCredits, creditSections } from "./sim/credits.js";
import { applyLettering } from "./ui/lettering.js";

const params = new URLSearchParams(location.search);
const debug = params.has("debug");
// ?debug&freeze: animation stands still (candle flicker, clouds, dust, the cleric's idle motion), so
// two renders of the same view can be compared pixel for pixel (the exposure still adapts).
const frozen = debug && params.has("freeze");
// Installable app: the service worker (sw.js) on the published site; locally only with ?sw.
registerWorker(params.has("sw"));
// Language: ?lang=, else the stored choice, else the browser's, else English (sim/lang.js). The L key
// and the settings menu change it at any time (setLang below).
const LANG_KEY = "cathedrals.lang";
let lang = pickLang({
  url: params.get("lang"),
  stored: (() => { try { return localStorage.getItem(LANG_KEY); } catch { return null; } })(),
  browser: navigator.languages || [navigator.language],
}, LANG_CODES);
let TEXT = LANGS[lang].TEXT;
document.documentElement.lang = lang;
// ?preview: the --preview builds (tools/preview.py) in models-preview/, lit live (world/preview.js);
// the page reloads by itself when a new preview build lands, keeping the player where they stood.
const preview = params.has("preview");

// Shows one readable message, replacing the static "Loading..." text of #start and any earlier error.
function showError(text) {
  const start = document.getElementById("start");
  if (start) start.hidden = true;
  document.getElementById("error")?.remove();
  const el = document.createElement("div");
  el.id = "error";
  el.textContent = text;
  el.style.cssText = "position:fixed;top:40%;left:0;right:0;text-align:center;font:18px system-ui,sans-serif;color:#fff;";
  document.body.appendChild(el);
}

async function fetchJson(rel) {
  const res = await fetch(new URL(rel, import.meta.url));
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

// One period at a time, each on its own map. Which one: ?period=, else the last one played
// (localStorage), else none: the start screen asks (sim/period.js pickPeriod). Choosing another
// period later (T menu) reloads the page with ?period= (goToPeriod); the models stay in the HTTP cache.
const PERIOD_KEY = "cathedrals.period";
let periods = null; // the index, src/world/periods.json: [{id, era, stream, layout, planned}] in menu order
let built = null; // the periods that can be loaded (not planned)
try {
  periods = (await fetchJson("./world/periods.json")).periods;
  built = builtPeriods(periods);
} catch (e) {
  console.error("periods.json failed to load:", e.message);
  showError(TEXT.ui.loadError);
}
const periodId = periods ? pickPeriod({
  url: params.get("period"),
  stored: (() => { try { return localStorage.getItem(PERIOD_KEY); } catch { return null; } })(),
}, built.map((p) => p.id)) : null;
// The visit's light (sim/light.js): day, or with ?light=night the baked night of a period that has
// one (periods.json `night`; ?night=<look> picks the look, else TUNING.night.look). Chosen
// before the period loads, in the period menu or on the start screen, and fixed for the visit: at
// night the sky's constant light, the glass glows and the exposure are the night's from here on.
const light = pickLight({ url: params.get("light"), look: params.get("night") }, TUNING.night,
  !!periods?.find((p) => p.id === periodId)?.night);
const night = light.id === "night" ? nightState(TUNING.night, TUNING.candles.intensity, light.look) : null;
if (night) applyNight(TUNING, night);
const EXPOSURE = night ? nightExposure(TUNING.exposure, TUNING.night.looks[light.look]) : TUNING.exposure;
// The start screen: the index loaded but no period is chosen yet.
const choosing = !!periods && !periodId;
// The overlays are lettered in a typeface of the period (sim/lettering.js); the faces' credits come
// from fonts/LOCK.json, shown in the settings menu (fetched below, after the overlay exists).
applyLettering(periodId);
let fontLock = null; // fonts/LOCK.json: the lettering credits
// The loaded period's layout (src/world/periods/<id>.json): ground, road, churches, start pose.
let layout = null;
if (periodId) {
  const file = built.find((p) => p.id === periodId).layout;
  try {
    layout = await fetchJson(`./world/${file}`);
    try { localStorage.setItem(PERIOD_KEY, periodId); } catch { /* no storage: ?period= still works */ }
  } catch (e) {
    console.error(`${file} failed to load:`, e.message);
    showError(TEXT.ui.loadError);
  }
}

const canvas = document.getElementById("game");
// WebGPURenderer: WebGPU where the browser has it, else its own WebGL2 backend (?debug&webgl forces
// that, to compare). Tone mapping and the sRGB encoding run in a separate pass at the end of the frame
// (the scene is drawn in linear light into a half-float target), not inline per material.
let renderer = null;
try {
  renderer = new THREE.WebGPURenderer({
    canvas, antialias: true,
    forceWebGL: debug && params.has("webgl"),
    trackTimestamp: debug && params.has("gputime"), // GPU time per frame (tools/look_check.cjs)
  });
  await renderer.init();
  renderer.onDeviceLost = (info) => {
    console.error("graphics device lost:", info.message);
    showError(TEXT.ui.noWebGL);
  };
} catch (e) {
  console.error("WebGPU and WebGL2 are not available:", e.message);
  renderer = null;
  showError(TEXT.ui.noWebGL);
}
// No renderer: nothing more can run. A module cannot return, so wait forever (the message stays).
if (!renderer) await new Promise(() => {});
// A touch screen (the main pointer is a finger): touch mode from the start (client/input.js), and a
// lower pixel ratio cap for phone GPUs.
const touchScreen = typeof matchMedia === "function" && matchMedia("(pointer: coarse)").matches;
renderer.setPixelRatio(Math.min(window.devicePixelRatio, touchScreen ? TUNING.touch.maxPixelRatio : 2));
// Phones: fullscreen and landscape from the first tap, the screen kept on while a period is open.
if (touchScreen) {
  fullscreenOnTap();
  if (periodId) keepAwake();
}
renderer.setSize(window.innerWidth, window.innerHeight);
// AgX keeps shadowed ground and the dim nave readable where ACES's toe crushed them (Task 9 fix 1).
// ?debug&tonemap=aces compares with ACES.
renderer.toneMapping = debug && params.get("tonemap") === "aces" ? THREE.ACESFilmicToneMapping : THREE.AgXToneMapping;
renderer.toneMappingExposure = EXPOSURE.outside; // driven every frame by the eye (below)
renderer.outputColorSpace = THREE.SRGBColorSpace;
// Physical lights: baked lightmaps are irradiance and assume physically correct lighting, the three.js
// default, so nothing is set here. PCFShadowMap filters softly (PCFSoftShadowMap is deprecated).
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;

// Debug override: ?debug&exposure=N fixes the exposure (no adaptation).
// Glare (fx/bloom.js) is on; ?debug&bloom=off draws without it, ?debug&bloom=threshold,knee,cap,
// strength,radius tries other numbers than TUNING.bloom's.
const bloomParam = debug ? params.get("bloom") : null;
const bloomOver = {};
if (bloomParam && bloomParam !== "off") {
  const v = bloomParam.split(",").map(Number);
  ["threshold", "knee", "cap", "strength", "radius"].forEach((k, n) => { if (Number.isFinite(v[n])) bloomOver[k] = v[n]; });
}
const exposureOverride = debug && params.has("exposure") ? Number(params.get("exposure")) : NaN;
const fixedExposure = Number.isFinite(exposureOverride) && exposureOverride > 0;

const scene = new THREE.Scene();
const C = TUNING.camera;
const fovFor = (aspect) => fitFov(C.fov, aspect, C.minHorizontalFov, C.maxFov);
const camera = new THREE.PerspectiveCamera(fovFor(window.innerWidth / window.innerHeight), window.innerWidth / window.innerHeight, 0.1, 4000);
const glare = bloomParam === "off" ? null : createBloom(renderer, scene, camera, bloomOver);
camera.rotation.order = "YXZ";

// The start screen shows the bare ground and sky behind its card (no road, no churches).
const world = layout || choosing ? createGround(scene, layout || {}, { frozen, night }) : null;
const surroundings = layout && periodId ? createSurroundings(scene, periodId, layout, { night }) : { colliders: [] };
const churches = createChurches(scene, layout || { churches: [] }, { preview, light });
// The only lights: the live sun and the altar candles. Skylight is in the church lightmaps and,
// for the open ground, in a constant ground lightmap (world/ground.js); no HemisphereLight.
const sunlight = createSunlight(scene, renderer, { night });
// Grass on the open ground (after the sun: it reads the sun's shadow); ?debug&nograss leaves it out.
const grass = surroundings.spec && !(debug && params.has("nograss"))
  ? createGrass(scene, { spec: surroundings.spec, layout, ground: world?.ground, touch: window.matchMedia("(pointer: coarse)").matches })
  : null;
// Card trees in place of the procedural ones (?debug&notrees keeps the procedural trees).
const trees = surroundings.spec?.trees?.length && !(debug && params.has("notrees"))
  ? createTrees(scene, { trees: surroundings.spec.trees, fallback: surroundings.treeMeshes, onLoad: () => sunlight.castersChanged() })
  : null;
// Stained glass of the nearest loaded church: floor patches, shafts, dust, opening shadow casters.
const glassLight = createGlassLight(scene);
const hud = createHud(document.getElementById("hud"), TEXT.ui);
if (preview) hud.setBanner(TEXT.ui.preview);
// A church that cannot load (no connection and never visited, or a server error) leaves a grey block: say why.
let churchFailed = false;
const failWatch = setInterval(() => {
  if (!churches.all().some((c) => c.status === "failed")) return;
  churchFailed = true;
  clearInterval(failWatch);
  hud.setBanner(TEXT.ui.churchLoadFailed);
}, 1000);

// The sun stands still at TUNING.sun.hour; ?hour=H puts it elsewhere (checks).
const hourParam = params.has("hour") && Number.isFinite(Number(params.get("hour")));
const state = {
  player: null,
  hour: hourParam ? clampHour(Number(params.get("hour"))) : TUNING.sun.hour,
  exposure: { current: EXPOSURE.outside, target: EXPOSURE.outside },
};

// Interior boxes and doorways (world) of the loaded churches, for the exposure blend; rebuilt (and
// the exposure re-snapped) when a manifest arrives or a church's status changes. A placeholder
// (model not shown or failed) never drives exposure.
let lightZones = { key: "", interiors: [], openings: [], zones: [] };
function zones() {
  const list = churches ? churches.all() : [];
  if (zonesKey(list) === lightZones.key) return false;
  lightZones = exposureZones(list, EXPOSURE);
  return true;
}
// The exposure snaps only when the zone of the eye changes (its own church's status or ambient), not
// when some other church loads far away (sim/exposure.js eyeZoneKey).
let eyeZone = null;

// Player state lives here (also window.game.state.player under ?debug). Yaw 0 faces -z.
const player = layout
  ? startPose(layout)
  : { x: 0, z: 0, yaw: TUNING.startScreen.yaw, pitch: TUNING.startScreen.pitch };
state.player = player;

const PREVIEW_KEY = "cathedrals.preview.player";
if (preview && layout) {
  try {
    const saved = JSON.parse(sessionStorage.getItem(PREVIEW_KEY) || "null");
    sessionStorage.removeItem(PREVIEW_KEY);
    if (saved && ["x", "z", "yaw", "pitch"].every((k) => Number.isFinite(saved[k]))) Object.assign(player, saved);
  } catch {
    // no storage: a reload starts at the road again
  }
  let polling = false;
  setInterval(async () => {
    if (polling) return;
    polling = true;
    try {
      if (await churches.changed()) {
        try { sessionStorage.setItem(PREVIEW_KEY, JSON.stringify(player)); } catch { /* no storage */ }
        location.reload();
      }
    } finally {
      polling = false;
    }
  }, TUNING.preview.pollSeconds * 1000);
}
function applyCamera() {
  camera.position.set(player.x, eyeHeight(player), player.z);
  camera.rotation.set(player.pitch, player.yaw, 0, "YXZ");
}
applyCamera();

// ?view=x,y,z,tx,ty,tz is a fixed debug camera: no pointer lock, the player does not move.
const view = (params.get("view") || "").split(",").map(Number);
const fixedView = view.length === 6 && view.every(Number.isFinite);
if (fixedView) {
  camera.position.set(view[0], view[1], view[2]);
  camera.lookAt(view[3], view[4], view[5]);
}
// ?debug&walktest lets scripted key events move the player without pointer lock (page check only).
// Without a period layout (the start screen, or an error shown) the pointer must not be lockable.
const input = createInput(canvas, { free: debug && params.has("walktest"), lockOnClick: !fixedView && !!layout, touch: touchScreen });
const touching = () => input.mode() === "touch" || touchScreen;
// The overlays' hints on a touch screen: tap outside to close, no keys.
// Periods still being built in the period menu: greyed, or hidden (TUNING.timeline.showPlanned).
const showPlanned = debug && params.has("planned") ? params.get("planned") !== "0" : TUNING.timeline.showPlanned;
const overlayUi = () => (touching() ? { ...TEXT.ui, close: TEXT.ui.tapClose, menuKeys: "" } : TEXT.ui);

// #start holds "Loading..." until the page runs; walking needs no click (client/input.js), so there is
// nothing to show in its place, except the count of files while a church takes long (liftVeil).
const startEl = document.getElementById("start");
startEl.hidden = true;
let veilUp = true;
const syncOverlay = () => {};
// Info panel / period menu / start screen / quiz overlay. While one is open the player does not move
// and the pointer is free; a key or a click outside the card closes it (not the start screen), and
// walking resumes (client/input.js lock()).
// Leaning over a lectern's book (world/book.js): while `lean` runs, the camera moves between the
// player's eye and the reading pose over the book (sim/book.js lerpPose) and the player cannot move
// or act; `reading` is the lectern's id while the camera is over its book (or on its way there).
// Closing the overlay leans back to the player's eye.
let reading = null;
let lean = null; // { from, to, t, then }
const BOOK_WIDTH = 2 * TUNING.book.page[1] + 0.04; // the open book across, metres (world/book.js)
const BOOK_ASPECT = BOOK_WIDTH / (TUNING.book.page[0] + 0.03);
const eyePose = () => ({ x: player.x, y: eyeHeight(player), z: player.z, yaw: player.yaw, pitch: player.pitch });
const camPose = () => ({ x: camera.position.x, y: camera.position.y, z: camera.position.z, yaw: camera.rotation.y, pitch: camera.rotation.x });
const bookSize = () => bookFrame(window.innerWidth, window.innerHeight, BOOK_ASPECT, TUNING.book.cover);
function leanIn(id, then) {
  const l = lecterns.get(id);
  if (!l || fixedView || reading === id) return then();
  const B = TUNING.book;
  const hfov = 2 * Math.atan(Math.tan((camera.fov * Math.PI) / 360) * camera.aspect);
  const to = l.book.pose(fitDistance(BOOK_WIDTH, hfov, bookSize().frac, B.minDist, B.maxDist));
  input.unlock();
  reading = id;
  lastLectern = id;
  lean = { from: camPose(), to, t: 0, then };
}
function leanBack() {
  const from = camPose();
  reading = null;
  lean = { from, to: eyePose(), t: 0, then: applyCamera };
}
function stepLean(dt) {
  if (!lean) return;
  lean.t = Math.min(1, lean.t + dt / TUNING.book.lean);
  const p = lerpPose(lean.from, lean.to, lean.t);
  camera.position.set(p.x, p.y, p.z);
  camera.rotation.set(p.pitch, p.yaw, 0, "YXZ");
  if (lean.t >= 1) {
    const then = lean.then;
    lean = null;
    then?.();
  }
}
const overlay = createOverlay(document.getElementById("overlay"), {
  inputActive: () => input.locked(),
  resume: () => { if (!fixedView && layout) input.lock(); },
  onChange: () => {
    // Before the first period is chosen nothing else may stay open (settings over the start screen)
    if (!overlay.isOpen() && choosing) return openStart();
    if (!overlay.isOpen() && reading) leanBack();
    syncOverlay();
    hud.setHintsVisible(!overlay.isOpen());
    hud.setOverlay(overlay.isOpen(), !overlay.isModal());
  },
});
// The menus are the parts of the lectern's book (ui/book.js): the info panel, the period menu, the
// settings and credits (and the start screen), with silk ribbons to go between them. A quiz
// question is in the book too while the camera leans over it. Opened away from a lectern (T, O, the
// touch menu button) the same book opens without the lean.
const BOOK_KINDS = new Set(["panel", "menu", "settings", "credits", "start"]);
const bookLook = bookStyle(periodId);
const bookFaces = [LETTERING[periodId]?.display, LETTERING[periodId]?.body].filter(Boolean);
// all of the book in the period's text face (sim/lettering.js), labels and hints too (index.html)
const bookText = bookLettering(periodId);
const bookFont = bookText ? { "--body-font": bookText.family, "--body-scale": String(bookText.size) } : {};
let lastLectern = null; // the lectern last read at: its era is the book's first part
const bookEra = () => [reading, lastLectern, periodId, ...lecterns.keys()].find((id) => id && TEXT.eras[id]) ?? null;
function bookTabs(kind) {
  const ui = TEXT.ui;
  const settingsTab = { label: ui.settingsTitle, active: kind === "settings" || kind === "credits", onClick: () => openSettings() };
  if (choosing) return [{ label: ui.menuTitle, active: kind === "start", onClick: openStart }, settingsTab];
  const era = bookEra();
  return [
    era && { label: TEXT.eras[era].name, active: kind === "panel" || kind === "quiz", onClick: () => openPanel(era) },
    { label: ui.menuTitle, active: kind === "menu", onClick: openMenu },
    settingsTab,
  ].filter(Boolean);
}
function openOverlay(kind, node, focus = null, opts = {}) {
  if (!BOOK_KINDS.has(kind) && !(kind === "quiz" && reading)) {
    overlay.show(kind, node, { focus, modal: opts.modal });
    input.unlock();
    return;
  }
  const spread = bookSpread(node, { style: bookLook, faces: bookFaces, tabs: bookTabs(kind), flow: kind !== "menu" && kind !== "start", ui: TEXT.ui });
  const { w, h } = bookSize();
  overlay.show(kind, spread, { focus, modal: opts.modal, book: { ...bookVars(bookLook), ...bookFont, "--book-w": `${w}px`, "--book-h": `${h}px` }, reading: !!reading });
  input.unlock();
}
// The book's pages on each lectern (world/book.js): the era's text in the current language.
function bookContent(id) {
  const era = TEXT.eras[id] ?? TEXT.eras[periodId];
  if (!era) return null;
  return {
    title: era.name,
    paras: (era.panel ?? []).map((p) => p.text),
    examplesTitle: TEXT.ui.examplesTitle,
    examples: (era.examples ?? []).map((e) => ({ name: e.name, facts: e.facts.map((f) => f.text) })),
  };
}
function drawBooks() {
  for (const [id, l] of lecterns) {
    const c = bookContent(id);
    if (c) l.book.setContent(c);
  }
}
// How to draw the open overlay again (in another language, setLang).
let reopen = null;
let audioTracks = {};
let assetData = null; // src/world/credits.json: third-party assets that ask for attribution, per period
function openPanel(id) {
  const era = TEXT.eras[id];
  if (!era) return;
  lastLectern = id;
  reopen = () => openPanel(id);
  const onTest = quizOn ? () => openQuestion(era.context[0].id) : null;
  openOverlay("panel", panelContent(era, overlayUi(), onTest, audioTracks[id] || [], {
    on: quizOn,
    toggle: () => { setQuizOn(!quizOn); openPanel(id); },
  }, assetCredits(id, assetData)));
}

// The quiz is optional (the N labels name the parts without it): off by default, toggled with Q (by
// KeyboardEvent.code) or the button on an info panel, and remembered. While it is off, aimed parts
// show no "What is this?" prompt, E does not open their questions, the panel has no "Test yourself"
// and the score is hidden; answers already given stay saved.
const QUIZ_ON_KEY = "cathedrals.quiz.on";
let quizOn = (() => { try { return localStorage.getItem(QUIZ_ON_KEY) === "on"; } catch { return false; } })();
function setQuizOn(on) {
  quizOn = on;
  try { localStorage.setItem(QUIZ_ON_KEY, on ? "on" : "off"); } catch { /* this visit only */ }
  refreshSettings("quiz");
}
window.addEventListener("keydown", (e) => {
  if (e.code !== "KeyQ" || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
  if (overlay.isOpen() && overlay.kind() !== "settings") return; // a panel's own button does it there
  e.preventDefault();
  setQuizOn(!quizOn);
});

// Quiz: one question per tagged element (TEXT.quiz, ids "<church>.<tag>") and the context questions
// of each era (TEXT.eras.<era>.context, opened from the panel). The score counts all of them; the
// first answer to each counts. Saved in localStorage when it is available.
const QUIZ_KEY = "cathedrals.quiz.v1";
// Question ids are the same in every language (content_check), so the score carries over.
let questions = new Map();
let contextNext = new Map(); // context question id -> the next one of the same era
function buildQuestions() {
  questions = new Map(Object.entries(TEXT.quiz));
  contextNext = new Map();
  for (const era of Object.values(TEXT.eras)) {
    (era.context || []).forEach((q, i, list) => {
      questions.set(q.id, q);
      if (list[i + 1]) contextNext.set(q.id, list[i + 1].id);
    });
  }
}
buildQuestions();
let quiz = createQuiz([...questions.keys()], (() => {
  try {
    const raw = localStorage.getItem(QUIZ_KEY);
    return raw ? JSON.parse(raw) : undefined;
  } catch {
    return undefined;
  }
})());
function saveQuiz() {
  try {
    localStorage.setItem(QUIZ_KEY, JSON.stringify(serialize(quiz)));
  } catch {
    // no storage (private window, blocked): the score lasts for this visit only
  }
}
function openQuestion(id) {
  const q = questions.get(id);
  if (!q) return;
  reopen = () => openQuestion(id);
  const nextId = contextNext.get(id);
  const node = quizContent(q, overlayUi(), {
    answeredBefore: isAnswered(quiz, id),
    next: nextId ? () => openQuestion(nextId) : null,
    onAnswer(choice) {
      const r = answer(quiz, id, choice, q.answer);
      if (r.state !== quiz) (quiz = r.state), saveQuiz();
      return { correct: r.correct, scoreText: formatScore(TEXT.ui.score, score(quiz)) };
    },
  });
  openOverlay("quiz", node);
}
// Loads another period: the page reloads with ?period=<id> (other parameters kept, one-shot debug
// ones dropped; sim/period.js periodSearch). The choice is remembered for the next visit.
// With the light chosen in the menu (day or night; a period without a night loads by day).
function goToPeriod(id, lightId = "day") {
  try { localStorage.setItem(PERIOD_KEY, id); } catch { /* no storage: ?period= carries it */ }
  const withNight = lightId === "night" && periods.some((p) => p.id === id && p.night);
  location.assign(location.pathname + lightSearch(periodSearch(location.search, id, lang), withNight ? "night" : "day"));
}
// The light chosen in the period menu or on the start screen (Day / Night buttons), offered when
// some period has a night; it starts as the light of this visit.
let menuLight = light.id;
const anyNight = !!periods?.some((p) => p.night && !p.planned);
const lightChoice = () => (anyNight ? {
  choice: menuLight, label: TEXT.ui.light, day: TEXT.ui.lightDay, night: TEXT.ui.lightNight, dayOnly: TEXT.ui.lightDayOnly,
  onChoice: (id) => { menuLight = id; reopen?.(); },
} : null);
function walkTo(t) {
  if (!t) return;
  Object.assign(player, { x: t.x, z: t.z, yaw: t.yaw, pitch: t.pitch ?? 0, floor: 0, y: 0 });
  reading = null;
  lean = null;
  applyCamera();
  overlay.close();
}
// The period menu (T): choosing another period loads it; choosing the current one walks you to its
// church door (or its start, with several churches, which are then listed for a jump to each door).
function openMenu() {
  if (!layout) return;
  reopen = openMenu;
  const list = menuEntries(periods, TEXT, periodId, layout, entries(churches.all(), TEXT), { planned: showPlanned });
  const { node, focus } = periodMenu(list, overlayUi(), {
    title: TEXT.ui.menuTitle,
    hint: TEXT.ui.menuHint,
    timeline: TEXT.timeline,
    light: lightChoice(),
    // the current period in another light loads again; in the light it has, its door
    onPick: (e) => (e.current && (menuLight === light.id || !e.night) ? walkTo(e.target) : goToPeriod(e.id, menuLight)),
    onChurch: (c) => walkTo(c.approach),
  });
  openOverlay("menu", node, focus);
}
// The start screen: no period chosen yet. It cannot be closed; choosing a period loads it.
function openStart() {
  reopen = openStart;
  const { node, focus } = periodMenu(menuEntries(periods, TEXT, null, null, [], { planned: showPlanned }), overlayUi(), {
    title: TEXT.ui.chooseTitle,
    hint: TEXT.ui.chooseHint,
    timeline: TEXT.timeline,
    closable: false,
    light: lightChoice(),
    onPick: (e) => goToPeriod(e.id, menuLight),
  });
  openOverlay("start", node, focus, { modal: true });
}
input.onChange(() => { syncOverlay(); hud.setTouch(input.mode() === "touch"); });
hud.setTouch(input.mode() === "touch");
// The Periods button of touch mode (no T key): opens the period menu, or closes an open overlay.
hud.onJumpButton((on) => input.setTouchJump(on));
hud.onMenuButton(() => (overlay.isOpen() ? !overlay.isModal() && overlay.close() : openMenu()));
syncOverlay();

// Switch every player-facing text to another language; an open panel, question or timeline is
// drawn again in it. The choice is remembered (localStorage) when storage is available.
function setLang(code) {
  if (!LANGS[code] || code === lang) return;
  lang = code;
  TEXT = LANGS[code].TEXT;
  document.documentElement.lang = code;
  try { localStorage.setItem(LANG_KEY, code); } catch { /* no storage: this visit only */ }
  buildQuestions();
  hud.setUi(TEXT.ui);
  if (preview) hud.setBanner(TEXT.ui.preview);
  if (churchFailed) hud.setBanner(TEXT.ui.churchLoadFailed);
  if (overlay.isOpen() && reopen) reopen();
  drawBooks();
}
// L cycles the language (by KeyboardEvent.code, like every key), walking or not, overlay open or not.
window.addEventListener("keydown", (e) => {
  if (e.code !== "KeyL" || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
  e.preventDefault();
  setLang(nextLang(lang, LANG_CODES));
});

// Quiz targets: world boxes "<church>.<tag>" of the loaded churches with an occlusion BVH (a
// placeholder has none), rebuilt when that set changes. The pick ray stops 0.5 m past the first church surface it
// hits (churches.occluders(), triangle BVHs: stained panes block, clear panes do not), so nothing
// behind a wall is picked. It stops at a stained pane itself: the Gothic aisle panes sit 0.25 m
// outside the aisle vault boxes, so with the 0.5 m margin a window seen from outside asked about the
// rib vault. A BVH ray costs about 0.01 ms; three's Raycaster tested every triangle of the big church
// meshes (2 to 4 ms a pick in the Gothic church).
const labelOf = (id) => TEXT.quiz[id] ?? TEXT.labels[id];
let quizTargets = { key: "", list: [] };
function targets(occ) {
  const loaded = churches ? churches.all().filter((c) => c.status === "loaded" && occ.has(c.id)) : [];
  const key = [...loaded.map((c) => c.id), ...[...people.values()].filter((p) => p.failed).map((p) => p.id)].join(",");
  if (key !== quizTargets.key) {
    const list = loaded.flatMap((c) => c.quiz.map((b) => ({ id: `${c.id}.${b.id}`, min: b.min, max: b.max })));
    // things with a label but no question (sim/labels.js)
    for (const c of loaded) {
      for (const b of LABEL_BOXES[c.id] ?? []) list.push({ ...aabbToWorld(c.placement, b), id: `${c.id}.${b.id}` });
    }
    // each church's cleric (world/clergy.js) is a target too, by his own box
    for (const c of loaded) {
      const cl = clerics.get(c.id);
      if (cl) list.push({ id: clericId(c.id), min: cl.place.box.min, max: cl.place.box.max });
      for (const p of people.values()) if (p.id.startsWith(`${c.id}.`) && !p.failed) list.push({ id: p.id, min: p.place.box.min, max: p.place.box.max });
    }
    quizTargets = { key, list: list.filter((t) => labelOf(t.id)) };
  }
  return quizTargets.list;
}
const pickDir = new THREE.Vector3();
const lastPick = { pos: new THREE.Vector3(Infinity, 0, 0), dir: new THREE.Vector3(), key: "", result: null, box: null, boxes: [] };
function pickedTarget() {
  const occ = churches ? churches.occluders() : new Map();
  const list = targets(occ);
  if (!list.length) return null;
  camera.getWorldDirection(pickDir);
  // Redo the pick only when the eye moves or turns.
  const P = TUNING.pick;
  if (lastPick.key === quizTargets.key && lastPick.pos.distanceToSquared(camera.position) < P.moveEpsilon ** 2 &&
      lastPick.dir.dot(pickDir) > P.turnCos) return lastPick.result;
  const o = [camera.position.x, camera.position.y, camera.position.z];
  const d = [pickDir.x, pickDir.y, pickDir.z];
  let hit = null;
  for (const bvh of occ.values()) {
    const h = raycastBVH(bvh, o, d, hit ? hit.dist : P.range);
    if (h) hit = h;
  }
  const maxDist = hit ? Math.min(P.range, hit.dist + (hit.flags & TRI_PANE ? P.behindPane : P.behindHit)) : P.range;
  const r = pickTarget(o, d, list, maxDist);
  lastPick.pos.copy(camera.position);
  lastPick.dir.copy(pickDir);
  lastPick.key = quizTargets.key;
  lastPick.result = r ? r.id : null;
  lastPick.box = r ? { min: r.min, max: r.max } : null;
  // every box of the same quiz id (all the compound piers, both rows of stalls), for the highlight
  lastPick.boxes = r ? list.filter((t) => t.id === r.id) : [];
  return lastPick.result;
}

// One lectern per church whose manifest has arrived (created lazily, once).
const lecterns = new Map();
// One cleric per church whose manifest has arrived and whose period has vestments (world/clergy.js,
// TUNING.clergy.spots), shown while the church's model is; lit once by a capture of the baked
// interior around him after the model has loaded.
const clerics = new Map();
function updateClergy(t) {
  for (const c of churches ? churches.all() : []) {
    const spot = TUNING.clergy.spots[c.id];
    if (!spot || !c.manifest || clerics.has(c.id)) continue;
    const cl = createCleric(scene, periodId, c.id, clericPlacement(spot, c.placement, c.colliders, TUNING.clergy),
      { procedural: params.has("debug") && params.get("cleric") === "procedural" });
    if (cl) clerics.set(c.id, cl);
  }
  // the lay people of a church (TUNING.people), once its manifest has arrived
  for (const c of churches ? churches.all() : []) {
    for (const spot of c.manifest ? TUNING.people.spots[c.id] ?? [] : []) {
      const id = personId(c.id, spot.id);
      if (people.has(id)) continue;
      const place = personPlacement(spot, c.placement, c.colliders, TUNING.people);
      people.set(id, createPerson(scene, id, place, `${TUNING.people.folder}/${c.id}-${spot.id}.glb`));
    }
  }
  for (const f of [...clerics.values(), ...people.values()]) {
    const c = churches.all().find((k) => k.id === f.id.split(".")[0]);
    f.group.visible = c?.status === "loaded" && !f.failed;
    if (f.group.visible) f.update(t);
  }
}
const people = new Map(); // "<church>.<person>" -> figure
const shown = () => [...clerics.values(), ...people.values()].filter((f) => f.group.visible);
const unlit = () => shown().filter((f) => !f.lit);
// one capture a frame: each draws the church six times
function lightClergy() {
  unlit()[0]?.light(renderer, scene);
}
const lookDir = new THREE.Vector3();

// Walking colliders: every church's floor-plan boxes plus the lecterns. Rebuilt only when a church's
// collider list is replaced (its manifest arrived or failed) or a lectern appears, not every frame.
let colliders = [];
let colliderRefs = [];
function walkColliders() {
  const list = churches ? churches.all() : [];
  const lay = [...people.values()].filter((p) => !p.failed); // no wall where nobody stands
  const stale = colliderRefs.length !== list.length + lecterns.size + clerics.size + lay.length ||
    list.some((c, i) => colliderRefs[i] !== c.colliders);
  if (stale) {
    colliders = [...list.flatMap((c) => c.colliders), ...[...lecterns.values()].map((l) => l.collider),
      ...[...clerics.values(), ...lay].map((f) => f.place.collider), ...surroundings.colliders];
    colliderRefs = [...list.map((c) => c.colliders), ...lecterns.keys(), ...clerics.keys(), ...lay.map((p) => p.id)];
  }
  return colliders;
}
// Inside its church (TUNING.lectern.spots), shown while the church's model is and lit once by a
// capture of the baked interior around it, as the clergy are.
const hasLectern = (c) => !!(c.manifest && TUNING.lectern.spots[c.id]);
function updateLecterns() {
  for (const c of churches ? churches.all() : []) {
    // placed only once the period's model has arrived (or failed), so it never pops in
    if (hasLectern(c) && !lecterns.has(c.id) && lecternReady(periodId)) {
      const l = createLectern(scene, c.id, c.placement, c.colliders, periodId);
      lecterns.set(c.id, l);
      const content = bookContent(c.id);
      if (content) l.book.setContent(content);
    }
    const l = lecterns.get(c.id);
    if (l) l.group.visible = c.status === "loaded";
  }
}
// Shine on marble, brass and gold (world/reflections.js), captured once per loaded church.
const reflections = createReflections();
let reflectionsDue = false;
function lightLecterns() {
  for (const l of lecterns.values()) if (l.group.visible && !l.lit) l.light(renderer, scene);
}
// Highlight of the aimed E target (fx/highlight.js), toggled with H (by KeyboardEvent.code) and
// remembered; off by default. A lectern's box is its model's bounds; a quiz target's is its pick box.
const HIGHLIGHT_KEY = "cathedrals.highlight";
const highlight = createHighlight(scene);
let highlightOn = (() => { try { return localStorage.getItem(HIGHLIGHT_KEY) === "on"; } catch { return false; } })(); // off by default (owner, 2026-12-06)
function toggleHighlight() {
  highlightOn = !highlightOn;
  try { localStorage.setItem(HIGHLIGHT_KEY, highlightOn ? "on" : "off"); } catch { /* this visit only */ }
  refreshSettings("highlight");
}
window.addEventListener("keydown", (e) => {
  if (e.code !== "KeyH" || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
  e.preventDefault();
  toggleHighlight();
});
// Architectural term subtitles: show the aimed part's name and 1-line gloss at the bottom of the
// screen. Toggled with N and remembered; on by default.
const LABELS_KEY = "cathedrals.labels";
let labelsOn = (() => { try { return localStorage.getItem(LABELS_KEY) !== "off"; } catch { return true; } })();
function toggleLabels() {
  labelsOn = !labelsOn;
  try { localStorage.setItem(LABELS_KEY, labelsOn ? "on" : "off"); } catch { /* this visit only */ }
  refreshSettings("labels");
}
window.addEventListener("keydown", (e) => {
  if (e.code !== "KeyN" || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
  e.preventDefault();
  toggleLabels();
});
// View readout (sim/coords.js, as in the arhitekt walks): the period, the light and a ?view= value of
// where the eye is and looks, top left, so a screenshot says where it was taken. Toggled with K (or
// the settings menu) for this visit only: off whenever the page opens (owner, 2026-12-17); ?coords
// turns it on for the visit. The choice was once remembered: forget an old stored one.
let coordsOn = params.has("coords");
try { localStorage.removeItem("cathedrals.coords"); } catch { /* storage unavailable */ }
function toggleCoords() {
  coordsOn = !coordsOn;
  refreshSettings("coords");
}
window.addEventListener("keydown", (e) => {
  if (e.code !== "KeyK" || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
  e.preventDefault();
  toggleCoords();
});
// Settings menu (ui/settings.js): language, highlight, labels, quiz and sound in one place, from the
// O key (by KeyboardEvent.code) or the gear button; O, the gear, E, T or Esc close it. Each setting's
// own key still works, and redraws the menu when it is open. Opened over the start screen (the
// language before the first choice), closing it brings the start screen back.
function openSettings(focusId = null) {
  reopen = () => openSettings(focusId);
  const toggle = { highlight: toggleHighlight, labels: toggleLabels, quiz: () => setQuizOn(!quizOn), sound: toggleSound, coords: toggleCoords };
  const { node, focus } = settingsContent(overlayUi(), {
    lang,
    langs: LANG_CODES.map((c) => ({ code: c, label: LANGS[c].META.label })),
    highlight: highlightOn, labels: labelsOn, quiz: quizOn, sound: soundOn, coords: coordsOn,
    lettering: letteringCredits(periodId, fontLock),
  }, {
    onLang: (code) => { reopen = () => openSettings(null); setLang(code); },
    onToggle: (id) => toggle[id](),
    onCredits: () => openCredits(),
  }, touching());
  const target = focusId ? node.querySelector(`button[data-id="${focusId}"]`) : focus;
  openOverlay("settings", node, target);
}
// Credits page (ui/credits.js) from the settings menu: every work by others the game uses, from
// world/credits.json (tools/cc0.py works) and the music and font locks, fetched the first time it opens;
// drawn at once with what has arrived and again when the rest comes. Back returns to the settings menu.
let creditLocks = null; // { audio, fonts } once fetched (null entries for a fetch that failed)
function openCredits() {
  reopen = () => openCredits();
  const eraName = (id) => TEXT.eras[id]?.name ?? TEXT.timeline?.names?.[id] ?? id;
  const sections = creditSections(assetData?.works, creditLocks?.audio, creditLocks?.fonts ?? fontLock, eraName);
  const { node, focus } = creditsContent(overlayUi(), sections, { onBack: () => openSettings("credits") });
  openOverlay("credits", node, focus);
  if (!creditLocks) {
    const get = (rel) => fetchJson(rel).catch((e) => { console.warn(`${rel}:`, e.message); return null; });
    Promise.all([get("../audio/LOCK.json"), fontLock ? Promise.resolve(fontLock) : get("../fonts/LOCK.json")])
      .then(([audio, fonts]) => {
        creditLocks = { audio, fonts };
        if (overlay.kind() === "credits") reopen?.();
      });
  }
}
// Draw the menu again after a setting changed, keeping the focus on that setting.
function refreshSettings(id) {
  if (overlay.kind() === "settings") openSettings(id);
}
if (periodId) {
  fetchJson("../fonts/LOCK.json").then((l) => {
    fontLock = l;
    if (overlay.kind() === "settings") reopen?.();
  }).catch((e) => console.warn("fonts/LOCK.json:", e.message));
}
function toggleSettings() {
  if (overlay.kind() === "settings") overlay.close();
  else if (!lean) {
    const open = () => openSettings();
    // at a lectern the camera leans over its book first
    const at = !overlay.isOpen() && !choosing && layout ? aimedLectern() : null;
    if (at) leanIn(at, open);
    else open();
  }
}
hud.onSettingsButton(toggleSettings);
window.addEventListener("keydown", (e) => {
  if (e.code !== "KeyO" || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
  e.preventDefault();
  toggleSettings();
});
// Procedural soundscape (fx/sound.js, sim/audio.js): exterior breeze, interior room tone, and
// footsteps with cathedral reverb. Toggled with M (or touch button) and remembered; on by default.
const SOUND_KEY = "cathedrals.sound";
const sound = createSound(TUNING.audio);
sound.setNight(!!night);
let soundOn = (() => { try { return localStorage.getItem(SOUND_KEY) !== "off"; } catch { return true; } })();
sound.setEnabled(soundOn);
let stepTracker = createStepTracker();
function toggleSound() {
  soundOn = !soundOn;
  sound.unlock();
  sound.setEnabled(soundOn);
  try { localStorage.setItem(SOUND_KEY, soundOn ? "on" : "off"); } catch { /* this visit only */ }
  refreshSettings("sound");
}
window.addEventListener("keydown", (e) => {
  if (e.code !== "KeyM" || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
  e.preventDefault();
  toggleSound();
});
// Browsers start audio only inside a user gesture: on touch screens that is touchend, pointerup or
// click, not touchstart or pointerdown. The listeners stay until the audio context runs.
const UNLOCK_EVENTS = ["pointerup", "touchend", "click", "keydown"];
const unlockSound = () => {
  sound.unlock();
  if (sound.running()) for (const ev of UNLOCK_EVENTS) window.removeEventListener(ev, unlockSound);
};
for (const ev of UNLOCK_EVENTS) window.addEventListener(ev, unlockSound, { passive: true });
// Asset credits (shown in the lectern panel; an open panel is drawn again with them).
fetchJson("./world/credits.json").then((d) => {
  assetData = d;
  if (overlay.kind() === "panel" || overlay.kind() === "credits") reopen?.();
}).catch((e) => console.warn("credits.json:", e.message));
// Period music playlist (audio/LOCK.json): streamed lazily after user interaction.
if (periodId) {
  fetchJson("../audio/LOCK.json").then((lock) => {
    audioTracks = lock.tracks || {};
    const list = audioTracks[periodId] || [];
    sound.onTrack((i) => hud.setNowPlaying(i === null ? null : list[i]));
    if (list.length) sound.setMusic(list.map((t) => new URL(`../audio/${t.file}`, import.meta.url).href));
  }).catch(() => {});
}
function aimedLectern() {
  camera.getWorldDirection(lookDir);
  const L = TUNING.lectern;
  const targets = [...lecterns].map(([id, l]) => ({ id, pos: l.pos }));
  return aimedAt([camera.position.x, camera.position.y, camera.position.z], [lookDir.x, lookDir.y, lookDir.z], targets, L.range, L.lookCos);
}

window.addEventListener("resize", () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.fov = fovFor(camera.aspect);
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

// The start veil hides the bare ground while the nearby churches stream in (a period change reloads
// the page, so this covers it too). It lifts once and fades out.
const veil = document.getElementById("veil");
const bootTime = performance.now();
let settled = 0;
let churchesAt = null; // seconds since boot when the churches near the start were there
function liftVeil(now) {
  if (!veilUp) return;
  const list = churches ? churches.all().map((c) => ({ pos: c.placement.pos, status: c.status })) : [];
  const where = { x: camera.position.x, z: camera.position.z };
  const t = (now - bootTime) / 1000;
  if (!veilReady(where, list, TUNING.stream.loadRadius, t, TUNING.veil.maxWait)) {
    const note = loadingNote(churches.all().map((c) => c.progress), t, TUNING.veil.noteAfter, TEXT.ui.loading);
    if (note && startEl.textContent !== note) startEl.textContent = note;
    startEl.hidden = !note;
    return;
  }
  startEl.hidden = true;
  churchesAt ??= t;
  // The first draw of a church compiles its shaders, and the wax, lectern and clergy captures follow over the
  // next frames: all of it behind the veil, not in its fade.
  const lecternDue = (churches ? churches.all() : []).some((c) => hasLectern(c) &&
    (!lecterns.has(c.id) || (lecterns.get(c.id).group.visible && !lecterns.get(c.id).lit)));
  settled = settledFrames(settled, sunlight.warming() || lecternDue || reflectionsDue ||
    shown().some((f) => !f.lit || !f.ready));
  if (settled < TUNING.veil.settle && t - churchesAt < TUNING.veil.settleWait) return;
  veilUp = false;
  veil.style.transition = `opacity ${TUNING.veil.fade}s ease-out`;
  veil.classList.add("lifted");
  syncOverlay();
}

// ?debug&read[=menu|settings|credits]: lean over the first lectern's book as soon as it is lit and open
// that part of it (the era's panel without a value), for screenshots.
let readParam = debug && params.has("read") ? params.get("read") : null;
let last = performance.now();
renderer.setAnimationLoop((now) => {
  const dt = Math.min(TUNING.camera.maxDt, Math.max(0, (now - last) / 1000));
  last = now;
  // The single consumer of input: everything that reacts to key presses reads `pressed` here.
  const { dx, dy, pressed, axis } = input.consume();
  stepLean(dt);
  updateLecterns();
  const litLectern = readParam !== null ? [...lecterns].find(([, l]) => l.lit)?.[0] : null;
  if (litLectern && !reading && !overlay.isOpen()) {
    const id = litLectern;
    const open = { menu: openMenu, settings: () => openSettings(), credits: openCredits }[readParam] ?? (() => openPanel(id));
    readParam = null;
    leanIn(id, open);
  }
  updateClergy(frozen ? 0 : now / 1000);
  // The lectern takes priority over a quiz target when both are aimed at.
  const aimed = overlay.isOpen() || lean ? null : aimedLectern();
  // Aimed parts matter for the quiz (E asks) and for the N labels; with both off nothing is picked.
  const picked = overlay.isOpen() || aimed || !(quizOn || labelsOn) ? null : pickedTarget();
  // A label-only target (TEXT.labels) has no question to ask.
  const asked = !!picked && quizOn && questions.has(picked);
  for (const action of pressed) {
    if (lean) break;
    if (action === "interact" || action === "timeline") {
      if (overlay.isModal()) continue;
      if (overlay.isOpen()) overlay.close();
      else if (action === "timeline") (aimed ? leanIn(aimed, openMenu) : openMenu());
      else if (aimed) leanIn(aimed, () => openPanel(aimed));
      else if (asked) openQuestion(picked);
      continue;
    }
  }
  let movedDist = 0;
  let running = false;
  let landed = false;
  if (!fixedView && !lean && input.locked() && !overlay.isOpen()) {
    const prevX = player.x;
    const prevZ = player.z;
    let next = look(player, dx, dy, TUNING.player.lookSensitivity);
    next = stepPlayer(next, input.held, dt, walkColliders(), TUNING.player.walk, axis);
    Object.assign(player, next);
    movedDist = player.airborne ? 0 : Math.hypot(player.x - prevX, player.z - prevZ);
    running = input.held.has("run") || (!!axis && axis.speed > TUNING.touch.walk);
    landed = !!player.landed && player.impact >= TUNING.audio.landImpact;
    applyCamera();
  }
  if (churches) churches.update({ x: camera.position.x, z: camera.position.z });
  hud.setStick(input.stick());

  const eye = camera.position;
  const all = churches ? churches.all() : [];
  sunlight.update(state.hour, eye, all, frozen ? 0 : dt);
  advanceWind(frozen ? 0 : dt);
  if (trees) trees.update(eye);
  if (grass) grass.update(eye, churches, [...lecterns.values()].map((l) => l.collider));
  // A full-light church's baked ground apron replaces the ground plane under and around it.
  if (world) world.setHoles(groundHoles(all));
  const near = nearestChurch(eye, all);
  glassLight.update(near, sunlight.state.direction, sunlight.state.intensity, frozen ? 0 : null);
  lightLecterns();
  lightClergy();
  reflectionsDue = reflections.update(renderer, scene, churches);
  const eyeArr = [eye.x, eye.y, eye.z];
  const stepRes = advanceSteps(stepTracker, movedDist, dt, running, TUNING.audio);
  stepTracker = stepRes.tracker;
  const stepEvent = stepRes.stepped
    ? { surface: surfaceFor(eyeArr, all), run: stepRes.run, index: stepRes.index }
    : landed
      ? { surface: surfaceFor(eyeArr, all), run: true, index: stepTracker.count }
      : null;
  sound.update({
    interior: interiorMix(eyeArr, all, TUNING.audio.blendDistance, TUNING.audio.outsideFade),
    decay: reverbDecay(near?.interiors, TUNING.audio),
    step: stepEvent,
    dt,
  });
  const tap = input.mode() === "touch";
  hud.setPrompt(overlay.isOpen() ? null : aimed ? (tap ? TEXT.ui.tapRead : TEXT.ui.read) : asked ? (tap ? TEXT.ui.tapAsk : TEXT.ui.ask) : null);
  const subEntry = !overlay.isOpen() && labelsOn && picked && labelOf(picked)?.label ? labelOf(picked) : null;
  hud.setSubtitle(subEntry);
  const hlTarget = !highlightOn || overlay.isOpen()
    ? null
    : aimed
      ? { key: `lectern:${aimed}`, root: lecterns.get(aimed)?.group }
      : picked && [...clerics.values(), ...people.values()].some((f) => !f.ready && (f.id === picked || clericId(f.id) === picked))
        ? null // still loading: the outline is drawn once, from the whole figure
      : picked && clerics.has(picked.split(".")[0]) && picked === clericId(picked.split(".")[0])
        ? { key: `quiz:${picked}`, root: clerics.get(picked.split(".")[0]).group, soft: clerics.get(picked.split(".")[0]).built }
      : picked && people.has(picked)
        ? { key: `quiz:${picked}`, root: people.get(picked).group, soft: true }
      : picked
        ? { key: `quiz:${picked}`, root: churches.models().get(picked.split(".")[0]), boxes: lastPick.boxes }
        : null;
  highlight.show(hlTarget);
  hud.setScore(quizOn ? score(quiz) : null);

  // Exposure follows the eye (the camera, also under ?view). Adaptation runs on log exposure, so
  // going in and coming out take the same time. When world data arrives (a manifest) the eye did
  // not move, so the exposure snaps instead of adapting (only when it changes the zone the eye is in).
  const E = EXPOSURE;
  const rebuilt = zones();
  const zoneNow = eyeZoneKey([eye.x, eye.y, eye.z], all);
  const changed = rebuilt && zoneNow !== eyeZone;
  eyeZone = zoneNow;
  const ex = state.exposure;
  // Each church has its own inside exposure (R18: insideExposure from its interior ambient level).
  // The approach outside a doorway counts only while looking into the church through it, along its
  // inward direction (R22, Task 14 fix 1; each side portal has its own).
  camera.getWorldDirection(lookDir);
  const approach = (o) => E.approachDistance * approachWeight(lookDir.x, lookDir.z, E.approachFacing, o.inward);
  ex.target = zonesTarget([eye.x, eye.y, eye.z], lightZones.zones, E.outside, E.blendDistance, approach,
    { hold: E.holdDistance, ease: E.approachEase, lead: E.approachLead });
  ex.current = changed ? ex.target : Math.exp(adapt(Math.log(ex.current), Math.log(ex.target), dt, E.tau));
  renderer.toneMappingExposure = fixedExposure ? exposureOverride : ex.current;

  if (coordsOn && layout) {
    camera.getWorldDirection(lookDir);
    hud.setCoords(coordsText({ period: periodId, light: night ? "night" : "day", eye: [eye.x, eye.y, eye.z], dir: [lookDir.x, lookDir.y, lookDir.z] }));
  } else hud.setCoords(null);

  if (glare) glare.render();
  else renderer.render(scene, camera);
  liftVeil(now);
});

// The start screen when no period is chosen. Else ?debug&panel=<era>, ?debug&timeline (the period
// menu) and ?debug&quiz=<id> open an overlay at once (screenshots).
if (choosing) openStart();
else if (!layout) { /* the error message stays */ }
else if (debug && TEXT.eras[params.get("panel")]) openPanel(params.get("panel"));
else if (debug && params.has("timeline")) openMenu();
else if (debug && questions.has(params.get("quiz"))) openQuestion(params.get("quiz"));

if (debug) {
  window.game = {
    glare,
    scene, camera, renderer, state, period: periodId, light, night, periods, layout, churches, input, sunlight, glassLight, overlay, lecterns, clerics, people, trees,
    quiz: { state: () => quiz, picked: () => pickedTarget(), open: openQuestion },
  };
}
