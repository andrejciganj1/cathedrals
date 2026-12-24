#!/usr/bin/env python3
"""Inputs of the built clerics (tools/blender/build_cleric.py), locked in assets/people/LOCK.json.

  python3 -I tools/people.py fetch     download the inputs into .cache/mpfb/ (git-ignored), check their
                                       sha256 and unpack them where the build looks for them
  python3 -I tools/people.py verify    licences and records of the inputs, and that every built model
                                       (models/clergy/<id>.glb) is the one the lock names and was built by
                                       the current build script (a publish gate and CI step)
  python3 -I tools/people.py stamp ID  record models/clergy/ID.glb in the lock (run it after each build)

Assets follow cc0.py's licence rules. A `tool` (the MPFB add-on, GPL) is used like Blender itself: it
runs in the build, none of its code is shipped; its data and what it generates are CC0.
"""
import json
import os
import sys
import urllib.request
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cc0  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCK = os.path.join(ROOT, "assets", "people", "LOCK.json")
CACHE = os.path.join(ROOT, ".cache", "mpfb")
BUILD = os.path.join(ROOT, "tools", "blender", "build_cleric.py")
MODELS = os.path.join(ROOT, "models", "clergy")
TOOL_LICENCES = ("GPL-3.0-or-later",)


def load():
    with open(LOCK) as fh:
        return json.load(fh)


def save(lock):
    with open(LOCK, "w") as fh:
        json.dump(lock, fh, indent=2, sort_keys=True)
        fh.write("\n")


def inputs_hash(lock):
    """What a built model depends on: the build script and the locked inputs."""
    import hashlib
    h = hashlib.sha256()
    with open(BUILD, "rb") as fh:
        h.update(fh.read())
    for name in sorted(lock["inputs"]):
        h.update(lock["inputs"][name]["sha256"].encode())
    return h.hexdigest()


def fetch(lock):
    os.makedirs(CACHE, exist_ok=True)
    for name, a in sorted(lock["inputs"].items()):
        path = os.path.join(CACHE, a["file"])
        if not (os.path.exists(path) and cc0.sha256_file(path) == a["sha256"]):
            print("fetching", a["url"], flush=True)
            req = urllib.request.Request(a["url"], headers={"User-Agent": "cathedrals-build"})
            with urllib.request.urlopen(req) as res, open(path + ".part", "wb") as out:
                while block := res.read(1 << 20):
                    out.write(block)
            if cc0.sha256_file(path + ".part") != a["sha256"]:
                os.remove(path + ".part")
                raise SystemExit(f"{name}: the download does not match the locked sha256")
            os.replace(path + ".part", path)
        dest = os.path.join(CACHE, a["unpack"])
        if not os.path.isdir(dest):
            with zipfile.ZipFile(path) as z:
                for info in z.infolist():      # no path may leave the destination
                    target = os.path.realpath(os.path.join(dest, info.filename))
                    if not target.startswith(os.path.realpath(dest) + os.sep) and target != os.path.realpath(dest):
                        raise SystemExit(f"{name}: unsafe path in archive: {info.filename}")
                z.extractall(dest)
        print("ready", name, dest)


def verify(lock):
    errs = []
    for name, a in sorted(lock["inputs"].items()):
        for key in ("page", "url", "sha256", "file", "unpack", "authors", "use"):
            if not a.get(key):
                errs.append(f"{name}: no {key}")
        if a.get("tool"):
            if not any(str(a.get("licence", "")).startswith(t) for t in TOOL_LICENCES):
                errs.append(f"{name}: tool licence {a.get('licence')!r} is not one of {', '.join(TOOL_LICENCES)}")
        else:
            errs += cc0.licence_errors(name, a)
        path = os.path.join(CACHE, a.get("file", ""))
        if a.get("file") and os.path.exists(path) and cc0.sha256_file(path) != a.get("sha256"):
            errs.append(f"{name}: .cache/mpfb/{a['file']} differs from the lock (fetch again)")
    want = inputs_hash(lock)
    built = sorted(f[:-4] for f in os.listdir(MODELS) if f.endswith(".glb")) if os.path.isdir(MODELS) else []
    for mid in sorted(set(built) | set(lock["models"])):
        m = lock["models"].get(mid)
        path = os.path.join(MODELS, mid + ".glb")
        if m is None:
            errs.append(f"models/clergy/{mid}.glb is not in the lock (build it with build_cleric.py)")
        elif not os.path.exists(path):
            errs.append(f"models/clergy/{mid}.glb is in the lock but missing")
        elif cc0.sha256_file(path) != m["sha256"]:
            errs.append(f"models/clergy/{mid}.glb differs from the lock (rebuild it)")
        elif m["inputs"] != want:
            errs.append(f"models/clergy/{mid}.glb is stale: build_cleric.py or its inputs changed (rebuild it)")
    return errs


def stamp(lock, mid):
    lock["models"][mid] = {"inputs": inputs_hash(lock), "sha256": cc0.sha256_file(os.path.join(MODELS, mid + ".glb"))}
    save(lock)


def main(argv):
    lock = load()
    if argv[:1] == ["fetch"]:
        fetch(lock)
    elif argv[:1] == ["verify"]:
        errs = verify(lock)
        for e in errs:
            print(e)
        print("OK" if not errs else f"{len(errs)} problem(s)")
        return 1 if errs else 0
    elif argv[:1] == ["stamp"] and len(argv) == 2:
        stamp(lock, argv[1])
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
