// Info panel content for one era: name, dates, short paragraphs and the two real examples.
// Returns a DOM node. With `onTest` and the era's context questions, the actions row has a
// "Test yourself" button that calls onTest(). With `quiz` ({ on, toggle }) it also has a button that
// turns the quiz on or off (the way to do it on a touch screen, which has no Q key). An era whose text is not written yet (no paragraphs,
// no examples) shows its name and dates only. credits: the period's music (audio/LOCK.json tracks);
// assets: its third-party images, scans and models that ask for attribution (sim/credits.js assetCredits).
import { el } from "./overlay.js";

export function panelContent(era, ui, onTest = null, credits = [], quiz = null, assets = null) {
  const root = el("article", "panel");
  root.appendChild(el("h1", "", era.name));
  root.appendChild(el("p", "dates", era.dates.text));
  if (era.built) root.appendChild(el("p", "dates built", era.built));
  for (const p of era.panel ?? []) root.appendChild(el("p", "body", p.text));
  const examples = era.examples ?? [];
  if (examples.length) root.appendChild(el("h2", "section", ui.examplesTitle));
  const grid = el("div", "examples");
  for (const ex of examples) {
    const box = el("section", "example");
    box.appendChild(el("h3", "", ex.name));
    box.appendChild(el("p", "place", ex.place.text));
    const ul = el("ul");
    for (const f of ex.facts) ul.appendChild(el("li", "", f.text));
    box.appendChild(ul);
    grid.appendChild(box);
  }
  root.appendChild(grid);
  const actions = el("div", "actions");
  root.appendChild(actions);
  if (onTest && era.context?.length) {
    const b = el("button", "action", ui.testYourself);
    b.type = "button";
    b.addEventListener("click", onTest);
    actions.appendChild(b);
  }
  if (quiz) {
    const b = el("button", "action secondary", quiz.on ? ui.quizDisable : ui.quizEnable);
    b.type = "button";
    b.setAttribute("aria-pressed", String(quiz.on));
    b.addEventListener("click", quiz.toggle);
    actions.appendChild(b);
  }
  if (credits.length) {
    const p = el("p", "credits");
    p.append(document.createTextNode(`${ui.musicCredit || "Music"}: `));
    credits.forEach((c, i) => {
      if (i > 0) p.append(document.createTextNode("; "));
      p.append(link(c.title, c.source), document.createTextNode(`, ${c.performer} (`));
      p.append(c.licenseUrl ? link(c.license, c.licenseUrl) : document.createTextNode(c.license));
      p.append(document.createTextNode(")"));
    });
    // The licences ask for changes to be indicated: the recordings were converted to AAC.
    if (ui.musicConverted) p.append(document.createTextNode(`. ${ui.musicConverted}`));
    root.appendChild(p);
  }
  if (assets?.list?.length) {
    const p = el("p", "credits");
    p.append(document.createTextNode(`${ui.assetCredit}: `));
    assets.list.forEach((c, i) => {
      if (i > 0) p.append(document.createTextNode("; "));
      p.append(link(c.title, c.source), document.createTextNode(`, ${c.authors} (`), link(c.licence, c.licenceUrl), document.createTextNode(")"));
    });
    // The licences ask for changes to be indicated, and CC BY-SA for what is made from the work to be
    // shared alike.
    p.append(document.createTextNode(`. ${ui.assetChanged}`));
    if (assets.shareAlike) p.append(document.createTextNode(` ${ui.assetShareAlike}`));
    root.appendChild(p);
  }
  root.appendChild(el("p", "hint", ui.close));
  root.actions = actions;
  return root;
}

function link(text, href) {
  const a = el("a", "", text);
  a.href = href;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  return a;
}
