// The Claude Code PreToolUse hook (.claude/hooks/guard.py): what it blocks (exit 2) and lets through (exit 0).
import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const hook = join(root, ".claude/hooks/guard.py");

function run(tool, input) {
  const r = spawnSync("python3", ["-I", hook], {
    input: JSON.stringify({ tool_name: tool, tool_input: input, cwd: root }),
    env: { ...process.env, CLAUDE_PROJECT_DIR: root },
    encoding: "utf8",
  });
  return r.status;
}
const bash = (command) => run("Bash", { command });

test("guard: Blender only through tools/gpu-run", () => {
  const B = "/Applications/Blender.app/Contents/MacOS/Blender";
  assert.equal(bash("blender -b --factory-startup --python tools/blender/build_church.py -- gothic models/gothic --full-light"), 2);
  assert.equal(bash(`${B} -b --python x.py`), 2);
  assert.equal(bash(`B=${B}; $B -b --python x.py`), 2);
  assert.equal(bash("cd tools && blender -b"), 2);
  assert.equal(bash("nohup blender -b x &"), 2);
  assert.equal(bash('tools/gpu-run "cathedrals:gothic full-light" blender -b --python tools/blender/build_church.py -- gothic models/gothic --full-light'), 0);
  assert.equal(bash(`tools/gpu-run "cathedrals:x" ${B} -b --python x.py`), 0);
  assert.equal(bash("blender --version"), 0);
  assert.equal(bash("blender --version 2>/dev/null | head -2"), 0);
  assert.equal(bash("blender --version 2>&1"), 0);
  assert.equal(bash('tools/cpu-run "cathedrals:cleric gothic" blender -b --python tools/blender/build_cleric.py -- gothic models/clergy'), 0);
  assert.equal(bash('tools/cpu-run "cathedrals:gothic" blender -b --python tools/blender/build_church.py -- gothic models/gothic --full-light'), 2);
  assert.equal(bash('tools/cpu-run "cathedrals:look" node tools/look_check.cjs http://localhost:8200/ shots/look'), 2);
  assert.equal(bash("pgrep -fl blender"), 0);
  assert.equal(bash(`ls ${B}`), 0);
  assert.equal(bash("which blender"), 0);
  assert.equal(bash("python3 -I tools/preview.py --once gothic"), 0);
  assert.equal(bash("cat > /tmp/x.sh <<'E'\nblender -b\nE\necho done"), 0);
});

test("guard: Blender inside loops, conditions and wrappers", () => {
  for (const c of [
    "for c in gothic baroque; do blender -b --python x.py -- $c; done",
    "for c in gothic baroque\ndo\n  blender -b --python x.py -- $c\ndone",
    "for c in a b; do OUT=/tmp/$c blender -b --python x.py; done",
    "for c in a b; do (blender -b --python x.py -- $c) & done; wait",
    "while true; do nohup blender -b x; done",
    "if true; then blender -b x; else blender -b y; fi",
    "if ! blender -b x; then echo failed; fi",
    "{ blender -b x; }",
    "echo gothic | xargs -P 2 -I{} blender -b --python x.py -- {}",
    "bash -c 'blender -b x'",
    "caffeinate -i blender -b x",
    "timeout 60 blender -b x",
  ]) assert.equal(bash(c), 2, c);
  for (const c of [
    'for c in gothic baroque; do tools/gpu-run "cathedrals:$c" blender -b --python x.py -- $c; done',
    'if true; then tools/cpu-run "cathedrals:lecterns" blender -b --python x.py; fi',
    "for c in gothic baroque; do python3 -I tools/preview.py $c --once; done",
    "for f in tools/blender/test_*.py; do python3 -I $f; done",
    "ls tools | xargs grep -l blender",
    "if pgrep -fl blender; then echo running; fi",
    'echo "how to do blender builds"',
  ]) assert.equal(bash(c), 0, c);
});

test("guard: ignored folders are never force-added", () => {
  assert.equal(bash("git add -f shots/look.png"), 2);
  assert.equal(bash("git add --force library/INDEX.md"), 2);
  assert.equal(bash("git add src/main.js"), 0);
  assert.equal(bash("git add -f src/main.js"), 0);
});

test("guard: commits only with the noreply address", () => {
  assert.equal(bash('git commit --author="A <someone@example.org>" -m x'), 2);
  assert.equal(bash('git commit -m "x\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"'), 0);
});

test("guard: only the cathedrals Worker", () => {
  assert.equal(bash("npx wrangler delete --name another-worker"), 2);
  assert.equal(bash("npx wrangler deploy --name other-worker"), 2);
  assert.equal(bash("npx wrangler delete"), 2);
  assert.equal(bash("npx wrangler deploy --name cathedrals"), 0);
  assert.equal(bash("node tools/publish.mjs --deploy"), 0);
});

test("guard: the GPU queue's administration stays with the owner", () => {
  assert.equal(bash("pueue reset"), 2);
  assert.equal(bash("pueue kill --all"), 2);
  assert.equal(bash("pueue parallel 2 --group gpu"), 2);
  assert.equal(bash("pueue status --group gpu"), 0);
  assert.equal(bash("pueue log 3"), 0);
});

test("guard: build output is never edited by hand", () => {
  assert.equal(run("Write", { file_path: join(root, "models/gothic/manifest.json") }), 2);
  assert.equal(run("Edit", { file_path: "models-preview/gothic/x.json" }), 2);
  assert.equal(run("Write", { file_path: join(root, "dist/index.html") }), 2);
  assert.equal(run("Edit", { file_path: join(root, "src/main.js") }), 0);
  assert.equal(run("Edit", { file_path: join(root, "tools/blender/churches/gothic.py") }), 0);
  assert.equal(run("Write", { file_path: "/private/tmp/scratch/models/x.json" }), 0);
});
