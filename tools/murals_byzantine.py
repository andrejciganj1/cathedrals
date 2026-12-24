"""Painters of the Byzantine church's two wall atlases (tools/blender/byzantine_mosaics.py): the drawn marble
facing and floor pieces, and the mosaics (photographs on a drawn gold ground). Called by tools/murals.py;
needs numpy and Pillow."""
from __future__ import annotations

import math
import os

import byzantine_mosaics as bm

VERSION = 1
SS = 2


def _tile(np, seed, w, h, tone, vein, bands=4, wander=1.3, width=0.1):
    """w x h px of textures.py's marble (a repeating 1024 px tile), 0 to 255."""
    import textures
    a = np.asarray(textures.marble(seed, 1024, tone=tone, vein=vein, bands=bands, wander=wander, width=width))[..., :3].astype(np.float64)
    a = a * (255.0 if a.max() <= 1.5 else 1.0)
    a = np.tile(a, (h // 1024 + 1, w // 1024 + 1, 1))[:h, :w]
    return a * (1.0 + _clouds(np, seed, w, h))[..., None]


def _clouds(np, seed, w, h):
    """Broad and middling light and dark patches (about -0.12 to 0.12) that repeat across the width."""
    from PIL import Image
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w))
    for cell, k in ((420, 0.055), (130, 0.045), (34, 0.03)):
        gw, gh = max(3, w // cell), max(3, h // cell)
        g = np.pad(rng.uniform(-1, 1, (gh, gw)), ((2, 2), (2, 2)), mode="wrap").astype(np.float32)
        cw, ch = w / gw, h / gh
        big = np.asarray(Image.fromarray(g).resize((round(w + 4 * cw), round(h + 4 * ch)), Image.BICUBIC))
        out += k * big[round(2 * ch):round(2 * ch) + h, round(2 * cw):round(2 * cw) + w]
    return out


GREY = ((186, 190, 192), (120, 128, 134))
PALE_RED = ((202, 164, 150), (150, 92, 84))
WHITE = ((224, 220, 210), (168, 168, 166))
DARK_GREEN = ((84, 102, 92), (150, 166, 152))
RED = ((126, 66, 60), (190, 156, 144))
YELLOW = ((196, 176, 138), (150, 122, 86))
WARM = ((208, 200, 186), (132, 124, 118))


def marble_atlas(np):
    w, h = bm.M_SIZE
    out = np.ones((h, w, 3)) * np.array(WHITE[0], dtype=np.float64)
    white = _tile(np, 101, 4096, 1100, *WHITE, bands=2, wander=2.0, width=0.06)
    grey = _tile(np, 102, 4096, 1100, *GREY, bands=5, wander=1.0, width=0.14)
    pale = _tile(np, 103, 4096, 1100, *PALE_RED, bands=5, wander=1.0, width=0.14)
    green = _tile(np, 104, 4096, 1100, *DARK_GREEN, bands=6, wander=1.6, width=0.1)
    red = _tile(np, 105, 4096, 1100, *RED, bands=6, wander=1.8, width=0.08)
    warm = _tile(np, 107, 4096, 1100, *WARM, bands=5, wander=1.0, width=0.14)
    yellow = _tile(np, 106, 4096, 1100, *YELLOW, bands=5, wander=1.0, width=0.12)

    def put(name, img):
        x, y, rw, rh = bm.M_REGIONS[name]
        p = bm.PAD
        out[y:y + rh, x:x + rw] = np.pad(img, ((p, p), (p, p), (0, 0)), mode="edge")

    def grid(name, um, vm):
        _, _, rw, rh = bm.M_REGIONS[name]
        rw, rh = rw - 2 * bm.PAD, rh - 2 * bm.PAD
        return rw, rh, *np.meshgrid((np.arange(rw) + 0.5) / rw * um, vm - (np.arange(rh) + 0.5) / rh * vm)

    def mix(img, mask, other):
        img[mask] = other[:img.shape[0], :img.shape[1]][mask]

    def mirrored(src, rw, rh, x, n, turn=0):
        """src sampled so that each panel's right half mirrors its left (slabs sawn from one block)."""
        pw = rw // n
        k = np.arange(rw) // pw
        s = np.arange(rw) % pw
        s = np.where(s < pw / 2, s, pw - 1 - s)
        col = (s + (k * 211) % 700) % src.shape[1]
        rows = np.arange(rh)
        return src[rows[:, None], col[None, :]]
    n = 8
    # base and slabs
    rw, rh, x, y = grid("dado", 9.6, 1.3)
    img = mirrored(grey, rw, rh, x, n) * 0.96
    mix(img, y < 0.2, white)
    e = np.abs((x + 0.6) % 1.2 - 0.6)
    img[(e < 0.004) & (y > 0.2)] *= 0.72
    img[np.abs(y - 0.2) < 0.005] *= 0.7
    put("dado", img)
    # red band between white fillets
    rw, rh, x, y = grid("redband", 9.6, 0.42)
    img = red[:rh, :rw].copy()
    edge = np.minimum(y, 0.42 - y)
    mix(img, edge < 0.05, white)
    img[np.abs(edge - 0.05) < 0.004] *= 0.65
    img[edge < 0.004] *= 0.7
    put("redband", img)
    # tall framed panels: grey, pale red, warm white, pale red ...; a white frame, a thin dark green one inside
    rw, rh, x, y = grid("panels", 9.6, 2.5)
    fields = [mirrored(s, rw, rh, x, n) for s in (grey, pale, warm, pale)]
    k = (x // 1.2).astype(int) % 4
    img = np.choose(k[..., None], fields)
    ex = np.minimum(x % 1.2, 1.2 - x % 1.2)
    edge = np.minimum(ex, np.minimum(y, 2.5 - y))
    mix(img, edge < 0.12, green)
    mix(img, edge < 0.075, white)
    for d in (0.12, 0.075, 0.0):
        img[np.abs(edge - d) < 0.004] *= 0.62
    put("panels", img)
    # carved cornice, painted light and shade of its mouldings and a row of small leaves
    rw, rh, x, y = grid("cornice", 9.6, 0.2)
    img = white[:rh, :rw].copy()
    shade = 1.0 - 0.10 * (y < 0.05) + 0.05 * (y > 0.16) - 0.16 * np.exp(-((y - 0.055) / 0.006) ** 2) - 0.12 * np.exp(-((y - 0.155) / 0.006) ** 2)
    px = (x % 0.12) - 0.06
    leaf = (np.abs(px) < 0.045 * np.sqrt(np.clip(1 - ((y - 0.075) / 0.07) ** 2, 0, 1))) & (y > 0.065) & (y < 0.145)
    shade = shade - 0.13 * (~leaf & (y > 0.065) & (y < 0.145)) - 0.08 * (leaf & (np.abs(px) < 0.005))
    put("cornice", img * shade[..., None])
    rw, rh, x, y = grid("white", 2.4, 1.2)
    put("white", white[:rh, :rw])
    rw, rh, x, y = grid("greenband", 7.2, 0.3)
    put("greenband", green[:rh, :rw] * 1.08)
    # --- floor pieces ---
    # the slab under the dome: white, book-matched along its middle, a green border 0.3 m wide between fillets (F15)
    rw, rh, x, y = grid("omphalion", *bm.OMPHALION)
    um, vm = bm.OMPHALION
    img = white[np.minimum(np.arange(rh), rh - 1 - np.arange(rh))[:, None], np.arange(rw)[None, :]].copy() * 1.03
    edge = np.minimum(np.minimum(x, um - x), np.minimum(y, vm - y))
    mix(img, edge < 0.30, green)
    mix(img, (edge < 0.035) | (np.abs(edge - 0.30) < 0.018), red)
    put("omphalion", img)
    # a round slab with four inlaid loops round it (F16)
    rw, rh, x, y = grid("roundel", 3.0, 3.0)
    img = white[:rh, :rw].copy()
    X, Y = x - 1.5, y - 1.5
    edge = np.minimum(1.5 - np.abs(X), 1.5 - np.abs(Y))
    band = lambda d, r: np.abs(d - r) < 0.055  # noqa: E731
    r = np.hypot(X, Y)
    for sx in (-1, 1):
        for sy in (-1, 1):
            q = np.hypot(X - sx * 1.0, Y - sy * 1.0)
            mix(img, q < 0.30, green if sx == sy else red)
            mix(img, band(q, 0.36), yellow)
            img[np.abs(np.abs(q - 0.36) - 0.055) < 0.006] *= 0.6
    mix(img, r < 0.78, white)
    mix(img, r < 0.70, red)
    mix(img, band(r, 0.84), yellow)
    img[np.abs(np.abs(r - 0.84) - 0.055) < 0.006] *= 0.6
    mix(img, edge < 0.09, green)
    put("roundel", img)
    # discs in a border of lozenges (F18)
    rw, rh, x, y = grid("discs", 3.0, 3.0)
    img = white[:rh, :rw].copy()
    X, Y = x - 1.5, y - 1.5
    edge = np.minimum(1.5 - np.abs(X), 1.5 - np.abs(Y))
    along = np.where(np.abs(X) > np.abs(Y), Y, X)
    loz = np.abs((along % 0.24) - 0.12) / 0.12 + np.abs(edge - 0.16) / 0.10 < 1
    mix(img, edge < 0.30, yellow)
    mix(img, (edge < 0.30) & loz, green)
    mix(img, (edge < 0.05) | (np.abs(edge - 0.29) < 0.015), red)
    for cx, cy, rad, src in ((0, 0, 0.52, red), (-0.8, -0.8, 0.28, green), (0.8, -0.8, 0.28, green), (-0.8, 0.8, 0.28, green), (0.8, 0.8, 0.28, green)):
        q = np.hypot(X - cx, Y - cy)
        mix(img, q < rad + 0.07, yellow)
        mix(img, q < rad, src)
        img[np.abs(q - rad) < 0.006] *= 0.6
    put("discs", img)
    return out


# --- mosaics ---

def _gold(np, w, h, mpx, rng, field=bm.FIELD):
    """Gold tesserae of about 2 cm in slightly uneven rows, w x h px at `mpx` metres a pixel; it repeats."""
    cell = 0.02
    rows, cols = round(h * mpx / cell), round(w * mpx / cell)
    y = (np.arange(h * SS) + 0.5) / (h * SS) * rows
    x = (np.arange(w * SS) + 0.5) / (w * SS) * cols
    shift = rng.uniform(0, 1, rows)
    iy = np.floor(y).astype(int)
    tx = x[None, :] + shift[iy][:, None]
    ix = np.floor(tx).astype(int) % cols
    tone = 1.0 + 0.16 * rng.standard_normal((rows, cols)).clip(-1.6, 1.6)
    warm = rng.uniform(-1, 1, (rows, cols))
    t, wm = tone[iy[:, None], ix], warm[iy[:, None], ix]
    fx, fy = tx % 1.0, (y % 1.0)[:, None]
    grout = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy)) < 0.09
    col = np.stack([t * (1 + 0.03 * wm), t, t * (1 - 0.10 * wm)], -1) * np.where(grout, 0.62, 1.05)[..., None]
    img = col.reshape(h, SS, w, SS, 3).mean(axis=(1, 3))
    return img / img.mean() * np.array(field, dtype=np.float64)


def _vine(np, x, y, h, gold):
    """A white and red vine on dark blue between jewelled lines (the arches' borders)."""
    img = np.ones(x.shape + (3,)) * (38, 52, 92)
    p = 0.6
    yy = y - h / 2
    def put(m, c): img[m] = c  # noqa: E704
    put(np.abs(yy - 0.075 * np.sin(2 * math.pi * x / p)) < 0.012, (196, 186, 150))
    k = np.floor(x / (p / 2))
    cx, side = (k + 0.5) * p / 2, 1 - 2 * (k % 2)
    dx, dy = x - cx, yy + 0.03 * side
    r, a = np.hypot(dx, dy), np.arctan2(dy * side, dx)
    leaf = 0.085 * (0.45 + 0.55 * np.abs(np.cos(2.5 * (a + math.pi / 2))))
    put(r < leaf, (108, 146, 112))
    put(r < 0.6 * leaf, (206, 178, 110))
    put(r < 0.018, (158, 60, 50))
    edge = h / 2 - np.abs(yy)
    m = edge < 0.06
    img[m] = gold[m]
    put((edge < 0.045) & (edge > 0.015) & (np.abs((x % 0.075) - 0.0375) < 0.018), (150, 56, 48))
    put(np.abs(edge - 0.062) < 0.006, (228, 220, 200))
    return img


def _photo(np, spec, w, h, gold, load, distance):
    """One photograph (`spec` as in byzantine_mosaics.PHOTOS) on the drawn gold."""
    from PIL import Image
    asset, turns, (x0, y0, x1, y1), outline = spec
    im = load(asset)
    for _ in range(turns):
        im = im.transpose(Image.ROTATE_270)
    iw, ih = im.size
    box = [x0 * iw, y0 * ih, x1 * iw, y1 * ih]
    # the picture's proportions are kept: with an outline the field is widened by gold, else the longer side is trimmed
    want, bw, bh = w / h, box[2] - box[0], box[3] - box[1]
    if outline:
        if bw / bh > want:
            nw, nh = bw, bw / want
        else:
            nw, nh = bh * want, bh
        ox, oy = box[0] - (nw - bw) / 2, box[3] - nh  # the extra gold above and at the sides
        box = [ox, oy, ox + nw, oy + nh]
    elif bw / bh > want:
        d = (bw - bh * want) / 2
        box[0], box[2] = box[0] + d, box[2] - d
    else:
        d = (bh - bw / want) / 2
        box[1], box[3] = box[1] + d, box[3] - d
    big = Image.new("RGB", (round(iw * 3), round(ih * 3)))
    big.paste(im, (iw, ih))
    a = np.asarray(big.resize((w, h), Image.LANCZOS, box=[box[0] + iw, box[1] + ih, box[2] + iw, box[3] + ih]), dtype=np.float64)
    alpha = np.ones((h, w))
    if outline:
        sx, sy = (box[2] - box[0]) / w, (box[3] - box[1]) / h
        xx, yy = np.meshgrid(box[0] + (np.arange(w) + 0.5) * sx, box[1] + (np.arange(h) + 0.5) * sy)
        d = distance(np, xx, yy, [(px * iw, py * ih) for px, py in outline])
        alpha = np.clip(1 - d / (bm.FEATHER * iw), 0, 1)
        alpha = alpha * alpha * (3 - 2 * alpha)
    # bring the photograph's own gold to the drawn gold: the mean of its yellow, middling pixels
    r_, g_, b_ = a[..., 0], a[..., 1], a[..., 2]
    lum = a @ (0.2126, 0.7152, 0.0722)
    inside = alpha > 0.99
    lo, hi = np.percentile(lum[inside], (25, 92))
    sat = (r_ - b_) / np.maximum(r_, 1)
    m = inside & (r_ > g_) & (g_ > b_) & (lum > lo) & (lum < hi) & (g_ > 0.62 * r_)
    m &= sat > np.percentile(sat[m], 55)
    mean = a[m].mean(axis=0)
    gain = np.array(bm.FIELD) / mean
    gain = np.clip(gain, 0.6, 2.2)
    # strong gains tint the figures: go four fifths of the way in colour, all of it in brightness
    gl = float((gain * (0.2126, 0.7152, 0.0722)).sum())
    gain = gl * (gain / gl) ** 0.8
    a = np.clip(a * gain, 0, 255)
    return gold * (1 - alpha[..., None]) + a * alpha[..., None]


def mosaic_atlas(np, load, distance):
    w, h = bm.M_SIZE
    out = np.ones((h, w, 3)) * np.array(bm.FIELD, dtype=np.float64)
    rng = np.random.default_rng(1000)
    p = bm.PAD
    for name, (x, y, rw, rh) in sorted(bm.REGIONS.items()):
        iw, ih = rw - 2 * p, rh - 2 * p
        if name == "gold":
            img = _gold(np, iw, ih, bm.TILES["gold"][0] / iw, rng)
        elif name in ("vine", "line"):
            um, vm = bm.TILES[name]
            gold = _gold(np, iw, ih, um / iw, rng)
            xx, yy = np.meshgrid((np.arange(iw) + 0.5) / iw * um, vm - (np.arange(ih) + 0.5) / ih * vm)
            if name == "vine":
                img = _vine(np, xx, yy, vm, gold)
            else:
                e = np.minimum(yy, vm - yy)
                img = gold.copy()
                img[e < 0.05] = (150, 56, 48)
                img[(e > 0.05) & (e < 0.062)] = (228, 220, 200)
        else:
            img = _photo(np, bm.PHOTOS[name], iw, ih, _gold(np, iw, ih, bm.TILES["gold"][0] / 1024, rng), load, distance)
        out[y:y + rh, x:x + rw] = np.pad(img, ((p, p), (p, p), (0, 0)), mode="edge")
    return out
