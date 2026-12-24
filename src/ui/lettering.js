// Period lettering in the page (src/sim/lettering.js): declares the faces (@font-face, downloaded
// only when used) and sets the period's CSS custom properties on <html>, with data-lettering=<period>
// for the rules in index.html that change more than a font (section titles). No period, or one
// without an entry: the plain default.
import { lettering, fontFaceCss } from "../sim/lettering.js";

export function applyLettering(periodId, doc = document) {
  if (!doc.getElementById("lettering-faces")) {
    const style = doc.createElement("style");
    style.id = "lettering-faces";
    style.textContent = fontFaceCss();
    doc.head.appendChild(style);
  }
  const root = doc.documentElement;
  const l = lettering(periodId);
  if (!l) {
    delete root.dataset.lettering;
    return null;
  }
  root.dataset.lettering = periodId;
  for (const [k, v] of Object.entries(l.vars)) root.style.setProperty(k, v);
  return l;
}
