"""Preview builds for iterating on church shapes: no light bake, a few seconds per church.

Usage: python3 -I tools/preview.py [--once] [id ...]

Builds every church of every period (src/world/periods.json; or only the ids given) with
`build_church.py --preview` into models-preview/<id>/, then watches tools/blender/ and rebuilds on
save: a change to churches/<id>.py rebuilds that church, a change to any other builder file (kit,
geom, church, textures, glass_pattern, build_church, check_build) rebuilds all of them. Test files
are ignored. `--once` builds and exits. Blender comes from $BLENDER, else `blender` on the PATH.

Open the page with ?preview (http://localhost:8200/?preview): it loads models-preview/ and lights
the churches live, and reloads by itself, keeping your position, when a preview build finishes.
The first build of a window shape draws its glass pattern (slow, pure Python); later builds reuse
it from .cache/glass/ (every build does).
"""
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDER_DIR = os.path.join(ROOT, "tools", "blender")
CHURCH_DIR = os.path.join(BUILDER_DIR, "churches")
OUT = os.path.join(ROOT, "models-preview")
POLL = 0.4  # seconds between checks for saved files
BUILD_TIMEOUT = 600  # seconds before a hung Blender build is stopped


def church_ids():
    """Every church of every built period (src/world/periods.json, then each period's layout), in index
    order. A planned period (still being built) has no layout."""
    world = os.path.join(ROOT, "src", "world")
    with open(os.path.join(world, "periods.json")) as fh:
        periods = json.load(fh)["periods"]
    ids = []
    for p in periods:
        if p.get("planned"):
            continue
        with open(os.path.join(world, p["layout"])) as fh:
            ids += [c["id"] for c in json.load(fh)["churches"]]
    return ids


def sources():
    """Builder source files -> mtime. Keys are paths relative to tools/blender/."""
    found = {}
    for d in (BUILDER_DIR, CHURCH_DIR):
        for name in os.listdir(d):
            if name.endswith(".py") and not name.startswith("test_"):
                path = os.path.join(d, name)
                try:
                    found[os.path.relpath(path, BUILDER_DIR)] = os.stat(path).st_mtime_ns
                except FileNotFoundError:  # removed between listdir and stat (git checkout, editor save)
                    continue
    return found


def affected(changed, ids):
    """The church ids a set of changed source files (relative paths) needs rebuilt, in layout order."""
    hit = set()
    for rel in changed:
        head, name = os.path.split(rel)
        if head == "churches":
            cid = name[:-3]
            if cid in ids:
                hit.add(cid)
        else:
            return list(ids)
    return [c for c in ids if c in hit]


def build(blender, cid):
    t = time.time()
    cmd = [blender, "-b", "--factory-startup", "--python-exit-code", "1",
           "--python", os.path.join(BUILDER_DIR, "build_church.py"), "--", cid, os.path.join(OUT, cid), "--preview"]
    try:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=BUILD_TIMEOUT)
    except subprocess.TimeoutExpired:
        print(f"{time.strftime('%H:%M:%S')}  {cid}: stopped after {BUILD_TIMEOUT} s (hung?); the page keeps the "
              "last good build", flush=True)
        return False
    dt = time.time() - t
    if r.returncode == 0:
        print(f"{time.strftime('%H:%M:%S')}  {cid}: built in {dt:.1f} s", flush=True)
        return True
    # Show the error: the traceback (Python) or the builder's own ERROR lines.
    lines = (r.stdout + r.stderr).splitlines()
    start = next((i for i, l in enumerate(lines) if l.startswith("Traceback")), None)
    shown = lines[start:] if start is not None else [l for l in lines if "ERROR" in l or "Error" in l][-15:]
    print(f"{time.strftime('%H:%M:%S')}  {cid}: FAILED after {dt:.1f} s; the page keeps the last good build", flush=True)
    for l in shown[-25:]:
        print("    " + l, flush=True)
    return False


def main():
    args = sys.argv[1:]
    once = "--once" in args
    ids = [a for a in args if a != "--once"]
    known = church_ids()
    unknown = [c for c in ids if c not in known]
    if unknown:
        sys.exit(f"unknown church id(s) {unknown}; the periods have {known}")
    ids = ids or known
    blender = os.environ.get("BLENDER") or shutil.which("blender")
    if not blender:
        sys.exit("Blender not found: put `blender` on the PATH or set BLENDER")

    seen = sources()
    ok = [build(blender, c) for c in ids]
    if once:
        sys.exit(0 if all(ok) else 1)
    print("watching tools/blender/ (Ctrl+C to stop); page: http://localhost:8200/?preview", flush=True)
    try:
        while True:
            time.sleep(POLL)
            if sources() == seen:
                continue
            time.sleep(POLL)  # let an editor finish writing (several files saved at once)
            now = sources()
            changed = {k for k in now.keys() | seen.keys() if now.get(k) != seen.get(k)}
            seen = now
            for cid in affected(changed, ids):
                build(blender, cid)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
