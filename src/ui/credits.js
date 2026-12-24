// Credits page (opened from the settings menu): every third-party work the game uses, by section
// (sim/credits.js creditSections). Each line: the work's title linked to its source page, its authors,
// date and provider, and its licence linked to the licence text. A Back button returns to the settings
// menu (onBack). Returns the node and the button to focus.
import { el } from "./overlay.js";

const HEADINGS = {
  artworks: "creditsArtworks", sculpture: "creditsSculpture", music: "musicCredit",
  materials: "creditsMaterials", people: "creditsPeople", lettering: "letteringCredit",
};
const NOTES = { music: "musicConverted", lettering: "letteringChanged", sculpture: "creditsSculptureNote" };

export function creditsContent(ui, sections, { onBack }) {
  const root = el("div", "creditsPage");
  root.appendChild(el("h1", "", ui.creditsTitle));
  root.appendChild(el("p", "intro", ui.creditsIntro));
  let last = null;
  for (const s of sections) {
    // Music has one section per period under one heading, the period's name above its tracks.
    if (s.id !== last) {
      if (last && NOTES[last] && ui[NOTES[last]]) root.appendChild(el("p", "note", ui[NOTES[last]]));
      root.appendChild(el("h2", "section", ui[HEADINGS[s.id]] ?? s.id));
      last = s.id;
    }
    if (s.name) root.appendChild(el("h3", "period", s.name));
    const ul = el("ul", "works");
    for (const i of s.items) {
      const li = el("li");
      li.append(i.source ? link(i.title, i.source) : document.createTextNode(i.title));
      if (i.detail) li.append(document.createTextNode(`, ${i.detail}`));
      li.append(document.createTextNode(" ("));
      li.append(i.licenceUrl ? link(i.licence, i.licenceUrl) : document.createTextNode(i.licence));
      li.append(document.createTextNode(")"));
      ul.appendChild(li);
    }
    root.appendChild(ul);
  }
  if (last && NOTES[last] && ui[NOTES[last]]) root.appendChild(el("p", "note", ui[NOTES[last]]));
  const actions = el("div", "actions");
  const back = el("button", "church nav", ui.creditsBack);
  back.type = "button";
  back.addEventListener("click", onBack);
  actions.appendChild(back);
  root.appendChild(actions);
  root.appendChild(el("p", "hint", ui.close));
  return { node: root, focus: back };
}

function link(text, href) {
  const a = el("a", "", text);
  a.href = href;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  return a;
}
