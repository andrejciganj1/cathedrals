"""Loaders for CC0 scans (assets/cc0) into textures.SCAN_LOADER's format.

`pil_loader` (system Python with Pillow: tests and tools) and `blender_loader` (inside Blender) read
the same derivative files and return the same arrays: colour sRGB 0..1 (n, n, 3), ao and height
0..1 (n, n), float32, rows bottom first (Blender's Image.pixels order), plus sizeM (the scan's
width in metres, from assets/cc0/LOCK.json). Both check the files against the lock first.
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cc0  # noqa: E402  (tools/cc0.py)


def _checked(name):
    lock = cc0.load_lock()
    if name not in lock["assets"]:
        raise KeyError(f"scan {name!r} is not in assets/cc0/LOCK.json")
    errs = [e for e in cc0.verify({"assets": {name: lock["assets"][name]}})]
    if errs:
        raise RuntimeError("; ".join(errs))
    return lock["assets"][name], cc0.asset_files(name, lock)


def pil_loader(name):
    from PIL import Image

    a, files = _checked(name)

    def read(m):
        im = Image.open(files[m])
        arr = np.asarray(im).astype(np.float32)
        arr = arr / (65535.0 if im.mode.startswith("I") else 255.0)
        return arr[::-1].copy()  # rows bottom first

    color = read("color")[..., :3]
    ao = read("ao")
    ao = ao[..., 0] if ao.ndim == 3 else ao
    return {"color": color, "ao": ao, "height": read("height"), "sizeM": float(a["sizeM"][0])}


def blender_loader(name):
    import bpy

    a, files = _checked(name)

    def read(m):
        img = bpy.data.images.load(files[m], check_existing=False)
        img.colorspace_settings.name = "Non-Color"  # raw values (the colour map stays sRGB-coded)
        w, h = img.size
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        return px.reshape(h, w, 4)

    return {"color": read("color")[..., :3], "ao": read("ao")[..., 0], "height": read("height")[..., 0],
            "sizeM": float(a["sizeM"][0])}
