#!/usr/bin/env python3
"""PreToolUse hook (Claude Code): the AGENTS.md rules that must not be forgotten.

Bash:
1. Blender only through a shared queue (`tools/gpu-run`; `tools/cpu-run` for jobs that neither render
   nor bake, never a church build or a look check), never directly (`--version`/`--help` and
   process checks such as `pgrep -fl blender` are fine).
2. Never force-add ignored paths (`library/`, `.cache/`, `shots/`, `dist/`, `models-preview/`) to git.
3. Commits only with the GitHub noreply address, never a work address.
4. Cloudflare: never touch a Worker other than `cathedrals`.
5. The GPU queue: never reset it, kill all its jobs or change its groups (the owner manages them).
Edit / Write:
6. Build output is never edited by hand: `models/`, `models-preview/`, `dist/` (rebuild instead).

Exit 2 blocks the tool call; the message on stderr goes to the agent. Must run on the system Python 3.9.
"""

import json
import os
import re
import subprocess
import sys

# What may stand between the start of a command and the program: shell words (a loop's `do`, 2026-12-23),
# variables, and wrappers with their options.
PREFIX = (r"((do|then|else|elif|if|while|until|!|\{|exec|nohup|time|env|command)\s+|\w+=\S*\s+"
          r"|(xargs|caffeinate|nice|timeout)(\s+-\S+)*(\s+(\d+\w?|\{\}))?(\s+-\S+)*\s+)*")
BLENDER_LAUNCH = [
    re.compile(r"Blender\.app/Contents/MacOS/Blender(\s|$|[\"';&|)])"),  # also "B=.../Blender; $B -b ..."
    re.compile(r"(^\s*|[;&|(]\s*|\b(ba|z)?sh\s+-\w*c\s+[\"']\s*|\b(exec|nohup|time)\s+)" + PREFIX + r"[\"']?(\S*/)?blender[\"']?(\s|$)",
               re.IGNORECASE | re.MULTILINE),
]
THROUGH_QUEUE = re.compile(r"(^|[\s;&|/(])(gpu|cpu)-run\s")
CPU_QUEUE = re.compile(r"(^|[\s;&|/(])cpu-run\s")
NEEDS_GPU = re.compile(r"build_church\.py|look_check\.cjs")
VERSION_ONLY = re.compile(r"[Bb]lender[\"']?\s+(--version|-v|--help|-h)\s*(\d?>\S*\s*)*($|[;&|])", re.MULTILINE)
HEREDOC = re.compile(r"<<-?\s*([\"']?)(\w+)\1[^\n]*\n")

IGNORED = re.compile(r"(^|\s|/)(library|\.cache|shots|dist|models-preview)(/|\s|$)")
FORCE_ADD = re.compile(r"\bgit\s+(-C\s+\S+\s+)?add\b[^;&|\n]*\s(-f|--force)\b")
COMMIT = re.compile(r"\bgit\s+(-C\s+\S+\s+)?(-c\s+\S+\s+)*commit\b")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
NOREPLY = "users.noreply.github.com"

WRANGLER = re.compile(r"\bwrangler\b")
OTHER_WORKER = re.compile(r"--name[= ]\s*(?!cathedrals\b)\S+")
WRANGLER_DELETE = re.compile(r"\bwrangler\s+(\S+\s+)*delete\b")

QUEUE_ADMIN = re.compile(r"\bpueue\s+(reset\b|kill\s+(-a|--all)\b|parallel\b|group\s+(add|remove|rm)\b)")

GENERATED = [
    (re.compile(r"^models/[^/]+/"), "church build output (rebuild it with tools/blender/build_church.py through tools/gpu-run)"),
    (re.compile(r"^models-preview/"), "preview build output (tools/preview.py)"),
    (re.compile(r"^dist/"), "publish output (node tools/publish.mjs)"),
]


def block(message):
    sys.stderr.write(message.strip() + "\n")
    sys.exit(2)


def without_heredocs(command):
    """Drop heredoc bodies: text written to a file or fed to Python is not a launch."""
    start = 0
    while True:
        m = HEREDOC.search(command, start)
        if not m:
            return command
        end = re.compile(r"^\s*" + re.escape(m.group(2)) + r"\s*$", re.MULTILINE).search(command, m.end())
        if not end:
            return command[:m.end()]
        command = command[:m.end()] + command[end.end():]
        start = m.end()


INSPECT = re.compile(r"^\s*(ls|which|type|stat|file|test|\[|pgrep|pkill|ps|command\s+-v)\b")
SEGMENTS = re.compile(r"&&|\|\||[;&|\n]")


def check_blender(command):
    if any(CPU_QUEUE.search(seg) and NEEDS_GPU.search(seg) for seg in SEGMENTS.split(command)):
        block("""
tools/cpu-run is for Blender jobs that neither render nor bake (cleric bodies and cloth). Church builds and
look checks need the GPU to themselves: queue them with tools/gpu-run (AGENTS.md, "GPU jobs").""")
    launches = [seg for seg in SEGMENTS.split(command)
                if any(p.search(seg) for p in BLENDER_LAUNCH) and not INSPECT.search(seg)]
    if not launches:
        return
    if all(THROUGH_QUEUE.search(seg) or VERSION_ONLY.search(seg) for seg in launches):
        return
    block("""
Blender is never started directly (AGENTS.md, "GPU jobs"): every Blender build goes through the shared GPU
queue (pueue group "gpu", one job at a time, shared with the arhitekt project and other sessions):
  tools/gpu-run "cathedrals:<what>" blender -b --factory-startup --python-exit-code 1 --python tools/blender/build_church.py -- ...
Run it in the background for long bakes. See the queue with `pueue status --group gpu`; never kill or
reorder jobs you did not queue.""")


def check_git(command, cwd):
    if FORCE_ADD.search(command) and IGNORED.search(command):
        block("""
library/, .cache/, shots/, dist/ and models-preview/ are never committed (AGENTS.md, "Git"); they are
ignored on purpose. Do not force-add them.""")
    if not COMMIT.search(command):
        return
    for email in (m.group(0) for m in EMAIL.finditer(command)):
        if NOREPLY not in email and email != "noreply@anthropic.com":
            block(f"""
Commits use the GitHub noreply address in this repo's git config, never another address ({email})
(AGENTS.md, "Remote").""")
    try:
        configured = subprocess.run(["git", "config", "user.email"], cwd=cwd, capture_output=True,
                                    text=True, timeout=5).stdout.strip()
    except Exception:
        return
    if configured and NOREPLY not in configured:
        block(f"""
This repo's git user.email is {configured}; commits must use the GitHub noreply address (AGENTS.md,
"Remote"). Ask the owner to fix the git config before committing.""")


def check_wrangler(command):
    if not WRANGLER.search(command):
        return
    if WRANGLER_DELETE.search(command) or OTHER_WORKER.search(command):
        block("""
Only the `cathedrals` Worker is ours (AGENTS.md, "Deploy"): never touch or delete another Worker on the
Cloudflare account. Deploy with `node tools/publish.mjs --deploy`.""")


def check_queue(command):
    if QUEUE_ADMIN.search(command):
        block("""
The shared GPU queue is managed by the owner: do not reset it, kill all its jobs or change its groups.
Queue jobs with tools/gpu-run; `pueue status --group gpu` shows the queue.""")


def check_generated(path, root):
    if not path:
        return
    full = os.path.abspath(os.path.join(root, path))
    if not full.startswith(root + os.sep):
        return
    rel = os.path.relpath(full, root).replace(os.sep, "/")
    for pattern, what in GENERATED:
        if pattern.search(rel):
            block(f"""
{rel} is {what}. Build output is never edited by hand (AGENTS.md): change the source and rebuild.""")


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    tool = data.get("tool_name", "")
    args = data.get("tool_input") or {}
    cwd = data.get("cwd") or os.getcwd()
    root = os.path.abspath(os.environ.get("CLAUDE_PROJECT_DIR") or cwd)
    if tool == "Bash":
        command = without_heredocs(args.get("command", ""))
        check_blender(command)
        check_git(command, cwd)
        check_wrangler(command)
        check_queue(command)
    elif tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        check_generated(args.get("file_path") or args.get("notebook_path"), root)


if __name__ == "__main__":
    main()
