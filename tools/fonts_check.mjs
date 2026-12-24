// Font lock check (a publish gate; tests/fonts.test.mjs runs it too): every face of the period
// lettering (src/sim/lettering.js) is recorded in fonts/LOCK.json with an allowed licence, its licence
// text shipped next to it, a pinned source, and a file whose sha256 matches; no file carries a
// Reserved Font Name of its original (OFL); and every face covers the characters the game's text uses
// (English, Croatian, and the German, Italian and French of the other translations), except the
// ones its lock entry lists as fallback.
// Usage: node tools/fonts_check.mjs  (prints OK or the problems, exit 1)
import { readFileSync, existsSync, readdirSync } from "node:fs";
import { createHash } from "node:crypto";
import { brotliDecompressSync } from "node:zlib";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { FACES, LETTERING, fontFile } from "../src/sim/lettering.js";

// Licences allowed for fonts: AGENTS.md's list plus SIL OFL 1.1 (owner, 2026-12-05).
export const ALLOWED = ["OFL-1.1", "CC0-1.0", "CC-BY-3.0", "CC-BY-4.0", "CC-BY-SA-3.0", "CC-BY-SA-4.0", "PD"];
// Characters every face must have, whatever the text files hold today: Croatian, German, Italian and
// French letters and their quotes, besides ASCII letters, digits and punctuation.
export const REQUIRED = [..."abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,:;!?'\"()-/&%+",
  ..."čćđšžČĆĐŠŽ", ..."äöüÄÖÜß„“", ..."àèéìòùÀÈÉÌÒÙ", ..."âçêëîïôûÿœæÂÇÊÎÔÛŒÆ«»’  "];
const MAX_BYTES = 64 * 1024; // a subset is small; a whole font slipping through is not

// WOFF2 (https://www.w3.org/TR/WOFF2/): table directory -> { tag: Buffer } of the decompressed tables
// (glyf, loca and hmtx may be transformed; only untransformed tables such as cmap are usable).
const TAGS = ["cmap", "head", "hhea", "hmtx", "maxp", "name", "OS/2", "post", "cvt ", "fpgm", "glyf", "loca", "prep",
  "CFF ", "VORG", "EBDT", "EBLC", "gasp", "hdmx", "kern", "LTSH", "PCLT", "VDMX", "vhea", "vmtx", "BASE", "GDEF", "GPOS",
  "GSUB", "EBSC", "JSTF", "MATH", "CBDT", "CBLC", "COLR", "CPAL", "SVG ", "sbix", "acnt", "avar", "bdat", "bloc", "bsln",
  "cvar", "fdsc", "feat", "fmtx", "fvar", "gvar", "hsty", "just", "lcar", "mort", "morx", "opbd", "prop", "trak", "Zapf",
  "Silf", "Glat", "Gloc", "Feat", "Sill"];
export function woff2Tables(buf) {
  if (buf.length < 48 || buf.toString("latin1", 0, 4) !== "wOF2") throw new Error("not a WOFF2 file");
  if (buf.toString("latin1", 4, 8) === "ttcf") throw new Error("font collections are not handled");
  const numTables = buf.readUInt16BE(12);
  const compressed = buf.readUInt32BE(20);
  let p = 48;
  const base128 = () => {
    let v = 0;
    for (let i = 0; i < 5; i++) {
      const b = buf[p++];
      v = v * 128 + (b & 0x7f);
      if (!(b & 0x80)) return v;
    }
    throw new Error("bad UIntBase128");
  };
  const dir = [];
  for (let i = 0; i < numTables; i++) {
    const flags = buf[p++];
    let tag = TAGS[flags & 0x3f];
    if ((flags & 0x3f) === 0x3f) { tag = buf.toString("latin1", p, p + 4); p += 4; }
    const version = flags >> 6;
    const orig = base128();
    const transformed = tag === "glyf" || tag === "loca" ? version !== 3 : version !== 0;
    dir.push({ tag, transformed, length: transformed ? base128() : orig });
  }
  const data = brotliDecompressSync(buf.subarray(p, p + compressed));
  const out = {};
  let off = 0;
  for (const t of dir) {
    out[t.tag] = t.transformed ? null : data.subarray(off, off + t.length);
    off += t.length;
  }
  if (off > data.length) throw new Error("table lengths run past the data");
  return out;
}

// cmap table -> Set of the code points mapped to a glyph (formats 4 and 12, Unicode subtables).
export function cmapCodepoints(cmap) {
  const n = cmap.readUInt16BE(2);
  const subs = [];
  for (let i = 0; i < n; i++) {
    const r = 4 + i * 8;
    const pid = cmap.readUInt16BE(r), eid = cmap.readUInt16BE(r + 2), off = cmap.readUInt32BE(r + 4);
    if (pid === 0 || (pid === 3 && (eid === 1 || eid === 10))) subs.push(off);
  }
  const set = new Set();
  for (const off of subs) {
    const format = cmap.readUInt16BE(off);
    if (format === 4) {
      const seg = cmap.readUInt16BE(off + 6) / 2;
      const ends = off + 14, starts = ends + seg * 2 + 2, deltas = starts + seg * 2, ranges = deltas + seg * 2;
      for (let s = 0; s < seg; s++) {
        const end = cmap.readUInt16BE(ends + s * 2), start = cmap.readUInt16BE(starts + s * 2);
        const delta = cmap.readUInt16BE(deltas + s * 2), ro = cmap.readUInt16BE(ranges + s * 2);
        for (let c = start; c <= end && c !== 0xffff; c++) {
          let g;
          if (ro === 0) g = (c + delta) & 0xffff;
          else {
            g = cmap.readUInt16BE(ranges + s * 2 + ro + (c - start) * 2);
            if (g) g = (g + delta) & 0xffff;
          }
          if (g) set.add(c);
        }
      }
    } else if (format === 12) {
      const groups = cmap.readUInt32BE(off + 12);
      for (let i = 0; i < groups; i++) {
        const g = off + 16 + i * 12;
        const start = cmap.readUInt32BE(g), end = cmap.readUInt32BE(g + 4), glyph = cmap.readUInt32BE(g + 8);
        for (let c = start; c <= end; c++) if (glyph + (c - start)) set.add(c);
      }
    }
  }
  return set;
}

// "U+0020-007E,U+00A0" -> (cp) => in range
export function inRanges(spec) {
  const ranges = spec.split(",").map((s) => {
    const [lo, hi] = s.trim().replace(/^U\+/i, "").split("-").map((h) => parseInt(h, 16));
    return [lo, hi ?? lo];
  });
  return (cp) => ranges.some(([lo, hi]) => cp >= lo && cp <= hi);
}

// The characters a face must cover: REQUIRED and every character of the text files (src/text/*.js)
// inside the lock's subset ranges (outside them, such as the ✕ of a hint, the system font draws it).
export function requiredChars(root, subset) {
  const inSubset = inRanges(subset);
  const set = new Set(REQUIRED.map((c) => c.codePointAt(0)));
  const dir = join(root, "src/text");
  for (const f of readdirSync(dir).filter((f) => f.endsWith(".js"))) {
    for (const ch of readFileSync(join(dir, f), "utf8")) {
      const cp = ch.codePointAt(0);
      if (cp >= 0x20 && inSubset(cp)) set.add(cp);
    }
  }
  return set;
}

const hex = (cp) => `U+${cp.toString(16).toUpperCase().padStart(4, "0")}`;
const show = (cp) => (cp > 0x20 && cp !== 0xa0 && cp !== 0x202f ? `${String.fromCodePoint(cp)} (${hex(cp)})` : hex(cp));

export function checkFonts(root) {
  const errors = [];
  const err = (m) => errors.push(m);
  let lock;
  try { lock = JSON.parse(readFileSync(join(root, "fonts/LOCK.json"), "utf8")); } catch (e) { return [`fonts/LOCK.json: ${e.message}`]; }
  if (typeof lock.subset !== "string") err("fonts/LOCK.json: no subset ranges");
  const need = requiredChars(root, lock.subset ?? "U+0020-007E");
  for (const [key, f] of Object.entries(lock.fonts ?? {})) {
    const at = `fonts/LOCK.json ${key}`;
    for (const field of ["family", "file", "based_on", "authors", "licence", "licence_file", "source_page", "source_url", "source_sha256", "sha256"]) {
      if (!f[field]) err(`${at}: missing ${field}`);
    }
    if (!ALLOWED.includes(f.licence)) err(`${at}: licence ${f.licence} is not allowed (${ALLOWED.join(", ")})`);
    if (f.file !== fontFile(key)) err(`${at}: file should be ${fontFile(key)}`);
    if (FACES[key] && f.family !== FACES[key]) err(`${at}: family ${f.family}, src/sim/lettering.js says ${FACES[key]}`);
    if (!/\/[0-9a-f]{40}\//.test(f.source_url ?? "")) err(`${at}: source_url is not pinned to a commit`);
    if (!/^[0-9a-f]{64}$/.test(f.source_sha256 ?? "")) err(`${at}: source_sha256 is not a sha256`);
    for (const rfn of f.reserved_font_names ?? []) {
      const r = rfn.toLowerCase().replace(/\s+/g, "");
      if (`${f.family}${f.file}`.toLowerCase().replace(/\s+/g, "").includes(r)) err(`${at}: uses the Reserved Font Name ${rfn}`);
    }
    if (f.licence_file && !existsSync(join(root, f.licence_file))) err(`${at}: licence file ${f.licence_file} is missing`);
    else if (f.licence === "OFL-1.1" && !readFileSync(join(root, f.licence_file), "utf8").includes("SIL Open Font License")) {
      err(`${at}: ${f.licence_file} is not the OFL text`);
    }
    if (!f.file || !existsSync(join(root, f.file))) { err(`${at}: ${f.file} is missing`); continue; }
    const buf = readFileSync(join(root, f.file));
    const sha = createHash("sha256").update(buf).digest("hex");
    if (sha !== f.sha256) err(`${at}: ${f.file} has sha256 ${sha}, the lock says ${f.sha256} (rebuild: tools/fonts.py build ${key})`);
    if (buf.length !== f.bytes) err(`${at}: ${f.file} is ${buf.length} bytes, the lock says ${f.bytes}`);
    if (buf.length > MAX_BYTES) err(`${at}: ${f.file} is ${buf.length} bytes (over ${MAX_BYTES}; subset it)`);
    let cps;
    try {
      const t = woff2Tables(buf);
      if (!t.cmap) throw new Error("no cmap table");
      cps = cmapCodepoints(t.cmap);
    } catch (e) { err(`${at}: ${f.file}: ${e.message}`); continue; }
    const fallback = new Set([...(f.fallback ?? "")].map((c) => c.codePointAt(0)));
    const missing = [...need].filter((cp) => !cps.has(cp) && !fallback.has(cp)).sort((a, b) => a - b);
    if (missing.length) err(`${at}: ${f.file} lacks ${missing.map(show).join(" ")} (add them to the subset, or to fallback on purpose)`);
  }
  for (const [period, e] of Object.entries(LETTERING)) {
    for (const k of [e.display, e.body].filter(Boolean)) {
      if (!lock.fonts?.[k]) err(`src/sim/lettering.js ${period}: face ${k} is not in fonts/LOCK.json`);
    }
  }
  for (const k of Object.keys(FACES)) if (!lock.fonts?.[k]) err(`src/sim/lettering.js FACES.${k} is not in fonts/LOCK.json`);
  return errors;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const errors = checkFonts(join(dirname(fileURLToPath(import.meta.url)), ".."));
  if (errors.length) {
    console.error(errors.join("\n"));
    process.exit(1);
  }
  console.log("OK");
}
