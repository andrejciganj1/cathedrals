"""Procedural, tileable surface textures (numpy; runs in Blender's Python).

Every generator returns an ndarray of shape (size, size, 4), float32: channels 0..2 are the colour,
sRGB-encoded in 0..1; channel 3 is a height in 0..1 used for the normal map. Row 0 is the bottom of
the image (v = 0), the same order as Blender's `Image.pixels`. Every texture tiles in u and v.

Church uvs come from `geom.box_uv(m, 2.0)`: one texture tile covers 2 m x 2 m, so 1024 px is about
2 mm per pixel. Courses and rows run along u (horizontal on walls, along the eaves on roofs).

`RECIPES` maps a material name to its texture; `recipe(material)` raises KeyError for a material
without one, so the build fails loudly instead of falling back to a default.
"""
from __future__ import annotations

import math

import numpy as np


def _rgb(c):
    return np.array([v / 255.0 for v in c], dtype=np.float32)


# --- noise ---

def tile_noise(rng, size, cells, octaves=4, persistence=0.5):
    """Tileable value noise in about 0..1: random lattices of `cells`, `2*cells`, ... points per side,
    smoothly interpolated with wrap-around, summed over octaves."""
    out = np.zeros((size, size), np.float32)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        n = cells * (2 ** o)
        if n > size:
            break
        lat = rng.random((n, n)).astype(np.float32)
        t = np.arange(size, dtype=np.float32) * n / size
        i0 = np.floor(t).astype(int) % n
        i1 = (i0 + 1) % n
        f = t - np.floor(t)
        f = f * f * (3 - 2 * f)
        # interpolate rows (v) then columns (u)
        a = lat[i0][:, i0] * (1 - f)[None, :] + lat[i0][:, i1] * f[None, :]
        b = lat[i1][:, i0] * (1 - f)[None, :] + lat[i1][:, i1] * f[None, :]
        out += amp * (a * (1 - f)[:, None] + b * f[:, None])
        total += amp
        amp *= persistence
    return out / total


def _partition(rng, total, parts, lo, hi):
    """`parts` integers in [lo, hi] (roughly) that sum to `total`."""
    for _ in range(1000):
        v = rng.integers(lo, hi + 1, parts)
        v = np.round(v * total / v.sum()).astype(int)
        v[-1] = total - v[:-1].sum()
        if v.min() >= lo * 0.8 and v.max() <= hi * 1.2:
            return [int(x) for x in v]
    raise RuntimeError("partition failed")


def _courses(rng, size, heights, min_len, max_len):
    """Label image of blocks laid in courses: returns (label, dist) where `label` is a block id per
    pixel and `dist` is the distance in px to the nearest joint (wrapping in both directions)."""
    label = np.zeros((size, size), np.int32)
    dist = np.zeros((size, size), np.float32)
    x = np.arange(size)
    y0, bid = 0, 0
    for h in heights:
        # block lengths along u, wrapping, with a random start offset
        lens = []
        while sum(lens) < size:
            lens.append(int(rng.integers(min_len, max_len + 1)))
        excess = sum(lens) - size
        lens[-1] -= excess
        if lens[-1] < min_len // 2 and len(lens) > 1:  # fold a stub into its neighbour
            stub = lens.pop()
            lens[-1] += stub
        edges = np.cumsum([0] + lens)
        off = int(rng.integers(0, size))
        xs = (x - off) % size
        k = np.searchsorted(edges, xs, side="right") - 1
        dx = np.minimum(xs - edges[k], edges[k + 1] - xs).astype(np.float32)
        rows = np.arange(h)
        dy = np.minimum(rows + 0.5, h - rows - 0.5).astype(np.float32)
        label[y0:y0 + h] = bid + k[None, :]
        dist[y0:y0 + h] = np.minimum(dx[None, :], dy[:, None])
        bid += len(lens)
        y0 += h
    return label, dist


def _per_block(rng, label, spread):
    """Random value per block id in [-spread, spread]."""
    vals = rng.uniform(-spread, spread, label.max() + 1).astype(np.float32)
    return vals[label]


def _pack(color, height):
    out = np.empty(color.shape[:2] + (4,), np.float32)
    out[..., :3] = np.clip(color, 0, 1)
    out[..., 3] = np.clip(height, 0, 1)
    return out


# --- CC0 scans (assets/cc0, recorded in assets/cc0/LOCK.json by tools/cc0.py) ---
# The pattern a material shows (courses, joints, bonds, boards, tile rows) stays procedural; a scan
# adds only the grain inside it: colour detail, chroma, ambient occlusion and relief, sampled with a
# random offset per block so neighbouring blocks never show the same patch. A scan with its own
# pattern (bricks, roof tiles, planks, pavers) is high-passed first (`highpass` px), which keeps its
# grain and drops the pattern.

SCAN_LOADER = None  # name -> {"color": (n, n, 3) sRGB 0..1, "ao": (n, n), "height": (n, n) 0..1,
#                      "sizeM": tile width in metres}; rows bottom first. Set by the build or tests.
_SCAN_CACHE = {}
_LAYER_CACHE = {}
TILE_M = 2.0  # one texture tile covers 2 m x 2 m (geom.box_uv(m, 2.0))


def scan(name):
    if name not in _SCAN_CACHE:
        if SCAN_LOADER is None:
            raise RuntimeError(f"scan {name!r}: textures.SCAN_LOADER is not set")
        _SCAN_CACHE[name] = SCAN_LOADER(name)
    return _SCAN_CACHE[name]


def _resample(a, m):
    """Periodic bilinear resample of a square (n, n[, c]) array to (m, m[, c])."""
    n = a.shape[0]
    t = (np.arange(m, dtype=np.float64) + 0.5) * n / m - 0.5
    i0 = np.floor(t).astype(int)
    f = (t - i0).astype(np.float32)
    i0 %= n
    i1 = (i0 + 1) % n
    if a.ndim == 3:
        fr, fc = f[:, None, None], f[None, :, None]
    else:
        fr, fc = f[:, None], f[None, :]
    rows = a[i0] * (1 - fr) + a[i1] * fr
    return rows[:, i0] * (1 - fc) + rows[:, i1] * fc


def _blur(a, r):
    """Periodic box blur of radius r px (twice, so close to a Gaussian), along both axes."""
    if r < 1:
        return a
    out = a.astype(np.float32)
    for _ in range(2):
        for axis in (0, 1):
            pad = [(r + 1, r)] + [(0, 0)] * (out.ndim - 1)
            moved = np.moveaxis(out, axis, 0)
            c = np.cumsum(np.pad(moved, pad, mode="wrap"), axis=0, dtype=np.float64)
            moved = ((c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)).astype(np.float32)
            out = np.moveaxis(moved, 0, axis)
    return out


def scan_layers(name, size, highpass=0, rotate=False):
    """The scan's grain fitted to one tile of `size` px: D, log-luminance detail (mean 0, clipped to
    +-0.6); C, chroma ratio (n, n, 3), mean 1; H, relief, unit standard deviation; A, ambient occlusion
    relative to its mean. The scan repeats round(TILE_M / its width) times across the tile.
    rotate: turn it a quarter turn (a scan whose grain runs along u used for grain along v)."""
    key = (name, size, highpass, rotate)
    if key in _LAYER_CACHE:
        return _LAYER_CACHE[key]
    s = scan(name)
    reps = max(1, int(round(TILE_M / float(s["sizeM"]))))
    px = size // reps
    hp = int(round(highpass * px / s["color"].shape[0])) if highpass else 0

    def fit(a):
        a = np.rot90(a) if rotate else a
        b = _resample(a.astype(np.float32), px)
        return np.tile(b, (reps, reps) + (1,) * (b.ndim - 2))

    color = fit(s["color"])
    lum = 0.2126 * color[..., 0] + 0.7152 * color[..., 1] + 0.0722 * color[..., 2] + 0.02
    logl = np.log(lum)
    d = logl - (_blur(logl, hp) if hp else logl.mean())
    chroma = color / lum[..., None]
    c = chroma / (_blur(chroma, hp) if hp else chroma.reshape(-1, 3).mean(axis=0))
    h = fit(s["height"])
    h = h - (_blur(h, hp) if hp else h.mean())
    h = h / (h.std() + 1e-6)
    ao = fit(s["ao"])
    ao = ao / max(float(ao.mean()), 1e-3)
    out = {"D": np.clip(d, -0.6, 0.6).astype(np.float32), "C": c.astype(np.float32),
           "H": h.astype(np.float32), "A": ao.astype(np.float32)}
    _LAYER_CACHE[key] = out
    return out


def _offsets(rng, label, size):
    """Per-pixel sample indices with a random offset per block (label None: no offset)."""
    y = np.arange(size)[:, None]
    x = np.arange(size)[None, :]
    if label is None:
        return np.broadcast_to(y, (size, size)), np.broadcast_to(x, (size, size))
    n = int(label.max()) + 1
    oy = rng.integers(0, size, n)
    ox = rng.integers(0, size, n)
    return (y + oy[label]) % size, (x + ox[label]) % size


def apply_scan(color, height, name, rng, label=None, mask=None, k=(1.0, 0.5, 0.03, 0.5), highpass=0,
               rotate=False):
    """Colour and height with a scan's grain: color * exp(kl * D) * (1 + kc * (C - 1)) * A ** ka and
    height + kh * H, weighted by `mask` (1 = full, e.g. block faces; None = everywhere).
    k = (kl, kc, kh, ka)."""
    size = color.shape[0]
    lay = scan_layers(name, size, highpass, rotate)
    iy, ix = _offsets(rng, label, size)
    kl, kc, kh, ka = k
    w = np.ones((size, size), np.float32) if mask is None else mask.astype(np.float32)
    f = np.exp(kl * lay["D"][iy, ix] * w)[..., None]
    f = f * (1 + kc * (lay["C"][iy, ix] - 1) * w[..., None])
    f = f * (np.clip(lay["A"][iy, ix], 0.05, 4.0) ** (ka * w))[..., None]
    return color * f, height + kh * lay["H"][iy, ix] * w


# --- generators ---

STONE_TONES = {
    "sandstone": (182, 148, 106),   # warm Romanesque sandstone
    "sandstone_pier": (170, 140, 104),  # same family, a little darker and greyer
    "limestone": (208, 200, 182),   # pale Gothic limestone
    "limestone_pier": (196, 190, 176),  # same family, a little darker and greyer (piers, ribs, tracery)
    "altar": (214, 206, 188),       # smooth pale stone
    "pietra_serena": (126, 135, 141),  # bluish grey (renaissance-choir-furnishings.md F28, F29; the value is ours)
}


def ashlar(seed, size=1024, tone="sandstone", courses=4, joint=5.0, scan=None, scan_k=(0.9, 0.5, 0.025, 0.5), varied=0.0):
    """Squared stone blocks in `courses` courses per tile, mortar joints `joint` px wide.
    scan: a CC0 scan's grain on the block faces (apply_scan), each block at its own offset; the
    procedural grain is then kept at a third. None gives the original texture.
    varied: 0 to 1, stones of different beds side by side, as in an outside wall: lighter and darker, more
    ochre and greyer blocks, and clouds of tone within a block; the mean colour stays the tone's."""
    rng = np.random.default_rng(seed)
    base = _rgb(STONE_TONES[tone] if isinstance(tone, str) else tone)
    ch = size // courses
    heights = _partition(rng, size, courses, int(ch * 0.8), int(ch * 1.2))
    label, dist = _courses(rng, size, heights, int(ch * 1.4), int(ch * 2.8))
    block = _per_block(rng, label, 0.07)
    hue = _per_block(rng, label, 0.03)
    grain = tile_noise(rng, size, 16, 5)
    fine = tile_noise(rng, size, 128, 2)
    if scan is None:  # the original expressions, bit for bit
        shade = 1.0 + block + 0.16 * (grain - 0.5) + 0.08 * (fine - 0.5)
    else:
        shade = 1.0 + block + (0.16 * (grain - 0.5) + 0.08 * (fine - 0.5)) / 3
    color = base[None, None, :] * shade[..., None]
    color[..., 0] *= 1 + hue
    color[..., 2] *= 1 - hue
    if varied:
        own = np.random.default_rng(seed + 7000)  # its own stream: the joints and grain stay as they were
        # no block much darker than the rest: on a long wall one dark block shows the 2 m repeat
        bed = np.maximum(_per_block(own, label, 1.0), -0.3 - np.minimum(block, 0) / 0.17)
        warm = _per_block(own, label, 1.0)
        cloud = tile_noise(own, size, 6, 4) - 0.5
        k = 1 + varied * (0.17 * bed + 0.22 * cloud)
        w = varied * (0.08 * np.clip(warm, 0, 1) - 0.02 * np.clip(-warm, 0, 1))  # ochre more than blue
        tint = np.stack([k * (1 + w), k, k * (1 - 1.6 * w)], -1).astype(np.float32)
        color *= tint / tint.mean((0, 1), keepdims=True)
    mortar = _rgb((196, 186, 166))
    m = np.clip((joint - dist) / 1.5, 0, 1)[..., None]  # 1 inside the joint, soft edge
    # height: block faces bulge slightly toward their middle, joints are recessed
    face = np.clip(dist / (joint * 4), 0, 1)
    if scan is None:
        height = 0.35 + 0.45 * np.sqrt(face) + 0.15 * grain + 0.05 * fine
    else:
        height = 0.35 + 0.45 * np.sqrt(face) + (0.15 * grain + 0.05 * fine) / 3
    if scan is not None:
        color, height = apply_scan(color, height, scan, rng, label, 1 - m[..., 0], scan_k)
    color = color * (1 - m) + mortar * (0.92 + 0.1 * fine[..., None]) * m
    height = np.where(dist < joint, 0.15 + 0.05 * fine, height)
    return _pack(color, height)


def flagstones(seed, size=1024, scan=None, scan_k=(0.8, 0.4, 0.03, 0.5), highpass=0):
    """Floor flags in three rows of unequal widths, dark joints, worn tone variation.
    scan: a scan's grain on each flag at its own offset (apply_scan); None gives the original."""
    rng = np.random.default_rng(seed)
    base = _rgb((150, 140, 126))
    heights = _partition(rng, size, 3, int(size / 3 * 0.75), int(size / 3 * 1.25))
    label, dist = _courses(rng, size, heights, int(size * 0.22), int(size * 0.45))
    block = _per_block(rng, label, 0.10)
    wear = tile_noise(rng, size, 8, 5)
    fine = tile_noise(rng, size, 128, 2)
    if scan is None:  # the original expressions, bit for bit
        color = base[None, None, :] * (1.0 + block + 0.22 * (wear - 0.5) + 0.08 * (fine - 0.5))[..., None]
    else:
        color = base[None, None, :] * (1.0 + block + 0.5 * (0.22 * (wear - 0.5) + 0.08 * (fine - 0.5)))[..., None]
    joint = 4.0
    m = np.clip((joint - dist) / 1.5, 0, 1)[..., None]
    height = 0.6 + 0.2 * wear + 0.05 * fine if scan is None else 0.6 + 0.5 * (0.2 * wear + 0.05 * fine)
    if scan is not None:
        color, height = apply_scan(color, height, scan, rng, label, 1 - m[..., 0], scan_k, highpass)
    color = color * (1 - m) + _rgb((92, 86, 78)) * m
    height = np.where(dist < joint, 0.1, height)
    return _pack(color, height)


def roof(seed, size=512, kind="tile", scan=None, scan_k=(0.7, 0.4, 0.02, 0.0), highpass=0):
    """kind "tile": terracotta tile courses along u, channels down the slope (v).
    kind "lead": grey lead sheets with standing seams down the slope."""
    rng = np.random.default_rng(seed)
    u = (np.arange(size, dtype=np.float32) + 0.5) / size
    fine = tile_noise(rng, size, 64, 3)
    blot = tile_noise(rng, size, 8, 4)
    if kind == "tile":
        cols, rows = 10, 8
        pu = (u * cols) % 1.0  # across one channel
        pv = (u * rows) % 1.0  # down one course
        # each tile bulges across (a half cylinder) and its lower end overlaps the next course
        across = np.sqrt(np.clip(1 - (2 * pu - 1) ** 2, 0, 1))[None, :]
        lap = np.clip(pv / 0.15, 0, 1)[:, None]
        height = across * (0.4 + 0.6 * lap) * 0.8 + 0.1 * fine
        ci = np.floor(u * cols).astype(int)
        ri = np.floor(u * rows).astype(int)
        tint = rng.uniform(-0.08, 0.08, (rows, cols)).astype(np.float32)[ri][:, ci]
        base = _rgb((164, 82, 52))
        shade = 0.7 + 0.35 * across * (0.5 + 0.5 * lap) + tint + 0.12 * (blot - 0.5)
        color = base[None, None, :] * shade[..., None]
        if scan is not None:  # one offset per tile (course x channel)
            color, height = apply_scan(color, height, scan, rng, ri[:, None] * cols + ci[None, :], None,
                                       scan_k, highpass)
    elif kind == "lead":
        sheets = 4
        ps = (u * sheets) % 1.0
        seam = np.exp(-((ps - 0.5) / 0.02) ** 2)[None, :] * np.ones((size, 1), np.float32)
        height = 0.3 + 0.6 * seam + 0.1 * fine
        base = _rgb((112, 118, 124))
        shade = 1.0 + 0.15 * (blot - 0.5) + 0.06 * (fine - 0.5) + 0.12 * seam
        color = base[None, None, :] * shade[..., None]
    else:
        raise ValueError(f"unknown roof kind {kind!r}")
    return _pack(color, height)


def plaster(seed, size=1024, courses=4, joints=True, tone=(228, 214, 184), scan=None,
            scan_k=(0.5, 0.2, 0.015, 0.2), cols=2):
    """Cream lime plaster painted with false ashlar: red-ochre double joint lines (`cols` blocks long and
    `courses` courses high per 2 m tile, staggered by half a block). Geometric only, no figures.
    joints=False: plain lime plaster in `tone` (the same mottling, no painted lines)."""
    rng = np.random.default_rng(seed)
    base = _rgb(tone)
    ochre = _rgb((168, 72, 42))
    mott = tile_noise(rng, size, 8, 5)
    fine = tile_noise(rng, size, 96, 2)
    if scan is None:  # the original expressions, bit for bit
        color = base[None, None, :] * (1.0 + 0.07 * (mott - 0.5) + 0.03 * (fine - 0.5))[..., None]
        height = 0.5 + 0.12 * mott + 0.05 * fine
    else:
        color = base[None, None, :] * (1.0 + 0.4 * (0.07 * (mott - 0.5) + 0.03 * (fine - 0.5)))[..., None]
        height = 0.5 + 0.4 * (0.12 * mott + 0.05 * fine)
    ch = size / courses
    bl = size / cols
    y = np.arange(size, dtype=np.float32)[:, None]
    x = np.arange(size, dtype=np.float32)[None, :]
    course = np.floor(y / ch)
    xs = (x + (course % 2) * (bl / 2)) % size

    def near(v, step):
        r = v % step
        return np.minimum(r, step - r)

    # double line: two 3 px strokes either side of the joint, 4 px gap
    def double(d):
        return ((d >= 2) & (d < 5)).astype(np.float32)

    if scan is not None:
        # painted false ashlar: each painted block at its own offset (its joint lines hide the seams);
        # plain plaster has no lines, so one continuous patch
        label = (course * cols + np.floor(xs / bl)).astype(np.int32) if joints else None
        color, height = apply_scan(color, height, scan, rng, label, None, scan_k)
    lines = np.maximum(double(near(y, ch) * np.ones_like(x)), double(near(xs, bl)))
    fade = 0.75 + 0.25 * tile_noise(rng, size, 32, 3)
    a = (lines * fade * (1.0 if joints else 0.0))[..., None]
    color = color * (1 - a) + ochre * a
    return _pack(color, height)


def planks(seed, size=512, boards=8, tone=(112, 76, 46), gap=2.5, scan=None, scan_k=(0.8, 0.3, 0.02, 0.0),
           highpass=0, rotate=False):
    """Vertical oak planks (along v), `boards` per 2 m tile (default 0.25 m wide), with grain and dark
    gaps `gap` px wide either side of each joint. The defaults give the `wood_door` texture."""
    rng = np.random.default_rng(seed)
    n = boards
    u = (np.arange(size, dtype=np.float32) + 0.5) / size
    k = np.floor(u * n).astype(int)
    pu = (u * n) % 1.0
    tint = rng.uniform(-0.1, 0.1, n).astype(np.float32)[k][None, :]
    # grain: coarse noise plus finer noise sampled at 4x the rate across u (still tileable), so its
    # features are 4x narrower across the planks than along them and read as streaks along v
    g = tile_noise(rng, size, 4, 4)
    g2 = tile_noise(rng, size, 32, 3)
    grain = 0.5 * g + 0.5 * g2[:, (np.arange(size) * 4) % size]
    base = _rgb(tone)
    g = 1.0 if scan is None else 0.5
    color = base[None, None, :] * (1.0 + tint + g * 0.25 * (grain - 0.5))[..., None]
    gaps = (np.minimum(pu, 1 - pu) * size / n < gap)[None, :] * np.ones((size, 1), bool)
    height = 0.6 + g * 0.2 * grain
    if scan is not None:  # one offset per board
        label = np.broadcast_to(k[None, :], (size, size))
        color, height = apply_scan(color, height, scan, rng, label, None, scan_k, highpass, rotate)
    color[gaps] = _rgb((40, 28, 20))
    height = np.where(gaps, 0.1, height)
    return _pack(color, height)


def coat(seed, size=1024, tone=(232, 212, 172), joint=(240, 234, 220), rows=7, cols=3, width=0.015, scan=None,
         scan_k=(0.35, 0.15, 0.01, 0.15)):
    """A thin matt coat of lime colour with painted single joints (Chartres and Amiens, 13th century,
    medieval-wall-colour.md F8, F12 to F15): `rows` courses of `cols` blocks on a 2 m tile, every other course half a
    block on, joints `width` metres wide. joint=None: the plain coat. No relief: the joints are paint."""
    rng = np.random.default_rng(seed)
    mott = tile_noise(rng, size, 8, 5)
    fine = tile_noise(rng, size, 96, 2)
    color = _rgb(tone)[None, None, :] * (1.0 + 0.10 * (mott - 0.5) + 0.03 * (fine - 0.5))[..., None]
    height = 0.5 + 0.05 * mott + 0.03 * fine
    if scan is not None:
        color, height = apply_scan(color, height, scan, rng, None, None, scan_k)
    if joint is not None:
        t = (np.arange(size, dtype=np.float32) + 0.5) / size
        v = t[:, None] * rows
        u = t[None, :] * cols + 0.5 * (np.floor(v) % 2)
        block = np.floor(u) % cols + cols * np.floor(v)
        shade = rng.uniform(-0.025, 0.025, rows * cols + cols)
        color = color * (1.0 + shade[block.astype(np.int32)])[..., None]
        wob = 0.0015 * (tile_noise(rng, size, 24, 3) - 0.5)
        du = np.abs(u - np.round(u)) * 2.0 / cols + wob
        dv = np.abs(v - np.round(v)) * 2.0 / rows + wob
        px = 2.0 / size
        a = np.clip((width / 2 + px / 2 - np.minimum(du, dv)) / px, 0, 1) * (0.8 + 0.2 * mott)
        color = color * (1 - a[..., None]) + _rgb(joint) * a[..., None]
    return _pack(color, height)


def brick_floor(seed, size=1024, tone=(168, 104, 74), joint=(176, 160, 138), scan=None, scan_k=(0.5, 0.2, 0.02, 0.3)):
    """A floor of flat bricks 25 by 12.5 cm in a herringbone (brick attested for the nave floor of 1582,
    baroque-furnishings.md F53; the pattern is ours), 2 m to the tile."""
    rng = np.random.default_rng(seed)
    n = 16
    t = (np.arange(size, dtype=np.float32) + 0.5) / size * n
    v, u = t[:, None] * np.ones((1, size), np.float32), t[None, :] * np.ones((size, 1), np.float32)
    i, j = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
    fu, fv = u - i, v - j
    k = (i - j) % 4
    # 0, 1: the two halves of a brick along u; 2, 3: of one along v (its upper and lower half)
    left, right = np.where(k == 1, 9.0, fu), np.where(k == 0, 9.0, 1 - fu)
    low, high = np.where(k == 2, 9.0, fv), np.where(k == 3, 9.0, 1 - fv)
    dist = np.minimum(np.minimum(left, right), np.minimum(low, high)) * size / n
    oi, oj = np.where(k == 1, i - 1, i) % n, np.where(k == 2, j - 1, j) % n
    label = oi + n * oj
    shade, hue = rng.uniform(-0.14, 0.12, n * n)[label], rng.uniform(-0.05, 0.05, n * n)[label]
    grain, fine = tile_noise(rng, size, 24, 4), tile_noise(rng, size, 128, 2)
    color = _rgb(tone)[None, None, :] * (1.0 + shade + 0.12 * (grain - 0.5) + 0.06 * (fine - 0.5))[..., None]
    color[..., 0] *= 1 + hue
    color[..., 2] *= 1 - hue
    height = 0.6 + 0.1 * grain
    if scan is not None:
        color, height = apply_scan(color, height, scan, rng, label, None, scan_k)
    m = np.clip((2.6 - dist) / 1.5, 0, 1)
    color = color * (1 - m[..., None]) + _rgb(joint) * (0.9 + 0.15 * fine[..., None]) * m[..., None]
    return _pack(color, np.where(dist < 2.6, 0.3, height))


def coffer(seed, size=1024, ground=(92, 60, 38), gold=(206, 158, 72)):
    """One ceiling coffer to the 2 m tile (its middle at the tile's middle): dark wood with gilded mouldings
    and a gilded rosette (gilded coffers: renaissance-choir-furnishings.md F36; the pattern is ours)."""
    rng = np.random.default_rng(seed)
    t = (np.arange(size, dtype=np.float32) + 0.5) / size * 2 - 1
    x, y = t[None, :] * np.ones((size, 1), np.float32), t[:, None] * np.ones((1, size), np.float32)
    px = 2.0 / size
    grain, fine = tile_noise(rng, size, 12, 4), tile_noise(rng, size, 128, 2)
    d, r, a = np.maximum(np.abs(x), np.abs(y)), np.hypot(x, y), np.arctan2(y, x)

    def band(q, lo, hi):
        return _edge(q, hi, px) * (1 - _edge(q, lo, px))
    # inside the beams' edge (0.84): a fillet, a row of eggs, a fillet, a wreath and a rosette
    egg = np.cos(np.where(np.abs(x) > np.abs(y), y, x) * math.pi / 0.0775)
    gilt = band(d, 0.76, 0.80) + band(d, 0.58, 0.60) + band(d, 0.64, 0.74) * _edge(-egg, 0.35, 0.15)
    petal = 0.20 + 0.10 * np.abs(np.cos(4 * a))
    gilt = np.clip(gilt + _edge(r, petal, px) * (1 - band(r, 0.085, 0.10)) + band(r, 0.40, 0.44), 0, 1)
    light = 0.86 + 0.25 * (0.5 + 0.5 * np.cos(8 * a)) * (r < 0.31) + 0.10 * (fine - 0.5)
    color = _rgb(ground)[None, None, :] * (1 + 0.25 * (grain - 0.5) + 0.08 * (fine - 0.5))[..., None]
    color = color * (1 - gilt[..., None]) + _rgb(gold) * light[..., None] * gilt[..., None]
    return _pack(color, 0.4 + 0.3 * gilt + 0.04 * grain)


def _edge(d, r, px):
    """1 where d < r, 0 where d > r, with a linear edge about one pixel (`px` in d units) wide."""
    return np.clip((r - d) / px + 0.5, 0, 1)


def diaper(seed, size=512, field=(150, 62, 38), motif=(204, 156, 72), accent=(230, 222, 200), cells=8,
           shape="lozenge"):
    """Painted diaper pattern, geometric only (no figures): a square grid of `cells` x `cells` cells
    per 2 m tile, so it tiles at any object size.
    shape "lozenge": in each cell a lozenge outline in `motif` with an `accent` centre; small accent
    lozenges where four cells meet.
    shape "roundel": in each cell a `motif` roundel with a field-coloured ring and an `accent` centre,
    rows of roundels separated by thin accent bands (along u)."""
    rng = np.random.default_rng(seed)
    t = (np.arange(size, dtype=np.float32) + 0.5) / size * cells
    pu = (t % 1.0)[None, :]
    pv = (t % 1.0)[:, None]
    px = cells / size  # one pixel in cell units
    f, m, a = _rgb(field), _rgb(motif), _rgb(accent)
    if shape == "lozenge":
        d = np.abs(pu - 0.5) + np.abs(pv - 0.5)  # 0 at the centre, 1 at the corners
        ring = _edge(d, 0.44, px) * (1 - _edge(d, 0.30, px))
        dot = _edge(d, 0.12, px) + (1 - _edge(d, 0.88, px))
        raised = ring + dot
    elif shape == "roundel":
        d = 2 * np.sqrt((pu - 0.5) ** 2 + (pv - 0.5) ** 2)  # 0 at the centre, 1 at the cell edge
        disc = _edge(d, 0.78, px) * (1 - _edge(d, 0.60, px)) + _edge(d, 0.48, px) * (1 - _edge(d, 0.22, px))
        band = _edge(np.minimum(pv, 1 - pv) * np.ones_like(pu), 0.04, px)
        ring, dot = disc, np.clip(_edge(d, 0.22, px) + band, 0, 1)
        raised = ring + dot
    else:
        raise ValueError(f"unknown diaper shape {shape!r}")
    ring = np.clip(ring, 0, 1)[..., None]
    dot = np.clip(dot, 0, 1)[..., None]
    color = f[None, None, :] * (1 - ring) + m * ring
    color = color * (1 - dot) + a * dot
    wear = tile_noise(rng, size, 8, 4)
    fine = tile_noise(rng, size, 64, 2)
    color = color * (1.0 + 0.10 * (wear - 0.5) + 0.05 * (fine - 0.5))[..., None]
    height = 0.45 + 0.08 * np.clip(raised, 0, 1) + 0.06 * wear + 0.03 * fine
    return _pack(color, height)


def metal(seed, size=256, tone=(176, 134, 64)):
    """Polished cast metal (brass): soft tone variation and faint tarnish, no pattern."""
    rng = np.random.default_rng(seed)
    soft = tile_noise(rng, size, 4, 4)
    fine = tile_noise(rng, size, 32, 2)
    tarnish = np.clip((tile_noise(rng, size, 8, 3) - 0.55) * 4, 0, 1)
    color = _rgb(tone)[None, None, :] * (1.0 + 0.14 * (soft - 0.5) + 0.04 * (fine - 0.5))[..., None]
    color = color * (1 - 0.25 * tarnish[..., None]) + _rgb((92, 84, 60)) * 0.25 * tarnish[..., None]
    height = 0.5 + 0.08 * soft + 0.02 * fine
    return _pack(color, height)


def cloth(seed, size=256, tone=(212, 202, 180)):
    """Linen: a fine plain weave (a 4 px checker of threads, tileable) over soft vertical folds."""
    rng = np.random.default_rng(seed)
    x = np.arange(size)
    weave = (((x[None, :] // 2) + (x[:, None] // 2)) % 2).astype(np.float32)
    fold = tile_noise(rng, size, 4, 3)
    fold = fold[:, (x * 4) % size]  # 4x narrower across u than along v: folds hang along v
    slub = tile_noise(rng, size, 64, 2)
    shade = 1.0 + 0.18 * (fold - 0.5) + 0.05 * (weave - 0.5) + 0.05 * (slub - 0.5)
    color = _rgb(tone)[None, None, :] * shade[..., None]
    height = 0.5 + 0.3 * (fold - 0.5) + 0.06 * weave + 0.03 * slub
    return _pack(color, height)


def normal_map(height, strength):
    """Tangent-space normal map (OpenGL convention, +y = +v) from a height field; rgb in 0..1."""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    n = np.stack([-dx, -dy, np.ones_like(height)], axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return (n * 0.5 + 0.5).astype(np.float32)


# --- Early Christian (research/periods/01-early-christian.md) ---

def brick(seed, size=1024, courses=24, tone=(152, 94, 68), mortar=(192, 182, 160), joint=6.0, scan=None,
          scan_k=(0.8, 0.5, 0.02, 0.0), highpass=0):
    """Late Roman brick (F105): long thin bricks in `courses` courses per 2 m tile with thick mortar
    beds (the Ravenna manner), each brick 4.5 to 6.5 course heights long."""
    rng = np.random.default_rng(seed)
    ch = size // courses
    heights = _partition(rng, size, courses, int(ch * 0.9), int(ch * 1.1))
    label, dist = _courses(rng, size, heights, int(ch * 4.5), int(ch * 6.5))
    block = _per_block(rng, label, 0.12)
    hue = _per_block(rng, label, 0.06)
    grain = tile_noise(rng, size, 16, 5)
    fine = tile_noise(rng, size, 128, 2)
    if scan is None:  # the original expressions, bit for bit
        color = _rgb(tone)[None, None, :] * (1.0 + block + 0.14 * (grain - 0.5) + 0.1 * (fine - 0.5))[..., None]
    else:
        color = _rgb(tone)[None, None, :] * (1.0 + block + 0.5 * (0.14 * (grain - 0.5) + 0.1 * (fine - 0.5)))[..., None]
    color[..., 0] *= 1 + hue
    color[..., 2] *= 1 - hue
    m = np.clip((joint - dist) / 1.5, 0, 1)[..., None]
    face = 0.55 + 0.2 * np.sqrt(np.clip(dist / (joint * 3), 0, 1)) + (0.1 if scan is None else 0.05) * grain
    mort = _rgb(mortar) * (0.92 + 0.1 * fine[..., None]) * np.ones_like(color)
    mh = 0.15 + 0.05 * fine
    if scan is not None:  # bricks each at their own offset; the mortar gets the grain too, softer
        color, face = apply_scan(color, face, scan, rng, label, None, scan_k, highpass)
        mort, mh = apply_scan(mort, mh, scan, rng, None, None, tuple(0.5 * v for v in scan_k), highpass)
    color = color * (1 - m) + mort * m
    height = np.where(dist < joint, mh, face)
    return _pack(color, height)


def _veins(rng, size, bands, wander, width):
    """Tileable marble veining in 0..1: thin wavy lines along u, `bands` per tile, displaced by noise."""
    v = (np.arange(size, dtype=np.float32) + 0.5) / size
    turb = tile_noise(rng, size, 4, 5)
    phase = 2 * np.pi * (bands * v[:, None] + wander * turb)
    return np.exp(-(np.abs(np.sin(phase)) / width) ** 2)


def slates(seed, size=1024, tone=(78, 84, 94), courses=10, cols=8):
    """Roof slates in courses along u, each half a slate from the next, their lower edges in shadow; v runs up
    the slope or, on a slab seen from above, across it."""
    rng = np.random.default_rng(seed)
    v, u = np.mgrid[0:size, 0:size].astype(np.float32) / size
    ri = np.minimum((v * courses).astype(int), courses - 1)
    pv = (v * courses) % 1.0
    q = u * cols + 0.5 * (ri % 2)
    ci = q.astype(int) % cols
    pu = q % 1.0
    tint = rng.uniform(-0.16, 0.16, (courses, cols)).astype(np.float32)[ri, ci]
    warm = rng.uniform(-0.05, 0.05, (courses, cols)).astype(np.float32)[ri, ci]
    blot, fine = tile_noise(rng, size, 8, 4), tile_noise(rng, size, 96, 2)
    gap = (np.minimum(pu, 1 - pu) * size / cols < 1.6) | (np.minimum(pv, 1 - pv) * size / courses < 2.0)
    color = _rgb(tone)[None, None, :] * (1.0 + tint + 0.22 * (blot - 0.5) + 0.1 * (fine - 0.5))[..., None]
    color[..., 0] *= 1 + warm
    color = np.where(gap[..., None], color * 0.45, color)
    height = np.where(gap, 0.1, 0.45 + 0.4 * (1 - pv) + 0.12 * fine)
    return _pack(color, height)


def gravestones(seed, size=1024, cols=4, rows=2):
    """A church floor of gravestones: `cols` x `rows` slabs of blue-grey and paler stone, each with a sunk border,
    worn lines of lettering and, on some, a shield or a roundel. One tile covers 4 m (the church sets the uvs)."""
    rng = np.random.default_rng(seed)
    v, u = np.mgrid[0:size, 0:size].astype(np.float32) / size
    ci, ri = np.minimum((u * cols).astype(int), cols - 1), np.minimum((v * rows).astype(int), rows - 1)
    wm, hm = 4.0 / cols, 4.0 / rows  # a slab in metres
    x, y = (u * cols) % 1.0 * wm, (v * rows) % 1.0 * hm
    n = cols * rows
    k = ri * cols + ci
    tones = np.array([_rgb(t) for t in ((132, 133, 132), (152, 150, 144), (120, 122, 123), (166, 159, 145))], np.float32)
    pick = rng.permutation(np.resize(np.arange(4), n))
    wear, fine = tile_noise(rng, size, 6, 5), tile_noise(rng, size, 128, 2)
    color = tones[pick][k] * (1.0 + rng.uniform(-0.08, 0.08, n).astype(np.float32)[k] + 0.3 * (wear - 0.5) + 0.1 * (fine - 0.5))[..., None]
    edge = np.minimum(np.minimum(x, wm - x), np.minimum(y, hm - y))
    cut = np.zeros((size, size), np.float32)
    cut = np.maximum(cut, np.clip(1 - np.abs(edge - 0.09) / 0.008, 0, 1))
    cut = np.maximum(cut, np.clip(1 - np.abs(edge - 0.14) / 0.005, 0, 1))
    worn = np.clip(1.6 * (tile_noise(rng, size, 5, 3) - 0.28), 0, 1)
    for s in range(n):
        inside = (k == s) & (edge > 0.17)
        style = s % 4
        y0 = 0.32
        if style in (0, 2):  # a shield (0) or a roundel (2) in the upper half
            dx, dy = x - wm / 2, y - 0.62
            d = np.abs(np.hypot(dx, dy) - 0.2) if style == 2 else np.abs(np.maximum(np.abs(dx) * 1.15, np.where(dy > 0, np.hypot(dx, dy * 0.8), np.abs(dy))) - 0.2)
            cut = np.where(inside, np.maximum(cut, np.clip(1 - d / 0.012, 0, 1)), cut)
            y0 = 1.02
        for row in range(int((hm - 0.3 - y0) / 0.115)):  # lines of letters: short strokes
            yc = y0 + row * 0.115
            half = (wm / 2 - 0.22) * (0.55 + 0.45 * rng.random())
            stroke = (np.sin(x * 2 * np.pi / 0.033 + 6 * rng.random()) > 0.1) & ((x * 9.7 + row * 0.37) % 1.0 > 0.18)
            on = inside & (np.abs(y - yc) < 0.027) & (np.abs(x - wm / 2) < half) & stroke
            cut = np.where(on, 0.75, cut)
    cut = cut * worn
    joint = np.clip((0.012 - edge) / 0.004, 0, 1)
    color = color * (1 - 0.45 * cut)[..., None]
    color = color * (1 - joint[..., None]) + _rgb((58, 54, 48)) * joint[..., None]
    height = np.where(edge < 0.01, 0.1, 0.65 + 0.15 * wear + 0.03 * fine - 0.3 * cut)
    return _pack(color.astype(np.float32), height.astype(np.float32))


def marble(seed, size=512, tone=(222, 220, 212), vein=(132, 136, 140), bands=3, wander=1.6, width=0.08):
    """Veined white marble (the Ravenna columns, F18, F30): a pale ground with soft clouding and
    thin grey veins."""
    rng = np.random.default_rng(seed)
    veins = 0.5 * _veins(rng, size, bands, wander, width) + 0.3 * _veins(rng, size, 2 * bands + 1, 1.5 * wander, 0.6 * width)
    cloud = tile_noise(rng, size, 6, 5)
    fine = tile_noise(rng, size, 96, 2)
    color = _rgb(tone)[None, None, :] * (1.0 + 0.06 * (cloud - 0.5) + 0.03 * (fine - 0.5))[..., None]
    a = (np.clip(veins, 0, 1) * (0.6 + 0.4 * cloud))[..., None]
    color = color * (1 - a) + _rgb(vein) * a
    height = 0.5 + 0.04 * cloud + 0.02 * fine
    return _pack(color, height)


def revetment(seed, size=1024):
    """Marble wall revetment (F111, F112): a 2 m tile of four 1 m panels, book-matched veined marble
    in two alternating tones, framed by thin strips of a darker marble (geometric only)."""
    rng = np.random.default_rng(seed)
    a = marble(seed + 1, size, tone=(214, 204, 178), vein=(150, 120, 88), bands=4, wander=1.2, width=0.12)[..., :3]
    b = marble(seed + 2, size, tone=(196, 206, 192), vein=(92, 112, 96), bands=5, wander=1.0, width=0.1)[..., :3]
    t = (np.arange(size, dtype=np.float32) + 0.5) / size
    cu = np.floor(t * 2)[None, :] * np.ones((size, 1), np.float32)
    cv = np.floor(t * 2)[:, None] * np.ones((1, size), np.float32)
    mirror = a[:, ::-1]  # book-matched: neighbours are mirror images
    field = np.where(((cu + cv) % 2 == 0)[..., None], np.where((cu == 0)[..., None], a, mirror), b)
    p = (t * 2) % 1.0
    edge = np.minimum(np.minimum(p, 1 - p)[None, :], np.minimum(p, 1 - p)[:, None])
    frame = (edge < 0.012).astype(np.float32)[..., None]
    fine = tile_noise(rng, size, 64, 2)
    color = field * (1 - frame) + _rgb((132, 100, 84)) * (0.9 + 0.1 * fine[..., None]) * frame
    height = 0.5 + 0.05 * frame[..., 0] + 0.02 * fine
    return _pack(color, height)


def sectile(seed, size=1024):
    """Opus sectile floor (F115): a 2 m tile on a field of white marble with a porphyry disc in a
    serpentine ring at its corners (so on the world's 2 m grid points: a strip from y = -1 to 1 m
    shows one row of discs on its axis), and a band of small red and green triangles inside thin
    fillets along its middle lines (the strip's edges and the lines between its discs)."""
    rng = np.random.default_rng(seed)
    white = marble(seed + 1, size, tone=(226, 222, 210), vein=(150, 150, 150), bands=2, wander=2.0, width=0.06)[..., :3]
    t = ((np.arange(size, dtype=np.float32) + 0.5) / size + 0.5) % 1.0  # half a tile on: discs at the corners
    u = t[None, :] * np.ones((size, 1), np.float32)
    v = t[:, None] * np.ones((1, size), np.float32)
    d = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2) * 2.0  # metres from the tile centre
    px = 2.0 / size
    red, green, dark = _rgb((118, 58, 60)), _rgb((70, 100, 84)), _rgb((150, 140, 128))
    fine = tile_noise(rng, size, 64, 2)
    disc = _edge(d, 0.3, px)[..., None]
    ring = (_edge(d, 0.37, px) * (1 - _edge(d, 0.32, px)))[..., None]
    color = white * (1 - ring) + green * ring
    color = color * (1 - disc) + red * (0.9 + 0.15 * fine[..., None]) * disc
    du, dv = np.minimum(u, 1 - u) * 2.0, np.minimum(v, 1 - v) * 2.0  # metres from the tile edges
    e = np.minimum(du, dv)
    bw = 0.06  # band half width (a 0.12 m band)
    band = (e < bw).astype(np.float32)[..., None]
    fillet = ((e >= bw) & (e < bw + 0.02)).astype(np.float32)[..., None]
    along = np.where(dv < du, u, v) * 2.0  # metres along the nearest edge
    tri = ((along / bw) % 1.0 < e / bw).astype(np.float32)[..., None]
    color = color * (1 - band) + (tri * red + (1 - tri) * green) * band
    color = color * (1 - fillet) + dark * fillet
    height = 0.5 + 0.03 * fine - 0.08 * fillet[..., 0]
    return _pack(color, height)


def slabs(seed, size=1024, tone=(226, 222, 210)):
    """White marble floor slabs (F115's white field): two 1 m courses per 2 m tile, each split into
    slabs of unequal length, thin grey joints, each slab a little different in tone."""
    rng = np.random.default_rng(seed)
    white = marble(seed + 1, size, tone=tone, vein=(150, 150, 150), bands=2, wander=2.0, width=0.05)[..., :3]
    label, dist = _courses(rng, size, [size // 2, size - size // 2], int(size * 0.3), int(size * 0.6))
    block = _per_block(rng, label, 0.04)
    color = white * (1.0 + block)[..., None]
    joint = 2.0
    m = np.clip((joint - dist) / 1.5, 0, 1)[..., None]
    color = color * (1 - m) + _rgb((150, 144, 134)) * m
    height = np.where(dist < joint, 0.3, 0.55)
    return _pack(color, height)


def tesserae(seed, size=512, field=(196, 156, 72), spread=0.12, cells=96):
    """Mosaic of square tesserae (about 2 cm on a 2 m tile at the default 96 cells) in `field`, each
    tessera a little different in tone, with dark grout lines (a gold ground, F118)."""
    rng = np.random.default_rng(seed)
    t = (np.arange(size, dtype=np.float32) + 0.5) / size * cells
    k = np.floor(t).astype(int)
    tone = rng.uniform(-spread, spread, (cells, cells)).astype(np.float32)[k][:, k]
    p = t % 1.0
    g = np.minimum(p, 1 - p) < 0.08
    grout = (g[None, :] | g[:, None]).astype(np.float32)
    color = _rgb(field)[None, None, :] * (1.0 + tone)[..., None]
    color = color * (1 - 0.6 * grout[..., None])
    height = 0.55 - 0.25 * grout + 0.05 * tone
    return _pack(color, height)


def apse_mosaic(seed, size=1024, radius=5.0):
    """The apse half dome (F87, F122, F123; no figures): a deep blue ground of tesserae with small gold
    stars, and a jewelled gold Latin cross in a gold medallion. Not a tile: the dome's uvs project its
    inner surface onto a vertical plane across the apse, seen from the nave: u = (y + radius) /
    (2 radius), v = height above the springing / radius (churches/early_christian.py `dome_uv`); image
    rows are v, bottom first. The crossing of the cross is left plain (at Classe it holds an image of
    Christ; Open questions)."""
    rng = np.random.default_rng(seed)
    t = (np.arange(size, dtype=np.float32) + 0.5) / size
    y = (t * 2 - 1)[None, :] * radius * np.ones((size, 1), np.float32)  # metres across
    z = t[:, None] * radius * np.ones((1, size), np.float32)  # metres up from the springing
    px = 2 * radius / size
    cells = size // 4
    k = np.floor(t * cells).astype(int)
    tone = rng.uniform(-0.12, 0.12, (cells, cells)).astype(np.float32)[k][:, k]
    blue, gold = _rgb((30, 46, 112)), _rgb((206, 166, 74))
    color = blue[None, None, :] * (1.0 + tone)[..., None]
    zc, rm = 0.46 * radius, 0.4 * radius
    dm = np.sqrt(y ** 2 + (z - zc) ** 2)
    medallion = _edge(dm, rm, px) * (1 - _edge(dm, rm - 0.14, px))
    star = np.zeros_like(y)  # small four-pointed stars on a jittered grid, kept off the medallion
    step = 0.55
    for gy in np.arange(-radius + step / 2, radius, step):
        for gz in np.arange(step / 2, radius, step):
            sy, sz = gy + rng.uniform(-0.15, 0.15), gz + rng.uniform(-0.15, 0.15)
            if math.hypot(sy, sz - zc) < rm + 0.3:
                continue
            ay, az = np.abs(y - sy), np.abs(z - sz)
            star = np.maximum(star, _edge(ay + az, 0.07, px))
    w = 0.09 * radius  # the cross: arms crossing a little above the medallion centre, the foot longer
    cz = zc + 0.06 * radius
    upright = (np.abs(y) < w / 2) & (z > zc - 0.33 * radius) & (z < zc + 0.3 * radius)
    arms = (np.abs(z - cz) < w / 2) & (np.abs(y) < 0.24 * radius)
    cross = (upright | arms).astype(np.float32)
    step_g = 0.12 * radius
    gem_d = np.minimum(np.sqrt(y ** 2 + ((z - cz) % step_g - step_g / 2) ** 2),
                       np.sqrt(((np.abs(y) % step_g) - step_g / 2) ** 2 + (z - cz) ** 2))
    gems = cross * _edge(gem_d, 0.05, px) * ((np.abs(y) + np.abs(z - cz)) > 0.2)
    gold_a = np.clip(medallion + star + cross, 0, 1)[..., None]
    color = color * (1 - gold_a) + gold * (1.0 + 0.6 * tone[..., None]) * gold_a
    alt = (np.floor((np.abs(y) + z) / 0.6) % 2 == 0)[..., None]
    gem_c = np.where(alt, _rgb((150, 36, 40)), _rgb((40, 120, 90)))
    color = color * (1 - gems[..., None]) + gem_c * gems[..., None]
    height = 0.5 + 0.06 * tone + 0.05 * gold_a[..., 0]
    return _pack(color, height)


# material -> (generator, kwargs, normal strength, roughness)
# --- modern (research/periods/modern.md): concrete, brick, metal ---

def board_concrete(seed, size=1024, boards=14, tone=(172, 168, 160), scan=None, scan_k=(0.4, 0.3, 0.012, 0.2),
                   lifts=1, ties=0, mark=1.0, cloud=0.1, pit=128):
    """Concrete with the marks of its formwork boards (modern.md F13, F23): `boards` upright boards per
    2 m tile, each a little different in tone and level with a fine ridge where two met and wood grain
    printed in it, `lifts` joints between two pours per tile and small pits from air bubbles. `ties`: a grid
    of ties x ties holes left by the formwork's tie rods; `mark` strengthens the board marks, `cloud` is the
    share of large blots, `pit` the pits' frequency per tile."""
    rng = np.random.default_rng(seed)
    widths = _partition(rng, size, boards, int(size / boards * 0.75), int(size / boards * 1.3))
    edges = np.concatenate([[0], np.cumsum(widths)])
    x = np.arange(size)
    k = np.searchsorted(edges, x, side="right") - 1
    near = np.minimum(x - edges[k], edges[k + 1] - x).astype(np.float32)
    tint = rng.uniform(-0.055, 0.055, boards).astype(np.float32)[k][None, :]
    level = rng.uniform(-0.09, 0.09, boards).astype(np.float32)[k][None, :]
    fine = tile_noise(rng, size, 32, 3)
    grain = fine[:, (np.arange(size) * 4) % size]
    blot = tile_noise(rng, size, 5, 5)
    streak = tile_noise(rng, size, 16, 3)[:1, :] * np.ones((size, 1), np.float32)
    ridge = np.exp(-(near / 1.6) ** 2)[None, :] * np.ones((size, 1), np.float32)
    pour = size / lifts
    y = np.arange(size, dtype=np.float32) % pour
    lift = np.exp(-(np.minimum(y, pour - y) / 2.2) ** 2)[:, None]
    pits = np.clip((tile_noise(rng, size, pit, 1) - 0.86) / 0.06, 0, 1)
    shade = 1 + mark * tint + cloud * (blot - 0.5) + 0.07 * (grain - 0.5) + 0.06 * (streak - 0.5) - 0.1 * mark * ridge - 0.16 * mark * lift - 0.18 * pits
    height = 0.5 + level + 0.1 * grain + 0.22 * ridge - 0.25 * lift - 0.3 * pits
    if ties:
        step = size / ties
        t = (np.arange(size, dtype=np.float32) + 0.5) % step - step / 2
        r = np.hypot(t[None, :], t[:, None]) / size
        hole = np.clip((0.0042 - r) / 0.0008, 0, 1)
        cone = np.clip((0.0068 - r) / 0.0008, 0, 1)
        shade = shade * (1 - 0.14 * cone) * (1 - 0.6 * hole)
        height = height - 0.12 * cone - 0.3 * hole
    color = _rgb(tone)[None, None, :] * shade[..., None]
    if scan is not None:
        color, height = apply_scan(color, height, scan, rng, None, None, scan_k)
    return _pack(color, height)


def running_brick(seed, size=1024, courses=26, per_row=3, tone=(134, 74, 56), mortar=(158, 150, 138), joint=4.0,
                  scan=None, scan_k=(0.6, 0.4, 0.02, 0.0), highpass=0):
    """Machine-made facing brick in monk bond: `courses` courses per 2 m tile, each `per_row` times two
    stretchers and a header, the header over the joint of the pair below; some headers burnt darker, the bricks varied in tone from red to nearly violet, thin grey joints."""
    rng = np.random.default_rng(seed)
    yy, xx = np.meshgrid(np.arange(size, dtype=np.float32), np.arange(size, dtype=np.float32), indexing="ij")
    ch, bw = size / courses, size / per_row
    row = np.floor(yy / ch).astype(np.int32)
    xs = (xx + (row % 2) * bw / 2) % size
    unit = np.floor(xs / bw).astype(np.int32)
    u = xs - unit * bw
    k = (u >= 0.4 * bw).astype(np.int32) + (u >= 0.8 * bw)  # two stretchers, then a header
    lo, hi = np.array([0, 0.4, 0.8])[k] * bw, np.array([0.4, 0.8, 1.0])[k] * bw
    label = (row * per_row + unit) * 3 + k
    fy = yy % ch
    dist = np.minimum(np.minimum(fy, ch - fy), np.minimum(u - lo, hi - u))
    block, hue = _per_block(rng, label, 0.17), _per_block(rng, label, 0.07)
    grain, fine = tile_noise(rng, size, 24, 4), tile_noise(rng, size, 128, 2)
    color = _rgb(tone)[None, None, :] * (1 + block + 0.1 * (grain - 0.5) + 0.08 * (fine - 0.5))[..., None]
    color[..., 0] *= 1 + hue
    color[..., 2] *= 1 - hue
    burnt = np.clip(_per_block(rng, label, 1.0), 0, 1) * (k == 2)
    color = color * (1 - 0.35 * burnt)[..., None]
    height = 0.62 + 0.08 * grain
    if scan is not None:
        color, height = apply_scan(color, height, scan, rng, label, None, scan_k, highpass)
    m = np.clip((joint - dist) / 1.5, 0, 1)
    color = color * (1 - m)[..., None] + (_rgb(mortar) * (0.9 + 0.14 * fine[..., None])) * m[..., None]
    height = height * (1 - m) + 0.2 * m
    return _pack(color, height)


def roof_sheet(seed, size=512, tone=(104, 142, 124), dark=(74, 88, 78)):
    """Sheet copper with standing seams down the slope (v), gone green, darker in patches."""
    rng = np.random.default_rng(seed)
    base = roof(seed, size, kind="lead")
    blot = np.clip(1.6 * tile_noise(rng, size, 6, 5) - 0.4, 0, 1)[..., None]
    shade = base[..., :3].mean(axis=2, keepdims=True) / _rgb((112, 118, 124)).mean()
    color = (_rgb(tone) * blot + _rgb(dark) * (1 - blot)) * shade
    return _pack(color, base[..., 3])


RECIPES = {
    "stone_romanesque": (ashlar, {"varied": 0.85, "seed": 11, "size": 1024, "tone": "sandstone", "scan": "worn_rock_natural_01",
                                  "scan_k": (0.8, 0.15, 0.02, 0.5)}, 6.0, 0.85),
    "stone_romanesque_pier": (ashlar, {"seed": 12, "size": 512, "tone": "sandstone_pier", "courses": 5,
                                       "joint": 3.0, "scan": "worn_rock_natural_01",
                                       "scan_k": (0.8, 0.15, 0.02, 0.5)}, 4.0, 0.85),
    "stone_gothic": (ashlar, {"varied": 0.5, "seed": 13, "size": 1024, "tone": "limestone", "courses": 5,
                              "scan": "worn_rock_natural_01", "scan_k": (0.8, 0.2, 0.02, 0.5)}, 6.0, 0.8),
    # the west front's carved and moulded parts and the spires: the wall's stone, its own lightmap
    "stone_gothic_carved": (ashlar, {"varied": 0.3, "seed": 26, "size": 1024, "tone": "limestone", "courses": 5,
                                     "scan": "worn_rock_natural_01", "scan_k": (0.8, 0.2, 0.02, 0.5)}, 6.0, 0.8),
    "stone_gothic_pier": (ashlar, {"seed": 20, "size": 512, "tone": "limestone_pier", "courses": 5,
                                   "joint": 3.0, "scan": "worn_rock_natural_01",
                                   "scan_k": (0.8, 0.2, 0.02, 0.5)}, 4.0, 0.8),
    "pietra_serena": (ashlar, {"seed": 50, "size": 512, "tone": "pietra_serena", "courses": 4, "joint": 1.2,
                               "scan": "worn_rock_natural_01", "scan_k": (0.5, 0.15, 0.015, 0.3)}, 2.0, 0.78),
    # the capitals' leaves: many small faces, so they get their own lightmap
    "pietra_serena_carved": (coat, {"seed": 52, "size": 512, "tone": (126, 135, 141), "joint": None,
                                    "scan": "worn_rock_natural_01"}, 1.0, 0.78),
    "coffer_gilded": (coffer, {"seed": 51, "size": 1024}, 3.0, 0.5),
    "plaster_romanesque": (plaster, {"seed": 14, "size": 1024, "courses": 6, "cols": 3, "scan": "grey_plaster_03"}, 1.5, 0.9),
    "floor_flag": (flagstones, {"seed": 15, "size": 1024, "scan": "rock_surface"}, 5.0, 0.75),
    "roof_tile": (roof, {"seed": 16, "size": 512, "kind": "tile", "scan": "clay_roof_tiles_02", "highpass": 3,
                           "scan_k": (0.25, 0.25, 0.006, 0.0)},
                  5.0, 0.8),
    "roof_lead": (roof, {"seed": 17, "size": 512, "kind": "lead"}, 3.0, 0.6),
    "wood_door": (planks, {"seed": 18, "size": 512, "scan": "old_planks_02", "highpass": 8}, 4.0, 0.7),
    "altar": (ashlar, {"seed": 19, "size": 512, "tone": "altar", "courses": 2, "joint": 2.0,
                       "scan": "worn_rock_natural_01", "scan_k": (0.5, 0.3, 0.012, 0.3)}, 2.0, 0.6),
    # furnishings (plan 2026-11-29); palettes after F108 (ochres, lime) and F109 (vermilion, azurite)
    "wood_furniture": (planks, {"seed": 21, "size": 512, "boards": 4, "tone": (124, 86, 54), "gap": 1.5,
                                "scan": "wood_planks", "highpass": 8, "rotate": True},
                       4.0, 0.65),
    "frontal_romanesque": (diaper, {"seed": 22, "size": 512, "field": (150, 62, 38), "motif": (204, 156, 72),
                                    "accent": (230, 222, 200), "cells": 8, "shape": "lozenge"}, 1.0, 0.85),
    "frontal_gothic": (diaper, {"seed": 23, "size": 512, "field": (44, 70, 138), "motif": (196, 58, 38),
                                "accent": (206, 160, 70), "cells": 6, "shape": "roundel"}, 1.0, 0.85),
    "metal_brass": (metal, {"seed": 24, "size": 256, "tone": (176, 134, 64)}, 1.0, 0.35),
    "cloth_linen": (cloth, {"seed": 25, "size": 256, "tone": (156, 140, 112)}, 1.5, 0.95),
    # Early Christian basilica (research/periods/01-early-christian.md)
    "brick_early_christian": (brick, {"seed": 31, "size": 1024, "scan": "church_bricks_02", "highpass": 6}, 5.0, 0.9),
    "plaster_early_christian": (plaster, {"seed": 32, "size": 512, "joints": False, "tone": (232, 224, 204),
                                         "scan": "white_stucco"},
                                1.5, 0.9),
    "marble_column": (marble, {"seed": 33, "size": 512}, 1.0, 0.45),
    "marble_revetment": (revetment, {"seed": 34, "size": 1024}, 1.0, 0.4),
    "floor_sectile": (sectile, {"seed": 35, "size": 1024}, 1.5, 0.5),
    "floor_marble": (slabs, {"seed": 40, "size": 1024}, 1.5, 0.45),
    "mosaic_apse": (apse_mosaic, {"seed": 36, "size": 1024}, 2.0, 0.6),
    "mosaic_gold": (tesserae, {"seed": 37, "size": 512}, 2.0, 0.5),
    "timber_early_christian": (planks, {"seed": 38, "size": 512, "boards": 6, "tone": (104, 72, 46), "gap": 1.5,
                                        "scan": "wood_planks", "highpass": 8, "rotate": True},
                               4.0, 0.75),
    # Gothic: yellow-ochre coat with white joints on walls and pier cores, longer and lower blocks on the vaults'
    # webs; white on shafts, capitals and ribs. Romanesque: limewashed piers and arches, red blocks in the arches
    "coat_gothic": (coat, {"seed": 43, "size": 1024, "scan": "white_stucco"}, 1.0, 0.92),
    "coat_gothic_web": (coat, {"seed": 44, "size": 1024, "rows": 12, "cols": 4, "scan": "white_stucco"}, 1.0, 0.92),
    "limewash": (coat, {"seed": 45, "size": 512, "tone": (236, 230, 214), "joint": None, "scan": "white_stucco"}, 1.0, 0.92),
    "limewash_red": (coat, {"seed": 46, "size": 512, "tone": (166, 84, 58), "joint": None, "scan": "white_stucco"}, 1.0, 0.92),
    # Baroque: brick nave floor, pilaster shafts of painted plaster (baroque-furnishings.md F7, F53)
    "floor_brick": (brick_floor, {"seed": 47, "size": 1024, "scan": "church_bricks_02"}, 2.0, 0.75),
    "plaster_pale_yellow": (coat, {"seed": 48, "size": 512, "tone": (232, 212, 164), "joint": None, "scan": "white_stucco"}, 1.0, 0.85),
    # Pre-Romanesque: the outside plastered all over in strongly red mortar with crushed brick (Aachen,
    # pre-romanesque-interior.md F14)
    "plaster_brick_red": (coat, {"seed": 53, "size": 1024, "tone": (160, 98, 78), "joint": None, "scan": "white_stucco"}, 1.2, 0.95),
    "metal_tin": (metal, {"seed": 49, "size": 256, "tone": (196, 198, 200)}, 1.0, 0.35),  # organ pipes
    # Byzantine: the templon's colonnettes (red marble veined white) and the altar's silk over a white cloth
    "marble_red": (marble, {"seed": 41, "size": 512, "tone": (128, 66, 58), "vein": (206, 188, 176), "bands": 5, "wander": 1.8,
                            "width": 0.1}, 1.0, 0.4),
    "silk_purple": (diaper, {"seed": 42, "size": 512, "field": (84, 34, 58), "motif": (190, 148, 78), "accent": (214, 196, 150),
                             "cells": 6, "shape": "roundel"}, 1.0, 0.7),
    "transenna": (marble, {"seed": 39, "size": 256, "tone": (214, 210, 198), "vein": (150, 150, 146)}, 1.0, 0.6),
    # Protestant (Dutch Reformed): dark red-brown brick in thin courses, slates, the boarded vaults' pale ochre,
    # a floor of gravestones, wrought iron, the chairs' lighter wood and the mourning boards' black paint
    "brick_dutch": (brick, {"seed": 54, "size": 1024, "courses": 32, "tone": (118, 64, 48), "mortar": (164, 152, 134), "joint": 3.6,
                            "scan": "church_bricks_02", "highpass": 6}, 4.0, 0.9),
    "roof_slate": (slates, {"seed": 55, "size": 1024}, 3.0, 0.6),
    "timber_vault": (planks, {"seed": 56, "size": 512, "boards": 10, "tone": (188, 158, 112), "gap": 1.2,
                              "scan": "old_planks_02", "highpass": 8}, 2.0, 0.75),
    "floor_grave": (gravestones, {"seed": 57, "size": 1024}, 3.0, 0.6),
    "metal_iron": (metal, {"seed": 58, "size": 256, "tone": (58, 56, 54)}, 1.0, 0.55),
    "oak_dutch": (planks, {"seed": 91, "size": 512, "boards": 7, "tone": (176, 132, 88), "gap": 1.2}, 1.5, 0.6),
    "oak_pews": (planks, {"seed": 93, "size": 512, "boards": 7, "tone": (176, 132, 88), "gap": 1.2}, 1.5, 0.6),
    "linen_white": (cloth, {"seed": 92, "size": 256, "tone": (226, 221, 208)}, 1.5, 0.95),
    "wood_chair": (planks, {"seed": 59, "size": 512, "boards": 4, "tone": (146, 108, 68), "gap": 1.0}, 1.5, 0.6),
    "board_black": (metal, {"seed": 90, "size": 256, "tone": (30, 28, 28)}, 0.6, 0.6),
    # Modern (modern.md F10, F13, F23, F32): board-marked concrete, facing brick, slate, natural wood, green
    # copper, dark steel, opal lamp glass
    "concrete_board": (board_concrete, {"seed": 60, "size": 1024, "scan": "grey_plaster_03"}, 3.0, 0.9),
    # the sanctuary's pale walls, 4 m to the tile (modern.py): boards, a pour every 2 m, tie holes every metre
    "concrete_pale": (board_concrete, {"seed": 69, "size": 2048, "boards": 26, "tone": (216, 212, 203), "lifts": 2,
                                       "ties": 4, "mark": 1.7, "cloud": 0.04, "pit": 512}, 3.0, 0.9),
    "concrete_fine": (board_concrete, {"seed": 61, "size": 512, "boards": 8, "tone": (178, 174, 166)}, 1.5, 0.88),
    "brick_modern": (running_brick, {"seed": 62, "size": 1024, "scan": "church_bricks_02", "highpass": 6}, 4.0, 0.9),
    "floor_slate": (slabs, {"seed": 63, "size": 1024, "tone": (92, 95, 99)}, 1.5, 0.5),
    "wood_modern": (planks, {"seed": 64, "size": 512, "boards": 10, "tone": (176, 126, 78), "gap": 1.2,
                             "scan": "wood_planks", "highpass": 8, "rotate": True}, 2.5, 0.55),
    "roof_copper": (roof_sheet, {"seed": 65, "size": 512}, 3.0, 0.6),
    "metal_dark": (metal, {"seed": 66, "size": 256, "tone": (62, 62, 62)}, 1.0, 0.45),
    "opal_glass": (coat, {"seed": 67, "size": 256, "tone": (244, 241, 230), "joint": None}, 0.3, 0.25),
    "plaster_white_modern": (coat, {"seed": 68, "size": 512, "tone": (236, 234, 227), "joint": None, "scan": "white_stucco"}, 1.0, 0.92),
}
# Recipes whose image is not a tile: drawn once over a surface that has its own uvs.
NOT_TILED = frozenset({"mosaic_apse"})
GLASS = ("glass_clear", "glass_stained")


def recipe(material):
    """(generator, kwargs, normal strength, roughness) for `material`; KeyError if there is none."""
    if material not in RECIPES:
        raise KeyError(f"no texture recipe for material {material!r}; add one to textures.RECIPES")
    return RECIPES[material]
