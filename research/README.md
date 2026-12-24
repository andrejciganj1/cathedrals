# Research

This folder is the single source of facts for the game. Files sit in `periods/` (one per era), `churches/` (one per real building) and `topics/` (subjects across eras, such as church furnishings). Every fact shown to the player (era info panels, building info panels, quiz questions and explanations) must come from a file here and cite a fact id, for example `research/periods/04-gothic.md#F3`. `tools/content.mjs` (`parseResearch`) reads these files.

## File format

```markdown
---
title: Chartres Cathedral
status: draft
---
## Summary
(two or three sentences)

## Facts
- F1: <one checkable statement> [S1]
- F2: ... [S2, S3]

## Sources
- S1: <author, title, publisher, year, page> or <organisation, page title, URL, accessed YYYY-MM-DD>

## Open questions
- <disagreements between sources, uncertain dates>

## Review log
| Date | Reviewer | Result | Changes |
|------|----------|--------|---------|
```

Rules for the parser: `status:` is read from the front matter; fact ids are lines that start with `- F<number>:`. Write each fact as one short, single, checkable statement so a panel or quiz line can cite it. Do not renumber ids once other files cite them.

## Status meanings

- `draft`: written, not reviewed.
- `reviewed`: at least one other model reviewed it, and every point raised is resolved or listed under Open questions.
- `approved`: set by the maintaining Claude session once the file is `reviewed` (the owner handed this over on 2026-12-23: not an expert, trusts the review). Never skip the review by another model. `--publish` checks require `approved`.

## Source rules

- Prefer standard architectural histories, official sites of the buildings, UNESCO World Heritage listings, and reputable encyclopedias.
- No unsourced facts. Each fact carries at least one source tag.
- Web sources: organisation, page title, URL, accessed date. Books: author, title, publisher, year, and page or chapter only if known. Never invent a source, quote or page number.
- Cite only pages that someone actually opened. Memory or "background knowledge" is not a source; a fact with no opened source is dropped or moved to Open questions. Unverified statements may appear under Open questions, labelled as such.
- Where sources disagree (dates especially), record both values under Open questions; do not pick one silently. Mark approximate dates "c.".
- Neutral framing: describe regional variation across Europe; do not present a style as one nation's property.
- No em dashes.

## Review procedure

0. Check the local library first: `library/` (git-ignored, not shipped) holds open-access and public-domain texts listed in `library/INDEX.md` and `library/FOUND.md`. Read the PDFs or texts directly (exact wording, page numbers) before relying on web summaries. When a fact can be cited to a page there, prefer that over Wikipedia or a dated encyclopedia.

1. A different model reviews each file against its cited sources and its own knowledge. It lists facts that are wrong, unsupported by the cited source, disputed, or framed in a politically, nationally or culturally partial way. It does not rewrite the file.
2. Apply the corrections. Add one row per review to the Review log (date, reviewer model, result, changes).
3. Set `status: reviewed` only when nothing raised is unresolved. Then the maintaining session may set `approved`, with a row in the Review log that says so.
