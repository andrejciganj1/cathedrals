// HUD: quiz score, crosshair dot, the E prompt, the settings button and the name of the music track
// that is playing. No standing key hints (owner, 2026-12-17): the menus are in the lectern's book.

// The line naming a playing track (audio/LOCK.json: title, performer): "♪ Title · Performer".
export function nowPlayingText(track) {
  if (!track || !track.title) return "";
  return `\u266A ${track.title}${track.performer ? ` \u00B7 ${track.performer}` : ""}`;
}

// "Quiz {correct}/{total}" with the numbers filled in.
export function formatScore(template, { correct, total }) {
  return String(template).replace("{correct}", correct).replace("{total}", total);
}

export function createHud(root, ui = {}) {
  const crosshair = document.createElement("div");
  crosshair.id = "crosshair";
  root.appendChild(crosshair);

  const score = document.createElement("div");
  score.id = "score";
  root.appendChild(score);

  let touch = false; // touch mode: the Periods and Jump buttons

  // Settings button, top right (a gear): opens the settings menu, or closes it when open. The HUD
  // ignores the pointer, the button does not; under pointer lock the cursor is hidden, so the O key
  // is the way there.
  const settingsButton = document.createElement("button");
  settingsButton.id = "settingsButton";
  settingsButton.type = "button";
  settingsButton.textContent = "\u2699\uFE0E";
  let settingsCb = () => {};
  settingsButton.addEventListener("click", (e) => { e.stopPropagation(); settingsCb(); });
  // The menus live in the book on each lectern (ui/book.js): the gear is not shown; O still opens them.
  settingsButton.hidden = true;
  root.appendChild(settingsButton);

  // Touch mode's Periods button (there is no T key), under the settings button; while an overlay that
  // can be closed is open it is a close button (on a phone the card may fill the screen).
  const menuButton = document.createElement("button");
  menuButton.id = "menuButton";
  menuButton.type = "button";
  menuButton.hidden = true;
  menuButton.textContent = ui.menuTitle;
  let menuCb = () => {};
  menuButton.addEventListener("click", (e) => { e.stopPropagation(); menuCb(); });
  root.appendChild(menuButton);
  // Touch mode's Jump button, bottom right (there is no Space key): jumps while held, as Space does.
  const jumpButton = document.createElement("button");
  jumpButton.id = "jumpButton";
  jumpButton.type = "button";
  jumpButton.hidden = true;
  jumpButton.textContent = ui.jump;
  let jumpCb = () => {};
  const jumpHold = (on) => (e) => { e.preventDefault(); e.stopPropagation(); jumpCb(on); };
  jumpButton.addEventListener("pointerdown", jumpHold(true));
  for (const ev of ["pointerup", "pointercancel", "pointerleave"]) jumpButton.addEventListener(ev, jumpHold(false));
  jumpButton.addEventListener("contextmenu", (e) => e.preventDefault());
  root.appendChild(jumpButton);
  // The view readout (sim/coords.js), top left under the score; off unless the setting is on.
  const coords = document.createElement("div");
  coords.id = "coords";
  coords.hidden = true;
  root.appendChild(coords);
  let coordsShown = "";
  // Touch mode's walking stick: a ring where the left thumb landed and a knob following it.
  const stick = document.createElement("div");
  stick.id = "stick";
  stick.hidden = true;
  const knob = document.createElement("div");
  stick.appendChild(knob);
  root.appendChild(stick);
  let overlayOpen = false;
  let overlayClosable = false;
  const syncMenu = () => {
    menuButton.hidden = !touch || (overlayOpen && !overlayClosable);
    jumpButton.hidden = !touch || overlayOpen;
    jumpButton.textContent = ui.jump;
    if (jumpButton.hidden) jumpCb(false);
    menuButton.textContent = overlayOpen ? "\u2715" : ui.menuTitle;
    settingsButton.title = ui.settingsTitle;
    settingsButton.setAttribute("aria-label", ui.settingsTitle);
  };
  syncMenu();

  // The playing music track, bottom right (under the touch Jump button); hidden with the crosshair.
  const nowPlaying = document.createElement("div");
  nowPlaying.id = "nowPlaying";
  nowPlaying.hidden = true;
  root.appendChild(nowPlaying);
  let track = null;
  let hintsVisible = true;
  const syncTrack = () => {
    const text = nowPlayingText(track);
    nowPlaying.textContent = text;
    nowPlaying.title = text ? `${ui.nowPlaying}: ${text.slice(2)}` : "";
    nowPlaying.setAttribute("aria-label", nowPlaying.title);
    nowPlaying.hidden = !text || !hintsVisible;
  };

  const prompt = document.createElement("div");
  prompt.id = "prompt";
  prompt.hidden = true;
  root.appendChild(prompt);

  const subtitle = document.createElement("div");
  subtitle.id = "subtitle";
  subtitle.hidden = true;
  const subTerm = document.createElement("div");
  subTerm.className = "term";
  const subGloss = document.createElement("div");
  subGloss.className = "gloss";
  subtitle.append(subTerm, subGloss);
  root.appendChild(subtitle);

  let promptShown = null;
  let subKey = null;
  return {
    // text or null; shown low and centred, under the crosshair area.
    setPrompt(text) {
      if (text === promptShown) return;
      promptShown = text;
      prompt.hidden = !text;
      prompt.textContent = text || "";
    },
    // { label, gloss } or null; subtitle bar at the bottom naming the aimed architectural part.
    setSubtitle(entry) {
      const key = entry ? `${entry.label}\0${entry.gloss || ""}` : null;
      if (key === subKey) return;
      subKey = key;
      subtitle.hidden = !entry;
      if (entry) {
        subTerm.textContent = entry.label;
        subGloss.textContent = entry.gloss || "";
        subGloss.hidden = !entry.gloss;
      }
    },
    // The crosshair and the track's name hide while an overlay is open.
    setHintsVisible(v) { crosshair.hidden = !v; hintsVisible = v; syncTrack(); if (!v) this.setSubtitle(null); },
    // { title, performer } of the playing music track (audio/LOCK.json), or null when none plays.
    setNowPlaying(t) { track = t || null; syncTrack(); },
    // An overlay opened or closed (closable: not the start screen); the touch button follows.
    setOverlay(open, closable) { overlayOpen = open; overlayClosable = closable; syncMenu(); },
    // Touch mode: the Periods and the Jump buttons.
    setTouch(on) { touch = on; syncMenu(); },
    // The view readout's text, or null to hide it.
    setCoords(text) {
      coords.hidden = !text;
      if (text && text !== coordsShown) { coordsShown = text; coords.textContent = text; }
    },
    // The touch stick (client/input.js stick()): { x, y, dx, dy } in CSS pixels, or null to hide it.
    setStick(k) {
      stick.hidden = !k || overlayOpen;
      if (stick.hidden) return;
      stick.style.left = `${k.x}px`;
      stick.style.top = `${k.y}px`;
      knob.style.transform = `translate(${k.dx}px, ${k.dy}px)`;
    },
    onMenuButton(cb) { menuCb = cb; },
    // cb(true) when the Jump button is pressed, cb(false) when it is let go (or hidden).
    onJumpButton(cb) { jumpCb = cb; },
    onSettingsButton(cb) { settingsCb = cb; },
    // All HUD text in another language (score, buttons; the prompt and banner are set by their callers).
    setUi(next) {
      ui = next;
      syncMenu();
      syncTrack();
      score.textContent = "";
    },
    // A standing line at the top centre (the ?preview notice, a church that failed to load).
    setBanner(text) {
      let el = root.querySelector("#banner");
      if (!el) {
        el = document.createElement("div");
        el.id = "banner";
        el.style.cssText = "position:absolute;top:12px;left:50%;transform:translateX(-50%);max-width:80vw;text-align:center;font:600 14px system-ui,sans-serif;color:#ffd98a;text-shadow:0 1px 3px #000;opacity:0.9;";
        root.appendChild(el);
      }
      el.textContent = text;
    },
    // null hides the score (quiz turned off).
    setScore(s) {
      const t = s ? formatScore(ui.score, s) : "";
      if (score.textContent !== t) score.textContent = t;
    },
  };
}
