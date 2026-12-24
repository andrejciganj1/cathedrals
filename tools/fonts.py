"""Period lettering fonts: fetch, instance, rename, subset (WOFF2) and record in fonts/LOCK.json.

Usage (needs fontTools and brotli: `pip install fonttools brotli`; only for building, not for checks):
  python3 -I tools/fonts.py build [name ...]   # rebuild fonts/<name>.woff2 from the recipes in the lock
  python3 -I tools/fonts.py list

fonts/LOCK.json holds one recipe per face (source pinned to a commit, its sha256, licence, authors,
variable-font instance) and what the build wrote (file sha256 and bytes). The check is in Node
(tools/fonts_check.mjs, also a publish gate): licences, hashes, licence files, glyph coverage.

Licences: SIL OFL 1.1 is allowed for fonts (owner, 2026-12-05), besides CC0, CC BY, CC BY-SA and public
domain. A subset is a Modified Version under the OFL, which may not carry a Reserved Font Name, so
every face is renamed "Cathedrals <Name>" inside the file (name table) and in the CSS; the credit in
the settings menu names the original font and its authors. Originals are cached in .cache/fonts/
(git-ignored), never committed.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "fonts" / "LOCK.json"
CACHE = ROOT / ".cache" / "fonts"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def fetch(url, want=None):
    """The bytes at url, cached by URL hash; checked against want (sha256) when given."""
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / sha256(url.encode())
    if not path.exists():
        # curl, not urllib: it uses the system's certificate store (python.org builds ship none)
        r = subprocess.run(["curl", "-sSfL", "--max-time", "120", "-A", "cathedrals-fonts/1.0", url], capture_output=True)
        if r.returncode != 0:
            raise SystemExit(f"fonts: {url}: curl failed: {r.stderr.decode().strip()}")
        path.write_bytes(r.stdout)
    data = path.read_bytes()
    if want and sha256(data) != want:
        raise SystemExit(f"fonts: {url} has sha256 {sha256(data)}, the lock says {want}")
    return data


def unicodes(spec):
    """'U+0020-007E,U+00A0' -> [0x20, ..., 0xA0]"""
    out = []
    for part in spec.split(","):
        part = part.strip().upper().removeprefix("U+")
        lo, _, hi = part.partition("-")
        out.extend(range(int(lo, 16), int(hi or lo, 16) + 1))
    return out


def rename(font, family):
    """Every name the OFL counts as the font's name -> family (Regular); copyright and licence kept."""
    name = font["name"]
    ps = family.replace(" ", "") + "-Regular"
    for rec in list(name.names):
        if rec.nameID in (16, 17, 21, 22, 25) or rec.nameID >= 256:
            name.removeNames(nameID=rec.nameID)
    values = {1: family, 2: "Regular", 3: f"{ps};cathedrals", 4: family, 6: ps}
    for nid, value in values.items():
        name.removeNames(nameID=nid)
        name.setName(value, nid, 3, 1, 0x409)
    if not name.getDebugName(13):
        name.setName("This Font Software is licensed under the SIL Open Font License, Version 1.1.", 13, 3, 1, 0x409)
    if not name.getDebugName(14):
        name.setName("https://openfontlicense.org", 14, 3, 1, 0x409)
    if "CFF " in font:
        raise SystemExit("fonts: CFF fonts are not handled (rename the CFF name too)")


def build(key, rec, subset_spec):
    from io import BytesIO
    from fontTools.ttLib import TTFont
    from fontTools import subset
    from fontTools.varLib.instancer import instantiateVariableFont

    src = fetch(rec["source_url"], rec.get("source_sha256"))
    rec["source_sha256"] = sha256(src)
    lic = fetch(rec["licence_url"])
    lic_path = ROOT / rec["licence_file"]
    lic_path.parent.mkdir(parents=True, exist_ok=True)
    lic_path.write_bytes(lic)

    # recalcTimestamp=False: the build is deterministic (head.modified stays the original's)
    font = TTFont(BytesIO(src), recalcTimestamp=False)
    if "fvar" in font:
        axes = {a.axisTag: rec.get("instance", {}).get(a.axisTag, a.defaultValue) for a in font["fvar"].axes}
        font = instantiateVariableFont(font, axes, updateFontNames=False)
        font.recalcTimestamp = False
        font["OS/2"].usWeightClass = 400  # one weight per face: CSS asks for normal
    rename(font, rec["family"])

    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "clig", "calt", "ccmp", "locl", "mark", "mkmk", "case", "cpsp"]
    opts.name_IDs = ["*"]
    opts.name_languages = [0x409]
    opts.hinting = False
    opts.notdef_outline = True
    opts.glyph_names = False
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=unicodes(subset_spec))
    sub.subset(font)
    out = ROOT / rec["file"]
    out.parent.mkdir(parents=True, exist_ok=True)
    buf = BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    data = buf.getvalue()
    out.write_bytes(data)
    rec["sha256"] = sha256(data)
    rec["bytes"] = len(data)
    print(f"{key}: {rec['file']} {len(data)} bytes ({rec['based_on']})")


def main(argv):
    lock = json.loads(LOCK.read_text())
    if not argv or argv[0] not in ("build", "list"):
        raise SystemExit(__doc__)
    if argv[0] == "list":
        for key, rec in lock["fonts"].items():
            print(f"{key}: {rec['family']} <- {rec['based_on']} ({rec['licence']}), {rec.get('bytes', '?')} bytes")
        return
    names = argv[1:] or list(lock["fonts"])
    for key in names:
        if key not in lock["fonts"]:
            raise SystemExit(f"fonts: no recipe {key}")
        build(key, lock["fonts"][key], lock["subset"])
    LOCK.write_text(json.dumps(lock, indent=2, ensure_ascii=True) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
