// Asset credits of a period (src/world/credits.json, written by tools/cc0.py credits from the asset
// lock): the third-party images, scans and models under an attribution licence (CC BY, CC BY-SA) that
// the period's church or surroundings use. The lectern panel shows them (src/ui/panel.js).

// { list: [{ title, authors: "A, B", licence, licenceUrl, source }], shareAlike } for a period; an
// empty list when it uses no such asset. shareAlike: one of them is CC BY-SA, so what is made from it
// is shared under the same licence (the panel says so).
export function assetCredits(periodId, data) {
  const entries = data?.periods?.[periodId] ?? [];
  return {
    list: entries.map((e) => ({
      title: e.title,
      authors: (e.authors ?? []).join(", "),
      licence: e.licence,
      licenceUrl: e.licenceUrl,
      source: e.source,
    })),
    shareAlike: entries.some((e) => e.shareAlike),
  };
}

// The credits page (src/ui/credits.js, opened from the settings menu): every third-party work the game
// uses, whatever its licence, in sections. works: credits.json `works` (tools/cc0.py works); audio:
// audio/LOCK.json (tracks per period); fonts: fonts/LOCK.json; eraName(id): a period's name for the
// music headings. Any of them may be missing (not loaded): its sections are left out.
// Returns [{ id, items: [{ title, source, detail, licence, licenceUrl }] }], empty sections dropped;
// detail is "authors, date, provider" without the empty parts.
const FONT_LICENCES = { "OFL-1.1": "SIL Open Font License 1.1" };
const join = (parts) => parts.filter((p) => p).join(", ");

export function creditSections(works, audio, fonts, eraName = (id) => id) {
  const fromWorks = (list = []) => list.map((w) => ({
    title: w.title,
    source: w.source,
    detail: join([(w.authors ?? []).join(", "), w.date, w.provider]),
    licence: w.licence,
    licenceUrl: w.licenceUrl,
  }));
  const sections = [
    { id: "artworks", items: fromWorks(works?.artworks) },
    { id: "sculpture", items: fromWorks(works?.sculpture) },
  ];
  for (const [period, tracks] of Object.entries(audio?.tracks ?? {})) {
    sections.push({
      id: "music",
      period,
      name: eraName(period),
      items: tracks.map((t) => ({
        title: t.title, source: t.source, detail: t.performer ?? "", licence: t.license, licenceUrl: t.licenseUrl ?? "",
      })),
    });
  }
  sections.push({ id: "materials", items: fromWorks(works?.materials) });
  sections.push({ id: "people", items: fromWorks(works?.people) });
  sections.push({
    id: "lettering",
    items: Object.values(fonts?.fonts ?? {}).map((f) => ({
      title: f.based_on, source: f.source_page, detail: f.authors ?? "",
      licence: FONT_LICENCES[f.licence] ?? f.licence, licenceUrl: f.licence_file ?? "",
    })).sort((a, b) => a.title.localeCompare(b.title)),
  });
  return sections.filter((s) => s.items.length);
}
