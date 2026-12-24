// Pure content checks: ties player-facing text to fact ids in research files.

export function parseResearch(markdown) {
  const lines = String(markdown).split(/\r?\n/);
  let status = null;
  if (lines[0] === "---") {
    for (let i = 1; i < lines.length && lines[i] !== "---"; i++) {
      const m = /^status:\s*(\S+)\s*$/.exec(lines[i]);
      if (m) status = m[1];
    }
  }
  // Fact ids count only inside the "## Facts" section: a note under Open questions that starts
  // with "- F3:" must not make a withdrawn or missing fact look present.
  const facts = new Set();
  let inFacts = false;
  for (const line of lines) {
    const h = /^##\s+(.*?)\s*$/.exec(line);
    if (h) {
      inFacts = h[1].toLowerCase() === "facts";
      continue;
    }
    const m = inFacts ? /^- (F\d+):/.exec(line) : null;
    if (m) facts.add(m[1]);
  }
  return { status, facts };
}

const isObj = (v) => v !== null && typeof v === "object";

export function collectSources(text) {
  const out = [];
  const walk = (node, path) => {
    if (!isObj(node)) return;
    if (!Array.isArray(node) && "source" in node) {
      const list = Array.isArray(node.source) ? node.source : [node.source];
      for (const source of list) out.push({ path: path.join("."), source });
    }
    for (const [k, v] of Object.entries(node)) {
      if (k === "source") continue;
      walk(v, [...path, k]);
    }
  };
  walk(text, []);
  return out;
}

const needsSource = (o) =>
  ["text", "question", "explain"].some((k) => typeof o[k] === "string");

export function checkContent(text, readFile, { publish = false, quizIds = [], labelIds = [] } = {}) {
  const errors = [];
  const warnings = [];
  const cache = new Map();
  const research = (rel) => {
    if (!cache.has(rel)) {
      const md = readFile(rel);
      cache.set(rel, md === null || md === undefined ? null : parseResearch(md));
    }
    return cache.get(rel);
  };
  const statusSeen = new Set();

  // Quiz ids: text entry without a manifest target is always an error. Manifests list one box per
  // tagged mesh, so an id can repeat; each id is checked once.
  const targets = new Set(quizIds);
  const quizText = isObj(text.quiz) ? Object.keys(text.quiz) : [];
  for (const id of quizText) {
    if (!targets.has(id)) errors.push(`quiz.${id}: no manifest quiz target with this id`);
  }
  // Manifest target without text: warning in dev, error in publish mode.
  for (const id of targets) {
    if (!quizText.includes(id)) {
      (publish ? errors : warnings).push(`quiz id ${id}: in a manifest but has no TEXT.quiz entry`);
    }
  }
  // Label-only targets (TEXT.labels, boxes in src/sim/labels.js): text and box go together, and the
  // text cites a fact like any other.
  const labels = isObj(text.labels) ? text.labels : {};
  for (const [id, l] of Object.entries(labels)) {
    if (!labelIds.includes(id)) errors.push(`labels.${id}: no box with this id in src/sim/labels.js`);
    if (!l?.label || !l?.gloss) errors.push(`labels.${id}: needs a label and a gloss`);
    if (!Array.isArray(l?.source) || !l.source.length) errors.push(`labels.${id}: player-facing text has no source`);
  }
  for (const id of new Set(labelIds)) if (!(id in labels)) errors.push(`label box ${id}: has no TEXT.labels entry`);
  // Context questions (TEXT.eras.<era>.context) place a style in time and in Europe. They have no
  // manifest target; their ids must be <era>.context-N.
  const questions = quizText.map((id) => [`quiz.${id}`, text.quiz[id]]);
  for (const [era, e] of Object.entries(isObj(text.eras) ? text.eras : {})) {
    if (!isObj(e) || e.context === undefined) continue;
    if (!Array.isArray(e.context)) {
      errors.push(`eras.${era}.context: must be a list of questions`);
      continue;
    }
    e.context.forEach((q, i) => {
      const path = `eras.${era}.context.${i}`;
      const m = isObj(q) && typeof q.id === "string" ? /^([a-z_]+)\.context-\d+$/.exec(q.id) : null;
      if (!m || m[1] !== era) errors.push(`${path}: context question id ${JSON.stringify(q?.id)} must be ${era}.context-<n>`);
      questions.push([path, q]);
    });
  }
  // Question ids are unique across TEXT.quiz and every era's context list (one score entry each).
  const seenIds = new Set();
  for (const [path, q] of questions) {
    const id = path.startsWith("quiz.") ? path.slice(5) : q?.id;
    if (typeof id !== "string") continue;
    if (seenIds.has(id)) errors.push(`${path}: duplicate question id ${id}`);
    seenIds.add(id);
  }
  // Every question: three option strings and `answer`, the index of the correct one.
  for (const [path, q] of questions) {
    const ok = isObj(q) && Array.isArray(q.options) && q.options.length === 3 && q.options.every((o) => typeof o === "string") &&
      Number.isInteger(q.answer) && q.answer >= 0 && q.answer < q.options.length;
    if (!ok) errors.push(`${path}: a question needs three string options and an integer answer index`);
  }

  const checkSource = (path, source) => {
    const m = typeof source === "string" ? /^([^#]+)#(F\d+)$/.exec(source) : null;
    if (!m) {
      errors.push(`${path}: malformed source ${JSON.stringify(source)} (want <file>#<factId>)`);
      return;
    }
    const [, rel, id] = m;
    if (!rel.startsWith("research/") || rel.split("/").includes("..")) {
      errors.push(`${path}: source path must be under research/ with no '..': ${rel}`);
      return;
    }
    const r = research(rel);
    if (!r) {
      errors.push(`${path}: research file not found: ${rel}`);
      return;
    }
    if (!r.facts.has(id)) errors.push(`${path}: ${rel} has no fact ${id}`);
    if (r.status !== "approved" && !statusSeen.has(rel)) {
      statusSeen.add(rel);
      const msg = `${rel}: status is ${r.status ?? "missing"}, not approved`;
      (publish ? errors : warnings).push(msg);
    }
  };

  const walk = (node, path) => {
    if (typeof node === "string") {
      if (node.includes("—")) errors.push(`${path.join(".")}: contains an em dash`);
      return;
    }
    if (!isObj(node)) return;
    const here = path.join(".");
    if (!Array.isArray(node)) {
      const underUi = path[0] === "ui";
      const hasSource = "source" in node && (!Array.isArray(node.source) || node.source.length > 0);
      if (!underUi && needsSource(node) && !hasSource) {
        errors.push(`${here}: player-facing text has no source`);
      }
      if ("source" in node) {
        const list = Array.isArray(node.source) ? node.source : [node.source];
        for (const s of list) checkSource(here, s);
      }
    }
    for (const [k, v] of Object.entries(node)) {
      if (k === "source") continue;
      walk(v, [...path, k]);
    }
  };
  walk(text, []);
  return { errors, warnings };
}

// A translation mirrors the base text (English): the same keys and list lengths, the same value for
// every `source`, `answer` and `id`, and a non-empty string wherever the base has a string. A string
// identical to the base's (longer than one word) is likely untranslated: a warning. meta.status must
// be "approved" (set only by the user) in publish mode.
export function checkTranslation(base, other, meta = {}, { publish = false } = {}) {
  const errors = [];
  const warnings = [];
  const code = meta.code ?? "?";
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  const walk = (a, b, path) => {
    const here = `${code}:${path.join(".") || "(root)"}`;
    if (typeof a === "string") {
      if (typeof b !== "string" || !b.trim()) errors.push(`${here}: missing translation`);
      else if (a === b && /\s/.test(a.trim())) warnings.push(`${here}: same as English, untranslated?`);
      return;
    }
    if (Array.isArray(a)) {
      if (!Array.isArray(b) || b.length !== a.length) {
        errors.push(`${here}: must be a list of ${a.length}, like English`);
        return;
      }
      a.forEach((v, i) => walk(v, b[i], [...path, i]));
      return;
    }
    if (isObj(a)) {
      if (!isObj(b)) {
        errors.push(`${here}: missing`);
        return;
      }
      for (const k of Object.keys(b)) if (!(k in a)) errors.push(`${here}.${k}: not in English`);
      for (const [k, v] of Object.entries(a)) {
        if (["source", "answer", "id"].includes(k)) {
          if (!same(v, b[k])) errors.push(`${here}.${k}: must equal English (${JSON.stringify(v)})`);
        } else {
          walk(v, b[k], [...path, k]);
        }
      }
      return;
    }
    if (!same(a, b)) errors.push(`${here}: must equal English (${JSON.stringify(a)})`);
  };
  walk(base, other, []);
  if (meta.status !== "approved") {
    (publish ? errors : warnings).push(`${code}: translation status is ${meta.status ?? "missing"}, not approved`);
  }
  return { errors, warnings };
}
