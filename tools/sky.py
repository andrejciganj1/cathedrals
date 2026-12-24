"""The night sky's moon for the page: src/world/moon.webp, the near side of the Moon as a disc.

  python3 -I tools/sky.py moon      draw it from assets/cc0/moon_lroc (NASA's CGI Moon Kit colour map)
  python3 -I tools/sky.py verify    check that the file is the one this script draws (prints OK)

The map is an equirectangular image of the whole Moon (longitude -180..180 left to right, the near
side's centre in the middle). The disc is the orthographic view from the Earth: each pixel inside the
unit circle is a point of the sphere facing us, looked up in the map (bilinear). A full moon is lit
from the front and is about as bright at its edge as in its middle, so the map's colour is shown as
it is. Outside the circle the image is black; alpha is not used (world/nightsky.js cuts the disc).
Needs numpy and Pillow (tooling only). Deterministic: the same inputs give the same bytes.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "cc0", "moon_lroc", "color.webp")
OUT = os.path.join(ROOT, "src", "world", "moon.webp")
RECORD = os.path.join(ROOT, "src", "world", "moon.json")
PX = 256
QUALITY = 90


def _sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def draw():
    import numpy as np
    from PIL import Image
    src = np.asarray(Image.open(SRC).convert("RGB"), np.float64)
    h, w = src.shape[:2]
    c = (np.arange(PX) + 0.5) / PX * 2 - 1
    x, y = np.meshgrid(c, -c)  # y up
    r2 = x * x + y * y
    inside = r2 < 1.0
    z = np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))
    lon = np.arctan2(x, z)
    lat = np.arcsin(np.clip(y, -1.0, 1.0))
    u = (lon / (2 * np.pi) + 0.5) * w - 0.5
    v = (0.5 - lat / np.pi) * h - 0.5
    u0, v0 = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = (u - u0)[..., None], (v - v0)[..., None]
    at = lambda uu, vv: src[np.clip(vv, 0, h - 1), uu % w]  # noqa: E731
    img = (at(u0, v0) * (1 - fu) + at(u0 + 1, v0) * fu) * (1 - fv) + (at(u0, v0 + 1) * (1 - fu) + at(u0 + 1, v0 + 1) * fu) * fv
    img[~inside] = 0.0
    Image.fromarray(np.clip(np.rint(img), 0, 255).astype(np.uint8)).save(OUT, format="WEBP", quality=QUALITY, method=6)
    with open(RECORD, "w") as fh:
        json.dump({"file": "moon.webp", "px": PX, "sha256": _sha(OUT), "source": "assets/cc0/moon_lroc/color.webp",
                   "sourceSha256": _sha(SRC), "made": "tools/sky.py moon"}, fh, indent=2, sort_keys=True)
        fh.write("\n")


def verify():
    """Errors (list of str): the moon image or its record is missing, or differs from the record."""
    if not (os.path.exists(OUT) and os.path.exists(RECORD)):
        return ["src/world/moon.webp or moon.json is missing: run `python3 -I tools/sky.py moon`"]
    with open(RECORD) as fh:
        rec = json.load(fh)
    errs = []
    if rec.get("sha256") != _sha(OUT):
        errs.append("src/world/moon.webp differs from src/world/moon.json")
    if rec.get("sourceSha256") != _sha(SRC):
        errs.append("assets/cc0/moon_lroc/color.webp changed: run `python3 -I tools/sky.py moon`")
    return errs


def main(argv):
    if argv[:1] == ["moon"]:
        draw()
    elif argv[:1] != ["verify"]:
        print(__doc__)
        return 2
    errs = verify()
    print("\n".join(errs) if errs else "OK")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
