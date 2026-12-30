// Publish the game on Cloudflare (Workers static assets; wrangler.jsonc).
// Usage: node tools/publish.mjs [--deploy] [--project <name>]
//
// Without --deploy: runs the publish gates and writes dist/ (git-ignored), the files the page needs
// (index.html, the app manifest, sw.js, icons/, fonts/, src/, models/, audio/) exactly as committed at HEAD,
// plus offline.json and the build stamped into sw.js (tools/pwa.mjs), so nothing local or uncommitted ships.
// Try it locally first: `python3 -I tools/serve.py 8201 dist`, then the page check on port 8201.
// With --deploy: also uploads dist/ with Cloudflare's wrangler (`wrangler deploy`, wrangler.jsonc) as
// the Worker "cathedrals" (--project <name> for another), served at the addresses in wrangler.jsonc.
// The first run needs `npx wrangler@<WRANGLER> login`.
//
// Gates: the shipped paths have no uncommitted changes; `content_check.mjs --publish` prints OK
// (all research and translations approved); every church passes check_build.py (no quick builds,
// the size is reported, not gated); the models are fresh (test_models_fresh.py), the lecterns too (test_lecterns.py); `cc0.py verify --publish`
// passes (allowed licences, no asset that needs a credit the game does not show), as do `icons.py verify` and
// `sculpture.py verify`; `fonts_check.mjs` prints OK
// (font licences, hashes, licence texts, glyph coverage); no shipped file is over
// Cloudflare's 25 MiB per static asset (refused here with its name and size, not halfway through a deploy).
// dist/ also holds a brotli copy <file>.glb.br of each glb (tools/precompress.mjs); the Worker
// worker/index.js (wrangler.jsonc, run first for /models/*) sends it to browsers that accept br.
import { execFileSync, spawnSync } from "node:child_process";
import { readFileSync, writeFileSync, rmSync, mkdirSync, statSync } from "node:fs";
import { shellPaths, parseLsTree, stampWorker, DATA_DIRS } from "./pwa.mjs";
import { precompress } from "./precompress.mjs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const WRANGLER = "4.163.0"; // pinned
const SHIPPED = ["index.html", "manifest.webmanifest", "sw.js", "icons", "fonts", "src", "models", "audio"];
const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const dist = join(root, "dist");
const args = process.argv.slice(2);
const deploy = args.includes("--deploy");
const pi = args.indexOf("--project");
const project = pi >= 0 ? args[pi + 1] : "cathedrals";
if (!/^[a-z0-9][a-z0-9-]{0,56}$/.test(project ?? "")) fail(`bad project name ${project}`);

function fail(msg) {
  console.error(`publish: ${msg}`);
  process.exit(1);
}
const run = (cmd, argv, opts = {}) => execFileSync(cmd, argv, { cwd: root, encoding: "utf8", ...opts });

// 1. Nothing uncommitted in what ships.
const dirty = run("git", ["status", "--porcelain", "--", ...SHIPPED]).trim();
if (dirty) fail(`uncommitted changes in shipped files; commit them first:\n${dirty}`);

// 2. Text and research approved.
const content = spawnSync("node", ["tools/content_check.mjs", "--publish"], { cwd: root, encoding: "utf8" });
if (content.status !== 0 || !/^OK$/m.test(content.stdout)) fail(`content check failed:\n${content.stdout}${content.stderr}`);

// 3. Every church's build passes its check, and the models are fresh.
const periods = JSON.parse(readFileSync(join(root, "src/world/periods.json"), "utf8")).periods.filter((p) => !p.planned);
const ids = periods.flatMap((p) => JSON.parse(readFileSync(join(root, "src/world", p.layout), "utf8")).churches.map((c) => c.id));
for (const id of ids) {
  const r = spawnSync("python3", ["-I", "tools/blender/check_build.py", `models/${id}`, id], { cwd: root, encoding: "utf8" });
  if (r.status !== 0) fail(`check_build ${id} failed:\n${r.stdout}${r.stderr}`);
}
const fresh = spawnSync("python3", ["-I", "tools/blender/test_models_fresh.py"], { cwd: root, encoding: "utf8" });
if (fresh.status !== 0) fail(`models are stale:\n${fresh.stdout}${fresh.stderr}`);
const lect = spawnSync("python3", ["-I", "tools/blender/test_lecterns.py"], { cwd: root, encoding: "utf8" });
if (lect.status !== 0) fail(`lecterns are stale or invalid:\n${lect.stdout}${lect.stderr}`);
// Third-party assets: allowed licences, and every CC BY or BY-SA asset credited in src/world/credits.json.
const assets = spawnSync("python3", ["-I", "tools/cc0.py", "verify", "--publish"], { cwd: root, encoding: "utf8" });
if (assets.status !== 0) fail(`asset lock check failed:\n${assets.stdout}${assets.stderr}`);
// The iconostasis icons (assets/icons/LOCK.json): the same licence rules, and the atlas the build embeds.
const icons = spawnSync("python3", ["-I", "tools/icons.py", "verify"], { cwd: root, encoding: "utf8" });
if (icons.status !== 0) fail(`icon lock check failed:\n${icons.stdout}${icons.stderr}`);
// The altarpieces (assets/altarpieces/, one atlas per church): every painting locked, each atlas against its record and layout.
const altarpieces = spawnSync("python3", ["-I", "tools/altarpieces.py", "verify"], { cwd: root, encoding: "utf8" });
if (altarpieces.status !== 0) fail(`altarpiece atlas check failed:\n${altarpieces.stdout}${altarpieces.stderr}`);
// Wall paintings drawn by script (assets/murals/): the committed image against its record and layout.
const murals = spawnSync("python3", ["-I", "tools/murals.py", "verify"], { cwd: root, encoding: "utf8" });
if (murals.status !== 0) fail(`drawn wall painting check failed:\n${murals.stdout}${murals.stderr}`);
// Scanned sculpture (assets/sculpture/LOCK.json): the same licence rules, and the meshes the build reads.
const sculpture = spawnSync("python3", ["-I", "tools/sculpture.py", "verify"], { cwd: root, encoding: "utf8" });
if (sculpture.status !== 0) fail(`sculpture lock check failed:\n${sculpture.stdout}${sculpture.stderr}`);
// The built clerics (assets/people/LOCK.json): input licences, and each model fresh against its build script.
const people = spawnSync("python3", ["-I", "tools/people.py", "verify"], { cwd: root, encoding: "utf8" });
if (people.status !== 0) fail(`cleric model check failed:\n${people.stdout}${people.stderr}`);
// The night sky's moon (src/world/moon.webp): the image tools/sky.py draws from its recorded source.
const moon = spawnSync("python3", ["-I", "tools/sky.py", "verify"], { cwd: root, encoding: "utf8" });
if (moon.status !== 0) fail(`night sky moon check failed:\n${moon.stdout}${moon.stderr}`);
// Period lettering fonts (fonts/LOCK.json).
const fonts = spawnSync("node", ["tools/fonts_check.mjs"], { cwd: root, encoding: "utf8" });
if (fonts.status !== 0 || !/^OK$/m.test(fonts.stdout)) fail(`font lock check failed:\n${fonts.stdout}${fonts.stderr}`);

// 4. dist/ from HEAD.
rmSync(dist, { recursive: true, force: true });
mkdirSync(dist);
const tar = run("git", ["archive", "--format=tar", "HEAD", ...SHIPPED], { encoding: "buffer", maxBuffer: 1 << 30 });
execFileSync("tar", ["-x", "-C", dist], { input: tar });
const files = run("git", ["ls-tree", "-r", "--name-only", "HEAD", "--", ...SHIPPED]).trim().split("\n");
const head = run("git", ["rev-parse", "--short", "HEAD"]).trim();
const MAX_FILE = 25 * 1024 * 1024; // Cloudflare Workers static assets: 25 MiB per file
const big = files.map((f) => [f, statSync(join(dist, f)).size]).filter(([, n]) => n > MAX_FILE);
if (big.length) fail(`files over Cloudflare's 25 MiB per-file limit (optimise them before deploying):\n` +
  big.map(([f, n]) => `  ${f}: ${(n / 1048576).toFixed(1)} MiB`).join("\n"));
// The installable app (tools/pwa.mjs): offline.json lists the data files with their blob hash and
// size; sw.js gets the build id, the shell to precache and the same data list.
const data = parseLsTree(run("git", ["ls-tree", "-r", "-l", "HEAD", "--", ...DATA_DIRS.map((d) => d.slice(0, -1))]));
writeFileSync(join(dist, "offline.json"), JSON.stringify({ build: head, data }));
const shell = shellPaths(files, ["offline.json"]);
writeFileSync(join(dist, "sw.js"), stampWorker(readFileSync(join(dist, "sw.js"), "utf8"), { build: head, shell, data }));
// Brotli copies of the glbs (tools/precompress.mjs), sent by the Worker (worker/index.js) to browsers
// that accept br; they are not in the service worker's lists (the browser unpacks them on the way).
// Copies of unchanged glbs come from .cache/brotli/ (persisted between CI deploys).
const packStart = Date.now();
const packed = precompress(dist, files, { cache: join(root, ".cache", "brotli") });
const mb = (n) => (n / 1048576).toFixed(1);
const sum = (k) => packed.reduce((a, p) => a + p[k], 0);
console.log(`brotli: ${packed.length} glbs, ${mb(sum("bytes"))} MB -> ${mb(sum("br"))} MB ` +
  `(${packed.filter((p) => p.hit).length} from the cache, ${((Date.now() - packStart) / 1000).toFixed(1)} s)`);
console.log(`dist/: ${files.length} files from ${head} (churches: ${ids.join(", ")}); ` +
  `service worker: ${shell.length} shell files, ${Object.keys(data).length} data files`);

if (!deploy) {
  console.log("OK (not uploaded; add --deploy to upload)");
  process.exit(0);
}

// 5. Upload.
const up = spawnSync("npx", ["-y", `wrangler@${WRANGLER}`, "deploy", "--name", project,
  "--message", `${head}: ${run("git", ["log", "-1", "--format=%s"]).trim()}`], { cwd: root, stdio: "inherit" });
if (up.status !== 0) fail("upload failed");
console.log("OK: uploaded (the address is in wrangler's output above)");
