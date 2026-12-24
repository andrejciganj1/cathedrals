"""Reachable standing spots under a roof that are in no interior box: the page's exposure treats
them as out of doors (src/sim/exposure.js reads manifest.interiors).

    python3 -I tools/blender/indoors_scan.py <id> ...

Reads the church scripts (no Blender; needs numpy), about two minutes a church. Per church: every
spot the walk colliders let a player reach (reach.flood), the eye there if it is in no interior box,
and of those the ones with the building above in five directions (straight up and four ways at 45
degrees), grouped into clusters. Expected leftovers: the Gothic belfry (kept at daylight exposure),
the Early Christian atrium walks (open colonnades), strips a step wide at an apse chord or in a
door's thickness."""
import importlib
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reach import flood  # noqa: E402
EYE, STEP = 1.65, 0.5
DIRS = np.array([(0, 0, 1), (0.7, 0, 0.7), (-0.7, 0, 0.7), (0, 0.7, 0.7), (0, -0.7, 0.7)], float)

def tris_of(meshes):
    out = []
    for m in meshes:
        v = np.asarray(m.verts, float)
        for f in m.faces:
            for i in range(1, len(f) - 1):
                out.append((v[f[0]], v[f[i]], v[f[i + 1]]))
    return np.asarray(out)

def hits(o, d, a, e1, e2):
    p = np.cross(d, e2); det = (e1 * p).sum(1)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    t = o - a; u = (t * p).sum(1) * inv
    q = np.cross(t, e1); v = (q * d).sum(1) * inv
    dist = (e2 * q).sum(1) * inv
    return bool((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (dist > 0.05)).any())

for cid in sys.argv[1:]:
    mod = importlib.import_module(f"churches.{cid}")
    c = mod.build()
    T = tris_of(c.meshes)
    a, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
    boxes = [(np.array(b[0]), np.array(b[1])) for b in c.interiors]
    walk = flood(c.colliders, (lo[0] - 8, 0), 0.3)
    g = walk._g
    seen = {}
    for k, hs in g.seen.items():
        i, j = divmod(k, g.ny)
        x, y = g.gx0 + (i + 0.5) * g.cell, g.gy0 + (j + 0.5) * g.cell
        if not (lo[0] <= x <= hi[0] and lo[1] <= y <= hi[1]):
            continue
        for h in hs:
            seen[(round(x / STEP), round(y / STEP), round(h, 2))] = (x, y, h)
    cand = []
    for (x, y, h) in seen.values():
        p = np.array((x, y, h + EYE))
        if any((p >= b0).all() and (p <= b1).all() for b0, b1 in boxes):
            continue
        cand.append(p)
    bad = []
    for p in cand:
        if all(hits(p, d / np.linalg.norm(d), a, e1, e2) for d in DIRS):
            bad.append(p)
    # cluster: 4-connected on the STEP grid per floor height band (1 m)
    cells = {(round(p[0] / STEP), round(p[1] / STEP), round(p[2])): p for p in bad}
    left = set(cells); groups = []
    while left:
        s = left.pop(); grp = [s]; q = [s]
        while q:
            i, j, z = q.pop()
            for n in ((i + 1, j, z), (i - 1, j, z), (i, j + 1, z), (i, j - 1, z), (i, j, z + 1), (i, j, z - 1)):
                if n in left:
                    left.remove(n); grp.append(n); q.append(n)
        groups.append(np.array([cells[k] for k in grp]))
    print(f"{cid}: {len(seen)} reachable spots, {len(cand)} outside the interior boxes, {len(bad)} of them roofed, {len(groups)} clusters")
    for G in sorted(groups, key=lambda G: -len(G)):
        mn, mx = G.min(0), G.max(0)
        print(f"   {len(G):4d} spots  x {mn[0]:.1f}..{mx[0]:.1f}  y {mn[1]:.1f}..{mx[1]:.1f}  eye z {mn[2]:.2f}..{mx[2]:.2f}")
