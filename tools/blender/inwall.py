"""Where can a visitor's eye stand inside a solid? (numpy)

Every spot a player can walk to (reach.flood over the colliders) is tested at eye height against the
church's meshes: a ray along +x counts the solids it leaves minus those it enters, so the count is how
many solids the eye is in. Colliders that miss a wall's real shape let the player step into the stone,
where the page draws the unlit joints between the wall's layers (the Neoclassical gallery doors, 2026-12-24).
"""
from __future__ import annotations

import numpy as np

from reach import flood

EYE = 1.65     # TUNING.player.eye
RADIUS = 0.3   # TUNING.player.radius
SKIP = ("glass", "cloth", "velvet")  # sheets and soft things, not walls


def _triangles(meshes):
    out = []
    for m in meshes:
        if m.material.startswith(SKIP):
            continue
        v = np.asarray(m.verts, dtype=float)
        idx = [(f[0], f[i], f[i + 1]) for f in m.faces for i in range(1, len(f) - 1)]
        if idx:
            out.append(v[np.asarray(idx)])
    return np.concatenate(out)


def eyes_in_walls(meshes, colliders, start=(-15.0, 0.0), cell=0.1, bounds=None, offsets=((0.0, 0.0),)):
    """[(x, y, floor height, solids)] of the reached cell centres whose eye, moved by
    one of `offsets`, is inside a solid (the camera's near distance finds walls it cuts open)."""
    walk = flood(colliders, start, RADIUS, cell)
    g = walk._g
    tri = _triangles(meshes)
    lo, hi = tri.min(axis=1), tri.max(axis=1)
    x0, x1 = (lo[:, 0].min(), hi[:, 0].max()) if bounds is None else bounds
    spots = {}  # floor height -> row j -> [i]
    for k, hs in g.seen.items():
        i, j = divmod(k, g.ny)
        if x0 <= g.gx0 + (i + 0.5) * g.cell <= x1:
            for h in hs:
                spots.setdefault(h, {}).setdefault(j, []).append(i)
    bad = []
    for h, rows in sorted(spots.items()):
        z = h + EYE + 1.234e-4  # off the round heights, so the ray meets no edge
        at = (lo[:, 2] <= z) & (hi[:, 2] > z)
        T, tlo, thi = tri[at], lo[at, 1], hi[at, 1]
        for ox, oy in offsets:
            for j, cols in rows.items():
                y = g.gy0 + (j + 0.5) * g.cell + 1.717e-4 + oy
                t = T[(tlo <= y) & (thi > y)]
                if not len(t):
                    continue
                a, b, c = t[:, 0], t[:, 1], t[:, 2]
                cr = lambda p, q: (p[:, 1] - y) * (q[:, 2] - z) - (p[:, 2] - z) * (q[:, 1] - y)
                wa, wb, wc = cr(b, c), cr(c, a), cr(a, b)
                hit = ((wa > 0) & (wb > 0) & (wc > 0)) | ((wa < 0) & (wb < 0) & (wc < 0))
                if not hit.any():
                    continue
                wa, wb, wc = wa[hit], wb[hit], wc[hit]
                s = wa + wb + wc  # its sign is the sign of the face normal's x
                x = (wa * a[hit, 0] + wb * b[hit, 0] + wc * c[hit, 0]) / s
                order = np.argsort(x)
                after = np.concatenate([np.cumsum(np.sign(s[order])[::-1])[::-1], [0.0]])
                px = g.gx0 + (np.asarray(cols) + 0.5) * g.cell + ox
                n = after[np.searchsorted(x[order], px)]
                bad += [(float(p), y, h, int(q)) for p, q in zip(px, n) if q > 0]
    return bad


def groups(bad, cell=0.1):
    """Bad spots joined into places: [(count, (x, y, floor))], largest first."""
    left = {(round(x / cell), round(y / cell), round(h * 2)): (x, y, h) for x, y, h, _ in bad}
    out = []
    while left:
        k, p = left.popitem()
        stack, pts = [k], [p]
        while stack:
            a, b, c = stack.pop()
            for da in (-2, -1, 0, 1, 2):
                for db in (-2, -1, 0, 1, 2):
                    for dc in (-1, 0, 1):
                        q = left.pop((a + da, b + db, c + dc), None)
                        if q:
                            stack.append((a + da, b + db, c + dc))
                            pts.append(q)
        out.append((len(pts), tuple(round(sum(v) / len(pts), 2) for v in zip(*pts))))
    return sorted(out, reverse=True)
