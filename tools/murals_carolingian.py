"""Painter of the Pre-Romanesque palace chapel's dome mosaic and wall paint (layouts in
tools/blender/carolingian_paint.py). Called by tools/murals.py; needs numpy and Pillow."""
from __future__ import annotations

import math
import os

import carolingian_paint as cp
from murals_byzantine import _clouds, _gold, _photo, _vine

VERSION = 1
SS = 3
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

INK = (72, 58, 60)
WHITE = (236, 230, 214)
SHADE = (176, 186, 192)
WARM = (206, 186, 150)
RED = (164, 52, 44)
FLESH = (218, 168, 130)
HAIR = (222, 220, 214)
GREEN = (74, 118, 96)
BLUE = (48, 72, 122)


def _mosaic(np, img, gold):
    """The drawing broken into tesserae: the drawn gold's own rows and grout laid over it, its colours
    evened out over cells of about 2 cm."""
    from PIL import Image
    h, w, _ = img.shape
    small = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((w // 4, h // 4), Image.BOX).resize((w, h), Image.NEAREST)
    a = 0.55 * np.asarray(small, dtype=np.float64) + 0.45 * img
    tone = gold.mean(-1, keepdims=True) / gold.mean()
    return a * (0.45 + 0.55 * tone)


def _elder(np, w, h, variant):
    """(drawing, mask) of one elder turned to the right, holding out a crown on veiled hands."""
    from PIL import Image, ImageDraw
    k = w * SS / 480
    im = Image.new("RGB", (w * SS, h * SS), cp.FIELD)
    mask = Image.new("L", im.size, 0)
    d, dm = ImageDraw.Draw(im), ImageDraw.Draw(mask)

    def pts(p):
        return [(x * k, y * k) for x, y in p]

    def curve(p, n=8):
        """Catmull-Rom through the points of a closed outline."""
        out = []
        for i in range(len(p)):
            a, b, c, e = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]
            for j in range(n):
                t = j / n
                out.append(tuple(0.5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - e[q]) * t * t
                                        + (3 * b[q] - a[q] - 3 * c[q] + e[q]) * t ** 3) for q in (0, 1)))
        return out

    def shape(p, fill, line=5, smooth=True):
        q = pts(curve(p) if smooth else p)
        d.polygon(q, fill=fill)
        dm.polygon(q, fill=255)
        if line:
            d.line(q + q[:2], fill=INK, width=round(line * k), joint="curve")
            dm.line(q + q[:2], fill=255, width=round(line * k), joint="curve")

    def stroke(p, fill, width):
        d.line(pts(p), fill=fill, width=round(width * k), joint="curve")

    def disc(x, y, r, fill, line=0):
        d.ellipse([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], fill=fill, outline=INK if line else None, width=max(1, round(line * k)))
        dm.ellipse([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], fill=255)
    lean = (0, 10, -6, 16)[variant]
    reach = (0, 14, 22, -8)[variant]
    lift = (0, -26, 14, -10)[variant]
    # feet in sandals
    for x, y in ((150, 868), (262, 872)):
        shape([(x - 34, y - 26), (x + 6, y - 30), (x + 62, y - 6), (x + 60, y + 8), (x - 30, y + 8)], FLESH, 4)
        stroke([(x + 6, y - 24), (x + 14, y + 6)], INK, 5)
    # tunic to the ankles
    shape([(150 + lean, 236), (232 + lean, 232), (272, 420), (300, 640), (318, 852), (250, 866), (190, 856), (112, 862), (118, 640), (124, 420)], WHITE)
    for x0, x1, c, wd in ((200, 236, RED, 10), (218, 262, RED, 10), (150, 140, SHADE, 9), (176, 170, SHADE, 12), (246, 292, SHADE, 10), (160, 206, WARM, 6)):
        stroke([(x0 + lean * 0.4, 420), (x0 + (x1 - x0) * 0.5, 640), (x1, 850)], c, wd)
    # mantle: over the shoulder, across the body and over both forearms, its end hanging from the hands
    hx, hy = 356 + reach, 388 + lift
    shape([(146 + lean, 226), (190 + lean, 214), (244 + lean, 232), (290 + lean, 300), (hx - 20, hy - 26), (hx + 26, hy - 6), (hx + 22, hy + 40),
           (hx + 8, hy + 170), (hx - 26, hy + 250), (hx - 44, hy + 120), (262, 560), (190, 690), (106, 742), (84, 560), (96, 360)], (228, 224, 212))
    for p, c, wd in (([(176 + lean, 244), (150, 400), (130, 560), (118, 716)], SHADE, 13), ([(206 + lean, 250), (190, 410), (176, 560), (166, 690)], SHADE, 10),
                     ([(236 + lean, 262), (240, 400), (222, 540), (206, 660)], WARM, 8), ([(120, 380), (104, 520), (100, 700)], WARM, 7),
                     ([(250 + lean, 290), (290, 380), (hx - 20, hy + 4)], SHADE, 10), ([(236, 350), (286, 440), (hx - 34, hy + 36)], SHADE, 10),
                     ([(226, 450), (280, 500), (hx - 40, hy + 80)], WARM, 8), ([(hx - 14, hy + 30), (hx - 20, hy + 130), (hx - 26, hy + 226)], SHADE, 9),
                     ([(hx + 6, hy + 30), (hx + 2, hy + 110), (hx - 8, hy + 190)], WARM, 7), ([(212, 560), (160, 640), (112, 690)], INK, 4),
                     ([(196 + lean, 236), (214, 330), (262, 420), (hx - 40, hy + 60)], INK, 4)):
        stroke(p, c, wd)
    # neck and head, bowed a little
    x, y = 204 + lean * 1.6, 146 + (0, 6, -4, 8)[variant]
    shape([(x - 26, y + 40), (x + 22, y + 40), (x + 26, y + 92), (x - 34, y + 92)], FLESH, 0)
    shape([(x - 58, y - 8), (x - 40, y - 58), (x + 4, y - 74), (x + 48, y - 54), (x + 60, y - 6), (x + 40, y + 20), (x - 34, y + 66), (x - 62, y + 44)], HAIR)
    shape([(x - 22, y - 30), (x + 14, y - 44), (x + 48, y - 26), (x + 60, y + 8), (x + 50, y + 44), (x + 14, y + 58), (x - 20, y + 34)], FLESH, 4)
    beard = (210, 206, 200) if variant % 2 == 0 else (150, 132, 118)
    shape([(x - 18, y + 26), (x + 14, y + 36), (x + 56, y + 26), (x + 54, y + 62), (x + 34, y + 96), (x + 4, y + 82)], beard, 4)
    for ex in (x + 12, x + 42):
        stroke([(ex - 12, y - 4), (ex + 10, y - 5)], INK, 5)
        disc(ex, y + 4, 5, INK)
    stroke([(x + 32, y - 2), (x + 38, y + 18), (x + 26, y + 20)], (150, 96, 76), 4)
    stroke([(x + 16, y + 34), (x + 42, y + 34)], RED, 5)
    # the crown: a gold ring with stones, dark inside, held on the covered hands
    cx, cy = hx + 34, hy - 48
    disc(cx, cy, 58, (222, 180, 84), 5)
    disc(cx, cy, 34, BLUE, 4)
    for j in range(8):
        a = 2 * math.pi * (j + 0.5) / 8
        disc(cx + 46 * math.cos(a), cy + 46 * math.sin(a), 8, (RED, WHITE, GREEN)[j % 3])
    img = np.asarray(im, dtype=np.float64).reshape(h, SS, w, SS, 3).mean(axis=(1, 3))
    m = np.asarray(mask, dtype=np.float64).reshape(h, SS, w, SS).mean(axis=(1, 3)) / 255
    return img, m


def _star(np, x, y):
    """alpha and colour of an eight-pointed red and white star in a unit square"""
    X, Y = x - 0.5, y - 0.5
    r, a = np.hypot(X, Y), np.arctan2(Y, X)
    edge = 0.17 + 0.24 * np.abs(np.cos(4 * a)) ** 3
    col = np.where((r < edge * 0.55)[..., None], np.array(WHITE, dtype=np.float64), np.array(RED, dtype=np.float64))
    return (r < edge).astype(float), col


def dome_atlas(np, load, distance):
    w, h = cp.SIZE
    p = cp.PAD
    out = np.ones((h, w, 3)) * np.array(cp.FIELD, dtype=np.float64)
    rng = np.random.default_rng(1100)
    for name, (x, y, rw, rh) in sorted(cp.REGIONS.items()):
        iw, ih = rw - 2 * p, rh - 2 * p
        gold = _gold(np, iw, ih, cp.TILES["gold"][0] / 1024, rng)
        if name == "gold":
            img = gold
        elif name.startswith("elder"):
            draw, m = _elder(np, iw, ih, int(name[5]) - 1)
            if name.endswith("l"):
                draw, m = draw[:, ::-1], m[:, ::-1]
            img = gold * (1 - m[..., None]) + _mosaic(np, draw, gold) * m[..., None]
        elif name == "star":
            xx, yy = np.meshgrid((np.arange(iw) + 0.5) / iw, (np.arange(ih) + 0.5) / ih)
            m, col = _star(np, xx, yy)
            img = gold * (1 - m[..., None]) + _mosaic(np, col, gold) * m[..., None]
        elif name in ("vine", "line"):
            um, vm = cp.TILES[name]
            g = _gold(np, iw, ih, um / iw, rng)
            xx, yy = np.meshgrid((np.arange(iw) + 0.5) / iw * um, vm - (np.arange(ih) + 0.5) / ih * vm)
            if name == "vine":
                img = _vine(np, xx, yy, vm, g)
            else:  # the elders' ground: a green meadow edge over a red line
                img = np.ones((ih, iw, 3)) * np.array(GREEN, dtype=np.float64) * (g.mean(-1, keepdims=True) / g.mean())
                img[yy < 0.045] = (150, 56, 48)
        else:
            img = _photo(np, cp.PHOTOS[name], iw, ih, gold, load, distance)
        out[y:y + rh, x:x + rw] = np.pad(img, ((p, p), (p, p), (0, 0)), mode="edge")
    return out


# --- walls ---

LIME = (226, 215, 190)
OCHRE = (196, 150, 84)
GREY = (120, 124, 120)


def _worn(np, img, seed, k=1.0):
    h, w, _ = img.shape
    rng = np.random.default_rng(seed)
    n = _clouds(np, seed, w, h) * 0.55 + 0.012 * rng.standard_normal((h, w))
    pale = np.clip(_clouds(np, seed + 1, w, h) * 9 - 0.55, 0, 1) * 0.35 * k
    img = img * (1 + n)[..., None]
    return img + (np.array(LIME, dtype=np.float64) - img) * pale[..., None]


def wall_atlas(np):
    from PIL import Image, ImageDraw, ImageFont
    w, h = cp.SIZE
    p = cp.PAD
    out = np.ones((h, w, 3)) * np.array(LIME, dtype=np.float64)

    def put(name, img):
        x, y, rw, rh = cp.W_REGIONS[name]
        out[y:y + rh, x:x + rw] = np.pad(img, ((p, p), (p, p), (0, 0)), mode="edge")

    def grid(name, um, vm):
        _, _, rw, rh = cp.W_REGIONS[name]
        rw, rh = (rw - 2 * p) * 2, (rh - 2 * p) * 2
        x, y = np.meshgrid((np.arange(rw) + 0.5) / rw * um, vm - (np.arange(rh) + 0.5) / rh * vm)
        return x, y, np.ones(x.shape + (3,)) * np.array(LIME, dtype=np.float64)

    def half(img):
        a, b, _ = img.shape
        return img.reshape(a // 2, 2, b // 2, 2, 3).mean(axis=(1, 3))
    um, vm = cp.VERSE_SIZE
    font = ImageFont.truetype(os.path.join(ROOT, "fonts", "capitalis.woff2"), 340)
    for k, verse in enumerate(cp.VERSES):
        name = f"verse{k}"
        x, y, img = grid(name, um, vm)
        edge = np.minimum(y, vm - y)
        img[edge < 0.045] = RED
        img[(edge > 0.052) & (edge < 0.062)] = INK
        img = half(img)
        ih, iw, _ = img.shape
        # the line of capitals, squeezed or spread to fill the side; a small cross before the first
        text = ("+ " if k == 0 else "") + verse
        box = font.getbbox(text)
        t = Image.new("L", (box[2] + 40, 480), 0)
        ImageDraw.Draw(t).text((20, 60), text, font=font, fill=255)
        t = t.crop(t.getbbox())
        tw, th = round(iw * 0.955), round(ih * 0.25 / vm)
        a = np.zeros((ih, iw))
        y0, x0 = (ih - th) // 2, (iw - tw) // 2
        a[y0:y0 + th, x0:x0 + tw] = np.asarray(t.resize((tw, th), Image.LANCZOS), dtype=np.float64) / 255
        img = img * (1 - a[..., None]) + np.array(RED, dtype=np.float64) * a[..., None]
        put(name, _worn(np, img, 1200 + k, 0.6))
    # a painted parapet: panels with crossed laths between posts, as on carved screens, under a red rail
    um, vm = cp.W_TILES["parapet"]
    x, y, img = grid("parapet", um, vm)
    t = x % 1.2
    e = np.minimum(t, 1.2 - t)
    inside = (e > 0.09) & (y > 0.12) & (y < vm - 0.17)
    img[~inside] = (206, 176, 124)
    kk = (x // 1.2).astype(int) % 2
    img[inside] = np.where(kk[inside][:, None] == 0, np.array((150, 74, 58)), np.array((92, 116, 104)))
    px, py = (t - 0.6), y - (0.12 + vm - 0.17) / 2
    s = 0.30
    for sg in (-1, 1):
        q = (px + sg * py) / s
        q = np.abs(q - np.round(q)) * s
        img[inside & (q < 0.026)] = (226, 208, 166)
        img[inside & (np.abs(q - 0.030) < 0.005)] = INK
    frame = np.minimum(e - 0.09, np.minimum(y - 0.12, vm - 0.17 - y))
    img[inside & (frame < 0.03)] = (226, 208, 166)
    img[np.abs(frame) < 0.006] = INK
    img[(y > vm - 0.09)] = RED
    img[np.abs(y - (vm - 0.09)) < 0.006] = INK
    img[(np.abs(y - (vm - 0.12)) < 0.006)] = INK
    put("parapet", _worn(np, half(img), 1300))
    # a band of leaves on ochre between red lines
    um, vm = cp.W_TILES["band"]
    x, y, img = grid("band", um, vm)
    img[:] = OCHRE
    t = (x % 0.4) - 0.2
    yy = y - vm / 2
    img[np.abs(yy - 0.05 * np.sin(2 * math.pi * x / 0.8)) < 0.012] = INK
    side = np.where((x // 0.4).astype(int) % 2 == 0, 1, -1)
    r, a = np.hypot(t, yy + 0.02 * side), np.arctan2((yy + 0.02 * side) * side, t)
    leaf = 0.075 * (0.4 + 0.6 * np.abs(np.cos(2.5 * (a + math.pi / 2))))
    img[r < leaf] = (238, 226, 196)
    img[r < leaf * 0.55] = RED
    edge = np.minimum(y, vm - y)
    img[edge < 0.04] = RED
    img[np.abs(edge - 0.046) < 0.006] = (238, 226, 196)
    put("band", _worn(np, half(img), 1310))
    x, y, img = grid("plaster", 2.6, 2.6)
    img = half(img)
    ih, iw, _ = img.shape
    c = _clouds(np, 1320, iw, ih) + np.roll(_clouds(np, 1321, iw, ih)[::-1], ih // 2, 0)
    ramp = np.minimum(np.arange(ih), ih - 1 - np.arange(ih)) / 60.0  # fades to even at the seam above and below
    put("plaster", img * (1 + 0.45 * c * np.clip(ramp, 0, 1)[:, None])[..., None])
    return out
