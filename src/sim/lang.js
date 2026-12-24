// Which language to show. Pure: no three.js, no DOM.

// The first of: ?lang=, the stored choice, the browser's preferred languages (by primary subtag,
// "hr-HR" counts as "hr"), else `fallback`. Unknown codes are skipped.
export function pickLang({ url = null, stored = null, browser = [] } = {}, codes, fallback = "en") {
  const known = (c) => (typeof c === "string" && codes.includes(c.toLowerCase()) ? c.toLowerCase() : null);
  return known(url) ?? known(stored) ?? browser.map((b) => known(String(b).split("-")[0])).find(Boolean) ?? fallback;
}

// The language after `current` in `codes`, wrapping around (the L key).
export function nextLang(current, codes) {
  const i = codes.indexOf(current);
  return codes[(i + 1) % codes.length];
}
