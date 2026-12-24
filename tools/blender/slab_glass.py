"""Slab glass (dalle de verre) images for the modern period (numpy).

Thick chunks of coloured glass set in dark mortar (research/periods/modern.md F35, F36), as our own
abstract design: pieces of very different sizes, and large movements of colour over the whole window, from
deep blue at the foot through violet and red to gold and white at the top, crossed by one rising ribbon of
warmer light. `seed` gives each window its own pieces, slant and ribbon. Images are lists of rows, top row first, of (r, g, b) in 0..255, as in
glass_pattern.py (a window with `style` "slab" is drawn here).
"""
from __future__ import annotations

import hashlib
import math
import random

import numpy as np

MORTAR = (22, 21, 20)
CELL = 34.0  # px at 64 px/m of the largest pieces (53 cm); most are split once or twice
SPLIT = (0.5, 0.34)  # chance that a piece is split into four, and that such a quarter is split again
TALL = 1.35  # pieces are this much taller than wide
GAP = 2.0  # half the mortar joint in px
SCALE = 2  # drawn at twice the other windows' px/m: the hard joints show steps from the gallery
RAMP = (
    (0.00, ((12, 26, 108), (16, 40, 140), (22, 62, 160), (10, 20, 82))),
    (0.30, ((30, 84, 176), (24, 56, 158), (54, 126, 188), (26, 104, 122))),
    (0.48, ((92, 34, 132), (58, 38, 150), (40, 92, 178), (138, 30, 86))),
    (0.62, ((176, 26, 40), (198, 54, 30), (134, 24, 74), (216, 96, 28))),
    (0.78, ((226, 144, 30), (236, 178, 48), (206, 84, 28), (240, 206, 110))),
    (1.01, ((244, 226, 160), (238, 236, 220), (236, 190, 66), (214, 228, 226))),
)
ACCENTS = ((198, 34, 36), (240, 190, 50), (232, 236, 232), (28, 122, 92))


def code_sha():
    """sha256 of this file: part of a slab glass image's cache key."""
    with open(__file__, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _colour(rng, t):
    t = min(1.0, max(0.0, t))
    if rng.random() < 0.03:
        return rng.choice(ACCENTS)
    for (_, below), (b, above) in zip(RAMP, RAMP[1:]):
        if t <= b:
            a = next(x for x, c in RAMP if c is below)
            return rng.choice(above if rng.random() < (t - a) / (b - a) else below)
    return rng.choice(RAMP[-1][1])


def _sites(rng, w, h):
    """(x, y) of the pieces: a coarse grid whose cells are split at random, twice at most."""
    cw = CELL * SCALE
    cols, rows = max(1, round(w / cw)), max(1, round(h / (cw * TALL)))
    out = []

    def cell(x0, y0, dx, dy, depth):
        if depth < 2 and rng.random() < SPLIT[depth]:
            for j in range(2):
                for i in range(2):
                    cell(x0 + i * dx / 2, y0 + j * dy / 2, dx / 2, dy / 2, depth + 1)
            return
        out.append((x0 + dx * rng.uniform(0.2, 0.8), y0 + dy * rng.uniform(0.2, 0.8)))
    for j in range(rows):
        for i in range(cols):
            cell(i * w / cols, j * h / rows, w / cols, h / rows, 0)
    return out


def pattern(seed, w, h):
    """Image of a window that is `w` x `h` px at glass_pattern.PX_PER_M; it comes out SCALE times larger."""
    rng = random.Random(seed * 7919 + 17)
    w, h = w * SCALE, h * SCALE
    gap, rim = GAP * SCALE, 1.8 * SCALE
    slant, wave = rng.uniform(-0.45, 0.45), rng.uniform(0, 2 * math.pi)
    foot, rise = rng.uniform(0.1, 0.35), rng.choice((-1, 1)) * rng.uniform(0.35, 0.6)
    sites = _sites(rng, w, h)
    if len(sites) < 2:
        sites = [(w * 0.5, h * 0.28), (w * 0.45, h * 0.74)]
    tones = []
    for x, y in sites:
        u, up = x / w, 1 - y / h
        t = 0.06 + 0.8 * up + slant * (u - 0.5) + 0.18 * math.sin(wave + 2.6 * u + 2.0 * up)
        ribbon = up - (foot + rise * (u if rise > 0 else u - 1) + 0.08 * math.sin(wave + 5 * u))
        t += 0.34 * math.exp(-(ribbon / 0.1) ** 2) * (1 - up)
        c, k = _colour(rng, t + rng.uniform(-0.035, 0.035)), rng.uniform(0.82, 1.1)
        tones.append([v * k for v in c])
    tones = np.array(tones)
    px, py = np.array([s[0] for s in sites]), np.array([s[1] for s in sites])
    img, xs = [], np.arange(w) + 0.5
    col = np.arange(w)
    for y in range(h):
        d = (TALL * (px[None, :] - xs[:, None])) ** 2 + ((py - y - 0.5) ** 2)[None, :]
        near = np.argpartition(d, 1, axis=1)[:, :2]
        d2 = np.take_along_axis(d, near, axis=1)
        flip = d2[:, 0] > d2[:, 1]
        a, b = np.where(flip, near[:, 1], near[:, 0]), np.where(flip, near[:, 0], near[:, 1])
        grad = 2 * np.hypot(TALL ** 2 * (px[a] - px[b]), py[a] - py[b]) + 1e-9
        edge = np.abs(d2[:, 1] - d2[:, 0]) / grad  # px to the joint
        glass = np.clip(edge - gap + 0.5, 0, 1)  # soft over one px
        if min(y, h - 1 - y) < 2 * SCALE:
            glass = glass * 0
        glass[np.minimum(col, w - 1 - col) < 2 * SCALE] = 0
        # the chipped rim of a slab glitters, its middle is deeper
        shine = np.where(edge < gap + rim, 1.16, 1.0)
        rgb = np.array(MORTAR) * (1 - glass[:, None]) + np.minimum(255, tones[a] * shine[:, None]) * glass[:, None]
        img.append([tuple(p) for p in rgb.astype(int).tolist()])
    return img
