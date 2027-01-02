"""Church model, manifest and composition helpers (pure Python, stdlib only).

A church definition builds meshes in Blender axes (x east, y north, z up, metres) with the
church-local origin at the centre of the west door threshold at floor level; the nave runs
toward +x. `manifest()` converts everything to three.js church-local axes (geom.to_three).
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field

import kit
from geom import Mesh, area, bounds, box_to_three, face_normal, footprint_to_three, rotate_z, signed_volume, to_three, translate

LANTERN_OFF = 0.45  # a portal lantern's flame stands this far off the wall it hangs on
COLLIDE_BELOW = 2.0  # add(): meshes starting below this height get their footprint as a collider


@dataclass
class Window:
    id: str
    corners: list  # 4 (x, y, z) corners of the opening's bounding rectangle on the inner face,
    #               counter-clockwise seen from inside
    inward: tuple  # unit normal pointing into the church
    glass: str  # "clear" | "stained"
    seed: int
    shape: str  # arch kind of the opening
    panel: str = ""  # optional image asset (assets/cc0, kind "image") set into the stained glass
    style: str = ""  # stained glass drawn another way: "slab" (slab_glass.py, the modern period)


@dataclass
class Church:
    id: str
    era: int
    meshes: list = field(default_factory=list)
    colliders: list = field(default_factory=list)  # (x0, x1, y0, y1): a wall of any height, or
    #                                                (x0, x1, y0, y1, top): a box whose upper face is at top
    #                                                (the page steps onto one low enough; stairs)
    interiors: list = field(default_factory=list)  # ((x0, y0, z0), (x1, y1, z1))
    windows: list = field(default_factory=list)
    door: tuple = (0.0, 0.0, 0.0)  # (x, y, width): the main (west) door, its way in is +x
    side_doors: list = field(default_factory=list)  # (x, y, width, (ix, iy)): other doorways, each with
    #                                                 the unit plan direction into the church (axis-aligned)
    light_zone: object = None  # (centroid, normal) of a face -> the name of its light zone: every material is baked
    #                            as one object per zone, each with its own sharpness (None: one object, as ever)
    light_density: dict = field(default_factory=dict)  # zone -> lightmap texels per metre
    rooms: list = field(default_factory=list)  # parts with their own brightness (a crypt), for the eye's adaptation:
    #                                            (name, [(min, max)], [(min, max, (ix, iy))]): boxes, and the
    #                                            openings into them with the plan direction in
    panel: tuple = (0.0, 0.0, 0.0)
    candles: list = field(default_factory=list)  # (x, y, z): wax candle and PointLight in the page
    lamps: list = field(default_factory=list)  # (x, y, z): flame and halo only, no PointLight
    lanterns: list = field(default_factory=list)  # (x, y, z, (wx, wy)): a lantern's flame by a portal and
    #                                               the unit plan direction from it to the wall it hangs
    #                                               on; lit at night only (baked), drawn by the page
    electric: list = field(default_factory=list)  # (x, y, z, candelas): an electric lamp's light inside its glass
    #                                               (mesh material `electric_glass`), on at night only (baked);
    #                                               such a church's lanterns are round glass lamps
    electric_glass: str = ""
    marks: dict = field(default_factory=dict)  # tag -> [(min, max)]: label boxes of things whose own mesh box would
    #                                            not do (painted walls, one mesh of many hanging lamps)
    night: bool = False  # a --full-light build also bakes the night light sets (build_church.py)
    sanctuary: list | None = None  # (x, y): points the clergy walk around (weathering's trodden floor);
    #                               None: the candles higher than 0.8 m (the altar's), or all candles
    sculpture: list = field(default_factory=list)  # names of the scanned figures used (assets/sculpture)
    artwork: dict = field(default_factory=dict)  # material -> repo-relative image used as its colour
    #                                              map instead of a textures.py recipe (an atlas of
    #                                              public-domain artworks; build_church.py embeds it)

    def night_lanterns(self, *pairs):
        """Give the church a baked night with a pair of lanterns per (wall face x, y off the axis, flame
        height): on a west-facing wall, one on each side of a portal on the axis."""
        self.lanterns = [(x - LANTERN_OFF, s * y, z, (1.0, 0.0)) for x, y, z in pairs for s in (1, -1)]
        self.night = True

    def add(self, mesh, collide=True):
        """Add a mesh; if `collide` and it starts below 2 m, its footprint becomes a collider with the
        mesh's top as its height."""
        self.meshes.append(mesh)
        if collide:
            (x0, y0, z0), (x1, y1, z1) = bounds(mesh)
            if z0 < COLLIDE_BELOW:
                self.colliders.append((x0, x1, y0, y1, z1))

    def sanctuary_points(self):
        """(x, y) points the clergy walk around, for weathering's trodden floor: `sanctuary` when set,
        else the candles higher than 0.8 m (the altar's), else all candles."""
        if self.sanctuary is not None:
            return [(float(p[0]), float(p[1])) for p in self.sanctuary]
        return [(p[0], p[1]) for p in self.candles if p[2] > 0.8] or [(p[0], p[1]) for p in self.candles]

    @property
    def quiz(self):
        """tag -> list of (min, max): one box per tagged mesh, in mesh order, then the marks."""
        out = {}
        for m in self.meshes:
            if m.tag is not None:
                out.setdefault(m.tag, []).append(bounds(m))
        for tag, boxes in self.marks.items():
            out.setdefault(tag, []).extend(boxes)
        return out


# --- manifest ---

def _r(v):
    """Round to 0.1 mm for the manifest; never emit -0.0."""
    return round(float(v), 4) + 0.0


def _pt(p):
    return [_r(v) for v in to_three(p)]


def _box(lo, hi):
    a, b = box_to_three(lo, hi)
    return {"min": [_r(v) for v in a], "max": [_r(v) for v in b]}


def _window(w):
    """A window's manifest entry. `panel` and `panelSha` (the image asset and its derivative's sha256,
    so a new crop makes the church stale) only when the window has a panel, so other churches keep
    their manifests and `source` hashes."""
    out = {"id": w.id, "corners": [_pt(p) for p in w.corners], "inward": _pt(w.inward),
           "glass": w.glass, "shape": w.shape}
    if w.panel:
        import os
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import cc0  # tools/cc0.py
        out["panel"] = w.panel
        out["panelSha"] = cc0.image_sha(w.panel)
    if w.style:
        out["style"] = w.style
    return out


def _file_sha(path):
    """sha256 of a repo-relative file (an artwork image: a new image makes its church stale)."""
    import os
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    with open(os.path.join(root, path), "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def manifest(church):
    """Everything Task 7 needs, in three.js church-local axes. `lamps` (flame-only lights: rood lights,
    hanging lamps), `artwork` (the sha256 of each artwork image, material -> sha) and `sideDoors` (doorways other than the main door, each with its `inward`
    direction, for the exposure blend), `lanterns` (portal lanterns, lit at night), `electric` (electric lamps, on at night) and `night` (the
    night's light, fulllight.night_record) are written only when the church has any, so a church without
    them keeps the manifest, and so the `source` hash, it had before the keys existed."""
    bs = [bounds(m) for m in church.meshes]
    lo = tuple(min(b[0][a] for b in bs) for a in range(3))
    hi = tuple(max(b[1][a] for b in bs) for a in range(3))
    dx, dy, width = church.door
    out = {
        "id": church.id,
        "era": church.era,
        "door": {"x": _r(dx), "z": _r(-dy), "width": _r(width)},
        "bounds": _box(lo, hi),
        "colliders": [{k: _r(v) for k, v in footprint_to_three(c).items()} for c in church.colliders],
        "interiors": [_box(a, b) for a, b in church.interiors],
        "windows": [_window(w) for w in church.windows],
        "quiz": [{"id": tag, **_box(*b)} for tag, boxes in sorted(church.quiz.items()) for b in boxes],
        "panel": _pt(church.panel),
        "candles": [_pt(p) for p in church.candles],
    }
    if church.rooms:
        out["rooms"] = [{"id": name, "interiors": [_box(*b) for b in boxes],
                         "openings": [{**_box(lo, hi), "inward": _pt((ix, iy, 0.0))} for lo, hi, (ix, iy) in openings]}
                        for name, boxes, openings in church.rooms]
    if church.lamps:
        out["lamps"] = [_pt(p) for p in church.lamps]
    if church.artwork:
        out["artwork"] = {mat: _file_sha(path) for mat, path in sorted(church.artwork.items())}
    if church.sculpture:
        import statuary
        out["sculpture"] = {name: statuary.sha(name) for name in sorted(set(church.sculpture))}
    if church.lanterns:
        out["lanterns"] = [{"at": _pt((x, y, z)), "wall": _pt((wx, wy, 0.0))} for x, y, z, (wx, wy) in church.lanterns]
    if church.electric:
        import fulllight
        out["electric"] = {"color": list(fulllight.NIGHT_ELECTRIC_COLOR), "glass": church.electric_glass,
                           "lamps": [{"at": _pt(p[:3]), "candelas": _r(p[3])} for p in church.electric]}
    if church.night:
        import fulllight  # the night's light is part of the source: changing it makes the church stale
        out["night"] = fulllight.night_record()
    if church.side_doors:
        out["sideDoors"] = [{"x": _r(x), "z": _r(-y), "width": _r(width), "inward": _pt((ix, iy, 0.0))}
                            for x, y, width, (ix, iy) in church.side_doors]
    return out


def source_hash(man):
    """sha256 of a `manifest()` dict; build_church.py records it as the manifest's `source`."""
    return hashlib.sha256(json.dumps(man, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


# --- painted interiors ---

def _face_centroid(m, f):
    """Area-weighted centroid of a planar convex face (fan triangulation)."""
    p0 = m.verts[f[0]]
    acc, total = [0.0, 0.0, 0.0], 0.0
    for k in range(1, len(f) - 1):
        p1, p2 = m.verts[f[k]], m.verts[f[k + 1]]
        e1 = [p1[a] - p0[a] for a in range(3)]
        e2 = [p2[a] - p0[a] for a in range(3)]
        cr = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        w = math.sqrt(sum(c * c for c in cr))
        for a in range(3):
            acc[a] += w * (p0[a] + p1[a] + p2[a]) / 3
        total += w
    if total == 0:
        return tuple(sum(m.verts[k][a] for k in f) / len(f) for a in range(3))
    return tuple(c / total for c in acc)


def _subset(m, idx, material):
    remap, verts, faces = {}, [], []
    for i in idx:
        out = []
        for k in m.faces[i]:
            if k not in remap:
                remap[k] = len(verts)
                verts.append(m.verts[k])
            out.append(remap[k])
        faces.append(tuple(out))
    uvs = None if m.uvs is None else [list(m.uvs[i]) for i in idx]
    return Mesh(verts, faces, material, m.tag, uvs)


def cut(m, axis, at):
    """`m` with every face that crosses the plane axis = at (0 x, 1 y, 2 z) divided there, for a wall whose
    faces belong to two rooms or to a room and the outside: interior_split decides face by face. Convex or
    not, a face must cross the plane twice at most. The mesh stays closed (neighbours share the new points)."""
    verts, faces, new = list(m.verts), [], {}
    uvs = None if m.uvs is None else []

    def crossing(i, j):
        key = (min(i, j), max(i, j))
        if key not in new:
            p, q = verts[key[0]], verts[key[1]]
            t = (at - p[axis]) / (q[axis] - p[axis])
            r = [a + (b - a) * t for a, b in zip(p, q)]
            r[axis] = at
            new[key] = len(verts)
            verts.append(tuple(r))
        return new[key]

    def add(corners):
        faces.append(tuple(k for k, _ in corners))
        if uvs is not None:
            uvs.append([uv for _, uv in corners])

    for i, f in enumerate(m.faces):
        uv = [None] * len(f) if m.uvs is None else m.uvs[i]
        side = [0 if abs(verts[k][axis] - at) < 1e-6 else (1 if verts[k][axis] > at else -1) for k in f]
        if not (1 in side and -1 in side):
            add(list(zip(f, uv)))
            continue
        low, high, crossed = [], [], 0
        for n, k in enumerate(f):
            n2 = (n + 1) % len(f)
            k2, s, s2 = f[n2], side[n], side[n2]
            if s <= 0:
                low.append((k, uv[n]))
            if s >= 0:
                high.append((k, uv[n]))
            crossed += s == 0
            if s * s2 < 0:
                t = (at - verts[k][axis]) / (verts[k2][axis] - verts[k][axis])
                c = (crossing(k, k2), None if uvs is None else tuple(a + (b - a) * t for a, b in zip(uv[n], uv[n2])))
                low.append(c)
                high.append(c)
                crossed += 1
        if crossed != 2:
            raise ValueError(f"cut: a face meets the plane at {crossed} points")
        add(low)
        add(high)
    return Mesh(verts, faces, m.material, m.tag, uvs)


def interior_split(meshes, interiors, mapping, tol=0.05, inside=None):
    """Faces whose centroid lies inside any interior box (expanded by `tol`) take
    mapping[mesh.material]; a mesh with faces on both sides is split into two meshes (outside
    faces keep the material). Meshes whose material is not in `mapping` pass through unchanged.
    Tags and per-face uvs carry over. The two pieces of a split mesh are open shells that
    together form the original closed surface. `inside`, a predicate on a point (x, y, z),
    replaces the boxes (for round rooms, where a box reaches through the wall)."""
    boxes = [tuple(a - tol for a in lo) + tuple(b + tol for b in hi) for lo, hi in interiors]

    def is_in(p):
        if inside is not None:
            return inside(p)
        return any(b[0] <= p[0] <= b[3] and b[1] <= p[1] <= b[4] and b[2] <= p[2] <= b[5] for b in boxes)

    out = []
    for m in meshes:
        new = mapping.get(m.material)
        if new is None:
            out.append(m)
            continue
        flags = [is_in(_face_centroid(m, f)) for f in m.faces]
        ins = [i for i, f in enumerate(flags) if f]
        outs = [i for i, f in enumerate(flags) if not f]
        if not ins:
            out.append(m)
        elif not outs:
            out.append(Mesh(list(m.verts), list(m.faces), new, m.tag, None if m.uvs is None else [list(u) for u in m.uvs]))
        else:
            out.append(_subset(m, outs, m.material))
            out.append(_subset(m, ins, new))
    return out


def split_zones(meshes, zone, min_area=60.0):
    """zone name -> meshes: the faces of `meshes` by zone(centroid, normal). Tags and uvs carry over."""
    out = {}
    for m in meshes:
        groups = {}
        for i, f in enumerate(m.faces):
            groups.setdefault(zone(_face_centroid(m, f), face_normal(m, i)), []).append(i)
        for name, idx in groups.items():
            out.setdefault(name, []).append(m if len(groups) == 1 else _subset(m, idx, m.material))
    # a zone of a few square metres is not worth a map of its own: it joins the material's largest
    size = {name: sum(area(m) for m in ms) for name, ms in out.items()}
    main = max(sorted(size), key=size.get)
    for name in [n for n in size if n != main and size[n] < min_area]:
        out[main].extend(out.pop(name))
    return out


def repaint(meshes, pick):
    """Faces take the material pick(mesh, centroid, normal) names (None keeps the mesh's own); a mesh with
    several is split like in interior_split. Tags and uvs carry over."""
    out = []
    for m in meshes:
        groups = {}
        for i, f in enumerate(m.faces):
            groups.setdefault(pick(m, _face_centroid(m, f), face_normal(m, i)) or m.material, []).append(i)
        if len(groups) == 1:
            (mat, _), = groups.items()
            out.append(m if mat == m.material else Mesh(list(m.verts), list(m.faces), mat, m.tag, None if m.uvs is None else [list(u) for u in m.uvs]))
        else:
            out.extend(_subset(m, idx, mat) for mat, idx in sorted(groups.items()))
    return out


# --- composition helpers ---

def place(m, deg, origin):
    """Rotate counter-clockwise by `deg` about the origin (seen from above), then move to `origin`."""
    return translate(rotate_z(m, deg), *origin)


def place_point(p, deg, origin):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (origin[0] + c * p[0] - s * p[1], origin[1] + s * p[0] + c * p[1], origin[2] + p[2])


def _place_footprint(fp, deg, origin):
    x0, x1, y0, y1 = fp
    pts = [place_point((x, y, 0), deg, origin) for x in (x0, x1) for y in (y0, y1)]
    clean = [(round(p[0], 9) + 0.0, round(p[1], 9) + 0.0) for p in pts]
    xs, ys = [p[0] for p in clean], [p[1] for p in clean]
    return (min(xs), max(xs), min(ys), max(ys))


def placed_wall(length, height, thickness, openings, material, deg, origin, n=12):
    """kit.wall placed with `place`, plus its door-split footprints (bounding boxes after the
    rotation, exact for multiples of 90 degrees). With deg=0 the front face (local y=0) faces -y;
    with deg=90 the wall runs +y from origin and the front face is at x=origin.x facing +x."""
    m = place(kit.wall(length, height, thickness, openings, material, n=n), deg, origin)
    fps = [_place_footprint(fp, deg, origin) for fp in kit.wall_footprint(length, thickness, openings)]
    return m, fps


def _fix_orientation(b, material, tag=None):
    m = b.mesh(material, tag)
    if signed_volume(m) < 0:
        m.faces = [tuple(reversed(f)) for f in m.faces]
    return m


def extrude(poly, axis, d0, d1, material, tag=None):
    """Prism from a convex polygon (list of 2D points, either winding) swept along `axis` from
    d0 to d1. The 2D coordinates are (y, z) for axis "x", (x, z) for "y" and (x, y) for "z"."""
    def p3(u, v, d):
        return {"x": (d, u, v), "y": (u, d, v), "z": (u, v, d)}[axis]
    b = kit.Builder()
    k = len(poly)
    b.face([p3(u, v, d0) for u, v in poly])
    b.face([p3(u, v, d1) for u, v in reversed(poly)])
    for i in range(k):
        (u0, v0), (u1, v1) = poly[i], poly[(i + 1) % k]
        b.face((p3(u0, v0, d0), p3(u0, v0, d1), p3(u1, v1, d1), p3(u1, v1, d0)))
    return _fix_orientation(b, material, tag)


def half_lathe(profile, segments, material, center=(0, 0), span=(-math.pi / 2, math.pi / 2)):
    """Revolve a closed convex profile of (r, z) points (either winding) about the vertical
    axis through `center` over the half turn facing +x (angles -90 to 90 degrees), with flat
    end caps in the plane x = center.x. Points with r = 0 become shared pole vertices.
    A half-cone roof slab over an apse is a parallelogram profile. `span` (radians from +x,
    toward +y) revolves over part of that half turn instead, capped at its ends."""
    if segments < 2:
        raise ValueError(f"half_lathe needs segments >= 2, got {segments}")
    area2 = sum(r0 * z1 - r1 * z0 for (r0, z0), (r1, z1) in zip(profile, profile[1:] + profile[:1]))
    prof = list(profile) if area2 > 0 else list(reversed(profile))
    cx, cy = center
    a0, a1 = span
    if not -math.pi / 2 <= a0 < a1 <= math.pi / 2:
        raise ValueError(f"half_lathe: span {span} is not inside the half turn")
    angs = [a0 + (a1 - a0) * i / segments for i in range(segments + 1)]

    def p(j, i):
        r, z = prof[j]
        a = angs[i]
        x = 0.0 if abs(a) == math.pi / 2 else r * math.cos(a)
        return (cx + x, cy + r * math.sin(a), z)

    b = kit.Builder()
    k = len(prof)
    for i in range(segments):
        for j in range(k):
            jn = (j + 1) % k
            b.face((p(j, i), p(j, i + 1), p(jn, i + 1), p(jn, i)))
    b.face([p(j, 0) for j in range(k)])
    b.face([p(j, segments) for j in reversed(range(k))])
    return _fix_orientation(b, material)


def opening_outline(op, n=12):
    """(u, z) polygon of an opening, counter-clockwise, sampled as kit.wall samples it."""
    if op.kind == "circle":
        r = op.width / 2
        mid = op.u0 + r
        c = kit.arch_curve("round", op.width, r, n)
        bot = [(mid + u, op.spring - z) for u, z in c]
        top = [(mid + u, op.spring + z) for u, z in reversed(c)]
        return bot[:-1] + top[:-1]
    rise = kit.default_rise(op.kind, op.width) if op.rise is None else op.rise
    mid = op.u0 + op.width / 2
    c = kit.arch_curve(op.kind, op.width, rise, 2 if op.kind == "rect" else n)
    return [(op.u0, float(op.sill)), (op.u0 + op.width, float(op.sill))] + \
        [(mid + u, op.spring + z) for u, z in reversed(c)]


def opening_top(op):
    if op.kind == "circle":
        return op.spring + op.width / 2
    return op.spring + (kit.default_rise(op.kind, op.width) if op.rise is None else op.rise)


PANE_T = 0.04  # glass pane thickness, centred in the wall
PANE_INSET = 0.005  # pane edges stand this far inside the reveals


def opening_window(wid, op, thickness, deg, origin, inner, glass="clear", seed=0, n=12, panel=""):
    """Window record and glass pane for an opening of a wall placed with `place(.., deg, origin)`.
    `inner` names the wall face toward the church: "front" (local y=0) or "back" (local y=thickness).
    Corners: the opening's bounding rectangle on that face, counter-clockwise seen from inside."""
    if inner not in ("front", "back"):
        raise ValueError(f"inner must be 'front' or 'back', not {inner!r}")
    bot = op.spring - op.width / 2 if op.kind == "circle" else op.sill
    top = opening_top(op)
    a, b = op.u0, op.u0 + op.width
    if inner == "front":
        local = [(a, 0.0, bot), (b, 0.0, bot), (b, 0.0, top), (a, 0.0, top)]
        normal = (0.0, -1.0, 0.0)
    else:
        local = [(b, thickness, bot), (a, thickness, bot), (a, thickness, top), (b, thickness, top)]
        normal = (0.0, 1.0, 0.0)
    corners = [place_point(p, deg, origin) for p in local]
    nx, ny, _ = place_point(normal, deg, (0.0, 0.0, 0.0))
    inward = (round(nx, 12) + 0.0, round(ny, 12) + 0.0, 0.0)
    poly = opening_outline(op, n)
    cu = sum(u for u, _ in poly) / len(poly)
    cz = sum(z for _, z in poly) / len(poly)

    def shrink(u, z):
        du, dz = u - cu, z - cz
        d = math.hypot(du, dz) or 1.0
        return (u - PANE_INSET * du / d, z - PANE_INSET * dz / d)

    if getattr(op, "splay", 0.0) > 0:
        py = thickness - 0.14 if inner == "front" else 0.14
    else:
        py = thickness / 2
    pane = extrude([shrink(u, z) for u, z in poly], "y", py - PANE_T / 2,
                   py + PANE_T / 2, "glass_" + glass)
    return Window(wid, corners, inward, glass, seed, op.kind, panel), place(pane, deg, origin)


def mirror_window(w, wid):
    """Mirror a window across y=0. Mirroring swaps left and right, so the corners are re-ordered
    [c1, c0, c3, c2]: still counter-clockwise from inside with corner 0 at the bottom left and corner 3
    above it, the order the glass texture and pane uvs rely on."""
    c0, c1, c2, c3 = w.corners
    return Window(wid, [(x, -y + 0.0, z) for x, y, z in (c1, c0, c3, c2)],
                  (w.inward[0], -w.inward[1] + 0.0, w.inward[2]), w.glass, w.seed, w.shape, w.panel)


def mirror_footprint(fp):
    x0, x1, y0, y1, *top = fp
    return (x0, x1, -y1 + 0.0, -y0 + 0.0, *top)
