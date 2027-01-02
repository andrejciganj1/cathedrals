"""Pure geometry core for church definitions (stdlib only, no numpy, no bpy).

Coordinates are Blender axes in metres: x east, y north, z up. Faces are
counter-clockwise seen from outside, so Newell normals point outward.
`to_three` converts a point to three.js axes (x east, y up, z south).
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class Mesh:
    verts: list  # list[tuple[float, float, float]]
    faces: list  # list[tuple[int, ...]], counter-clockwise seen from outside
    material: str
    tag: str | None = None
    uvs: list | None = None  # list[list[tuple[float, float]]], per face per corner


def _copy(m, verts=None, faces=None, uvs="keep"):
    if uvs == "keep":
        uvs = None if m.uvs is None else [list(f) for f in m.uvs]
    return Mesh(
        list(m.verts) if verts is None else verts,
        [tuple(f) for f in m.faces] if faces is None else faces,
        m.material,
        m.tag,
        uvs,
    )


# --- transforms (all return new meshes) ---

def translate(m, dx, dy, dz):
    return _copy(m, verts=[(x + dx, y + dy, z + dz) for x, y, z in m.verts])


def rotate_z(m, deg, origin=(0, 0, 0)):
    """Rotate counter-clockwise (seen from above) by `deg` degrees about a vertical axis through `origin`."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    ox, oy = origin[0], origin[1]
    verts = []
    for x, y, z in m.verts:
        dx, dy = x - ox, y - oy
        verts.append((ox + c * dx - s * dy, oy + s * dx + c * dy, z))
    return _copy(m, verts=verts)


def cut(m, axis, d, tol=1e-6):
    """The mesh with every face that crosses the plane axis = d (0 x, 1 y, 2 z) divided along it: same surface,
    still closed. For convex faces without uvs, so that each side can take its own paint."""
    if m.uvs is not None:
        raise ValueError("cut: the mesh already has uvs")
    verts, faces, new = list(m.verts), [], {}

    def on_edge(i, j):
        key = (min(i, j), max(i, j))
        if key not in new:
            p, q = verts[key[0]], verts[key[1]]
            t = (d - p[axis]) / (q[axis] - p[axis])
            new[key] = len(verts)
            verts.append(tuple(d if k == axis else p[k] + t * (q[k] - p[k]) for k in range(3)))
        return new[key]

    for f in m.faces:
        side = [0 if abs(m.verts[i][axis] - d) <= tol else 1 if m.verts[i][axis] > d else -1 for i in f]
        if not (1 in side and -1 in side):
            faces.append(tuple(f))
            continue
        for keep in (1, -1):
            part = []
            for k, i in enumerate(f):
                j, si, sj = f[(k + 1) % len(f)], side[k], side[(k + 1) % len(f)]
                if si in (0, keep):
                    part.append(i)
                if si * sj < 0:
                    part.append(on_edge(i, j))
            faces.append(tuple(part))
    return Mesh(verts, faces, m.material, m.tag, None)


def clip(m, axis, d, keep):
    """The part of a closed mesh on one side of the plane axis = d (keep: 1 above, -1 below), closed again with a flat
    face where it was cut. No uvs (see cut)."""
    m = cut(m, axis, d)
    faces = [f for f in m.faces if keep * sum(m.verts[i][axis] - d for i in f) / len(f) > 1e-6]
    edges = {(f[k], f[(k + 1) % len(f)]) for f in faces for k in range(len(f))}
    after = {b: a for a, b in edges if (b, a) not in edges}  # open edges, turned round: the outlines of the cut
    while after:
        loop = [next(iter(after))]
        while after[loop[-1]] != loop[0]:
            loop.append(after.pop(loop[-1]))
        del after[loop[-1]]
        faces.append(tuple(loop))
    used = {i: n for n, i in enumerate(sorted({i for f in faces for i in f}))}
    return Mesh([m.verts[i] for i in used], [tuple(used[i] for i in f) for f in faces], m.material, m.tag, None)


def mirror_y(m):
    """Mirror across the plane y=0. Face winding (and per-corner uvs) are reversed so faces stay outward."""
    uvs = None if m.uvs is None else [list(reversed(f)) for f in m.uvs]
    return _copy(
        m,
        verts=[(x, -y, z) for x, y, z in m.verts],
        faces=[tuple(reversed(f)) for f in m.faces],
        uvs=uvs,
    )


def merge(meshes, material=None, tag=None):
    """Concatenate meshes into one (no vertex welding). Material defaults to the first mesh's."""
    if not meshes:
        raise ValueError("merge needs at least one mesh")
    have_uv = [m.uvs is not None for m in meshes]
    if any(have_uv) and not all(have_uv):
        raise ValueError("merge: either all meshes have uvs or none")
    verts, faces, uvs = [], [], [] if all(have_uv) else None
    for m in meshes:
        base = len(verts)
        verts.extend(m.verts)
        faces.extend(tuple(i + base for i in f) for f in m.faces)
        if uvs is not None:
            uvs.extend(list(f) for f in m.uvs)
    return Mesh(verts, faces, material if material is not None else meshes[0].material,
                tag if tag is not None else meshes[0].tag, uvs)


# --- measures ---

def bounds(m):
    xs = [v[0] for v in m.verts]
    ys = [v[1] for v in m.verts]
    zs = [v[2] for v in m.verts]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def _newell(pts):
    nx = ny = nz = 0.0
    k = len(pts)
    for i in range(k):
        x0, y0, z0 = pts[i]
        x1, y1, z1 = pts[(i + 1) % k]
        nx += (y0 - y1) * (z0 + z1)
        ny += (z0 - z1) * (x0 + x1)
        nz += (x0 - x1) * (y0 + y1)
    return nx, ny, nz


def polygon_area(pts):
    nx, ny, nz = _newell(pts)
    return 0.5 * math.sqrt(nx * nx + ny * ny + nz * nz)


def face_normal(m, i):
    """Unit normal of face i (Newell's method); (0,0,0) for a degenerate face."""
    nx, ny, nz = _newell([m.verts[k] for k in m.faces[i]])
    ln = math.sqrt(nx * nx + ny * ny + nz * nz)
    if ln == 0:
        return (0.0, 0.0, 0.0)
    return (nx / ln + 0.0, ny / ln + 0.0, nz / ln + 0.0)


def face_area(m, i):
    return polygon_area([m.verts[k] for k in m.faces[i]])


def area(m):
    return sum(face_area(m, i) for i in range(len(m.faces)))


def signed_volume(m):
    """Volume enclosed by a closed mesh; positive when faces point outward."""
    vol = 0.0
    for f in m.faces:
        p0 = m.verts[f[0]]
        for k in range(1, len(f) - 1):
            p1, p2 = m.verts[f[k]], m.verts[f[k + 1]]
            vol += (p0[0] * (p1[1] * p2[2] - p1[2] * p2[1])
                    - p0[1] * (p1[0] * p2[2] - p1[2] * p2[0])
                    + p0[2] * (p1[0] * p2[1] - p1[1] * p2[0]))
    return vol / 6.0


def mesh_problems(m, min_area=1e-9, plane_tol=1e-6):
    """List of human-readable problems: bad indices, degenerate, non-planar or non-convex faces, uv shape."""
    probs = []
    nv = len(m.verts)
    for i, f in enumerate(m.faces):
        if len(f) < 3:
            probs.append(f"face {i}: fewer than 3 vertices")
            continue
        if any(not isinstance(k, int) or k < 0 or k >= nv for k in f):
            probs.append(f"face {i}: index out of range")
            continue
        if len(set(f)) != len(f):
            probs.append(f"face {i}: repeated vertex")
        pts = [m.verts[k] for k in f]
        nx, ny, nz = _newell(pts)
        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
        if 0.5 * ln <= min_area:
            probs.append(f"face {i}: degenerate (area {0.5 * ln:.3g})")
            continue
        n = (nx / ln, ny / ln, nz / ln)
        if len(f) > 3:
            d0 = sum(n[a] * pts[0][a] for a in range(3))
            if any(abs(sum(n[a] * p[a] for a in range(3)) - d0) > plane_tol for p in pts):
                probs.append(f"face {i}: not planar")
            for k in range(len(pts)):
                a, b, c = pts[k - 1], pts[k], pts[(k + 1) % len(pts)]
                e1 = [b[j] - a[j] for j in range(3)]
                e2 = [c[j] - b[j] for j in range(3)]
                cr = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
                if sum(cr[j] * n[j] for j in range(3)) < -1e-9:
                    probs.append(f"face {i}: not convex")
                    break
    if m.uvs is not None:
        if len(m.uvs) != len(m.faces):
            probs.append("uvs: count differs from faces")
        else:
            for i, (f, uv) in enumerate(zip(m.faces, m.uvs)):
                if len(uv) != len(f):
                    probs.append(f"uvs {i}: corner count differs from face")
    return probs


# --- bake helpers ---

def segment_hits_box(p, q, box, tol=0.0):
    """Whether the segment p -> q meets the axis-aligned box ((x0, y0, z0), (x1, y1, z1)) grown by
    `tol` (slab test)."""
    lo, hi = box
    t0, t1 = 0.0, 1.0
    for a in range(3):
        d = q[a] - p[a]
        b0, b1 = lo[a] - tol, hi[a] + tol
        if abs(d) < 1e-15:
            if p[a] < b0 or p[a] > b1:
                return False
            continue
        u0, u1 = (b0 - p[a]) / d, (b1 - p[a]) / d
        if u0 > u1:
            u0, u1 = u1, u0
        t0, t1 = max(t0, u0), min(t1, u1)
        if t0 > t1:
            return False
    return True


def weighted_median(values, weights):
    """The value at which the running weight (values sorted ascending) first reaches half the total."""
    if not values:
        raise ValueError("weighted_median of nothing")
    pairs = sorted(zip(values, weights))
    half = sum(w for _, w in pairs) / 2
    run = 0.0
    for v, w in pairs:
        run += w
        if run >= half:
            return v
    return pairs[-1][0]


# --- uvs ---

def box_uv(m, tile_m):
    """Per-face-corner uvs from world coordinates: each face takes the two axes across its
    dominant normal axis ((y,z) for x faces, (x,z) for y faces, (x,y) for z faces) divided by tile_m.
    Apply after placement so tiling is continuous across pieces."""
    uvs = []
    for i, f in enumerate(m.faces):
        n = face_normal(m, i)
        ax = max(range(3), key=lambda a: abs(n[a]))
        ua, va = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[ax]
        uvs.append([(m.verts[k][ua] / tile_m, m.verts[k][va] / tile_m) for k in f])
    return _copy(m, uvs=uvs)


# --- three.js conversion ---

def _neg(v):
    """-v without producing a negative zero (keeps JSON output clean)."""
    return 0.0 if v == 0 else -v


def to_three(p):
    x, y, z = p
    return (x, z, _neg(y))


def box_to_three(lo, hi):
    """Axis-aligned box (min, max) in Blender axes -> (min3, max3) in three.js axes."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    return (x0, z0, _neg(y1)), (x1, z1, _neg(y0))


def footprint_to_three(fp):
    """Footprint (x0, x1, y0, y1) in Blender axes -> {"x0","x1","z0","z1"} in three.js axes; a fifth
    value (the top, Blender z) becomes "top" (three.js y), and a sixth non-zero value becomes
    "bottom" (for elevated slabs/parapets that can be walked under)."""
    x0, x1, y0, y1, *rest = fp
    out = {"x0": x0, "x1": x1, "z0": _neg(y1), "z1": _neg(y0)}
    if rest:
        out["top"] = rest[0]
    if len(rest) > 1 and rest[1] != 0:
        out["bottom"] = rest[1]
    return out
