"""Write a church's colliders into its built manifest without a bake (pure Python).

    python3 -I tools/blender/recollide.py <id> [...]

Colliders are invisible: they are in the manifest only, not in the glb or the lightmaps. This refuses unless
the rest of the definition is what was built (the recorded `source` must be the hash of today's definition with
the committed colliders in it). As everywhere, the hash covers church.manifest(), not every vertex: use this only for a
change to colliders, never together with a change to geometry.
"""
import importlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import church  # noqa: E402
import inputs  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))


def recollide(built, fresh):
    """The built manifest with the colliders (and `source`) of the fresh definition; ValueError when
    anything else changed since the build."""
    if church.source_hash({**fresh, "colliders": built["colliders"]}) != built["source"]:
        raise ValueError("more than the colliders changed since the build: rebuild this church")
    return {**built, "colliders": fresh["colliders"], "source": church.source_hash(fresh)}


def main(ids):
    for cid in ids:
        path = os.path.join(ROOT, "models", cid, "manifest.json")
        with open(path) as fh:
            text = fh.read()
        built = json.loads(text)
        if built.get("inputs") != inputs.input_hashes():
            raise SystemExit(f"{cid}: textures, scans, weathering or assets changed: rebuild this church")
        fresh = church.manifest(importlib.import_module(f"churches.{cid}").build())
        try:
            new = recollide(built, fresh)
        except ValueError as e:
            raise SystemExit(f"{cid}: {e}")
        for kw in ({"indent": 1}, {"indent": 2}, {}):  # keep the file's own layout
            if json.dumps(built, **kw).strip() == text.strip():
                break
        else:
            raise SystemExit(f"{cid}: unknown manifest layout")
        with open(path, "w") as fh:
            fh.write(json.dumps(new, **kw) + ("\n" if text.endswith("\n") else ""))
        print(f"{cid}: {len(built['colliders'])} -> {len(new['colliders'])} colliders")


if __name__ == "__main__":
    main(sys.argv[1:])
