"""Wall decoration drawn by script: draw, verify.

  python3 -I tools/murals.py draw [romanesque|romanesque_apse|byzantine|renaissance|early_christian|russian_orthodox|byzantine_walls|pre_romanesque|early_christian_upper|baroque|protestant]   writes assets/murals/<name>.webp and <name>.json
  python3 -I tools/murals.py verify                       the committed images against their records and layouts

Romanesque: painted strips (no third-party image); the layout is tools/blender/romanesque_paint.py's.
Romanesque apse: the apostle band on the apse wall, a photograph of the Taull apse (assets/cc0)
thrown onto the wall's facets and unrolled; the layout is tools/blender/romanesque_apse.py's.
Byzantine: the apse half dome, a photograph of the Hagia Sophia apse mosaic (assets/cc0) on a drawn
gold ground; the layout is tools/blender/byzantine_apse.py's.
Renaissance: the side altars' frontal (paliotto), a photograph of a 15th-century Italian velvet
(assets/cc0) repeated at its real scale, edged with a drawn gold galloon; the layout is tools/blender/renaissance_frontal.py's.
Early Christian: the mosaic bands over the nave arcades, panoramas of Sant'Apollinare Nuovo (assets/cc0)
straightened, with drawn borders and gold, cut into an atlas (tools/blender/early_christian_mosaic.py);
and the curtains' linen, drawn (tools/blender/early_christian_vela.py).
Rus' and Muscovy: the atlas of the wall paintings, photographs of Dionisy's frescoes at Ferapontov and of
Rublev's Christ at Vladimir (assets/cc0) with drawn cloths, bands, grounds and roundels (tools/blender/rus_frescoes.py).
Byzantine walls: two atlases, the drawn marble facing and the mosaics of Hosios Loukas, Daphni, Nea Moni and
Kyiv (assets/cc0) on a drawn gold ground (tools/blender/byzantine_mosaics.py, tools/murals_byzantine.py).
Pre-Romanesque: the dome's gold mosaic and the painted walls with their inscription (tools/blender/carolingian_paint.py,
tools/murals_carolingian.py). Early Christian upper walls: photographs of Sant'Apollinare Nuovo on drawn gold, and the
arches' soffits (early_christian_upper.py, tools/murals_early_christian.py). Baroque: Gaulli's vault painting
(baroque_vault.py, tools/murals_photos.py). Protestant: the Ten Commandments board (protestant_board.py, tools/murals_protestant.py).
Each church names its image in Church.artwork, so its manifest records the sha256 and only that
church goes stale with a new image. `draw` needs numpy and Pillow; `verify` is stdlib only. The WebP
encoder may differ between Pillow versions, so `verify` checks the committed file's hash, not a redraw.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "blender"), HERE]  # HERE: the painters (python3 -I does not add it)

import baroque_vault as bv  # noqa: E402
import byzantine_apse as ba  # noqa: E402
import byzantine_mosaics as bm  # noqa: E402
import carolingian_paint as cp  # noqa: E402
import early_christian_mosaic as ecm  # noqa: E402
import early_christian_upper as ecu  # noqa: E402
import early_christian_vela as ecv  # noqa: E402
import protestant_board as pb  # noqa: E402
import renaissance_frontal as rf  # noqa: E402
import romanesque_apse as ra  # noqa: E402
import romanesque_paint as rp  # noqa: E402
import rus_frescoes as ru  # noqa: E402

OUT = os.path.join(ROOT, rp.IMAGE)
RECORD = os.path.splitext(OUT)[0] + ".json"
VERSION = 1
BYZ_OUT = os.path.join(ROOT, ba.IMAGE)
BYZ_RECORD = os.path.splitext(BYZ_OUT)[0] + ".json"
APSE_OUT = os.path.join(ROOT, ra.IMAGE)
APSE_RECORD = os.path.splitext(APSE_OUT)[0] + ".json"
APSE_VERSION = 1
BYZ_VERSION = 1
REN_OUT = os.path.join(ROOT, rf.IMAGE)
REN_RECORD = os.path.splitext(REN_OUT)[0] + ".json"
REN_VERSION = 1
EC_OUT = os.path.join(ROOT, ecm.IMAGE)
EC_RECORD = os.path.splitext(EC_OUT)[0] + ".json"
EC_VERSION = 1
VELA_OUT = os.path.join(ROOT, ecv.IMAGE)
VELA_RECORD = os.path.splitext(VELA_OUT)[0] + ".json"
VELA_VERSION = 1
RUS_OUT = os.path.join(ROOT, ru.IMAGE)
RUS_RECORD = os.path.splitext(RUS_OUT)[0] + ".json"
RUS_VERSION = 1
LOCK = os.path.join(ROOT, "assets", "cc0", "LOCK.json")
SS = 2  # supersampling
QUALITY = 90

# earth pigments (sRGB)
PLASTER = (226, 212, 184)
CLOTH = (236, 228, 208)
RED = (150, 58, 40)
DEEP_RED = (128, 44, 38)
YELLOW = (200, 152, 72)
GREEN = (92, 110, 88)
DARK = (58, 42, 36)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _grid(np, strip):
    """x (m along, 0..repeat) and y (m above the bottom edge) of every supersampled pixel centre."""
    _, rows, repeat, height = rp.STRIPS[strip]
    w, h = rp.SIZE[0] * SS, (rows - 2 * rp.GUTTER) * SS
    x = (np.arange(w) + 0.5) / w * repeat
    y = (1.0 - (np.arange(h) + 0.5) / h) * height
    return np.meshgrid(x, y)


def _canvas(np, x, colour):
    return np.broadcast_to(np.array(colour, dtype=np.float64), x.shape + (3,)).copy()


def _put(img, mask, colour):
    img[mask] = colour


def _frieze(np):
    x, y = _grid(np, "frieze")
    _, _, repeat, height = rp.STRIPS["frieze"]
    img = _canvas(np, x, PLASTER)
    cell = 0.07  # a key is eight cells; the repeat holds an even number of keys
    key_h = 7 * cell
    y0 = (height - key_h) / 2
    for lo, hi in ((0.0, y0), (height - y0, height)):
        edge = 0.012
        band = (y > lo + 0.02) & (y < hi - 0.02)
        _put(img, band, YELLOW)
        _put(img, band & ((y < lo + 0.02 + edge) | (y > hi - 0.02 - edge)), DARK)
    key = np.array([[1, 1, 1, 1, 1, 1, 1, 0],
                    [1, 0, 0, 0, 0, 0, 1, 0],
                    [1, 0, 1, 1, 1, 0, 1, 0],
                    [1, 0, 1, 0, 0, 0, 1, 0],
                    [1, 0, 1, 1, 1, 1, 1, 0],
                    [1, 0, 0, 0, 0, 0, 0, 0],
                    [1, 1, 1, 1, 1, 1, 1, 1]], dtype=bool)
    col = np.floor(x / cell).astype(int) % 8
    row = np.floor((height - y0 - y) / cell).astype(int)
    inside = (row >= 0) & (row < 7)
    on = np.zeros(x.shape, dtype=bool)
    on[inside] = key[row[inside], col[inside]]
    odd = (np.floor(x / (8 * cell)).astype(int) % 2).astype(bool)
    _put(img, on & ~odd, RED)
    _put(img, on & odd, GREEN)
    return img


def _drapery(np):
    x, y = _grid(np, "drapery")
    _, _, repeat, height = rp.STRIPS["drapery"]
    img = _canvas(np, x, PLASTER)
    swag = 0.85
    t = (x / swag) % 1.0
    bow = 4.0 * t * (1.0 - t)  # 0 at the hanging points, 1 midway
    rail = height - 0.09
    top = rail - 0.03 - 0.10 * bow
    hem = 0.16 + 0.03 * np.cos(2 * math.pi * t * 3)
    cloth = (y < top) & (y > hem)
    _put(img, cloth, CLOTH)
    # folds: nested bows from the two hanging points, alternately shaded
    line = 0.011
    depth = 0.10
    k = 0
    while depth < 1.25:
        curve = rail - 0.03 - depth * bow
        nxt = rail - 0.03 - (depth + 0.19) * bow
        if k % 2:
            _put(img, cloth & (y < curve) & (y > nxt), (222, 208, 184))
        _put(img, cloth & (np.abs(y - curve) < line * (0.6 + 0.4 * bow)), RED)
        depth += 0.19
        k += 1
    # pleats hanging under each point, and the cloth's edge
    d = np.minimum(t, 1.0 - t) * swag
    for off, lw in ((0.0, 0.012), (0.045, 0.007), (0.085, 0.006)):
        _put(img, cloth & (np.abs(d - off) < lw) & (y < rail - 0.12), RED)
    _put(img, (y < top) & (y > top - 0.016), DARK)
    # hem band and fringe
    _put(img, (y <= hem + 0.07) & (y > hem), YELLOW)
    _put(img, (np.abs(y - hem - 0.07) < 0.008) | (np.abs(y - hem) < 0.008), DARK)
    fringe = (y <= hem) & (y > hem - 0.07) & ((x / 0.025) % 1.0 < 0.5)
    _put(img, fringe, RED)
    # small roundels on the cloth, clear of the upper folds
    for cy in (0.48, 0.80):
        cx = (np.floor(x / (swag / 2)) + 0.5) * (swag / 2)
        r = np.hypot(x - cx, y - cy)
        _put(img, cloth & (r < 0.045) & (r > 0.028), GREEN)
        _put(img, cloth & (r < 0.014), RED)
    # rail the cloth hangs from, with nails at the points
    _put(img, y > rail, DEEP_RED)
    _put(img, (y > rail) & (y < rail + 0.012), DARK)
    _put(img, np.hypot(d, y - (rail - 0.005)) < 0.028, DARK)
    return img


def _masonry(np):
    x, y = _grid(np, "masonry")
    _, _, repeat, height = rp.STRIPS["masonry"]
    img = _canvas(np, x, PLASTER)
    course, block = 0.3, 0.6
    row = np.floor(y / course).astype(int)
    fy = y - row * course
    sx = x + (row % 2) * block / 2
    fx = sx % block
    bed = (np.abs(fy - 0.012) < 0.006) | (np.abs(fy - 0.036) < 0.006)  # double bed line
    joint = (np.abs(fx - block / 2) < 0.006) & (fy > 0.036)
    _put(img, bed | joint, RED)
    # a six-petalled flower in each block
    cy = fy - (course + 0.036) / 2
    cx = np.where(fx > block / 2, fx - block, fx)
    r = np.hypot(cx, cy)
    ang = np.arctan2(cy, cx)
    petal = 0.05 * np.abs(np.cos(3 * ang))
    _put(img, (r < petal) & (r > 0.012), RED)
    _put(img, r < 0.009, YELLOW)
    return img


def _hanging(np):
    x, y = _grid(np, "hanging")
    _, _, repeat, height = rp.STRIPS["hanging"]
    img = _canvas(np, x, DEEP_RED)
    pitch = 0.8
    cx = (np.floor(x / pitch) + 0.5) * pitch
    cy = (np.floor(y / pitch) + 0.5) * pitch
    dx, dy = x - cx, y - cy
    r = np.hypot(dx, dy)
    _put(img, r < 0.345, YELLOW)
    _put(img, r < 0.315, DARK)
    _put(img, r < 0.300, GREEN)
    pearls = (r > 0.318) & (r < 0.342) & (np.cos(16 * np.arctan2(dy, dx)) > 0.3)
    _put(img, pearls, CLOTH)
    # a cross with flared arms in each roundel
    ax, ay = np.abs(dx), np.abs(dy)
    arm = ((ax < 0.035 + 0.22 * ay) & (ay < 0.23) & (ay > 0.03)) | ((ay < 0.035 + 0.22 * ax) & (ax < 0.23) & (ax > 0.03))
    _put(img, arm & (r < 0.30), YELLOW)
    _put(img, r < 0.05, RED)
    # lozenges between four roundels
    lx = np.abs((x / pitch) % 1.0 - 0.0)
    lx = np.minimum(lx, 1.0 - lx) * pitch
    ly = np.abs((y / pitch) % 1.0)
    ly = np.minimum(ly, 1.0 - ly) * pitch
    _put(img, lx + ly < 0.085, YELLOW)
    _put(img, lx + ly < 0.045, GREEN)
    # borders: top band, bottom band and fringe
    _put(img, (y > height - 0.10) | (y < 0.16), YELLOW)
    _put(img, (np.abs(y - (height - 0.10)) < 0.009) | (np.abs(y - 0.16) < 0.009), DARK)
    zig = np.abs(((x / 0.16) % 1.0) - 0.5) * 2
    _put(img, (y < 0.16) & (y > 0.07) & (np.abs((y - 0.07) / 0.09 - zig) < 0.16), RED)
    _put(img, (y < 0.06) & ((x / 0.02) % 1.0 < 0.5), DEEP_RED)
    _put(img, (y < 0.06) & ((x / 0.02) % 1.0 >= 0.5), PLASTER)
    # folds: soft vertical shading
    fold = 0.86 + 0.14 * np.cos(2 * math.pi * x / 0.4)
    return img * fold[..., None]


def _wear(np, img, seed, loss):
    """Uneven pigment and small losses toward the plaster; periodic along x so the strip repeats."""
    rng = np.random.default_rng(seed)
    h, w, _ = img.shape
    xs = np.arange(w) / w * 2 * math.pi
    ys = np.arange(h) / w * 2 * math.pi
    low = np.zeros((h, w))
    for _ in range(14):
        fx = int(rng.integers(1, 9))
        fy = float(rng.uniform(1.0, 9.0))
        ph = rng.uniform(0, 2 * math.pi, 2)
        low += np.cos(fx * xs[None, :] + ph[0]) * np.cos(fy * ys[:, None] + ph[1])
    low /= 4.0
    grain = rng.normal(0.0, 1.0, (h, w))
    img = img * (1.0 + 0.045 * low[..., None] + 0.02 * grain[..., None])
    gone = np.clip((low + 0.5 * grain - 1.5) * loss, 0.0, 0.8)[..., None]
    return img * (1.0 - gone) + np.array(PLASTER, dtype=np.float64) * gone


def draw_romanesque():
    import numpy as np
    from PIL import Image

    w, h = rp.SIZE
    out = np.zeros((h, w, 3), dtype=np.float64)
    painters = {"frieze": (_frieze, 0.5), "drapery": (_drapery, 0.5), "masonry": (_masonry, 0.6), "hanging": (_hanging, 0.0)}
    for seed, (name, (row0, rows, _, _)) in enumerate(sorted(rp.STRIPS.items())):
        painter, loss = painters[name]
        img = _wear(np, painter(np), seed + 1, loss)
        body = rows - 2 * rp.GUTTER
        img = img.reshape(body, SS, w, SS, 3).mean(axis=(1, 3))
        img = np.concatenate([np.repeat(img[:1], rp.GUTTER, 0), img, np.repeat(img[-1:], rp.GUTTER, 0)])
        out[row0:row0 + rows] = img
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(OUT, "WEBP", quality=QUALITY, method=6)
    record = {"image": rp.IMAGE, "px": list(rp.SIZE), "sha256": sha256_file(OUT), "layout": rp.layout_hash(VERSION),
              "made_by": f"tools/murals.py draw v{VERSION}: numpy, {SS}x supersampled, WebP quality {QUALITY}"}
    with open(RECORD, "w") as fh:
        json.dump(record, fh, indent=2)
        fh.write("\n")
    return record


def _apse_source():
    """Repo path and sha256 (from the asset lock) of the photograph the apostle band comes from."""
    with open(LOCK) as fh:
        entry = json.load(fh)["assets"][ra.SOURCE]
    der = entry["derivatives"]["color"]
    return os.path.join("assets", "cc0", ra.SOURCE, der["file"]), der["sha256"]


def _bilinear(np, img, x, y):
    """img (h, w, 3) sampled at float px (pixel centres at integer + 0.5), clamped to its edges."""
    h, w, _ = img.shape
    x = np.clip(x - 0.5, 0.0, w - 1.0)
    y = np.clip(y - 0.5, 0.0, h - 1.0)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    x1, y1 = np.minimum(x0 + 1, w - 1), np.minimum(y0 + 1, h - 1)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    top = img[y0, x0] * (1 - fx) + img[y0, x1] * fx
    bottom = img[y1, x0] * (1 - fx) + img[y1, x1] * fx
    return top * (1 - fy) + bottom * fy


def draw_romanesque_apse():
    import numpy as np
    from PIL import Image

    src_rel, src_sha = _apse_source()
    photo = np.asarray(Image.open(os.path.join(ROOT, src_rel)).convert("RGB"), dtype=np.float64)
    ox, oy = ra.SOURCE_ORIGIN
    x0, x1, y0, y1 = ra.PLASTER_PATCH
    patch = photo[int(y0 - oy):int(y1 - oy), int(x0 - ox):int(x1 - ox)]
    profile = np.median(patch, axis=1)  # (rows, 3): the plaster's tone down the patch
    k = 15  # smooth it over 31 rows
    pad = np.concatenate([np.repeat(profile[:1], k, 0), profile, np.repeat(profile[-1:], k, 0)])
    profile = np.stack([np.convolve(pad[:, c], np.ones(2 * k + 1) / (2 * k + 1), "valid") for c in range(3)], 1)
    ref = (ra.RADIUS * math.cos(math.radians(ra.PLASTER_DEG)), ra.RADIUS * math.sin(math.radians(ra.PLASTER_DEG)))
    # the plaster's own grain: the patch's luminance against its local mean (a 31 px box blur)
    lum = patch @ np.array([0.2126, 0.7152, 0.0722])
    cum = np.pad(lum, ((k + 1, k), (k + 1, k)), mode="reflect").cumsum(0).cumsum(1)
    n_box = (2 * k + 1) ** 2
    mean = (cum[2 * k + 1:, 2 * k + 1:] - cum[:-2 * k - 1, 2 * k + 1:] - cum[2 * k + 1:, :-2 * k - 1]
            + cum[:-2 * k - 1, :-2 * k - 1]) / n_box
    grain_img = lum / mean

    def grain_at(sm, zm):
        """The patch's grain at sm, zm m, mirrored to tile (ra.PLASTER_PX px per m)."""
        gh, gw = grain_img.shape
        gx = np.abs(((sm * ra.PLASTER_PX) % (2 * gw)) - gw).astype(int).clip(0, gw - 1)
        gy = np.abs(((zm * ra.PLASTER_PX) % (2 * gh)) - gh).astype(int).clip(0, gh - 1)
        return grain_img[gy, gx]
    rng = np.random.default_rng(ra.SEED)
    # each boundary between a painted segment and a loss wanders along the height (degrees)
    lams = [2.0 * (0.05 / 2.0) ** (j / (ra.EDGE_WAVES - 1)) for j in range(ra.EDGE_WAVES)]
    waves = {b: [(lam * float(rng.uniform(0.8, 1.25)), float(rng.uniform(0, 2 * math.pi)),
                  (lam / 2.0) ** 0.6 * float(rng.uniform(0.5, 1.0))) for lam in lams]
             for b in range(len(ra.SEGMENTS) - 1)}
    norm = sum((lam / 2.0) ** 0.6 * 0.75 for lam in lams)
    low_waves = [(int(rng.integers(1, 9)), float(rng.uniform(1.0, 7.0)), *rng.uniform(0, 2 * math.pi, 2))
                 for _ in range(12)]
    w, h = ra.SIZE
    half = h // 2
    body = half - 2 * ra.GUTTER
    L = ra.facet_length()
    out = np.zeros((h, w, 3))
    for hi, facets in enumerate(ra.HALVES):
        n = len(facets)
        cols = (np.arange(w * SS) + 0.5) / (w * SS) * n  # facets from the half's left edge
        k = np.minimum(np.floor(cols).astype(int), n - 1)
        x = (cols - k) * L
        pts = np.array([ra.wall_point(facets[kk], xx) for kk, xx in zip(k, x)])  # (W, 2)
        deg = np.degrees(np.arctan2(pts[:, 1], pts[:, 0]))
        z = ra.Z[1] - (np.arange(body * SS) + 0.5) / (body * SS) * (ra.Z[1] - ra.Z[0])  # (H,)
        dd, zz = np.meshgrid(deg, z)
        # perturbed boundaries; a pixel's segment, and its distance (m along the wall) to a loss edge
        seg = np.zeros(dd.shape, dtype=int)
        edge = np.full(dd.shape, np.inf)
        for b in range(len(ra.SEGMENTS) - 1):
            wander = sum(a * np.sin(2 * math.pi * z / lam + ph) for lam, ph, a in waves[b]) / norm
            bound = ra.SEGMENTS[b][1] + ra.EDGE * wander[:, None]
            seg += (dd > bound).astype(int)
            edge = np.minimum(edge, np.abs(np.radians(dd - bound)) * ra.RADIUS)
        lost = np.zeros(dd.shape, dtype=bool)
        for (d0, d1), (z0, z1) in ra.LOSSES:
            box = (dd >= d0) & (dd <= d1) & (zz >= z0) & (zz <= z1)
            lost |= box
            inner = np.minimum(np.minimum(np.radians(dd - d0), np.radians(d1 - dd)) * ra.RADIUS,
                               np.minimum(zz - z0, z1 - zz))
            outer = np.hypot(np.maximum(np.maximum(np.radians(d0 - dd), np.radians(dd - d1)) * ra.RADIUS, 0),
                             np.maximum(np.maximum(z0 - zz, zz - z1), 0))
            edge = np.minimum(edge, np.where(box, inner, outer))
        img = np.zeros(dd.shape + (3,))
        alpha = np.zeros(dd.shape)
        for s, (_, _, shift) in enumerate(ra.SEGMENTS):
            on = (seg == s) & ~lost
            if shift is None or not on.any():
                continue
            a = math.radians(shift)
            qx = np.cos(a) * pts[:, 0] - np.sin(a) * pts[:, 1]
            qy = np.sin(a) * pts[:, 0] + np.cos(a) * pts[:, 1]
            px, py = ra.photo_px((qx[None, :], qy[None, :]), zz)
            px = np.broadcast_to(px, dd.shape)
            sample = _bilinear(np, photo, px[on] - ox, py[on] - oy)
            img[on] = sample
            t = np.clip(edge[on] / ra.FEATHER, 0.0, 1.0)
            alpha[on] = t * t * (3 - 2 * t)
        # the plaster: the photograph's own bare plaster, with a slow unevenness and grain
        s_m = cols[None, :] * L
        low = sum(np.cos(fx * s_m / (n * L) * 2 * math.pi + p0) * np.cos(fq * zz / 6.0 * math.pi + p1)
                  for fx, fq, p0, p1 in low_waves) / 6.0
        grain = grain_at(np.broadcast_to(s_m + hi * 50.0, dd.shape), zz)
        _, prow = ra.photo_px(ref, z)
        tone = profile[np.clip(np.rint(prow - y0).astype(int), 0, len(profile) - 1)]  # (H, 3)
        wall = tone[:, None, :] * ((1.0 + ra.PLASTER_LOW * low) * grain)[..., None]
        img = img * alpha[..., None] + wall * (1 - alpha[..., None])
        img = img.reshape(body, SS, w, SS, 3).mean(axis=(1, 3))
        img = np.concatenate([np.repeat(img[:1], ra.GUTTER, 0), img, np.repeat(img[-1:], ra.GUTTER, 0)])
        out[hi * half:(hi + 1) * half] = img
    os.makedirs(os.path.dirname(APSE_OUT), exist_ok=True)
    Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(APSE_OUT, "WEBP", quality=QUALITY, method=6)
    record = {"image": ra.IMAGE, "px": list(ra.SIZE), "sha256": sha256_file(APSE_OUT), "source": src_rel,
              "source_sha256": src_sha, "layout": ra.layout_hash(APSE_VERSION, src_sha),
              "plaster": [[round(float(v), 1) for v in profile[0]], [round(float(v), 1) for v in profile[-1]]],
              "made_by": f"tools/murals.py draw romanesque_apse v{APSE_VERSION}: the photograph thrown onto "
                         f"the apse wall's facets from the half dome's viewpoint and unrolled (bilinear, {SS}x "
                         f"supersampled), losses in the photograph's own plaster, WebP quality {QUALITY}"}
    with open(APSE_RECORD, "w") as fh:
        json.dump(record, fh, indent=2)
        fh.write("\n")
    return record


def verify_romanesque_apse():
    errs = []
    if not os.path.exists(APSE_OUT) or not os.path.exists(APSE_RECORD):
        return [f"{ra.IMAGE} or its record is missing: run tools/murals.py draw romanesque_apse"]
    with open(APSE_RECORD) as fh:
        record = json.load(fh)
    src_rel, src_sha = _apse_source()
    if record.get("sha256") != sha256_file(APSE_OUT):
        errs.append(f"{ra.IMAGE}: the file's sha256 differs from romanesque_apse.json")
    if sha256_file(os.path.join(ROOT, src_rel)) != src_sha:
        errs.append(f"{src_rel}: differs from the asset lock")
    if record.get("layout") != ra.layout_hash(APSE_VERSION, src_sha):
        errs.append(f"{ra.IMAGE}: made with another layout, source or painter version: "
                    "run tools/murals.py draw romanesque_apse")
    return errs


def verify():
    return (verify_romanesque() + verify_byzantine() + verify_romanesque_apse() + verify_renaissance()
            + verify_early_christian() + verify_russian_orthodox() + verify_atlases())


def verify_romanesque():
    errs = []
    if not os.path.exists(OUT) or not os.path.exists(RECORD):
        return [f"{rp.IMAGE} or its record is missing: run tools/murals.py draw"]
    with open(RECORD) as fh:
        record = json.load(fh)
    if record.get("sha256") != sha256_file(OUT):
        errs.append(f"{rp.IMAGE}: the file's sha256 differs from romanesque.json")
    if record.get("layout") != rp.layout_hash(VERSION):
        errs.append(f"{rp.IMAGE}: drawn with another layout or painter version: run tools/murals.py draw")
    return errs


def _byz_source():
    """Repo path and sha256 (from the asset lock) of the photograph the apse image starts from."""
    with open(LOCK) as fh:
        entry = json.load(fh)["assets"][ba.SOURCE]
    der = entry["derivatives"]["color"]
    return os.path.join("assets", "cc0", ba.SOURCE, der["file"]), der["sha256"]


def _outline_distance(np, y, z, poly):
    """Distance in m from each point (y, z) to the polygon `poly` ((y, z) vertices), 0 inside."""
    inside = np.zeros(y.shape, dtype=bool)
    dist = np.full(y.shape, np.inf)
    for (y0, z0), (y1, z1) in zip(poly, poly[1:] + poly[:1]):
        if z1 != z0:
            crosses = (z0 > z) != (z1 > z)
            inside ^= crosses & (y < y0 + (z - z0) * (y1 - y0) / (z1 - z0))
        dy, dz = y1 - y0, z1 - z0
        t = np.clip(((y - y0) * dy + (z - z0) * dz) / (dy * dy + dz * dz), 0.0, 1.0)
        dist = np.minimum(dist, np.hypot(y - (y0 + t * dy), z - (z0 + t * dz)))
    return np.where(inside, 0.0, dist)


def draw_byzantine():
    import numpy as np
    from PIL import Image

    src_rel, src_sha = _byz_source()
    photo = Image.open(os.path.join(ROOT, src_rel)).convert("RGB")
    w, h = ba.SIZE
    r = ba.RADIUS
    mx, mz = 2 * r / w, (r - ba.Z_LO) / h  # m per pixel across and up (on the chord plane)
    ph_m = ba.PHOTO_Z[1] - ba.PHOTO_Z[0]
    pw_m = ph_m * photo.width / photo.height
    # the photograph resampled to the image's pixels, placed by whole pixels
    x0 = round((ba.PHOTO_Y - pw_m / 2 + r) / mx)
    y0 = round((r - ba.PHOTO_Z[1]) / mz)
    pw, ph = round(pw_m / mx), round(ph_m / mz)
    pic = np.asarray(photo.resize((pw, ph), Image.LANCZOS), dtype=np.float64)
    # metres of every pixel centre of the photograph's area
    ys = (x0 + np.arange(pw) + 0.5) * mx - r
    zs = r - (y0 + np.arange(ph) + 0.5) * mz
    yy, zz = np.meshgrid(ys, zs)
    top_left = (ba.PHOTO_Y - pw_m / 2, ba.PHOTO_Z[1])
    poly = [(top_left[0] + fx * pw_m, top_left[1] - fy * ph_m) for fx, fy in ba.OUTLINE]
    d = _outline_distance(np, yy, zz, poly)
    a = np.clip(1.0 - d / ba.FEATHER, 0.0, 1.0)
    alpha = a * a * (3 - 2 * a)
    band = pic[(d > ba.BAND[0]) & (d < ba.BAND[1])]
    mean = band.mean(axis=0)
    tones = 1.0 + ba.SPREAD * (np.clip(band / mean, 0.35, 1.6) - 1.0)

    # the drawn ground: tesserae in staggered rows, each with the tone of one sampled gold pixel
    rng = np.random.default_rng(ba.SEED)
    rows = int(math.ceil((r - ba.Z_LO) / ba.TESSERA)) + 1
    cols = int(math.ceil(2 * r / ba.TESSERA)) + 2
    shift = rng.uniform(0.0, 1.0, rows)
    pick = tones[rng.integers(0, len(tones), (rows, cols))]
    low_rng = np.random.default_rng(ba.SEED + 1)
    waves = [(int(low_rng.integers(1, 7)), float(low_rng.uniform(1.0, 6.0)), *low_rng.uniform(0, 2 * math.pi, 2))
             for _ in range(10)]
    out = np.zeros((h, w, 3))
    yc = (np.arange(w * SS) + 0.5) / SS * mx  # m from the left edge
    for j0 in range(0, h, 256):
        zc = r - (j0 + (np.arange(256 * SS) + 0.5) / SS) * mz
        tz = (zc - ba.Z_LO) / ba.TESSERA
        iz = np.clip(np.floor(tz).astype(int), 0, rows - 1)
        ty = yc[None, :] / ba.TESSERA + shift[iz][:, None]
        iy = np.clip(np.floor(ty).astype(int), 0, cols - 1)
        fy, fz = ty % 1.0, (tz % 1.0)[:, None]
        g = ba.GROUT / 2
        grout = (np.minimum(fy, 1 - fy) < g) | (np.minimum(fz, 1 - fz) < g)
        col = pick[iz[:, None], iy] * np.where(grout, ba.GROUT_SHADE, 1.0)[..., None]
        low = sum(np.cos(fx * yc[None, :] / (2 * r) * 2 * math.pi + p0)
                  * np.cos(fq * zc[:, None] / r * math.pi + p1) for fx, fq, p0, p1 in waves) / 10.0
        col = col * (1.0 + ba.LOW * low)[..., None]
        col = col.reshape(256, SS, w, SS, 3).mean(axis=(1, 3))
        out[j0:j0 + 256] = col * mean
    # the drawn ground comes out darker than the gold it samples by its joints: lift it to that gold
    ground = out[(np.arange(h) % 7 == 0)][:, ::7].reshape(-1, 3).mean(axis=0)
    out *= (mean / ground)[None, None, :]
    region = out[y0:y0 + ph, x0:x0 + pw]
    out[y0:y0 + ph, x0:x0 + pw] = region * (1 - alpha[..., None]) + pic * alpha[..., None]
    gain = np.array(ba.FIELD, dtype=np.float64) / mean
    out = out * gain
    os.makedirs(os.path.dirname(BYZ_OUT), exist_ok=True)
    Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(BYZ_OUT, "WEBP", quality=QUALITY, method=6)
    record = {"image": ba.IMAGE, "px": list(ba.SIZE), "sha256": sha256_file(BYZ_OUT), "source": src_rel,
              "source_sha256": src_sha, "layout": ba.layout_hash(BYZ_VERSION, src_sha),
              "gold_mean": [round(float(v), 1) for v in mean], "gain": [round(float(v), 4) for v in gain],
              "made_by": f"tools/murals.py draw byzantine v{BYZ_VERSION}: photograph resampled (Lanczos) into "
                         f"OUTLINE, feathered {ba.FEATHER} m into tesserae drawn from its own gold ({SS}x "
                         f"supersampled), channels scaled so that the gold's mean becomes {list(ba.FIELD)}, "
                         f"WebP quality {QUALITY}"}
    with open(BYZ_RECORD, "w") as fh:
        json.dump(record, fh, indent=2)
        fh.write("\n")
    return record


def _asset_source(name):
    """Repo path and sha256 (from the asset lock) of an image asset's colour derivative."""
    with open(LOCK) as fh:
        der = json.load(fh)["assets"][name]["derivatives"]["color"]
    return os.path.join("assets", "cc0", name, der["file"]), der["sha256"]


def _velvet_tile(np, Image, photo):
    """One pattern repeat of the velvet (rf.TILE: fractions of the turned photograph) as float RGB at the
    frontal image's pixels per metre. A true repeat continues past its edges as it starts, so the
    photograph just right of the repeat is faded into its first columns and the photograph just above
    it into its last rows (rf.BLEND of the repeat): the tile then joins itself without a seam."""
    photo = photo.transpose({90: Image.ROTATE_90, 180: Image.ROTATE_180, 270: Image.ROTATE_270}[rf.TURN])
    W, H = photo.size
    fx0, fy0, fx1, fy1 = rf.TILE
    bx, by = rf.BLEND
    tw, th = fx1 - fx0, fy1 - fy0
    box = (round(fx0 * W), round((fy0 - by * th) * H), round((fx1 + bx * tw) * W), round(fy1 * H))
    ax, ay = rf.px_per_m()
    rw, rh = round(rf.REPEAT[0] * ax), round(rf.REPEAT[1] * ay)
    mw, mh = round(bx * rw), round(by * rh)
    big = np.asarray(photo.crop(box).resize((rw + mw, rh + mh), Image.LANCZOS), dtype=np.float64)
    tile = big[mh:, :rw].copy()
    if mw:
        t = (np.arange(mw) + 0.5) / mw
        a = (t * t * (3 - 2 * t))[None, :, None]  # 0 at the left edge: there the photograph past the right edge
        tile[:, :mw] = big[mh:, rw:] * (1 - a) + tile[:, :mw] * a
    t = (np.arange(mh) + 0.5) / mh
    a = (t * t * (3 - 2 * t))[:, None, None]  # 1 at the bottom edge: there the photograph above the top edge
    tile[rh - mh:] = tile[rh - mh:] * (1 - a) + big[:mh, :rw] * a
    return tile


def _galloon(np, along, across, width):
    """Gold braid (rf.GOLD): a diagonal woven rib, darker toward its two edges. `along` and `across`
    are m along and across the band, `width` its width in m."""
    rib = 0.5 + 0.5 * np.cos((along + across) / rf.RIB * 2 * math.pi)
    edge = np.clip(np.minimum(across, width - across) / (0.15 * width), 0.0, 1.0)
    shade = (0.78 + 0.22 * rib) * (0.7 + 0.3 * edge)
    return np.array(rf.GOLD, dtype=np.float64) * shade[..., None]


def draw_renaissance():
    import numpy as np
    from PIL import Image

    src_rel, src_sha = _asset_source(rf.SOURCE)
    photo = Image.open(os.path.join(ROOT, src_rel)).convert("RGB")
    w, h = rf.SIZE
    tile = _velvet_tile(np, Image, photo)
    th, tw, _ = tile.shape
    ax, ay = rf.px_per_m()
    # x (m from the frontal's left edge) and z (m above the floor) of every pixel centre; row 0 is the top
    xs = (np.arange(w) + 0.5) / ax
    zs = rf.Z1 - (np.arange(h) + 0.5) / ay
    xx, zz = np.meshgrid(xs, zs)
    # the velvet, its repeats centred across the frontal and standing on the galloon at the bottom
    x_off = (2 * rf.HALF_W / 2 - rf.REPEAT[0] / 2) % rf.REPEAT[0]
    col = np.floor(((xx - x_off) % rf.REPEAT[0]) * ax).astype(int) % tw
    up = zz - (rf.VISIBLE[0] + rf.GALLOON) + rf.PHASE
    row = (th - 1 - np.floor((up % rf.REPEAT[1]) * ay).astype(int)) % th
    out = tile[row, col]
    z_lo, z_hi = rf.VISIBLE
    # the galloon round the field: bottom, top and the two sides
    for g, along, across in (((zz >= z_lo) & (zz < z_lo + rf.GALLOON), xx, zz - z_lo),
                             ((zz < z_hi) & (zz >= z_hi - rf.GALLOON), xx, z_hi - zz),
                             (xx < rf.GALLOON, zz, xx),
                             (xx >= 2 * rf.HALF_W - rf.GALLOON, zz, 2 * rf.HALF_W - xx)):
        g = g & (zz >= z_lo) & (zz < z_hi)
        out[g] = _galloon(np, along[g], across[g], rf.GALLOON)
    # below and above what shows (in the step and the mensa): the galloon's colour
    out[(zz < z_lo) | (zz >= z_hi)] = np.array(rf.GOLD, dtype=np.float64) * 0.8
    os.makedirs(os.path.dirname(REN_OUT), exist_ok=True)
    Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(REN_OUT, "WEBP", quality=QUALITY, method=6)
    record = {"image": rf.IMAGE, "px": list(rf.SIZE), "sha256": sha256_file(REN_OUT), "source": src_rel,
              "source_sha256": src_sha, "layout": rf.layout_hash(REN_VERSION, src_sha),
              "made_by": f"tools/murals.py draw renaissance v{REN_VERSION}: one repeat of the photograph "
                         f"(turned {rf.TURN} degrees, Lanczos, top and bottom cross-faded) laid side by side at "
                         f"{[round(v, 4) for v in rf.REPEAT]} m, drawn galloon round it, WebP quality {QUALITY}"}
    with open(REN_RECORD, "w") as fh:
        json.dump(record, fh, indent=2)
        fh.write("\n")
    return record


def verify_renaissance():
    errs = []
    if not os.path.exists(REN_OUT) or not os.path.exists(REN_RECORD):
        return [f"{rf.IMAGE} or its record is missing: run tools/murals.py draw renaissance"]
    with open(REN_RECORD) as fh:
        record = json.load(fh)
    src_rel, src_sha = _asset_source(rf.SOURCE)
    if record.get("sha256") != sha256_file(REN_OUT):
        errs.append(f"{rf.IMAGE}: the file's sha256 differs from renaissance.json")
    if sha256_file(os.path.join(ROOT, src_rel)) != src_sha:
        errs.append(f"{src_rel}: differs from the asset lock")
    if record.get("layout") != rf.layout_hash(REN_VERSION, src_sha):
        errs.append(f"{rf.IMAGE}: made with another layout, source or painter version: run tools/murals.py draw renaissance")
    return errs


def verify_byzantine():
    errs = []
    if not os.path.exists(BYZ_OUT) or not os.path.exists(BYZ_RECORD):
        return [f"{ba.IMAGE} or its record is missing: run tools/murals.py draw byzantine"]
    with open(BYZ_RECORD) as fh:
        record = json.load(fh)
    src_rel, src_sha = _byz_source()
    if record.get("sha256") != sha256_file(BYZ_OUT):
        errs.append(f"{ba.IMAGE}: the file's sha256 differs from byzantine.json")
    if sha256_file(os.path.join(ROOT, src_rel)) != src_sha:
        errs.append(f"{src_rel}: differs from the asset lock")
    if record.get("layout") != ba.layout_hash(BYZ_VERSION, src_sha):
        errs.append(f"{ba.IMAGE}: made with another layout, source or painter version: run tools/murals.py draw byzantine")
    return errs


# --- Early Christian: the nave mosaic bands and the curtains' linen ---

MEANDER_KEY = ["11111110",
               "10000010",
               "10111010",
               "10101010",
               "10100010",
               "10111110",
               "10000000",
               "11111111"]


def _interp(points, f):
    """Piecewise-linear value of [(x, y), ...] at x = f (an array), held flat beyond the ends."""
    import numpy as np
    xs, ys = zip(*points)
    return np.interp(f, xs, ys)


def _ec_band(np, Image, side, pxm, height_px):
    """One wall's band, as seen from the nave (left to right), LENGTH long and BAND_Z high, as a float
    array; and the photograph's gold (sRGB mean)."""
    edges = ecm.EDGES[side]
    src_rel, _ = _asset_source(ecm.SOURCES[side])
    with open(LOCK) as fh:
        crop = json.load(fh)["assets"][ecm.SOURCES[side]]["crop"]
    photo = np.asarray(Image.open(os.path.join(ROOT, src_rel)).convert("RGB"), dtype=np.float64)
    hd, wd, _ = photo.shape
    # the original's size: the derivative is its crop at full size (max_px is at least its width)
    w0 = wd / (crop[2] - crop[0])
    h0 = hd / (crop[3] - crop[1])
    x0, x1 = edges["x"]
    xs = np.linspace(x0, x1, 200)
    band_h = (_interp(edges["bottom"], xs) - _interp(edges["top"], xs)).mean() * h0
    ph_m = ecm.photo_height()
    pw_m = ph_m * (x1 - x0) * w0 / band_h
    total_w = int(round(ecm.LENGTH * pxm[0]))
    top_px = int(round(ecm.TOP_BORDER * pxm[1]))
    bot_px = int(round(ecm.BOTTOM_BORDER * pxm[1]))
    ph = height_px - top_px - bot_px
    pw = int(round(pw_m * pxm[0]))
    if pw > total_w:
        raise SystemExit(f"{side}: the photograph ({pw_m:.1f} m) is longer than the band")
    # the straightened photograph: each output column samples down from its top to its bottom curve
    f = x0 + (np.arange(pw) + 0.5) / pw * (x1 - x0)
    top = _interp(edges["top"], f)
    bot = _interp(edges["bottom"], f)
    g = (np.arange(ph) + 0.5) / ph
    fy = top[None, :] + g[:, None] * (bot - top)[None, :]
    sx = np.broadcast_to((f - crop[0]) * w0, fy.shape)
    sy = (fy - crop[1]) * h0
    pic = _bilinear(np, photo, sx, sy)
    # even the light along the band (the panoramas' windows and lamps light it unevenly)
    lum = pic.mean(axis=(0, 2))
    span = max(3, int(ecm.LEVEL_SPAN * pxm[0]))
    k = np.ones(span) / span
    smooth = np.convolve(np.pad(lum, span, mode="edge"), k, mode="same")[span:-span]
    pic *= ((lum.mean() / smooth) ** ecm.LEVEL)[None, :, None]
    # the gold: the inscription row's warmest middle tones (letters, haloes and the green left out)
    zone = pic[: ph // 6].reshape(-1, 3)
    l = zone.mean(axis=1)
    warm = zone[:, 0] - zone[:, 2]
    lo, hi = np.percentile(l, [40, 90])
    pick = (l >= lo) & (l <= hi) & (warm >= np.percentile(warm, 70))
    gold = zone[pick].mean(axis=0)
    # the canvas: drawn gold tesserae, the photograph at the east end, drawn borders
    rng = np.random.default_rng(ecm.SEED + (0 if side == "north" else 1))
    t = max(2, int(round(ecm.TESSERA * pxm[0])))
    tones = rng.normal(1.0, 0.08, (height_px // t + 2, total_w // t + 2))
    tones = np.where(rng.random(tones.shape) < ecm.GLINT[0], ecm.GLINT[1], tones)  # tesserae catching the light
    canvas = gold[None, None, :] * np.kron(tones, np.ones((t, t)))[:height_px, :total_w, None]
    east_right = ecm.EAST_RIGHT[side]
    c0 = total_w - pw if east_right else 0
    canvas[top_px:top_px + ph, c0:c0 + pw] = pic
    edge_col = c0 if east_right else c0 + pw - 1  # a dark line where the photograph meets the gold
    line = max(2, int(0.02 * pxm[0]))
    sl = slice(edge_col - line // 2, edge_col + line - line // 2)
    canvas[top_px:top_px + ph, sl] = np.array(ecm.MOULDING, dtype=np.float64)
    # the top border, from the top: red, white, the meander, white, red, white, blue
    rows = [(0.040, ecm.RED), (0.010, ecm.WHITE), (0.130, None), (0.010, ecm.WHITE), (0.040, ecm.RED),
            (0.010, ecm.WHITE), (0.020, ecm.BLUE)]
    y = 0
    for i, (hm, col) in enumerate(rows):
        n = int(round(hm * pxm[1])) if i < len(rows) - 1 else top_px - y
        if col is not None:
            canvas[y:y + n] = np.array(col, dtype=np.float64)
        else:
            key = np.array([[c == "1" for c in r] for r in MEANDER_KEY])
            unit = n / key.shape[0]
            yy = ((np.arange(n) + 0.5) / unit).astype(int).clip(0, key.shape[0] - 1)
            xx = ((np.arange(total_w) + 0.5) / unit).astype(int) % key.shape[1]
            m = key[yy[:, None], xx[None, :]]
            canvas[y:y + n] = np.where(m[..., None], np.array(ecm.MEANDER, dtype=np.float64),
                                       np.array(ecm.MEANDER_GROUND, dtype=np.float64))
        y += n
    # the bottom moulding: dark, with two lighter lines
    b0 = height_px - bot_px
    canvas[b0:] = np.array(ecm.MOULDING, dtype=np.float64)
    for frac in (0.25, 0.7):
        r = b0 + int(frac * bot_px)
        canvas[r:r + max(1, bot_px // 10)] = np.array(ecm.MOULDING, dtype=np.float64) * 1.6
    return canvas, gold, pw_m


def draw_early_christian():
    import numpy as np
    from PIL import Image

    pxm = ecm.px_per_m()
    content = ecm.CELL - 2 * ecm.GUTTER
    height_px = content
    atlas = np.zeros((ecm.SIZE[1], ecm.SIZE[0], 3))
    info = {}
    for side in ("north", "south"):
        canvas, gold, pw_m = _ec_band(np, Image, side, pxm, height_px)
        total_w = canvas.shape[1]
        if total_w != ecm.TILES * content:
            raise SystemExit(f"band is {total_w} px, not {ecm.TILES} x {content}")
        padded = np.pad(canvas, ((ecm.GUTTER, ecm.GUTTER), (ecm.GUTTER, ecm.GUTTER), (0, 0)), mode="edge")
        for k in range(ecm.TILES):
            c, r = ecm.cell(side, k)
            atlas[r * ecm.CELL:(r + 1) * ecm.CELL, c * ecm.CELL:(c + 1) * ecm.CELL] = \
                padded[:, k * content:k * content + ecm.CELL]
        info[side] = {"photo_m": round(pw_m, 2), "gold": [round(float(v), 1) for v in gold]}
    os.makedirs(os.path.dirname(EC_OUT), exist_ok=True)
    Image.fromarray(np.clip(atlas + 0.5, 0, 255).astype(np.uint8)).save(EC_OUT, "WEBP", quality=QUALITY, method=6)
    shas = {side: _asset_source(n)[1] for side, n in sorted(ecm.SOURCES.items())}
    record = {"image": ecm.IMAGE, "px": list(ecm.SIZE), "sha256": sha256_file(EC_OUT),
              "sources": {side: _asset_source(n)[0] for side, n in sorted(ecm.SOURCES.items())},
              "source_sha256": shas, "layout": ecm.layout_hash(EC_VERSION, shas), "bands": info,
              "made_by": f"tools/murals.py draw early_christian v{EC_VERSION}: each panorama's band straightened "
                         f"between measured edges (bilinear), its light evened over {ecm.LEVEL_SPAN} m "
                         f"(strength {ecm.LEVEL}), laid from the east end on drawn gold tesserae with drawn "
                         f"borders, cut into {ecm.TILES} cells a wall with {ecm.GUTTER} px gutters, WebP quality {QUALITY}"}
    with open(EC_RECORD, "w") as fh:
        json.dump(record, fh, indent=2)
        fh.write("\n")
    vela = draw_vela()
    return {"mosaic": record, "vela": vela}


def draw_vela():
    import numpy as np
    from PIL import Image

    w, h = ecv.SIZE
    mx, my = ecv.U_M / w, ecv.V_M / h  # m per pixel across and up
    rng = np.random.default_rng(ecv.SEED)
    out = np.zeros((h, w, 3))
    xs = (np.arange(w * SS) + 0.5) / SS * mx
    for j0 in range(0, h, 128):
        zs = ecv.V_M - (j0 + (np.arange(128 * SS) + 0.5) / SS) * my  # m above the hem
        xx, zz = np.meshgrid(xs, zs)
        # linen: a faint weave and slubs
        weave = 0.03 * np.cos(xx / 0.0012 * math.pi) * np.cos(zz / 0.0012 * math.pi)
        col = np.ones(xx.shape + (3,)) * np.array(ecv.LINEN, dtype=np.float64)
        col *= (1.0 + weave)[..., None]
        # rosettes on a half-drop grid (the grid repeats across the image's width)
        px, pz = ecv.ROSETTE_PITCH
        row = np.floor(zz / pz)
        cx = (np.floor(xx / px - 0.5 * (row % 2)) + 0.5 + 0.5 * (row % 2)) * px
        cz = (row + 0.5) * pz
        dx, dz = xx - cx, zz - cz
        rr = np.hypot(dx, dz)
        ang = np.arctan2(dz, dx)
        petal = ecv.ROSETTE_R * (0.55 + 0.45 * np.abs(np.cos(2 * ang)))
        field = zz > ecv.HEM_BAND[1] + 0.12
        col[(rr < petal) & field] = ecv.ROSETTE
        col[(rr < 0.28 * ecv.ROSETTE_R) & field] = ecv.ROSETTE_EYE
        # the purple band over the hem, gold lines at its edges
        b0, b1 = ecv.HEM_BAND
        band = (zz >= b0) & (zz < b1)
        col[band] = ecv.BAND
        for e in (b0, b1 - ecv.GOLD_LINE):
            col[(zz >= e) & (zz < e + ecv.GOLD_LINE)] = ecv.ROSETTE_EYE
        # the fringe: threads hanging from a knotted row
        fr = zz < ecv.FRINGE
        thread = (np.abs(((xx / 0.014) % 1.0) - 0.5) < 0.28)
        col[fr & ~thread] = np.array(ecv.LINEN, dtype=np.float64) * 0.55
        col[fr & thread] = np.array(ecv.LINEN, dtype=np.float64) * 0.97
        knots = (zz >= ecv.FRINGE - 0.012) & (zz < ecv.FRINGE)
        col[knots] = np.array(ecv.LINEN, dtype=np.float64) * 0.85
        col = col.reshape(128, SS, w, SS, 3).mean(axis=(1, 3))
        out[j0:j0 + 128] = col
    out *= (1.0 + 0.025 * rng.standard_normal((h, w)))[..., None]
    os.makedirs(os.path.dirname(VELA_OUT), exist_ok=True)
    Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(VELA_OUT, "WEBP", quality=QUALITY, method=6)
    record = {"image": ecv.IMAGE, "px": list(ecv.SIZE), "sha256": sha256_file(VELA_OUT),
              "layout": ecv.layout_hash(VELA_VERSION),
              "made_by": f"tools/murals.py draw early_christian v{VELA_VERSION}: drawn linen, rosettes, band and "
                         f"fringe ({SS}x supersampled), WebP quality {QUALITY}"}
    with open(VELA_RECORD, "w") as fh:
        json.dump(record, fh, indent=2)
        fh.write("\n")
    return record


def verify_early_christian():
    errs = []
    for out, rec in ((EC_OUT, EC_RECORD), (VELA_OUT, VELA_RECORD)):
        if not os.path.exists(out) or not os.path.exists(rec):
            return [f"{os.path.relpath(out, ROOT)} or its record is missing: run tools/murals.py draw early_christian"]
    with open(EC_RECORD) as fh:
        record = json.load(fh)
    if record.get("sha256") != sha256_file(EC_OUT):
        errs.append(f"{ecm.IMAGE}: the file's sha256 differs from its record")
    shas = {}
    for side, n in sorted(ecm.SOURCES.items()):
        src_rel, src_sha = _asset_source(n)
        shas[side] = src_sha
        if sha256_file(os.path.join(ROOT, src_rel)) != src_sha:
            errs.append(f"{src_rel}: differs from the asset lock")
    if record.get("layout") != ecm.layout_hash(EC_VERSION, shas):
        errs.append(f"{ecm.IMAGE}: made with another layout, source or painter version: run tools/murals.py draw early_christian")
    with open(VELA_RECORD) as fh:
        record = json.load(fh)
    if record.get("sha256") != sha256_file(VELA_OUT):
        errs.append(f"{ecv.IMAGE}: the file's sha256 differs from its record")
    if record.get("layout") != ecv.layout_hash(VELA_VERSION):
        errs.append(f"{ecv.IMAGE}: drawn with another layout or painter version: run tools/murals.py draw early_christian")
    return errs


# --- Rus' and Muscovy: the fresco atlas (tools/blender/rus_frescoes.py) ---

RUS = {"blue": (134, 158, 178), "green": (128, 143, 108), "ochre": (200, 166, 104), "pink": (207, 160, 143),
       "lilac": (160, 143, 165), "white": (226, 219, 204), "red": (170, 106, 92), "brown": (122, 82, 66), "grey": (150, 146, 142)}


def _smooth_noise(np, rng, h, w, cell):
    """Noise in -1..1 with features of about `cell` px that repeats across the width and height."""
    from PIL import Image
    gh, gw = max(2, h // cell), max(2, w // cell)
    g = rng.uniform(-1, 1, (gh, gw))
    g = np.pad(g, 2, mode="wrap")
    big = Image.fromarray(g.astype(np.float32)).resize((round(w * (gw + 4) / gw), round(h * (gh + 4) / gh)), Image.BICUBIC)
    a = np.asarray(big)
    oy, ox = round(2 * h / gh), round(2 * w / gw)
    return a[oy:oy + h, ox:ox + w]


def _rus_worn(np, img, rng):
    """Uneven old lime paint: soft clouds and a fine grain, no loss of drawing."""
    h, w, _ = img.shape
    n = 0.05 * _smooth_noise(np, rng, h, w, 90) + 0.055 * _smooth_noise(np, rng, h, w, 14) + 0.02 * rng.standard_normal((h, w))
    pale = np.clip(_smooth_noise(np, rng, h, w, 9) * 1.6 - 0.75, 0, 1) * 0.30  # small rubbed spots
    img = img * (1.0 + n)[..., None]
    return img + (np.array((214, 208, 196), dtype=np.float64) - img) * pale[..., None]


def _rus_grid(np, name, w, h):
    """x (m from the left) and y (m from the bottom) of a drawn strip's or tile's pixels, supersampled."""
    um, vm = ru.TILES[name]
    x = (np.arange(w * SS) + 0.5) / (w * SS) * um
    y = vm - (np.arange(h * SS) + 0.5) / (h * SS) * vm
    return np.meshgrid(x, y)


def _rus_cloth(np, x, y):
    """The painted cloths of the lowest register (F15): white hangings in shallow swags with grey folds,
    a double line and roundels, hung from a red rail."""
    h = ru.TILES["cloth"][1]
    img = _canvas(np, x, RUS["ochre"])
    swag = 1.2
    t = (x / swag) % 1.0
    bow = 4.0 * t * (1.0 - t)
    rail = h - 0.10
    top = rail - 0.02 - 0.07 * bow
    hem = 0.13 + 0.025 * np.cos(2 * math.pi * t * 4)
    cloth = (y < top) & (y > hem)
    _put(img, cloth, RUS["white"])
    d = np.minimum(t, 1.0 - t) * swag  # from the nearest hanging point
    down = np.clip((rail - y) / rail, 0, 1)
    # long folds falling from the points, spreading downwards
    for k in range(1, 7):
        c = 0.018 * k + down * 0.075 * k
        wd = 0.004 + 0.012 * down
        _put(img, cloth & (np.abs(d - c) < wd) & (y < rail - 0.05), (205, 203, 200) if k % 2 else (221, 217, 209))
        _put(img, cloth & (np.abs(d - c - wd) < 0.0035), RUS["grey"])
    # shallow bowed folds between them
    for k in range(3):
        curve = rail - 0.17 - 0.13 * k - (0.10 + 0.05 * k) * bow
        _put(img, cloth & (np.abs(y - curve) < 0.004) & (d > 0.16), RUS["grey"])
    # roundels with a cross-shaped leaf, and the bands near the hem
    cx = (np.floor(x / swag) + 0.5) * swag
    rr = np.hypot(x - cx, y - 0.80)
    ang = np.arctan2(y - 0.80, x - cx)
    _put(img, rr < 0.205, RUS["white"])
    _put(img, (rr < 0.20) & (rr > 0.182), RUS["red"])
    _put(img, (rr < 0.168) & (rr > 0.160), RUS["brown"])
    _put(img, rr < 0.135 * np.abs(np.cos(2 * ang)) ** 0.7, RUS["ochre"])
    _put(img, rr < 0.03, RUS["red"])
    for y0, lw, col in ((0.30, 0.011, "red"), (0.265, 0.005, "brown"), (0.44, 0.011, "red"), (0.475, 0.005, "brown")):
        _put(img, cloth & (np.abs(y - y0) < lw), RUS[col])
    p = ((x / 0.15) % 1.0 - 0.5) * 0.15
    _put(img, (np.abs(p) + np.abs(y - 0.37) < 0.042) & (np.abs(p) + np.abs(y - 0.37) > 0.028), RUS["grey"])
    _put(img, np.abs(p) + np.abs(y - 0.37) < 0.013, RUS["red"])
    _put(img, (np.abs(y - top) < 0.008) | (np.abs(y - hem) < 0.007), RUS["brown"])
    _put(img, y > rail, RUS["red"])
    _put(img, np.abs(y - rail) < 0.006, RUS["white"])
    _put(img, np.hypot(d, y - rail + 0.01) < 0.024, RUS["brown"])
    return img


def _rus_ornament(np, x, y):
    """Running scroll of leaves on ochre between white lines (the ornament bands under the vaults)."""
    h = ru.TILES["ornament"][1]
    img = _canvas(np, x, RUS["ochre"])
    p = 0.8
    yy = y - h / 2
    wave = 0.095 * np.sin(2 * math.pi * x / p)
    _put(img, np.abs(yy - wave) < 0.014, RUS["green"])
    k = np.floor(x / (p / 2))
    cx, side = (k + 0.5) * p / 2, 1 - 2 * (k % 2)
    dx, dy = x - cx, (yy + 0.045 * side)
    r, a = np.hypot(dx, dy), np.arctan2(dy * side, dx)
    leaf = 0.105 * (0.45 + 0.55 * np.abs(np.cos(2.5 * (a + math.pi / 2))))
    _put(img, r < leaf + 0.007, RUS["white"])
    _put(img, r < leaf, RUS["lilac"])
    _put(img, r < 0.55 * leaf, RUS["pink"])
    _put(img, r < 0.02, RUS["brown"])
    edge = h / 2 - np.abs(yy)
    _put(img, edge < 0.055, RUS["red"])
    _put(img, (edge < 0.066) & (edge > 0.054), RUS["white"])
    return img


def _rus_band(np, x, y):
    h = ru.TILES["band"][1]
    img = _canvas(np, x, RUS["red"])
    edge = np.minimum(y, h - y)
    _put(img, (edge < 0.034) & (edge > 0.018), RUS["white"])
    return img


def _rus_grass(np, x, y):
    """The green ground the figures stand on, its upper edge gently waved into the blue."""
    img = _canvas(np, x, RUS["blue"])
    _put(img, y < 0.175 + 0.018 * np.sin(2 * math.pi * x / 1.6) + 0.007 * np.sin(2 * math.pi * x / 0.48), RUS["green"])
    return img


def _rus_beam(np, w, h):
    """The icon screen's beams (tyabla): painted flowers on red (F38; colours ours)."""
    y, x = np.mgrid[0:h * SS, 0:w * SS]
    x, y = (x + 0.5) / (w * SS) * ru.BEAM_REPEAT, (0.5 - (y + 0.5) / (h * SS)) * 0.15
    p = ru.BEAM_REPEAT / 6
    img = _canvas(np, x, (128, 54, 44))
    _put(img, np.abs(y - 0.022 * np.sin(2 * math.pi * x / p)) < 0.0045, (120, 142, 96))
    k = np.floor(x / (p / 2))
    dx, dy = x - (k + 0.5) * p / 2, y + 0.006 * (1 - 2 * (k % 2))
    r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
    leaf = 0.046 * (0.6 + 0.4 * np.cos(6 * a))
    _put(img, r < leaf, (226, 208, 170))
    _put(img, r < 0.6 * leaf, (196, 150, 76))
    _put(img, r < 0.009, (128, 54, 44))
    _put(img, 0.075 - np.abs(y) < 0.012, (196, 150, 76))
    return img.reshape(h, SS, w, SS, 3).mean(axis=(1, 3))


def _rus_velvet(np, w, h):
    """A dark green velvet cloth under an icon, with a white Golgotha cross and a gold edge (F46, F47, F59)."""
    y, x = np.mgrid[0:h * SS, 0:w * SS]
    x, y = ((x + 0.5) / (w * SS) - 0.5) * 1.4, (1 - (y + 0.5) / (h * SS)) * 0.42
    img = _canvas(np, x, (52, 78, 58)) * (1 + 0.10 * np.cos(2 * math.pi * x / 0.117) + 0.05 * np.cos(2 * math.pi * x / 0.047))[..., None]
    gold, white = (188, 150, 78), (222, 216, 200)
    edge = np.minimum(np.minimum(0.7 - np.abs(x), y), 0.42 - y)
    _put(img, (edge < 0.03) & (edge > 0.012), gold)
    _put(img, (np.abs(x) < 0.009) & (y > 0.09) & (y < 0.36), white)
    _put(img, (np.abs(x) < 0.075) & (np.abs(y - 0.285) < 0.009), white)
    _put(img, (np.abs(x) < 0.036) & (np.abs(y - 0.325) < 0.008), white)
    _put(img, (np.abs(x) < 0.045) & (np.abs(y - 0.17 + 0.4 * x) < 0.009), white)
    for k in range(3):
        _put(img, (np.abs(x) < 0.10 - 0.028 * k) & (np.abs(y - 0.062 - 0.016 * k) < 0.0055), white)
    return img.reshape(h, SS, w, SS, 3).mean(axis=(1, 3))


def _rus_ground(np, x, y):
    return _canvas(np, x, RUS["blue"])


def _rus_photo(np, name, w, h):
    from PIL import Image
    asset, (x0, y0, x1, y1), sat, con = ru.PHOTOS[name]
    im = Image.open(os.path.join(ROOT, _asset_source(asset)[0])).convert("RGB")
    iw, ih = im.size
    box = [x0 * iw, y0 * ih, x1 * iw, y1 * ih]
    # keep the picture's proportions: trim the longer side about its middle
    want = w / h
    bw, bh = box[2] - box[0], box[3] - box[1]
    if bw / bh > want:
        d = (bw - bh * want) / 2
        box[0], box[2] = box[0] + d, box[2] - d
    else:
        d = (bh - bw / want) / 2
        box[1], box[3] = box[1] + d, box[3] - d
    a = np.asarray(im.resize((w, h), Image.LANCZOS, box=box), dtype=np.float64)
    grey = (a * (0.2126, 0.7152, 0.0722)).sum(-1, keepdims=True)
    a = grey + (a - grey) * sat
    m = a.mean((0, 1))
    a = m + (a - m) * con
    # one wall, one light: bring each photograph's mean brightness to the drawn ground's neighbourhood
    lum = float((m * (0.2126, 0.7152, 0.0722)).sum())
    return np.clip(a * (ru.PHOTO_LUM / lum) ** 0.75, 0, 255)


def _rus_medallion(np, name, w, h):
    """A roundel on the blue ground: a photograph (or a drawn cross) inside a red and white ring."""
    y, x = np.mgrid[0:h, 0:w]
    r = np.hypot((x + 0.5) / w - 0.5, (y + 0.5) / h - 0.5) * 2
    ang = np.arctan2(0.5 - (y + 0.5) / h, (x + 0.5) / w - 0.5)
    if name in ru.PHOTOS:
        inner = _rus_photo(np, name, w, h)
    else:
        inner = _canvas(np, r, RUS["lilac"])
        dx, dy = np.abs((x + 0.5) / w - 0.5) * 2, np.abs((y + 0.5) / h - 0.5) * 2
        arm = lambda a, b: (a < 0.09 + 0.10 * b) & (b < 0.62)
        _put(inner, arm(dx, dy) | arm(dy, dx), RUS["white"])
        _put(inner, r < 0.16, RUS["ochre"])
        _put(inner, (r < 0.76) & (r > 0.70) & (np.cos(16 * ang) > 0), RUS["ochre"])
    soft = lambda edge: np.clip((edge - r) * w / 2 + 0.5, 0, 1)[..., None]
    out = _canvas(np, r, RUS["blue"])
    for edge, col in ((0.99, RUS["red"]), (0.93, RUS["white"]), (0.89, RUS["brown"])):
        out = out + (np.array(col, dtype=np.float64) - out) * soft(edge)
    return out + (inner - out) * soft(0.875)


def draw_russian_orthodox():
    import numpy as np
    from PIL import Image

    w, h = ru.SIZE
    out = np.ones((h, w, 3)) * np.array(RUS["blue"], dtype=np.float64)
    drawn = {"cloth": _rus_cloth, "ornament": _rus_ornament, "band": _rus_band, "grass": _rus_grass, "ground": _rus_ground}
    for i, (name, (x, y, rw, rh)) in enumerate(sorted(ru.REGIONS.items())):
        iw, ih = rw - 2 * ru.PAD, rh - 2 * ru.PAD
        rng = np.random.default_rng(1502 + i)
        if name in drawn:
            xx, yy = _rus_grid(np, name, iw, ih)
            img = _rus_worn(np, drawn[name](np, xx, yy).reshape(ih, SS, iw, SS, 3).mean(axis=(1, 3)), rng)
        elif name in ("beam", "velvet"):
            img = {"beam": _rus_beam, "velvet": _rus_velvet}[name](np, iw, ih)
        elif name.startswith("m_"):
            img = _rus_medallion(np, name, iw, ih)
        else:
            img = _rus_photo(np, name, iw, ih)
            if name == "christ":  # a round glory: the wall round it becomes the drawn blue ground
                yy, xx = np.mgrid[0:ih, 0:iw]
                r = np.hypot((xx + 0.5) / iw - 0.5, (yy + 0.5) / ih - 0.5) * 2
                img = img + (np.array(RUS["blue"], dtype=np.float64) - img) * np.clip((r - 0.985) * iw / 2 + 0.5, 0, 1)[..., None]
            e = max(3, round(0.008 * iw))  # a red line frames each picture
            for sl in (np.s_[:e], np.s_[-e:], np.s_[:, :e], np.s_[:, -e:]):
                if name not in ("christ", "nicholas"):
                    img[sl] = RUS["red"]
        out[y:y + rh, x:x + rw] = np.pad(img, ((ru.PAD, ru.PAD), (ru.PAD, ru.PAD), (0, 0)), mode="edge")
    os.makedirs(os.path.dirname(RUS_OUT), exist_ok=True)
    Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(RUS_OUT, "WEBP", quality=QUALITY, method=4)
    sources = _rus_sources()
    record = {"image": ru.IMAGE, "px": list(ru.SIZE), "sha256": sha256_file(RUS_OUT), "sources": sources,
              "layout": ru.layout_hash(RUS_VERSION, sources),
              "made_by": f"tools/murals.py draw russian_orthodox v{RUS_VERSION}: photographs of the frescoes cropped, resized "
                         f"(Lanczos) and evened in brightness; cloths, bands, grounds and roundels drawn; WebP quality {QUALITY}"}
    with open(RUS_RECORD, "w") as fh:
        json.dump(record, fh, indent=2)
        fh.write("\n")
    return record


def _rus_sources():
    return {a: _asset_source(a)[1] for a in sorted({p[0] for p in ru.PHOTOS.values()})}


def verify_russian_orthodox():
    if not os.path.exists(RUS_OUT) or not os.path.exists(RUS_RECORD):
        return [f"{ru.IMAGE} or its record is missing: run tools/murals.py draw russian_orthodox"]
    errs = []
    with open(RUS_RECORD) as fh:
        record = json.load(fh)
    sources = _rus_sources()
    if record.get("sha256") != sha256_file(RUS_OUT):
        errs.append(f"{ru.IMAGE}: the file's sha256 differs from russian_orthodox.json")
    for a, sha in sources.items():
        rel = _asset_source(a)[0]
        if sha256_file(os.path.join(ROOT, rel)) != sha:
            errs.append(f"{rel}: differs from the asset lock")
    if record.get("layout") != ru.layout_hash(RUS_VERSION, sources):
        errs.append(f"{ru.IMAGE}: made with another layout, source or painter version: run tools/murals.py draw russian_orthodox")
    return errs


def _load_asset(name):
    from PIL import Image
    return Image.open(os.path.join(ROOT, _asset_source(name)[0])).convert("RGB")


# --- wall atlases (wallpaint.Atlas) whose painters live in their own modules ---

def _atlases():
    """name -> (atlas, assets it uses, painter version, what the layout hash covers besides the atlas, painter)"""
    import murals_byzantine as mb
    import murals_carolingian as mc
    import murals_early_christian as me
    import murals_photos as mp
    import murals_protestant as mt
    return {
        "byzantine_marble": (bm.MARBLE, (), mb.VERSION, {}, lambda np: mb.marble_atlas(np)),
        "byzantine_mosaics": (bm.MOSAIC, sorted({p[0] for p in bm.PHOTOS.values()}), mb.VERSION, {"photos": bm.PHOTOS},
                              lambda np: mb.mosaic_atlas(np, _load_asset, _outline_distance)),
        "carolingian_dome": (cp.DOME, sorted({p[0] for p in cp.PHOTOS.values()}), mc.VERSION, {"photos": cp.PHOTOS},
                             lambda np: mc.dome_atlas(np, _load_asset, _outline_distance)),
        "carolingian_walls": (cp.WALL, (), mc.VERSION, {"verses": cp.VERSES}, lambda np: mc.wall_atlas(np)),
        "early_christian_upper": (ecu.UPPER, sorted({p[0] for p in ecu.PHOTOS.values()}), me.VERSION, {"photos": ecu.PHOTOS},
                                  lambda np: me.upper_atlas(np, _load_asset, _outline_distance)),
        "baroque_vault": (bv.VAULT, sorted({p[0] for p in bv.PHOTOS.values()} | {bv.DOME_PHOTO[0], bv.PEND_PHOTO[0]}), mp.VERSION,
                          {"photos": bv.PHOTOS, "fill": bv.FILL, "crossing": [mp.CROSSING_VERSION, bv.DOME_PHOTO, bv.DOME_EYE,
                           bv.DOME_FILL, bv.PEND_PHOTO, bv.PEND_EDGES, bv.PEND_FOOT, bv.PEND_EYE]},
                          lambda np: mp.baroque_vault(np, bv, _load_asset)),
        "protestant_board": (pb.ATLAS, (), mt.VERSION, {"text": [pb.HEADING, pb.TABLETS]}, lambda np: mt.board(np)),
    }


ATLAS_GROUPS = {"byzantine_walls": ("byzantine_marble", "byzantine_mosaics"),
                "pre_romanesque": ("carolingian_dome", "carolingian_walls"),
                "early_christian_upper": ("early_christian_upper",), "baroque": ("baroque_vault",),
                "protestant": ("protestant_board",)}


def draw_atlases(names):
    import numpy as np
    from PIL import Image
    record = None
    for name in names:
        atlas, assets, version, more, painter = _atlases()[name]
        out = os.path.join(ROOT, atlas.image)
        img = np.clip(painter(np) + 0.5, 0, 255).astype(np.uint8)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        Image.fromarray(img).save(out, "WEBP", quality=QUALITY, method=4)
        sources = {a: _asset_source(a)[1] for a in assets}
        record = {"image": atlas.image, "px": list(atlas.size), "sha256": sha256_file(out), "sources": sources,
                  "layout": atlas.layout_hash(version, sources, **more),
                  "made_by": f"tools/murals.py draw, {name} v{version}, WebP quality {QUALITY}"}
        with open(os.path.splitext(out)[0] + ".json", "w") as fh:
            json.dump(record, fh, indent=2)
            fh.write("\n")
    return record


def verify_atlases():
    errs = []
    for name, (atlas, assets, version, more, _) in _atlases().items():
        out = os.path.join(ROOT, atlas.image)
        rec = os.path.splitext(out)[0] + ".json"
        if not os.path.exists(out) or not os.path.exists(rec):
            errs.append(f"{atlas.image} or its record is missing: run tools/murals.py draw")
            continue
        with open(rec) as fh:
            record = json.load(fh)
        sources = {a: _asset_source(a)[1] for a in assets}
        for a, sha in sources.items():
            if sha256_file(os.path.join(ROOT, _asset_source(a)[0])) != sha:
                errs.append(f"{a}: differs from the asset lock")
        if record.get("sha256") != sha256_file(out):
            errs.append(f"{atlas.image}: the file's sha256 differs from its record")
        if record.get("layout") != atlas.layout_hash(version, sources, **more):
            errs.append(f"{atlas.image}: made with another layout, source or painter version: run tools/murals.py draw")
    return errs


def main(argv):
    painters = {"romanesque": draw_romanesque, "romanesque_apse": draw_romanesque_apse, "byzantine": draw_byzantine,
                "renaissance": draw_renaissance, "early_christian": draw_early_christian, "russian_orthodox": draw_russian_orthodox}
    painters.update({g: (lambda ns=ns: draw_atlases(ns)) for g, ns in ATLAS_GROUPS.items()})
    if not argv or argv[0] not in ("draw", "verify") or (argv[0] == "verify" and len(argv) > 1) \
            or any(a not in painters for a in argv[1:]):
        print(__doc__)
        return 2
    if argv[0] == "draw":
        for name in argv[1:] or sorted(painters):
            print(json.dumps(painters[name](), indent=2))
        return 0
    errs = verify()
    for e in errs:
        print(e)
    print("OK" if not errs else f"{len(errs)} error(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
