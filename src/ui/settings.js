// Settings menu content (O key or the gear button): the language and the on/off settings in one
// place. Each toggle is a button showing its key (not on a touch screen) and its state; clicking it
// calls onToggle(id) and the caller draws the menu again. Returns the node and the first button.
import { el } from "./overlay.js";
import { settingsRows, splitKey } from "../sim/settings.js";

// state: { lang, langs: [{ code, label }], highlight, labels, quiz, sound, lettering }; touch: no key hints.
// lettering: the credits of the period's
// typefaces (sim/lettering.js letteringCredits), [{ name, authors, licence, licenceUrl, source }].
export function settingsContent(ui, state, { onLang, onToggle, onCredits = null }, touch = false) {
  const root = el("div", "settings");
  root.appendChild(el("h1", "", ui.settingsTitle));
  const key = (k) => el("span", "key", touch ? "" : k);

  const langRow = el("div", "setting");
  langRow.append(key(splitKey(ui.language).key), el("span", "name", ui.languageTitle));
  const seg = el("span", "choices");
  let focus = null;
  for (const { code, label } of state.langs) {
    const b = el("button", "choice nav", label);
    b.type = "button";
    b.setAttribute("aria-pressed", String(code === state.lang));
    b.addEventListener("click", () => onLang(code));
    seg.appendChild(b);
    if (code === state.lang) focus = b;
  }
  langRow.appendChild(seg);
  root.appendChild(langRow);

  for (const row of settingsRows(ui, state)) {
    const b = el("button", "setting toggle nav");
    b.type = "button";
    b.dataset.id = row.id;
    b.setAttribute("aria-pressed", String(row.on));
    b.append(key(row.key), el("span", "name", row.text), el("span", "switch"));
    b.addEventListener("click", () => onToggle(row.id));
    root.appendChild(b);
  }
  if (onCredits) {
    // The credits page (ui/credits.js): every work by others that the game uses.
    const b = el("button", "setting nav");
    b.type = "button";
    b.dataset.id = "credits";
    b.append(key(""), el("span", "name", ui.creditsTitle), el("span", "more", "\u203a"));
    b.addEventListener("click", onCredits);
    root.appendChild(b);
  }
  if (!touch) root.appendChild(el("p", "hint", ui.menuKeys));
  root.appendChild(el("p", "hint", ui.close));
  if (state.lettering?.length) root.appendChild(letteringCredit(ui, state.lettering));
  return { node: root, focus };
}

// "Lettering: Cinzel, Natanael Gama (SIL Open Font License 1.1). The fonts were subset ..."
function letteringCredit(ui, credits) {
  const p = el("p", "credits");
  const link = (text, href) => {
    const a = el("a", "", text);
    a.href = href;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    return a;
  };
  p.append(document.createTextNode(`${ui.letteringCredit}: `));
  credits.forEach((c, i) => {
    if (i > 0) p.append(document.createTextNode("; "));
    p.append(link(c.name, c.source), document.createTextNode(`, ${c.authors} (`), link(c.licence, c.licenceUrl), document.createTextNode(")"));
  });
  if (ui.letteringChanged) p.append(document.createTextNode(`. ${ui.letteringChanged}`));
  return p;
}
