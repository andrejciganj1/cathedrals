// Every check CI runs, in one command and in parallel.
// Usage: node tools/check.mjs [--quick]
//   --quick: only what a change to src/, text or an asset lock can break (seconds): the Node tests, the
//   content check and the lock checks. Without it also every tools/blender/test_*.py (model freshness
//   among them) and check_build.py on each church.
// Needs python3 with numpy and Pillow; no GPU, no Blender, no network. Prints one line per check, the
// output of those that failed, and OK or FAIL; exits 1 on a failure. CI calls this file, so a new gate
// belongs here (and in tools/publish.mjs when a deploy must not go out without it).
import { spawn } from "node:child_process";
import { readFileSync, readdirSync } from "node:fs";
import { availableParallelism } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const LOCKS = ["cc0", "icons", "altarpieces", "murals", "sculpture", "people", "sky"];

// Test files that take longest alone, run as this many processes (each builds the church again, so more
// is not always faster). First in the list, so that they do not end up alone at the end.
export const SHARDS = { "test_gothic.py": 4, "test_trees.py": 3, "test_early_christian.py": 2 };

// The unittest names (Class.test_x) in a test file's source, dealt out to n processes.
export function shards(source, n) {
  const out = Array.from({ length: n }, () => []);
  let cls = null, i = 0;
  for (const line of source.split("\n")) {
    cls = /^class (\w+)/.exec(line)?.[1] ?? cls;
    const t = /^    def (test\w*)\(/.exec(line)?.[1];
    if (t) out[i++ % n].push(`${cls}.${t}`);
  }
  return out.filter((names) => names.length);
}

// The checks as [name, command, args]. pythonTests: [{ file, source }].
export function checks({ quick, pythonTests, churches }) {
  const py = (name, ...args) => [name, "python3", ["-I", ...args]];
  const fast = [
    ["node tests", "node", ["--test", "tests/*.test.mjs"]],
    ["content", "node", ["tools/content_check.mjs", "--publish"]],
    ["fonts", "node", ["tools/fonts_check.mjs"]],
    ...LOCKS.map((t) => py(t, `tools/${t}.py`, "verify", ...(t === "cc0" ? ["--publish"] : []))),
  ];
  if (quick) return fast;
  return [
    ...pythonTests.filter((t) => SHARDS[t.file]).flatMap(({ file, source }) => shards(source, SHARDS[file])
      .map((names, i, all) => py(`${file} ${i + 1}/${all.length}`, `tools/blender/${file}`, ...names))),
    ...pythonTests.filter((t) => !SHARDS[t.file]).map(({ file }) => py(file, `tools/blender/${file}`)),
    ...churches.map((id) => py(`build ${id}`, "tools/blender/check_build.py", `models/${id}`, id)),
    ...fast,
  ];
}

export function builtChurches(dir = root) {
  const read = (p) => JSON.parse(readFileSync(join(dir, "src/world", p), "utf8"));
  return read("periods.json").periods.filter((p) => !p.planned).flatMap((p) => read(p.layout).churches.map((c) => c.id));
}

function run([name, cmd, args]) {
  return new Promise((resolve) => {
    const t0 = Date.now();
    const child = spawn(cmd, args, { cwd: root });
    let out = "";
    child.stdout.on("data", (d) => (out += d));
    child.stderr.on("data", (d) => (out += d));
    const done = (ok) => resolve({ name, ok, out, s: (Date.now() - t0) / 1000 });
    child.on("error", (e) => { out += e.message; done(false); });
    child.on("close", (code) => done(code === 0));
  });
}

async function main() {
  const list = checks({
    quick: process.argv.includes("--quick"),
    pythonTests: readdirSync(join(root, "tools/blender")).filter((f) => /^test_.*\.py$/.test(f)).sort()
      .map((file) => ({ file, source: readFileSync(join(root, "tools/blender", file), "utf8") })),
    churches: builtChurches(),
  });
  const failed = [];
  let next = 0;
  const worker = async () => {
    while (next < list.length) {
      const r = await run(list[next++]);
      console.log(`${r.ok ? "ok  " : "FAIL"} ${r.s.toFixed(1).padStart(6)} s  ${r.name}`);
      if (!r.ok) failed.push(r);
    }
  };
  await Promise.all(Array.from({ length: Math.max(2, availableParallelism() - 1) }, worker));
  for (const r of failed) console.log(`\n=== ${r.name}\n${r.out.trimEnd()}`);
  console.log(failed.length ? `\nFAIL: ${failed.map((r) => r.name).join(", ")}` : `OK (${list.length} checks)`);
  process.exit(failed.length ? 1 : 0);
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) await main();
