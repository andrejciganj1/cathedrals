// Periods: which one to load, the period menu (T) and the address that switches to another period.
// The page shows one period at a time, each on its own map (src/world/periods/<id>.json, listed in
// src/world/periods.json). Pure: no three.js, no DOM.

// The period to load: ?period=, else the last one played (stored), else null (the start screen).
// Unknown ids are skipped; case does not matter.
export function pickPeriod({ url = null, stored = null } = {}, ids) {
  const known = (id) => (typeof id === "string" && ids.includes(id.toLowerCase()) ? id.toLowerCase() : null);
  return known(url) ?? known(stored) ?? null;
}

// A layout's start pose ({x, z, yaw, pitch}); `pitch` is optional in the layout (0, level).
export function startPose(layout) {
  const s = layout.start;
  return { x: s.pos[0], z: s.pos[1], yaw: s.yaw, pitch: s.pitch ?? 0 };
}

// The periods that can be loaded: every entry of the index not marked `planned` (a period whose
// church is still being built is listed in the menu as "in preparation", or not at all, but never
// loaded, stored or saved for offline play).
export function builtPeriods(periods) {
  return periods.filter((p) => !p.planned);
}

// Menu entries, one per period, in menu order: the shared ("common") periods first, then each stream
// (src/world/periods.json `stream`: "west", "east") in the order its first period appears, each in
// index order. periods: the index ([{id, era, stream, layout, planned, alongside}]); text: TEXT (names
// and dates from TEXT.eras.<id>; a planned period without eras text takes its name from
// TEXT.timeline.names.<id>); current: the loaded period's id (null on the start screen); layout: the
// loaded period's layout; churches: sim/timeline.js entries of its churches (each with its door
// approach point); opts.planned: list planned periods (default true). `night`: the period can be
// visited by night (periods.json `night`; sim/light.js).
// The current period's `target` is where choosing it takes you: the door of its church when it has
// one, else its start pose. With several churches, they are listed under it (`churches`) for a direct
// jump to each door. Other periods have no target: choosing one switches period.
export function menuEntries(periods, text, current = null, layout = null, churches = [], { planned = true } = {}) {
  const order = ["common"];
  for (const p of periods) if (!order.includes(p.stream ?? "common")) order.push(p.stream);
  return order
    .flatMap((s) => periods.filter((p) => (p.stream ?? "common") === s))
    .filter((p) => planned || !p.planned)
    .map((p) => {
      const era = text.eras?.[p.id] || {};
      const here = p.id === current && !p.planned;
      return {
        id: p.id,
        era: p.era,
        stream: p.stream ?? "common",
        alongside: p.alongside ?? [],
        planned: !!p.planned,
        night: !!p.night && !p.planned,
        name: era.name ?? text.timeline?.names?.[p.id] ?? p.id,
        dates: p.planned ? "" : era.dates?.text ?? "",
        built: p.planned ? "" : era.built ?? "", // the date the game's own church stands for
        current: here,
        target: !here ? null : churches.length === 1 ? churches[0].approach : layout ? startPose(layout) : null,
        churches: here && churches.length > 1 ? churches : [],
      };
    });
}

// How far the period names must shrink so that none touches its neighbour: a factor of at most 1, or
// null when the names would end up under `min` px or the smaller labels (which keep their size) do not
// fit: then the menu is a list. labels: [{ name, other, room }] in px, the longest word of the name and
// of the lines under it, and the column's width; size: the names' full font size.
export function nameFit(labels, { size, min, gap }) {
  let fit = 1;
  for (const { name, other, room } of labels) {
    if (other > room - gap) return null;
    if (name > 0) fit = Math.min(fit, (room - gap) / name);
  }
  return size * fit < min ? null : fit;
}

// Where each menu entry sits on the branched bar: a grid of `cols` columns and one row per stream
// (`rows`, in menu order). Shared periods take one column each and span every row (the trunk); the
// first stream ("west") takes the next columns, one per period. A period of another stream sits under
// the periods it ran alongside (`alongside`, ids; those not listed are skipped), else right after the
// previous period of its stream; the last period of such a stream reaches to the last column.
// Returns { cols, trunk (columns of shared periods), rows: [stream ids], cells: [{ entry, row (index
// into rows, -1 for the trunk), col, span }] } in menu order.
export function timelineGrid(list) {
  const trunk = list.filter((e) => e.stream === "common");
  const rows = [...new Set(list.filter((e) => e.stream !== "common").map((e) => e.stream))];
  const cells = trunk.map((entry, i) => ({ entry, row: -1, col: i, span: 1 }));
  const main = list.filter((e) => e.stream === rows[0]);
  const colOf = new Map(main.map((e, i) => [e.id, trunk.length + i]));
  main.forEach((entry) => cells.push({ entry, row: 0, col: colOf.get(entry.id), span: 1 }));
  let cols = Math.max(trunk.length + main.length, trunk.length + 1);
  const side = [];
  rows.slice(1).forEach((stream, r) => {
    let next = trunk.length;
    const own = list.filter((e) => e.stream === stream);
    own.forEach((entry, i) => {
      const at = entry.alongside.map((id) => colOf.get(id)).filter((c) => c !== undefined);
      const col = at.length ? Math.max(Math.min(...at), next) : next;
      const end = at.length ? Math.max(...at, col) : col;
      const cell = { entry, row: r + 1, col, span: end - col + 1, last: i === own.length - 1 };
      side.push(cell);
      next = end + 1;
      cols = Math.max(cols, next);
    });
  });
  for (const c of side) {
    if (c.last && !c.entry.alongside.length) c.span = Math.max(c.span, cols - c.col);
    delete c.last;
    cells.push(c);
  }
  return { cols, trunk: trunk.length, rows, cells };
}

// One-shot debug parameters that must not carry over into another period (a fixed camera, an overlay
// opened at load).
const ONE_SHOT = ["view", "period", "panel", "timeline", "quiz"];

// The query string (with "?") that loads period `id`, keeping the other parameters (?debug, ?hour,
// ?preview and so on). A ?lang= in the address would override the language chosen since, so it is
// set to `lang`. Flags keep their bare form ("?debug", not "?debug=").
export function periodSearch(search, id, lang = null) {
  const p = new URLSearchParams(search);
  for (const k of ONE_SHOT) p.delete(k);
  p.append("period", id);
  if (lang && p.has("lang")) p.set("lang", lang);
  const enc = encodeURIComponent;
  return "?" + [...p].map(([k, v]) => (v === "" ? enc(k) : `${enc(k)}=${enc(v)}`)).join("&");
}
