"""Smoothing and growing of baked lightmaps (build_church.py). Pure numpy, no Blender: tested by
test_smoothing.py, which keeps the plain first version as the reference.

Each colour is worked on alone, in its own thread, on a plane with an empty border one texel wide, so
the four neighbours of a block of rows are plain slices and nothing is allocated per step. The sums run
in the same order as in the plain version, so the result is the same to the last bit, and no thread
reads what another writes, so scheduling cannot change it.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import numpy as np

SMOOTH_STEPS = 48  # masked diffusion steps: a Gaussian of sigma ~ sqrt(0.4 * 48) = 4.4 texels (~20 cm)
FIREFLY_STEPS, FIREFLY_FACTOR = 8, 4.0  # texels brighter than 4x their local mean are clamped to it
DILATE_STEPS = 4  # px the smoothed islands are grown into the empty background (texture filtering)
ROWS = 32  # rows per block: a block of a 2048 px map (its two planes and the divisor) stays in the cache


def _divisor(mask):
    """Per texel, itself plus its covered 4-neighbours (float32); infinite where uncovered, so that
    dividing by it leaves those texels at 0."""
    m = np.pad(mask, 1).astype(np.float32)
    n = m[1:-1, 1:-1] + m[:-2, 1:-1] + m[2:, 1:-1] + m[1:-1, :-2] + m[1:-1, 2:]
    n[~mask] = np.inf
    return n


def _diffuse(a, b, div, steps):
    """`steps` rounds of masked averaging of the bordered plane `a` (0 where uncovered), with `b`
    (borders 0) as the other buffer. Returns (result, the other buffer)."""
    h, w = div.shape
    # a texel that is not a number would leak through the background (inf / inf): clear that each step
    leaks = None if np.isfinite(a).all() else np.isinf(div)
    with np.errstate(invalid="ignore"):
        for _ in range(steps):
            for y in range(1, h + 1, ROWS):
                e = min(y + ROWS, h + 1)
                o = b[y:e, 1:-1]
                np.add(a[y:e, 1:-1], a[y - 1:e - 1, 1:-1], out=o)
                o += a[y + 1:e + 1, 1:-1]
                o += a[y:e, :-2]
                o += a[y:e, 2:]
                o /= div[y - 1:e - 1]
            if leaks is not None:
                b[1:-1, 1:-1][leaks] = 0.0
            a, b = b, a
    return a, b


def _per_colour(v, mask, work):
    """Runs work(bordered plane, spare plane, divisor) -> bordered plane on each colour of v (h, w, k)."""
    h, w, k = v.shape
    out = np.empty((h, w, k), np.float32)
    if out.size == 0:
        return out
    div = _divisor(mask)

    def one(c):
        a = np.zeros((h + 2, w + 2), np.float32)
        np.copyto(a[1:-1, 1:-1], v[..., c], where=mask, casting="same_kind")
        out[..., c] = work(a, np.zeros_like(a), div)[1:-1, 1:-1]

    with ThreadPoolExecutor(k) as pool:
        list(pool.map(one, range(k)))
    return out


def masked_diffuse(v, mask, steps):
    """`steps` rounds of averaging each covered texel with its covered 4-neighbours. Uncovered texels
    take no part, so the mean is never pulled toward the black background (no dark island edges)
    and islands, which the packing keeps apart by empty texels, never mix."""
    return _per_colour(v, mask, lambda a, b, div: _diffuse(a, b, div, steps)[0])


def smooth_lightmap(irr, mask):
    """Noise removal for a baked lightmap: clamp fireflies against the local mean, then masked
    diffusion. Used instead of OIDN, which (without guide passes; an island-mask albedo guide did not
    help) darkened island edges to 20-75% of their true mean and left dark smudges along every
    joint between meshes; with the background filled it stopped denoising instead."""
    def work(a, b, div):
        local, spare = _diffuse(a.copy(), b, div, FIREFLY_STEPS)
        local *= FIREFLY_FACTOR
        local += 1e-7
        np.minimum(a, local, out=a)
        return _diffuse(a, spare, div, SMOOTH_STEPS)[0]
    return _per_colour(irr, mask, work)


def dilate(irr, mask, steps=DILATE_STEPS):
    """Grows the covered texels `steps` px into the empty background (each new texel the mean of its
    covered 4-neighbours); covered texels are unchanged. Keeps bilinear filtering and mipmaps in the
    page from pulling black into island edges. Only the ring of new texels is computed each step."""
    h, w, k = irr.shape
    out = np.zeros((h + 2, w + 2, k), irr.dtype)  # an empty border, so every texel has four neighbours
    out[1:-1, 1:-1] = irr
    m = np.pad(mask, 1)
    flat, fm, row = out.reshape(-1, k), m.reshape(-1), w + 2
    for _ in range(steps):
        near = np.zeros_like(m)
        near[1:-1, 1:-1] = (m[:-2, 1:-1] | m[2:, 1:-1] | m[1:-1, :-2] | m[1:-1, 2:]) & ~m[1:-1, 1:-1]
        ring = np.flatnonzero(near)
        if not ring.size:
            break
        acc = np.zeros((ring.size, k), irr.dtype)
        cnt = np.zeros(ring.size, np.float32)
        for step in (-row, row, -1, 1):
            c = fm[ring + step]
            acc += flat[ring + step] * c[:, None]
            cnt += c
        flat[ring] = acc / cnt[:, None]
        fm[ring] = True
    return out[1:-1, 1:-1].copy()
