"""Altarpiece atlases: one square image per church of every painting its retables show
(tools/blender/altarpiece_layout.py says which goes where and lays each atlas out).

The paintings are `kind: "image"` assets in assets/cc0/LOCK.json (fetched with
`python3 -I tools/cc0.py fetch-commons`, licence rules and derivatives checked by `tools/cc0.py verify`).
`atlas` pastes each derivative, resized (Lanczos) to its rectangle, with PAD px of bled edge, and
records the image's sha256 and the layout hash in assets/altarpieces/<church>.json; `verify` checks that
every painting is locked and that each atlas matches its record and the current layout. A new atlas
makes its church stale (the manifest's `artwork` records the image's sha256).

  python3 -I tools/altarpieces.py atlas [church ...]   build assets/altarpieces/<church>.webp (needs Pillow)
  python3 -I tools/altarpieces.py verify               stdlib only (a publish and CI gate)
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import altarpiece_layout as AL  # noqa: E402  (tools/blender/altarpiece_layout.py)
import cc0  # noqa: E402

ATLAS_QUALITY = 90
BACKGROUND = (40, 30, 20)
BOARD = (104, 74, 42)  # the sides and back of a cut-out panel
SPANDREL_THRESH = 60  # how far from the corner's white a pixel may be and still be filled


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def build_atlas(layout):
    from PIL import Image  # tooling only

    lock = cc0.load_lock()
    rects = layout.atlas(lock)
    sheet = Image.new("RGB", (layout.ATLAS_PX, layout.ATLAS_PX), BACKGROUND)
    pad = AL.PAD
    for name, (x0, y0, x1, y1) in sorted(rects.items()):
        im = Image.open(cc0.asset_files(name, lock)["color"]).convert("RGB")
        w, h = x1 - x0, y1 - y0
        im = im.resize((w, h), Image.LANCZOS)
        if name in layout.ARCHED:
            from PIL import ImageDraw
            for corner in ((0, 0), (w - 1, 0)):
                ImageDraw.floodfill(im, corner, layout.SPANDREL, thresh=SPANDREL_THRESH)
        g = layout.GAIN.get(name, 1.0) if isinstance(layout.GAIN, dict) else layout.GAIN
        if g != 1.0:  # linear light, rolling off so that nothing clips
            lin = [((v / 255 + 0.055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in range(256)]
            out = [g * x / (1 + (g - 1) * x) for x in lin]
            im = im.point([round(255 * (1.055 * y ** (1 / 2.4) - 0.055 if y > 0.0031308 else 12.92 * y)) for y in out] * 3)
        if name in layout.CUTS:
            from PIL import ImageDraw
            mask = Image.new("L", (w, h), 0)
            draw = ImageDraw.Draw(mask)
            for a0, b0, a1, b1 in layout.CUTS[name].rects:
                draw.rectangle((round(a0 * w), round(b0 * h), round(a1 * w) - 1, round(b1 * h) - 1), fill=255)
            for cx, cy, rx, ry in layout.CUTS[name].discs:
                draw.ellipse(((cx - rx) * w, (cy - ry) * h, (cx + rx) * w, (cy + ry) * h), fill=255)
            im = Image.composite(im, Image.new("RGB", (w, h), BOARD), mask)
        # bleed: the painting stretched by pad px on every side, then the painting itself on top
        sheet.paste(im.resize((w + 2 * pad, h + 2 * pad), Image.NEAREST), (x0 - pad, y0 - pad))
        sheet.paste(im, (x0, y0))
    image = os.path.join(ROOT, layout.IMAGE)
    os.makedirs(os.path.dirname(image), exist_ok=True)
    sheet.save(image, "WEBP", quality=ATLAS_QUALITY, method=6)
    meta = {"image": os.path.basename(image), "sha256": sha256_file(image), "layout": layout.layout_hash(lock),
            "size": layout.ATLAS_PX, "density_px_per_m": round(layout.density(lock), 1)}
    with open(os.path.join(ROOT, layout.JSON), "w") as fh:
        json.dump(meta, fh, indent=2, sort_keys=True)
        fh.write("\n")
    print(f"atlas {layout.IMAGE}: {len(rects)} paintings, {meta['density_px_per_m']} px/m, "
          f"{os.path.getsize(image)} bytes")


def verify(lock=None, layouts=None):
    """Errors (list of str); empty = OK: every painting a slot names is a locked image, and each atlas
    matches its record and the current layout."""
    lock = lock or cc0.load_lock()
    errs = []
    for church, layout in sorted((layouts or AL.LAYOUTS).items()):
        bad = []
        for slot, (name, _) in sorted(layout.SLOTS.items()):
            a = lock["assets"].get(name)
            if a is None:
                bad.append(f"{church} {slot}: {name} is not in assets/cc0/LOCK.json")
            elif a.get("kind") != "image":
                bad.append(f"{church} {slot}: {name} is not an image asset")
        if bad:
            errs.extend(bad)
            continue
        image, record = os.path.join(ROOT, layout.IMAGE), os.path.join(ROOT, layout.JSON)
        if not os.path.exists(record) or not os.path.exists(image):
            errs.append(f"{layout.IMAGE} or {layout.JSON} missing (python3 -I tools/altarpieces.py atlas {church})")
            continue
        with open(record) as fh:
            meta = json.load(fh)
        if meta.get("image") != os.path.basename(image):
            errs.append(f"{layout.JSON} names {meta.get('image')}, not {os.path.basename(image)}")
        if meta.get("sha256") != sha256_file(image):
            errs.append(f"{layout.IMAGE} differs from {layout.JSON}")
        if meta.get("layout") != layout.layout_hash(lock):
            errs.append(f"{church} altarpiece layout or paintings changed: remake it "
                        f"(python3 -I tools/altarpieces.py atlas {church})")
    return errs


def main(argv):
    if not argv or argv[0] not in ("atlas", "verify"):
        raise SystemExit(__doc__)
    if argv[0] == "atlas":
        names = argv[1:] or sorted(AL.LAYOUTS)
        for n in names:
            if n not in AL.LAYOUTS:
                raise SystemExit(f"{n}: no altarpiece layout (have {', '.join(sorted(AL.LAYOUTS))})")
            build_atlas(AL.LAYOUTS[n])
    errs = verify()
    print("\n".join(errs) if errs else "OK")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
