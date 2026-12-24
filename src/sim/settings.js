// The settings menu's rows (pure). Each toggle's text is its HUD hint ("H  Highlight: on"): the key
// before the double space, the words after it, so the menu shows the key beside each setting and a
// touch screen (no keys) shows the words alone.

// "H  Highlight: on" -> { key: "H", text: "Highlight: on" }; no double space: no key.
export function splitKey(s) {
  const str = String(s);
  const i = str.indexOf("  ");
  return i < 0 ? { key: "", text: str } : { key: str.slice(0, i), text: str.slice(i + 2) };
}

export const TOGGLES = [
  ["highlight", "highlightOn", "highlightOff"],
  ["labels", "labelsOn", "labelsOff"],
  ["quiz", "quizOn", "quizOff"],
  ["sound", "soundOn", "soundOff"],
  ["coords", "coordsOn", "coordsOff"],
];

// state: { highlight, labels, quiz, sound, coords } booleans. Returns [{ id, key, text, on }] in menu order.
export function settingsRows(ui, state) {
  return TOGGLES.map(([id, on, off]) => ({ id, on: !!state[id], ...splitKey(state[id] ? ui[on] : ui[off]) }));
}
