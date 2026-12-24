"""Painter of atlases that hold photographs only (each cropped to its region, its proportions kept by trimming
the longer side): the Baroque vault, the Early Christian nave mosaics. Called by tools/murals.py."""
from __future__ import annotations

VERSION = 1
CROSSING_VERSION = 1  # baroque_vault's dome and pendentives


def photo_atlas(np, atlas, photos, load, fill, tone=None):
    """photos: region -> (asset, quarter turns clockwise, crop, _); tone(name, image) may correct a picture."""
    from PIL import Image
    w, h = atlas.size
    p = atlas.pad
    out = np.ones((h, w, 3)) * np.array(fill, dtype=np.float64)
    for name, (asset, turns, (x0, y0, x1, y1), _) in sorted(photos.items()):
        x, y, rw, rh = atlas.regions[name]
        im = load(asset)
        for _ in range(turns):
            im = im.transpose(Image.ROTATE_270)
        iw, ih = im.size
        box = [x0 * iw, y0 * ih, x1 * iw, y1 * ih]
        want, bw, bh = (rw - 2 * p) / (rh - 2 * p), box[2] - box[0], box[3] - box[1]
        if bw / bh > want:
            d = (bw - bh * want) / 2
            box[0], box[2] = box[0] + d, box[2] - d
        else:
            d = (bh - bw / want) / 2
            box[1], box[3] = box[1] + d, box[3] - d
        a = np.asarray(im.resize((rw - 2 * p, rh - 2 * p), Image.LANCZOS, box=box), dtype=np.float64)
        if tone:
            a = tone(name, a)
        out[y:y + rh, x:x + rw] = np.pad(a, ((p, p), (p, p), (0, 0)), mode="edge")
    return out


def _sample(np, a, x, y):
    """Bilinear samples of the image a (h, w, 3) at pixel positions x, y."""
    h, w = a.shape[:2]
    x, y = np.clip(x - 0.5, 0, w - 1.001), np.clip(y - 0.5, 0, h - 1.001)
    i, j = x.astype(int), y.astype(int)
    fx, fy = (x - i)[..., None], (y - j)[..., None]
    return (a[j, i] * (1 - fx) + a[j, i + 1] * fx) * (1 - fy) + (a[j + 1, i] * (1 - fx) + a[j + 1, i + 1] * fx) * fy


def _region(np, atlas, name, at, n=2):
    """Paint one region: at(s, t) gives the colour at s (left to right), t (bottom to top), n x n samples a pixel."""
    x, y, w, h = atlas.regions[name]
    p = atlas.pad
    iw, ih = w - 2 * p, h - 2 * p
    s, t = np.meshgrid((np.arange(iw * n) + 0.5) / (iw * n), 1 - (np.arange(ih * n) + 0.5) / (ih * n))
    a = at(s, t).reshape(ih, n, iw, n, 3).mean(axis=(1, 3))
    return (slice(y, y + h), slice(x, x + w)), np.pad(a, ((p, p), (p, p), (0, 0)), mode="edge")


def baroque_vault(np, bv, load):
    """The nave vault's photograph with the dome and the pendentives beside it."""
    out = photo_atlas(np, bv.VAULT, bv.PHOTOS, load, bv.FILL)
    asset, rim, eye = bv.DOME_PHOTO
    im = np.asarray(load(asset), dtype=np.float64)
    size = im.shape[1]

    def dome(s, t):
        dx, dy = 2 * s - 1, 1 - 2 * t
        r = np.hypot(dx, dy)
        q = np.clip((r / bv.DOME_FILL - bv.DOME_EYE) / (1 - bv.DOME_EYE), 0.0, 1.0)
        c = [eye[i] + (rim[i] - eye[i]) * q for i in range(3)]
        r = np.maximum(r, 1e-9)
        return _sample(np, im, (c[0] + c[2] * dx / r) * size, (c[1] + c[2] * dy / r) * size)

    where, a = _region(np, bv.VAULT, "dome", dome)
    out[where] = a
    asset, (pw, _), _ = bv.PEND_PHOTO
    im = np.asarray(load(asset), dtype=np.float64)
    k = im.shape[1] / pw
    for q in range(4):
        where, a = _region(np, bv.VAULT, f"pendentive_{q}",
                           lambda s, t: _sample(np, im, *(v * k for v in bv.pendentive_point(q, s, t))))
        out[where] = a
    return out
