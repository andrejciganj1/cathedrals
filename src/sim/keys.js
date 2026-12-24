// Physical key position (KeyboardEvent.code) -> action. Keys never use event.key: it changes with
// layout (AZERTY sends code KeyW for its "z" key, which is where W sits on QWERTY).
const MAP = {
  KeyW: "forward", ArrowUp: "forward",
  KeyS: "back", ArrowDown: "back",
  KeyA: "left", ArrowLeft: "left",
  KeyD: "right", ArrowRight: "right",
  ShiftLeft: "run", ShiftRight: "run",
  Space: "jump",
  KeyE: "interact", KeyT: "timeline",
};

export function actionFor(code) {
  return Object.hasOwn(MAP, code) ? MAP[code] : null;
}
