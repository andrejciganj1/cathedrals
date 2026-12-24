// Installable app (sw.js, manifest.webmanifest), pure: what tools/publish.mjs stamps into the
// service worker of a build. The shell (page, code, text, icons) is precached on install and replaced
// with each build; the data (models/, audio/) is cached per file the first time it is fetched or saved
// for offline, and kept across builds while its git blob hash is unchanged.

export const DATA_DIRS = ["models/", "audio/"];
export const isData = (path) => DATA_DIRS.some((d) => path.startsWith(d));

// Shipped paths -> the shell: "./" (the page as start_url asks for it) and every path that is not
// data and not the worker itself, sorted. extra: generated files (offline.json).
export function shellPaths(files, extra = []) {
  const rest = [...files, ...extra].filter((f) => f && !isData(f) && f !== "sw.js");
  return ["./", ...[...new Set(rest)].sort()];
}

// `git ls-tree -r -l <rev> -- models audio` output -> { path: [blobHash, bytes] } for data files.
export function parseLsTree(text) {
  const out = {};
  for (const line of text.split("\n")) {
    const m = /^\d+ blob ([0-9a-f]{40,64})\s+(\d+)\t(.+)$/.exec(line.trim());
    if (m && isData(m[3])) out[m[3]] = [m[1], Number(m[2])];
  }
  return out;
}

// The worker source with its three placeholders filled; throws if one is missing (a renamed marker
// would otherwise ship a worker that caches nothing).
export function stampWorker(src, { build, shell, data }) {
  if (!/^[0-9a-f]{4,40}$/.test(build)) throw new Error(`bad build id ${build}`);
  const marks = [
    ['/*BUILD*/"dev"', JSON.stringify(build)],
    ["/*SHELL*/[]", JSON.stringify(shell)],
    ["/*DATA*/{}", JSON.stringify(data)],
  ];
  let out = src;
  for (const [mark, value] of marks) {
    if (out.split(mark).length !== 2) throw new Error(`sw.js must contain ${mark} exactly once`);
    out = out.replace(mark, () => value);
  }
  return out;
}
