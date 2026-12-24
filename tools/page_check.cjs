// Loads the page in the installed Chrome and fails on any page error or console error.
// One exception: Chrome's own "Failed to load resource ... 404" line for a church manifest or
// model (models/<id>/manifest.json or models/<id>/<id>.glb). A missing church is an expected
// state (the page warns once and shows a placeholder), so that line is printed but not counted.
// Usage: NODE_PATH=... node tools/page_check.cjs <url with ?debug> [screenshot.png] [--walk] [--disk]
// --disk: no server; the url's origin (any localhost port) is answered with the files of the current
// folder. Use it in a worktree: a server on 8200 usually serves another checkout, and the check would
// silently test old code.
// --walk: needs ?debug&walktest&period=<id> in the url (without a period the start screen is up and
// nobody walks); holds KeyW and asserts the player moves by more than 1 m within 10 s.
const WALK = process.argv.includes('--walk');
const ARGS = process.argv.slice(2).filter((a) => !a.startsWith('--'));
const DISK = process.argv.includes('--disk');
const fs = require("fs"), path = require("path");
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".webmanifest": "application/manifest+json", ".glb": "model/gltf-binary", ".webp": "image/webp", ".png": "image/png", ".woff2": "font/woff2", ".m4a": "audio/mp4" };
const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch({ channel: "chrome", args: ["--use-angle=metal", "--enable-gpu"] });
  const p = await b.newPage({ viewport: { width: 1280, height: 800 } });
  let bad = false;
  const missingChurch = /\/models\/[^/]+\/(manifest\.json|[^/]+\.glb)$/;
  p.on("console", (m) => {
    const url = (m.location() && m.location().url) || "";
    if (m.type() === "error" && m.text().startsWith("Failed to load resource: the server responded with a status of 404") && missingChurch.test(url))
      console.log("expected 404 (not counted):", url);
    else if (m.type() === "error") (bad = true), console.log("console error:", m.text().slice(0, 300));
    else if (m.type() === "warning") console.log("warning:", m.text().slice(0, 300));
  });
  p.on("pageerror", (e) => ((bad = true), console.log("pageerror:", e.message)));
  if (DISK) await p.context().route(`${new URL(ARGS[0]).origin}/**`, (r) => {
    const name = decodeURIComponent(new URL(r.request().url()).pathname);
    const file = path.join(process.cwd(), name.endsWith("/") ? `${name}index.html` : name);
    if (!fs.existsSync(file)) return r.fulfill({ status: 404, body: "" });
    return r.fulfill({ body: fs.readFileSync(file), contentType: TYPES[path.extname(file)] ?? "application/octet-stream" });
  });
  await p.goto(ARGS[0]);
  await p.waitForFunction(() => window.game, null, { timeout: 15000 }).catch(() => ((bad = true), console.log("no window.game")));
  // The church is there and warmed up when the start veil lifts; then its fade (TUNING.veil.fade).
  await p.waitForFunction(() => document.getElementById("veil")?.classList.contains("lifted"), null, { timeout: 45000 })
    .catch(() => ((bad = true), console.log("the start veil did not lift")));
  await p.waitForTimeout(1500);
  if (WALK) {
    const at = () => p.evaluate(() => [window.game.state.player.x, window.game.state.player.z]);
    const a = await at();
    await p.keyboard.down("KeyW");
    // Until 1 m is walked, 10 s at most: a busy machine draws the first frames slowly.
    const t0 = Date.now();
    await p.waitForFunction(([x, z]) => Math.hypot(window.game.state.player.x - x, window.game.state.player.z - z) > 1.2, a, { timeout: 10000 }).catch(() => {});
    console.log(`walk: ${((Date.now() - t0) / 1000).toFixed(1)} s`);
    await p.keyboard.up("KeyW");
    const b2 = await at();
    const moved = Math.hypot(b2[0] - a[0], b2[1] - a[1]);
    console.log("walk: (x, z)", a.map((n) => n.toFixed(2)).join(", "), "->", b2.map((n) => n.toFixed(2)).join(", "), `(${moved.toFixed(2)} m)`);
    if (!(moved > 1)) (bad = true), console.log("walk failed: moved 1 m or less (needs ?debug&walktest&period=<id>)");
  }
  if (ARGS[1]) {
    fs.mkdirSync(path.dirname(ARGS[1]), { recursive: true });
    await p.screenshot({ path: ARGS[1] });
  }
  // Chrome can hang on closing when several run at once: the verdict does not wait for it.
  await Promise.race([b.close(), new Promise((r) => setTimeout(r, 5000))]);
  console.log(bad ? "FAIL" : "OK");
  process.exit(bad ? 1 : 0);
})().catch((e) => { console.error(e.message); process.exit(1); });
