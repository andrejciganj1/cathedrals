"""Checks a church build output directory (pure Python, stdlib only).

`check(out_dir, church_id, budget_mb=None, allow_quick=False) -> list[str]`: empty means pass.
The download size is reported, not gated (owner, 2026-12-02: optimise later); pass budget_mb to gate it.
A quick build (manifest `"quick": true`, low-sample lightmaps) is an error unless allow_quick.
`blenderVersion` (bpy.app.version_string) is optional (older manifests lack it), a string when present.
`candles` (checked when present; every church writes it) and `lamps` (optional: written only by a church that has flame-only lights) are
lists of [x, y, z] points with finite numbers, in three.js church-local metres inside the bounds.
`sideDoors` (optional: doorways other than the main door) is a list of {x, z, width, inward}: finite
numbers, width > 0, inward a horizontal axis-aligned unit vector [x, 0, z].
CLI: python3 -I tools/blender/check_build.py <out_dir> <church_id> [--allow-quick]
"""
from __future__ import annotations

import json
import math
import os
import struct
import sys

REQUIRED = ("id", "era", "door", "bounds", "colliders", "interiors", "windows", "quiz", "panel", "candles",
            "model", "source", "lightmaps", "bakeSun", "lightmapEncoding")
MB = 1024 * 1024


def glb_json(path):
    """The JSON chunk of a binary glTF file as a dict; ValueError if it is not a glb."""
    with open(path, "rb") as fh:
        data = fh.read()
    if len(data) < 20:
        raise ValueError(f"{path}: too short for a glb")
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2:
        raise ValueError(f"{path}: not a glTF 2 binary")
    if length != len(data):
        raise ValueError(f"{path}: header length {length} but file has {len(data)} bytes")
    clen, ctype = struct.unpack_from("<I4s", data, 12)
    if ctype != b"JSON" or 20 + clen > len(data):
        raise ValueError(f"{path}: first chunk is not JSON")
    return json.loads(data[20:20 + clen].decode("utf-8"))


def _files(manifest):
    """Relative paths of every file the manifest names (model, lightmaps, glass textures)."""
    out = []
    if isinstance(manifest.get("model"), str):
        out.append(manifest["model"])
    for v in (manifest.get("lightmaps") or {}).values():
        if isinstance(v, dict) and isinstance(v.get("file"), str):
            out.append(v["file"])
    for st in (manifest.get("lightSets") or {}).values():
        for v in ((st or {}).get("lightmaps") or {}).values() if isinstance(st, dict) else []:
            if isinstance(v, dict) and isinstance(v.get("file"), str):
                out.append(v["file"])
    for w in manifest.get("windows") or []:
        if isinstance(w, dict) and isinstance(w.get("texture"), str):
            out.append(w["texture"])
    return out


def total_bytes(out_dir, manifest):
    """Bytes of the existing files the manifest names (each counted once)."""
    seen = set()
    total = 0
    for rel in _files(manifest):
        p = os.path.join(out_dir, rel)
        if rel not in seen and os.path.isfile(p):
            seen.add(rel)
            total += os.path.getsize(p)
    return total


def _point_errors(m, key):
    """Errors for the point list m[key] (candles, lamps): each an [x, y, z] of finite numbers inside
    the manifest bounds (1 cm tolerance)."""
    pts = m.get(key)
    if pts is None:
        return []
    if not isinstance(pts, list):
        return [f"manifest: {key} must be a list of [x, y, z] points"]
    b = m.get("bounds") if isinstance(m.get("bounds"), dict) else {}
    lo, hi = b.get("min"), b.get("max")
    errs = []
    for i, p in enumerate(pts):
        if not (isinstance(p, list) and len(p) == 3 and all(
                isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in p)):
            errs.append(f"manifest: {key}[{i}] must be [x, y, z] with finite numbers, not {p!r}")
        elif isinstance(lo, list) and isinstance(hi, list) and len(lo) == len(hi) == 3 and \
                not all(lo[a] - 0.01 <= p[a] <= hi[a] + 0.01 for a in range(3)):
            errs.append(f"manifest: {key}[{i}] {p} lies outside the church bounds")
    return errs


def _side_door_errors(m):
    doors = m.get("sideDoors")
    if doors is None:
        return []
    if not isinstance(doors, list):
        return ["manifest: sideDoors must be a list"]

    def num(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)

    errs = []
    for i, d in enumerate(doors):
        inward = d.get("inward") if isinstance(d, dict) else None
        if not (isinstance(d, dict) and num(d.get("x")) and num(d.get("z")) and num(d.get("width"))
                and d["width"] > 0):
            errs.append(f"manifest: sideDoors[{i}] needs finite x, z and a positive width")
        elif not (isinstance(inward, list) and len(inward) == 3 and all(num(v) for v in inward)
                  and inward[1] == 0 and sorted(abs(v) for v in inward) == [0, 0, 1]):
            errs.append(f"manifest: sideDoors[{i}].inward must be a horizontal axis-aligned unit vector, "
                        f"not {inward!r}")
    return errs


def _full_light_errors(m, lightmaps):
    """A full-light build (`lighting: "full"`, build_church.py --full-light): log-encoded lightmaps,
    each with `stops` > 0; an `apron` naming a lightmapped mesh, with a rectangle and the open-ground
    irradiance it blends to; a bakeSun that includes the direct light. Without `lighting` nothing is
    required (the default build)."""
    if "lighting" not in m:
        return []
    if m["lighting"] != "full":
        return [f"manifest: lighting must be 'full' when present, not {m['lighting']!r}"]
    errs = []
    if (m.get("lightmapEncoding") or {}).get("transfer") != "log2":
        errs.append("manifest: a full-light build needs lightmapEncoding.transfer 'log2'")
    for name, v in lightmaps.items():
        if isinstance(v, dict) and not (isinstance(v.get("stops"), (int, float)) and v["stops"] > 0):
            errs.append(f"lightmap {name!r}: a full-light lightmap needs stops > 0")
    a = m.get("apron")
    if not isinstance(a, dict):
        return errs + ["manifest: a full-light build needs an apron"]
    errs += _apron_errors(a, lightmaps)
    if not (m.get("bakeSun") or {}).get("includesDirect"):
        errs.append("manifest: a full-light bakeSun must say includesDirect")
    return errs


def _apron_errors(a, lightmaps, where="apron"):
    if a.get("mesh") not in lightmaps:
        return [f"{where} mesh {a.get('mesh')!r} has no lightmap"]
    errs = []
    lo, hi = a.get("min"), a.get("max")
    if not (isinstance(lo, list) and isinstance(hi, list) and len(lo) == len(hi) == 2 and all(
            isinstance(v, (int, float)) for v in lo + hi) and lo[0] < hi[0] and lo[1] < hi[1]):
        errs.append(f"{where}: min and max must be [x, z] with min < max")
    if not (isinstance(a.get("open"), list) and len(a["open"]) == 3 and all(
            isinstance(v, (int, float)) and v > 0 for v in a["open"])):
        errs.append(f"{where}: open must be a positive rgb irradiance")
    return errs


def _light_set_errors(m, lightmaps, allow_quick=False):
    """manifest.lightSets (other baked light states, e.g. the night looks): each set lights the same
    meshes as `lightmaps`, with its own apron mesh in place of the day's, log-encoded like them, and has
    a positive interiorAmbient (a quick build's may measure 0) and an apron. A church with `night` in
    its manifest must have a set for every look."""
    sets = m.get("lightSets")
    errs = []
    looks = ((m.get("night") or {}).get("looks") or {}) if isinstance(m.get("night"), dict) else {}
    if sets is None:
        return [f"manifest: night look {k!r} has no light set" for k in looks] if m.get("lighting") == "full" else []
    if not isinstance(sets, dict) or m.get("lighting") != "full":
        return ["manifest: lightSets must be an object, on a full-light build"]
    for k, look in looks.items():
        if not isinstance(look, dict) or look.get("set") not in sets:
            errs.append(f"manifest: night look {k!r} has no light set")
    day_apron = (m.get("apron") or {}).get("mesh")
    want = {n for n in lightmaps if n != day_apron}
    for name, st in sets.items():
        lm = st.get("lightmaps") if isinstance(st, dict) else None
        a = st.get("apron") if isinstance(st, dict) else None
        if not isinstance(lm, dict) or not isinstance(a, dict):
            errs.append(f"light set {name!r}: needs lightmaps and an apron")
            continue
        got = {n for n in lm if n != a.get("mesh")}
        if got != want:
            errs.append(f"light set {name!r}: its meshes differ from the day's ({sorted(got ^ want)[:5]})")
        for n, v in lm.items():
            if not (isinstance(v, dict) and isinstance(v.get("file"), str) and isinstance(v.get("intensity"), (int, float))
                    and v["intensity"] > 0 and isinstance(v.get("stops"), (int, float)) and v["stops"] > 0):
                errs.append(f"light set {name!r}: lightmap {n!r} needs a file, intensity > 0 and stops > 0")
        errs += _apron_errors(a, lm, f"light set {name!r} apron")
        amb = st.get("interiorAmbient")
        if not isinstance(amb, (int, float)) or isinstance(amb, bool) or not (amb > 0 or (allow_quick and amb == 0)):
            errs.append(f"light set {name!r}: interiorAmbient must be a positive number")
    return errs


def check(out_dir: str, church_id: str, budget_mb=None, allow_quick=False) -> list:
    errs = []
    mpath = os.path.join(out_dir, "manifest.json")
    try:
        with open(mpath) as fh:
            m = json.load(fh)
    except (OSError, ValueError) as e:
        return [f"manifest: cannot read {mpath}: {e}"]
    if not isinstance(m, dict):
        return ["manifest: not a JSON object"]

    for k in REQUIRED:
        if k not in m:
            errs.append(f"manifest: missing key {k!r}")
    if "blenderVersion" in m and not isinstance(m["blenderVersion"], str):
        errs.append("manifest: blenderVersion must be a string")
    if m.get("quick") and not allow_quick:
        errs.append("manifest: this is a quick build (low-sample lightmaps); rebuild without --quick")
    if "id" in m and m["id"] != church_id:
        errs.append(f"manifest: id {m['id']!r} is not {church_id!r}")

    errs += _point_errors(m, "candles") + _point_errors(m, "lamps") + _side_door_errors(m)

    for w in m.get("windows") or []:
        if "texture" not in w:
            errs.append(f"window {w.get('id')!r}: no glass texture")
    lightmaps = m.get("lightmaps") or {}
    for name, v in lightmaps.items():
        if not isinstance(v, dict) or not isinstance(v.get("file"), str):
            errs.append(f"lightmap {name!r}: no file")
        elif not isinstance(v.get("intensity"), (int, float)) or not v["intensity"] > 0:
            errs.append(f"lightmap {name!r}: intensity must be a positive number")

    errs += _full_light_errors(m, lightmaps)
    errs += _light_set_errors(m, lightmaps, allow_quick)

    amb = m.get("interiorAmbient")
    if not isinstance(amb, (int, float)) or isinstance(amb, bool) or not amb > 0:
        errs.append("manifest: interiorAmbient must be a positive number")

    for rel in _files(m):
        if not os.path.isfile(os.path.join(out_dir, rel)):
            errs.append(f"missing file {rel}")

    total = total_bytes(out_dir, m)
    if budget_mb is not None and total > budget_mb * MB:
        errs.append(f"over budget: {total} bytes ({total / MB:.2f} MB) > {budget_mb} MB")

    model = m.get("model")
    gpath = os.path.join(out_dir, model) if isinstance(model, str) else None
    if gpath and os.path.isfile(gpath):
        try:
            doc = glb_json(gpath)
        except ValueError as e:
            errs.append(str(e))
        else:
            meshes = {me.get("name"): me for me in doc.get("meshes", [])}
            every = dict(lightmaps)
            for st in (m.get("lightSets") or {}).values():  # a set's own meshes (its apron)
                for name, v in ((st.get("lightmaps") if isinstance(st, dict) else None) or {}).items():
                    every.setdefault(name, v)
            lightmaps = every
            for name in lightmaps:
                me = meshes.get(name)
                if me is None:
                    errs.append(f"lightmap mesh {name!r} is not in {model}")
                elif not all("TEXCOORD_1" in p.get("attributes", {}) for p in me.get("primitives", [])):
                    errs.append(f"lightmap mesh {name!r} has a primitive without TEXCOORD_1")
                elif isinstance(lightmaps[name], dict) and "material" in lightmaps[name]:
                    mats = doc.get("materials", [])
                    used = {mats[p["material"]].get("name") for p in me.get("primitives", [])
                            if isinstance(p.get("material"), int) and p["material"] < len(mats)}
                    if used != {lightmaps[name]["material"]}:
                        errs.append(f"lightmap mesh {name!r}: manifest material {lightmaps[name]['material']!r} "
                                    f"but the glb uses {sorted(map(str, used))}")
            for w in m.get("windows") or []:
                if "mesh" in w and w["mesh"] not in meshes:
                    errs.append(f"window {w.get('id')!r}: mesh {w['mesh']!r} is not in {model}")
    return errs


def main(argv):
    allow_quick = "--allow-quick" in argv
    args = [a for a in argv if a != "--allow-quick"]
    if len(args) != 2:
        print("usage: check_build.py <out_dir> <church_id> [--allow-quick]", file=sys.stderr)
        return 2
    errs = check(args[0], args[1], allow_quick=allow_quick)
    try:
        with open(os.path.join(args[0], "manifest.json")) as fh:
            total = total_bytes(args[0], json.load(fh))
        print(f"size {total} bytes ({total / MB:.2f} MB; reported, not gated)")
    except (OSError, ValueError):
        pass
    for e in errs:
        print("ERROR", e)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
