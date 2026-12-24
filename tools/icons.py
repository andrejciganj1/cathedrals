"""Icons of the Rus' and Muscovy iconostasis: derive, atlas, verify.

Every icon is a faithful photographic reproduction of a two-dimensional public-domain painting
(EU DSM Directive Art. 14; Wikimedia Commons "PD-Art"), recorded in assets/icons/LOCK.json in the
entry format of assets/cc0/LOCK.json (page, licence, authors, pd_basis, downloaded, originals with url,
bytes and sha256, derivatives with file, px and sha256) plus `work` (subject, date, attribution and
holding as Commons gives them; to be checked before any of it becomes player-facing text). The licence
rules are tools/cc0.py's (`licence_errors`); this separate lock could be folded into the CC0 lock as
`kind: "image"` assets.

Originals are kept in .cache/icons/originals/ (git-ignored); derivatives (long side at most DERIVE_PX,
WebP) are committed under assets/icons/<name>/color.webp. The atlas,
assets/icons/atlas.webp, is made from the derivatives with the layout of tools/blender/iconostasis.py
(assets/icons/atlas.json records its sha256 and layout hash); the church build embeds it in the glb as
the icon panels' colour map, and the church's manifest records its sha256 (`artwork`).

  python3 -I tools/icons.py derive [<name> ...]   remake derivatives from the cached originals
  python3 -I tools/icons.py atlas                 remake the atlas from the derivatives
  python3 -I tools/icons.py verify                licences, derivatives and atlas against the lock

`derive` and `atlas` need Pillow; `verify` is stdlib only (the gate test imports it).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, "blender")):
    if p not in sys.path:
        sys.path.insert(0, p)

import cc0  # noqa: E402
import iconostasis  # noqa: E402

ASSETS = os.path.join(ROOT, "assets", "icons")
LOCK = os.path.join(ASSETS, "LOCK.json")
CACHE = os.path.join(ROOT, ".cache", "icons", "originals")
ATLAS = os.path.join(ASSETS, "atlas.webp")
ATLAS_JSON = os.path.join(ASSETS, "atlas.json")
DERIVE_VERSION = 1
DERIVE_PX = 768
DERIVE = f"tools/icons.py derive v{DERIVE_VERSION}: RGB, Lanczos to at most {DERIVE_PX} px on the long side, WebP quality 90"
ATLAS_QUALITY = 88


def sha256_file(path):
    return cc0.sha256_file(path)


def load_lock(path=LOCK):
    with open(path) as fh:
        return json.load(fh)


def save_lock(lock, path=LOCK):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(lock, fh, indent=2, sort_keys=True, ensure_ascii=False)
        fh.write("\n")


def derive(names=None):
    from PIL import Image
    lock = load_lock()
    for name in names or sorted(lock["assets"]):
        a = lock["assets"][name]
        src = os.path.join(CACHE, a["originals"]["color"]["file"])
        if sha256_file(src) != a["originals"]["color"]["sha256"]:
            raise SystemExit(f"{name}: cached original differs from the lock")
        im = Image.open(src).convert("RGB")
        k = min(1.0, DERIVE_PX / max(im.size))
        if k < 1:
            im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        d = os.path.join(ASSETS, name)
        os.makedirs(d, exist_ok=True)
        out = os.path.join(d, "color.webp")
        im.save(out, "WEBP", quality=90, method=6)
        a["derivatives"] = {"color": {"file": "color.webp", "px": max(im.size), "sha256": sha256_file(out)}}
        a["derive"] = DERIVE
        print(f"{name}: {im.size[0]}x{im.size[1]}")
    save_lock(lock)


def _cover(im, aspect, crop):
    """The centred part of `im` (after the fractional `crop`) with width/height `aspect`."""
    l, t, r, b = crop
    im = im.crop((round(l * im.width), round(t * im.height), round(r * im.width), round(b * im.height)))
    if im.width / im.height > aspect:
        w = round(im.height * aspect)
        x = (im.width - w) // 2
        return im.crop((x, 0, x + w, im.height))
    h = round(im.width / aspect)
    y = (im.height - h) // 2
    return im.crop((0, y, im.width, y + h))


def build_atlas():
    from PIL import Image
    lock = load_lock()
    rects = iconostasis.atlas()
    sheet = Image.new("RGB", (iconostasis.ATLAS_W, iconostasis.ATLAS_H), (40, 30, 20))
    pad = iconostasis.PAD
    for name, (x0, y0, x1, y1) in sorted(rects.items()):
        a = lock["assets"][name]
        im = Image.open(os.path.join(ASSETS, name, a["derivatives"]["color"]["file"])).convert("RGB")
        w, h = x1 - x0, y1 - y0
        im = _cover(im, w / h, iconostasis.CROP.get(name, iconostasis.EDGE)).resize((w, h), Image.LANCZOS)
        # bleed: the image stretched by pad px on every side, then the image itself on top
        big = im.resize((w + 2 * pad, h + 2 * pad), Image.NEAREST)
        sheet.paste(big, (x0 - pad, y0 - pad))
        sheet.paste(im, (x0, y0))
    sheet.save(ATLAS, "WEBP", quality=ATLAS_QUALITY, method=6)
    meta = {"image": "atlas.webp", "sha256": sha256_file(ATLAS), "layout": iconostasis.layout_hash(),
            "size": [iconostasis.ATLAS_W, iconostasis.ATLAS_H]}
    with open(ATLAS_JSON, "w") as fh:
        json.dump(meta, fh, indent=2, sort_keys=True)
        fh.write("\n")
    print(f"atlas {ATLAS}: {len(rects)} icons, {os.path.getsize(ATLAS)} bytes")


def verify(lock=None):
    """Errors (list of str); empty = OK. The licence rules of tools/cc0.py; an asset whose licence
    asks for attribution is refused (the game shows no asset credits yet); every derivative's
    sha256; every icon the iconostasis uses is in the lock; the atlas matches atlas.json and the
    current layout."""
    lock = lock or load_lock()
    errs = []
    for name, a in sorted(lock["assets"].items()):
        errs += cc0.licence_errors(name, a)
        if cc0.LICENCES.get(a.get("licence"), (False,))[0]:
            errs.append(f"{name}: {a['licence']} needs a credit in the game, which does not show asset credits yet")
        for key in ("work", "originals", "downloaded"):
            if not a.get(key):
                errs.append(f"{name}: no {key}")
        for d in a.get("derivatives", {}).values():
            p = os.path.join(ASSETS, name, d["file"])
            if not os.path.exists(p):
                errs.append(f"{name}/{d['file']}: missing")
            elif sha256_file(p) != d["sha256"]:
                errs.append(f"{name}/{d['file']}: sha256 differs from assets/icons/LOCK.json")
        if not a.get("derivatives"):
            errs.append(f"{name}: no derivatives")
    for name in iconostasis.icons():
        if name not in lock["assets"]:
            errs.append(f"{name}: used on the iconostasis but not in assets/icons/LOCK.json")
    if not os.path.exists(ATLAS_JSON) or not os.path.exists(ATLAS):
        errs.append("assets/icons/atlas.webp or atlas.json missing (python3 -I tools/icons.py atlas)")
    else:
        with open(ATLAS_JSON) as fh:
            meta = json.load(fh)
        if meta.get("sha256") != sha256_file(ATLAS):
            errs.append("assets/icons/atlas.webp differs from atlas.json")
        if meta.get("layout") != iconostasis.layout_hash():
            errs.append("icon atlas layout changed: remake it (python3 -I tools/icons.py atlas)")
    return errs


def main(argv):
    if not argv or argv[0] not in ("derive", "atlas", "verify"):
        raise SystemExit(__doc__)
    if argv[0] == "derive":
        derive(argv[1:])
    elif argv[0] == "atlas":
        build_atlas()
    else:
        errs = verify()
        print("\n".join(errs) if errs else "OK")
        raise SystemExit(1 if errs else 0)


if __name__ == "__main__":
    main(sys.argv[1:])
