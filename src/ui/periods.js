// Period menu content (T) and the start screen: the periods on a branched bar (sim/period.js
// timelineGrid). The shared periods (Early Christian) form the trunk on the left; it forks into one
// track per stream (West, East), each period a stop on its track, a period of the eastern stream
// spanning the western periods it ran alongside. The current period is marked; periods still being
// built are greyed as "in preparation" and cannot be chosen (or are not listed at all, see
// TUNING.timeline.showPlanned). Under the bar, when the current period has several churches, one
// button per church.
// list: sim/period.js menuEntries. opts: title, hint (texts), timeline (TEXT.timeline: stream names,
// the planned note, the branch sentence), closable (adds the close hint), onPick(entry) when a period
// is clicked, onChurch(churchEntry) when a church is clicked.
// opts.light: the visit's light, when some period has a night (sim/light.js): { choice ("day" or
// "night"), label, day, night, dayOnly (texts), onChoice(id) }. Two buttons under the title choose
// it; with Night chosen, a period without a night says "by day only" (it loads by day).
// Returns the node and the button to focus first (the current period, else the first). Arrow keys
// move through the stops in menu order (trunk, West, East; ui/overlay.js), Enter chooses.
import { el } from "./overlay.js";
import { timelineGrid, nameFit } from "../sim/period.js";
import { TUNING } from "../tuning.js";

// Sizes the names to their columns (sim/period.js nameFit), or turns the bar into a list (index.html
// .tree.stacked) when it is too narrow for them; the width of the words depends on the language and on
// the period's typeface, so they are measured.
function fit(tree) {
  tree.classList.remove("stacked");
  tree.style.removeProperty("--fit");
  tree.classList.add("measure");
  const width = (n) => n.getBoundingClientRect().width;
  const labels = [...tree.querySelectorAll(".stop")].map((stop) => {
    const [name, ...rest] = stop.querySelector(".label").children;
    return { name: width(name), other: Math.max(0, ...rest.map(width)), room: width(stop) };
  });
  const first = tree.querySelector(".stop .name");
  const size = first ? parseFloat(getComputedStyle(first).fontSize) : 0;
  tree.classList.remove("measure");
  const f = nameFit(labels, { size, min: TUNING.timeline.minName, gap: TUNING.timeline.gap });
  if (f === null) tree.classList.add("stacked");
  else tree.style.setProperty("--fit", f.toFixed(3));
}

// Fits the tree when it is first laid out, when its width changes and when a typeface has loaded, until
// it leaves the page. The list is taller than the bar, so it opens scrolled to the current period, which
// has the focus.
function keepFitted(tree) {
  let last = 0;
  const onFonts = () => tree.isConnected && fit(tree);
  const sizes = new ResizeObserver(() => {
    if (!tree.isConnected) {
      sizes.disconnect();
      document.fonts.removeEventListener("loadingdone", onFonts);
      return;
    }
    const w = tree.clientWidth;
    if (!w || w === last) return;
    fit(tree);
    if (!last && tree.classList.contains("stacked")) tree.querySelector(".stop.current")?.scrollIntoView({ block: "nearest" });
    last = w;
  });
  sizes.observe(tree);
  document.fonts.addEventListener("loadingdone", onFonts);
}

export function periodMenu(list, ui, { title, hint, timeline = {}, closable = true, light = null, onPick, onChurch }) {
  const root = el("div", "periods");
  root.appendChild(el("h1", "", title));
  if (light) {
    const row = el("div", "light");
    row.setAttribute("role", "group");
    row.setAttribute("aria-label", light.label);
    row.appendChild(el("span", "light-label", light.label));
    for (const id of ["day", "night"]) {
      const b = el("button", id === light.choice ? "light-choice on" : "light-choice", light[id]);
      b.type = "button";
      b.setAttribute("aria-pressed", id === light.choice ? "true" : "false");
      b.addEventListener("click", () => id !== light.choice && light.onChoice(id));
      row.appendChild(b);
    }
    root.appendChild(row);
  }
  const g = timelineGrid(list);
  const branched = g.rows.length >= 2;
  const tree = el("div", branched ? "tree branched" : "tree");
  tree.style.gridTemplateColumns = `repeat(${g.cols}, minmax(0, 1fr))`;
  tree.style.gridTemplateRows = `repeat(${Math.max(g.rows.length, 1)}, 1fr)`;
  // The trunk's track sits halfway between the first and the last stream track (each at the top of
  // its row; the rows are equal).
  const n = g.rows.length;
  if (branched) tree.style.setProperty("--trunk", `${(50 * (n - 1)) / n}%`);
  let focus = null;
  for (const { entry: e, row, col, span } of g.cells) {
    const cls = ["stop", e.planned ? "planned" : "nav", e.current ? "current" : "", row < 0 && branched ? "trunk" : ""];
    const b = el("button", cls.filter(Boolean).join(" "));
    b.type = "button";
    b.style.gridColumn = `${col + 1} / span ${span}`;
    b.style.order = 2 * row + 2; // the list's order (stacked): the trunk, then each stream under its name
    b.style.gridRow = row < 0 ? (branched ? `1 / span ${n}` : "1") : `${row + 1}`;
    const inner = el("span", "label");
    inner.appendChild(el("span", "name", e.name));
    if (e.planned) inner.appendChild(el("span", "dates soon", timeline.planned ?? ""));
    else inner.appendChild(el("span", "dates", e.dates));
    if (e.built) inner.appendChild(el("span", "dates built", e.built));
    if (light?.choice === "night" && !e.planned && !e.night) inner.appendChild(el("span", "dates soon", light.dayOnly));
    if (e.current) inner.appendChild(el("span", "here", ui.youAreHere));
    b.appendChild(inner);
    if (e.planned) {
      b.disabled = true;
      b.setAttribute("aria-disabled", "true");
    } else {
      b.addEventListener("click", () => onPick(e));
      if (e.current || !focus) focus = b;
    }
    tree.appendChild(b);
  }
  if (branched) {
    // The fork: from the first stream track down to the last, at the left of the first stream column.
    const fork = el("span", "fork");
    fork.style.gridColumn = `${g.trunk + 1}`;
    fork.style.gridRow = `1 / span ${n - 1}`;
    tree.appendChild(fork);
  }
  if (n >= 1) {
    // Stream names, above the start of each track.
    g.rows.forEach((s, r) => {
      const label = el("span", "stream", timeline.streams?.[s] ?? s);
      label.style.gridColumn = `${g.trunk + 1} / -1`;
      label.style.gridRow = `${r + 1}`;
      label.style.order = 2 * r + 1;
      tree.appendChild(label);
    });
  }
  root.appendChild(tree);
  keepFitted(tree);
  if (branched && timeline.branch?.text) root.appendChild(el("p", "branch", timeline.branch.text));
  const here = list.find((e) => e.current && e.churches.length);
  if (here) {
    const row = el("div", "churches");
    for (const c of here.churches) {
      const b = el("button", "church nav", c.name);
      b.type = "button";
      b.addEventListener("click", () => onChurch(c));
      row.appendChild(b);
    }
    root.appendChild(row);
  }
  root.appendChild(el("p", "hint", hint));
  root.appendChild(el("p", "hint", ui.menuKeys));
  if (closable) root.appendChild(el("p", "hint", ui.close));
  return { node: root, focus };
}
