"""Panels for stained glass: load an image asset (assets/cc0, kind "image") and resample it to the
pixel box glass_pattern.panel_box gives. Works in Blender (bpy) and in system Python (Pillow), with
the same result: the derivative is checked against the lock, decoded to sRGB 0..255, averaged over
each target pixel's area in linear light, and encoded back.
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cc0  # noqa: E402  (tools/cc0.py)


def _path(name):
    lock = cc0.load_lock()
    a = lock["assets"].get(name)
    if not a or a.get("kind") != "image":
        raise KeyError(f"{name!r} is not an image asset in assets/cc0/LOCK.json")
    errs = cc0.verify({"assets": {name: a}})
    if errs:
        raise RuntimeError("; ".join(errs))
    return cc0.asset_files(name, lock)["color"]


def load(name):
    """sRGB 0..1 float32 (h, w, 3), rows top first."""
    path = _path(name)
    try:
        import bpy
    except ImportError:
        bpy = None
    if bpy is not None:
        img = bpy.data.images.load(path, check_existing=False)
        img.colorspace_settings.name = "Non-Color"  # raw sRGB-coded values
        w, h = img.size
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        return px.reshape(h, w, 4)[::-1, :, :3].copy()
    from PIL import Image
    return np.asarray(Image.open(path).convert("RGB")).astype(np.float32) / 255.0


def aspect(name):
    w, h = cc0.load_lock()["assets"][name]["derivatives"]["color"]["px"]
    return w / h


def _weights(n_out, n_in):
    """(n_out, n_in) matrix: each output sample is the area average of the input it covers."""
    m = np.zeros((n_out, n_in), np.float64)
    scale = n_in / n_out
    for i in range(n_out):
        a, b = i * scale, (i + 1) * scale
        j0, j1 = int(np.floor(a)), min(n_in, int(np.ceil(b)))
        for j in range(j0, j1):
            m[i, j] = min(b, j + 1) - max(a, j)
        m[i] /= m[i].sum()
    return m


def _to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _to_srgb(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 0), 1 / 2.4) - 0.055)


def resample(srgb, pw, ph):
    """Rows (top first) of pw (r, g, b) tuples in 0..255, ph rows."""
    lin = _to_linear(srgb.astype(np.float64))
    wy, wx = _weights(ph, lin.shape[0]), _weights(pw, lin.shape[1])
    out = np.einsum("yi,ijc,xj->yxc", wy, lin, wx)
    rgb = np.clip(np.rint(_to_srgb(out) * 255.0), 0, 255).astype(int)
    return [[tuple(int(v) for v in px) for px in row] for row in rgb]
