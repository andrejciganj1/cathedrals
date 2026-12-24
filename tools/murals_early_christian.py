"""Painter of the Early Christian upper mosaics' atlas (tools/blender/early_christian_upper.py): photographs of
Sant'Apollinare Nuovo on drawn gold, with drawn borders and arch soffits. Called by tools/murals.py."""
from __future__ import annotations

import math

import early_christian_upper as eu
import murals_byzantine as mb

VERSION = 1
SEED = 557
RED, WHITE, BLUE, GREEN = (140, 48, 42), (226, 218, 198), (44, 58, 104), (72, 104, 74)


def _tesserae(np, img, mpx, rng, cell=0.022):
    """Break a drawn pattern into tesserae: each cell takes its middle's colour, with uneven tone and grout."""
    h, w, _ = img.shape
    rows, cols = round(h * mpx / cell), round(w * mpx / cell)
    y, x = (np.arange(h) + 0.5) / h * rows, (np.arange(w) + 0.5) / w * cols
    iy, ix = y.astype(int), x.astype(int)
    my, mx = ((iy + 0.5) / rows * h).astype(int), ((ix + 0.5) / cols * w).astype(int)
    tone = 1 + 0.10 * rng.standard_normal((rows, cols)).clip(-1.6, 1.6)
    fy, fx = np.minimum(y % 1, 1 - y % 1)[:, None], np.minimum(x % 1, 1 - x % 1)[None, :]
    return img[my[:, None], mx[None, :]] * tone[iy[:, None], ix[None, :]][..., None] * np.where(np.minimum(fx, fy) < 0.10, 0.72, 1.04)[..., None]


def _soffit(np, w, h, gold):
    """A lattice of coloured bands like weaving, a flower in each field, between red and white edges; it
    repeats along u (1.2 m: three fields)."""
    W, H = eu.TILES["soffit"]
    x, y = np.meshgrid((np.arange(w) + 0.5) / w * W, (np.arange(h) + 0.5) / h * H)
    img = gold.copy()
    p = 0.4
    a, b = (x + (y - H / 2)) / p, (x - (y - H / 2)) / p
    da, db = np.abs(a - np.round(a)) * p / math.sqrt(2), np.abs(b - np.round(b)) * p / math.sqrt(2)
    d = np.minimum(da, db)
    img[d < 0.034] = WHITE
    img[(d < 0.024)] = BLUE
    knot = np.hypot(da, db) < 0.05
    img[knot] = RED
    img[np.hypot(da, db) < 0.022] = WHITE
    fa, fb = (a - np.floor(a) - 0.5) * p / math.sqrt(2), (b - np.floor(b) - 0.5) * p / math.sqrt(2)
    r, t = np.hypot(fa, fb), np.arctan2(fb, fa)
    img[r < 0.075 * (0.55 + 0.45 * np.abs(np.cos(2 * t)))] = GREEN
    img[r < 0.050 * (0.55 + 0.45 * np.abs(np.cos(2 * t)))] = WHITE
    img[r < 0.016] = RED
    e = np.minimum(y, H - y)
    for k, c in ((0.09, WHITE), (0.075, RED), (0.03, WHITE), (0.015, BLUE)):
        img[e < k] = c
    return img


def _border(np, w, h):
    """A red band with white pearls and blue lozenges between white lines (0.2 m high, repeats along u)."""
    W, H = eu.TILES["border"]
    x, y = np.meshgrid((np.arange(w) + 0.5) / w * W, (np.arange(h) + 0.5) / h * H - H / 2)
    img = np.ones((h, w, 3)) * RED
    k = x / 0.2
    dx, odd = (k - np.floor(k) - 0.5) * 0.2, np.floor(k) % 2 == 1
    img[odd & (np.abs(dx) + np.abs(y) < 0.055)] = (196, 156, 72)
    img[odd & (np.abs(dx) + np.abs(y) < 0.036)] = BLUE
    img[~odd & (np.hypot(dx, y) < 0.022)] = WHITE
    img[np.abs(y) > 0.066] = WHITE
    img[np.abs(y) > 0.082] = BLUE
    return img


def upper_atlas(np, load, distance):
    w, h = eu.SIZE
    p = eu.PAD
    rng = np.random.default_rng(SEED)
    out = np.ones((h, w, 3)) * np.array(mb.bm.FIELD, dtype=np.float64)
    for name, (x, y, rw, rh) in eu.REGIONS.items():
        iw, ih = rw - 2 * p, rh - 2 * p
        wrap = name in eu.TILES
        if wrap:
            mpx = eu.TILES[name][0] / iw
        else:
            mpx = (eu.SAINT_H if name in eu.SAINTS else eu.SCENE_H) / ih
        gold = mb._gold(np, iw, ih, mpx, rng)
        if name == "gold":
            a = gold
        elif name == "soffit":
            a = _tesserae(np, _soffit(np, iw, ih, gold), mpx, rng, cell=0.013)
        elif name == "border":
            a = _tesserae(np, _border(np, iw, ih), mpx, rng)
        else:
            a = mb._photo(np, eu.PHOTOS[name], iw, ih, gold, load, distance)
        if wrap:
            a = np.pad(a, ((0, 0), (p, p), (0, 0)), mode="wrap")
            a = np.pad(a, ((p, p), (0, 0), (0, 0)), mode="wrap" if name == "gold" else "edge")
        else:
            a = np.pad(a, ((p, p), (p, p), (0, 0)), mode="edge")
        out[y:y + rh, x:x + rw] = a
    return out
