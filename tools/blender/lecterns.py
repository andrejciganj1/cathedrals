"""The lectern of each period (pure Python, stdlib only): the reading stand outside a church's west
door that holds the period's book (src/world/book.js). Built by tools/blender/build_lectern.py into
models/lecterns/<period>.glb and <period>.json; research/topics/lecterns.md says what each form rests on.

Blender axes in metres, the origin on the ground at the lectern's centre: x east, y north, z up. The
reader stands on the west side (-x) facing east; the desk slopes up toward +x by `tilt`. Every
design returns a Lectern: its meshes, the desk (the centre of the desk's top face, where the book
lies, and its tilt) and the footprint (a floor-plan box for the walking collider).
"""
from __future__ import annotations

import hashlib
import math
import os
from dataclasses import dataclass, field

import kit
from geom import Mesh, bounds, face_normal, signed_volume, translate

TAU = 2 * math.pi


@dataclass
class Lectern:
    meshes: list
    desk: tuple  # (x, y, z) centre of the desk's top face, Blender axes
    tilt: float  # radians, the desk rising toward +x
    desk_size: tuple  # (along the slope, across)
    footprint: tuple = None  # (x0, x1, y0, y1), set by finish()
    notes: dict = field(default_factory=dict)


# Materials: name -> (texture generator in textures.py, its arguments, normal strength, roughness,
# metalness, double sided, uv tile in metres). build_lectern.py makes them; they are the lecterns' own
# (not textures.RECIPES, so changing one does not make the churches stale).
MATERIALS = {
    "lectern_marble": ("marble", {"seed": 61, "size": 512, "tone": (226, 222, 212), "vein": (140, 140, 142), "bands": 3}, 1.0, 0.45, 0.0, False, 0.8),
    "lectern_limestone": ("marble", {"seed": 62, "size": 512, "tone": (214, 202, 176), "vein": (184, 170, 142), "bands": 2, "wander": 2.4, "width": 0.2}, 1.6, 0.85, 0.0, False, 0.9),
    "lectern_limestone_rom": ("marble", {"seed": 63, "size": 512, "tone": (182, 168, 142), "vein": (160, 146, 120), "bands": 2, "wander": 2.6, "width": 0.22}, 1.8, 0.9, 0.0, False, 0.9),
    # carved and inlaid faces, on their own uvs (build_lectern.relief): (pattern, the face's width and
    # height in metres, the generator and arguments of the stone, wood or metal they are cut in)
    "lectern_ambo_front": ("relief", {"pattern": "ambo_front", "size": 1024, "width": 1.257, "height": 0.8,
                                      "base": ("marble", {"seed": 72, "size": 1024, "tone": (233, 229, 220), "vein": (150, 150, 152), "bands": 3})}, 3.0, 0.45, 0.0, False, None),
    "lectern_ambo_side": ("relief", {"pattern": "ambo_side", "size": 512, "width": 0.5, "height": 0.8,
                                     "base": ("marble", {"seed": 73, "size": 512, "tone": (233, 229, 220), "vein": (150, 150, 152), "bands": 3})},
                          3.0, 0.45, 0.0, False, None),
    "lectern_vine_side": ("relief", {"pattern": "vine_side", "size": 512, "width": 0.5, "height": 0.37,
                                     "base": ("marble", {"seed": 74, "size": 512, "tone": (182, 168, 142), "vein": (160, 146, 120), "bands": 2, "wander": 2.6, "width": 0.22})}, 4.0, 0.9, 0.0, False, None),
    "lectern_vine_front": ("relief", {"pattern": "vine_front", "size": 512, "width": 0.66, "height": 0.145,
                                      "base": ("marble", {"seed": 75, "size": 512, "tone": (182, 168, 142), "vein": (160, 146, 120), "bands": 2, "wander": 2.6, "width": 0.22})}, 4.0, 0.9, 0.0, False, None),
    "lectern_brass_wing": ("relief", {"pattern": "wing", "size": 512, "width": 0.45, "height": 0.4,
                                      "base": ("metal", {"seed": 76, "size": 512, "tone": (184, 142, 70)})}, 2.5, 0.38, 0.45, False, None),
    "lectern_intarsia_board": ("relief", {"pattern": "intarsia_board", "size": 512, "width": 0.46, "height": 0.62,
                                          "base": ("planks", {"seed": 77, "size": 512, "boards": 2, "tone": (90, 60, 39), "gap": 0.3, "scan": "wood_planks", "highpass": 8, "rotate": True})}, 0.6, 0.5, 0.0, False, None),
    "lectern_intarsia_end": ("relief", {"pattern": "intarsia_end", "size": 512, "width": 0.8, "height": 0.23,
                                        "base": ("planks", {"seed": 78, "size": 512, "boards": 2, "tone": (90, 60, 39), "gap": 0.3, "scan": "wood_planks", "highpass": 8, "rotate": True})}, 0.6, 0.5, 0.0, False, None),
    # the modern ambo: board-marked concrete and pale wood
    "lectern_concrete": ("board_concrete", {"seed": 79, "size": 512, "boards": 14}, 1.6, 0.9, 0.0, False, 1.2),
    "lectern_ash": ("planks", {"seed": 80, "size": 512, "boards": 3, "tone": (176, 126, 78), "gap": 0.4, "scan": "wood_planks", "highpass": 8, "rotate": True}, 1.6, 0.55, 0.0, False, 0.6),
    "lectern_oak_dutch": ("planks", {"seed": 81, "size": 512, "boards": 3, "tone": (150, 106, 64), "gap": 0.4, "scan": "wood_planks", "highpass": 8, "rotate": True}, 1.8, 0.6, 0.0, False, 0.6),
    "lectern_mahogany": ("planks", {"seed": 82, "size": 512, "boards": 2, "tone": (112, 56, 36), "gap": 0.2, "scan": "wood_planks", "highpass": 8, "rotate": True}, 1.0, 0.4, 0.0, False, 0.6),
    "lectern_oak": ("planks", {"seed": 64, "size": 512, "boards": 3, "tone": (118, 82, 50), "gap": 0.5, "scan": "wood_planks", "highpass": 8, "rotate": True}, 2.0, 0.7, 0.0, False, 0.6),
    "lectern_walnut": ("planks", {"seed": 65, "size": 512, "boards": 3, "tone": (82, 54, 34), "gap": 0.4, "scan": "wood_planks", "highpass": 8, "rotate": True}, 1.6, 0.5, 0.0, False, 0.6),
    # metals stay half metallic: the page has no environment map, so a full metal shows only the sun
    "lectern_brass": ("metal", {"seed": 66, "size": 256, "tone": (184, 142, 70)}, 0.8, 0.38, 0.45, False, 0.5),
    "lectern_gilt": ("metal", {"seed": 67, "size": 256, "tone": (206, 164, 82)}, 0.6, 0.32, 0.5, False, 0.5),
    # silk cloths in a woven diaper (textures.diaper): crimson with gold lozenges; gold with red roundels
    "lectern_cloth_byzantine": ("diaper", {"seed": 68, "size": 512, "field": (118, 24, 32), "motif": (176, 128, 58),
                                           "accent": (196, 160, 96), "cells": 16, "shape": "lozenge"}, 1.0, 0.75, 0.0, True, 0.7),
    "lectern_cloth_rus": ("diaper", {"seed": 69, "size": 512, "field": (176, 132, 54), "motif": (124, 40, 30),
                                     "accent": (150, 108, 46), "cells": 16, "shape": "roundel"}, 1.0, 0.6, 0.2, True, 0.7),
    "lectern_braid": ("metal", {"seed": 70, "size": 256, "tone": (214, 172, 84)}, 0.8, 0.45, 0.35, True, 0.2),
    # the carved interlace panel (build_lectern.interlace), on the panel's own uvs: (width, height) in metres
    "lectern_interlace": ("interlace", {"size": 512, "width": 0.46, "height": 0.62}, 4.0, 0.85, 0.0, False, None),
}


# --- small helpers -------------------------------------------------------------------------------

def _map(m, f, flip=False):
    """A copy of mesh m with every vertex mapped by f; flip reverses the faces (for a mirror)."""
    faces = [tuple(reversed(fc)) for fc in m.faces] if flip else [tuple(fc) for fc in m.faces]
    uvs = None if m.uvs is None else [list(reversed(u)) if flip else list(u) for u in m.uvs]
    return Mesh([f(*v) for v in m.verts], faces, m.material, m.tag, uvs)


def rotate_y(m, ang, origin=(0, 0, 0)):
    """Turn about an axis parallel to y through origin; a positive angle lifts +x (x toward z)."""
    ox, oy, oz = origin
    c, s = math.cos(ang), math.sin(ang)
    return _map(m, lambda x, y, z: (ox + (x - ox) * c - (z - oz) * s, y, oz + (x - ox) * s + (z - oz) * c))


def rotate_x(m, ang, origin=(0, 0, 0)):
    """Turn about an axis parallel to x; a positive angle turns +y toward +z."""
    ox, oy, oz = origin
    c, s = math.cos(ang), math.sin(ang)
    return _map(m, lambda x, y, z: (x, oy + (y - oy) * c - (z - oz) * s, oz + (y - oy) * s + (z - oz) * c))


def rotate_z(m, ang, origin=(0, 0, 0)):
    ox, oy, oz = origin
    c, s = math.cos(ang), math.sin(ang)
    return _map(m, lambda x, y, z: (ox + (x - ox) * c - (y - oy) * s, oy + (x - ox) * s + (y - oy) * c, z))


def scale(m, sx, sy, sz):
    return _map(m, lambda x, y, z: (x * sx, y * sy, z * sz), flip=(sx * sy * sz) < 0)


def sphere(r, center, material, segments=16, rings=10):
    prof = [(r * math.sin(math.pi * i / rings), -r * math.cos(math.pi * i / rings)) for i in range(rings + 1)]
    return translate(kit.lathe(prof, segments, material), *center)


def disc(r, z0, z1, material, segments=24, center=(0, 0)):
    return kit.lathe([(0, z0), (r, z0), (r, z1), (0, z1)], segments, material, center)


def square_lathe(profile, material):
    """A lathe of four sides turned 45 degrees: square mouldings whose half-width is the profile's r."""
    return rotate_z(kit.lathe([(r * math.sqrt(2), z) for r, z in profile], 4, material), math.pi / 4)


def prism(poly, y0, y1, material):
    """A convex (x, z) polygon extruded along y from y0 to y1."""
    b = kit.Builder()
    k = len(poly)
    area2 = sum(x0 * z1 - x1 * z0 for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1]))
    pts = list(poly) if area2 > 0 else list(reversed(poly))  # counter-clockwise in (x, z): normal -y
    b.face([(x, y0, z) for x, z in pts])
    b.face([(x, y1, z) for x, z in reversed(pts)])
    for i in range(k):
        (xa, za), (xb, zb) = pts[i], pts[(i + 1) % k]
        b.face(((xa, y0, za), (xa, y1, za), (xb, y1, zb), (xb, y0, zb)))
    return b.mesh(material)


def plate(poly, t, material):
    """A convex (x, y) polygon as a slab from z = 0 up to z = t."""
    b = kit.Builder()
    area2 = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))
    pts = list(poly) if area2 > 0 else list(reversed(poly))
    b.face([(x, y, t) for x, y in pts])
    b.face([(x, y, 0.0) for x, y in reversed(pts)])
    k = len(pts)
    for i in range(k):
        (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % k]
        b.face(((xa, ya, 0.0), (xb, yb, 0.0), (xb, yb, t), (xa, ya, t)))
    return b.mesh(material)


def on_desk(m, h, tilt, x0=0.0):
    """Place a mesh built in the desk's own frame (x up the slope, y across, z out of the desk's top
    face, origin at the top face's centre) onto a desk whose top centre is at (x0, 0, h)."""
    return translate(rotate_y(m, tilt), x0, 0, h)


def desk(h, tilt, depth, width, thick, material, ledge=0.03, x0=0.0):
    """The sloping desk: a slab whose top face centre is (0, 0, h), rising toward +x, with a ledge
    along its lower (west) edge that the book rests against."""
    slab = translate(kit.box(-depth / 2, depth / 2, -width / 2, width / 2, -thick, 0, material), 0, 0, 0)
    lip = kit.box(-depth / 2, -depth / 2 + 0.025, -width / 2, width / 2, -0.01, ledge, material)
    return [on_desk(slab, h, tilt, x0), on_desk(lip, h, tilt, x0)]


def cushion(r, side, h, material, n=32):
    """A cushion capital: round (radius r) at the bottom, square (side) at the top, its four faces
    rounding down into the shaft."""
    b = kit.Builder()
    rings = 6
    def sq(a):  # a point on the square's outline at angle a
        c, s = math.cos(a), math.sin(a)
        k = (side / 2) / max(abs(c), abs(s))
        return c * k, s * k
    ang = [TAU * i / n for i in range(n)]
    pts = []
    for j in range(rings + 1):
        t = j / rings
        w = math.sin(t * math.pi / 2)  # quick to widen, then square
        row = []
        for a in ang:
            qx, qy = sq(a)
            row.append(((1 - w) * r * math.cos(a) + w * qx, (1 - w) * r * math.sin(a) + w * qy, h * t))
        pts.append(row)
    b.face(list(reversed([(x, y, 0.0) for x, y, _ in pts[0]])))
    b.face([p for p in pts[-1]])
    for j in range(rings):
        for i in range(n):
            k = (i + 1) % n
            a, c = pts[j], pts[j + 1]
            b.face((a[i], a[k], c[k]))
            b.face((a[i], c[k], c[i]))
    return b.mesh(material)


def finish(lec, margin=0.02):
    """Set the footprint from the meshes' extent below 0.5 m (the part a walker meets)."""
    xs, ys = [], []
    for m in lec.meshes:
        for x, y, z in m.verts:
            if z < 0.5:
                xs.append(x)
                ys.append(y)
    lec.footprint = (min(xs) - margin, max(xs) + margin, min(ys) - margin, max(ys) + margin)
    return lec


# --- the eight lecterns ------------------------------------------------------------------------------

DESK = (0.52, 0.72)  # a desk's size, along the slope and across: an open book of 0.37 x 0.54 m and a margin


def early_christian():
    """A reduced marble ambo standing on the ground (research F7, F10, F13, F14): a plinth; a body whose
    front, toward the reader, is the semicircular parapet of the Ravenna ambos, its curved face carved
    with a Chi-Rho in a ring, its sides with framed rosettes; a cornice; a sloping slab on a wedge."""
    m = "lectern_marble"
    parts = [kit.box(-0.63, 0.43, -0.47, 0.47, 0, 0.12, m)]
    cx, r, xb = -0.15, 0.40, 0.35
    body = translate(plate(d_poly(cx, r, xb, 24), 0.80, m), 0, 0, 0.12)

    def rule(pts, n):
        if abs(n[2]) > 0.5:
            return None
        if n[0] < -1e-6 and abs(n[1]) < 0.9999:  # the curved front
            def uv(p):
                a = math.atan2(p[1], p[0] - cx) % TAU
                return ((a - math.pi / 2) / math.pi, (p[2] - 0.12) / 0.80)
            return "lectern_ambo_front", [uv(p) for p in pts]
        if abs(n[1]) > 0.9999:  # the flat sides
            sgn = 1 if n[1] > 0 else -1
            return "lectern_ambo_side", [((xb - p[0]) / 0.5 if sgn > 0 else (p[0] - cx) / 0.5, (p[2] - 0.12) / 0.80) for p in pts]
        return None

    parts += split_faces(body, rule)
    parts.append(translate(plate(d_poly(cx, r + 0.03, xb + 0.03, 24), 0.06, m), 0, 0, 0.92))
    tilt = math.radians(24)
    depth, width, thick = 0.48, 0.64, 0.05
    h = 1.0 + depth / 2 * math.sin(tilt)  # the front (reader's) edge at 1.0 m
    x0 = -0.08
    parts += desk(h, tilt, depth, width, thick, m, x0=x0)
    parts.append(wedge(h, tilt, x0, 0.2, thick, 0.97, 0.28, m))
    return finish(Lectern(parts, (x0, 0.0, h), tilt, (depth, width)))


def d_poly(cx, r, xb, n):
    """A D-shaped (x, y) outline: a half circle of radius r about (cx, 0) toward -x, closed by a box
    back to x = xb."""
    pts = [(cx + r * math.cos(math.pi / 2 + math.pi * i / n), r * math.sin(math.pi / 2 + math.pi * i / n)) for i in range(n + 1)]
    return pts + [(xb, -r), (xb, r)]


def wedge(h, tilt, x0, half, thick, z_floor, half_y, material):
    """A support under a sloping desk (top centre (x0, 0, h), thickness thick): from z_floor up to the
    desk's underside between local u = -half and +half."""
    c, s = math.cos(tilt), math.sin(tilt)

    def under(u):
        return (x0 + u * c + thick * s, h + u * s - thick * c)

    (xl, zl), (xr, zr) = under(-half), under(half)
    poly = [(xl, z_floor), (xr, z_floor), (xr, zr)]
    if zl > z_floor + 0.002:
        poly.append((xl, zl))
    return prism(poly, -half_y, half_y, material)


def split_faces(m, rule):
    """Splits a closed mesh by face: rule(points, normal) gives (material, uvs) for a face that takes
    its own material and uvs, or None to keep m's material (tiled uvs). Each piece is open (tag "open")."""
    groups = {}
    for i, f in enumerate(m.faces):
        pts = [m.verts[k] for k in f]
        got = rule(pts, face_normal(m, i))
        key, uv = (m.material, None) if got is None else got
        g = groups.setdefault(key, ([], []))
        g[0].append(pts)
        g[1].append(uv)
    out = []
    for mat, (faces, uvs) in groups.items():
        b = kit.Builder()
        kept = []
        for pts, uv in zip(faces, uvs):
            n0 = len(b.faces)
            b.face(pts)
            if len(b.faces) > n0:
                kept.append(uv)
        piece = b.mesh(mat, "open")
        if all(u is not None for u in kept):
            # Builder may drop repeated corners; faces here have none, so the uvs line up
            piece.uvs = [list(u) for u in kept]
        out.append(piece)
    return out


def board(h, tilt, x0, depth, width, thick, material, top_material, ledge=0.03):
    """A desk board (top centre (x0, 0, h), rising toward +x) whose top face takes top_material on uvs
    across the whole board, with a ledge along its lower edge."""
    slab = kit.box(-depth / 2, depth / 2, -width / 2, width / 2, -thick, 0, material)

    def rule(pts, n):
        if n[2] > 0.999:
            return top_material, [((p[0] + depth / 2) / depth, (p[1] + width / 2) / width) for p in pts]
        return None

    pieces = split_faces(slab, rule)
    lip = kit.box(-depth / 2, -depth / 2 + 0.022, -width / 2, width / 2, -0.01, ledge, material)
    return [on_desk(p, h, tilt, x0) for p in pieces + [lip]]


def romanesque():
    """A carved stone desk on five shafts, after the lecterns of Crowle and Norton (research F43 to F45):
    a chamfered plinth, a central and four corner shafts with cushion capitals, an abacus, and a wedge
    whose sunk top lies inside a rim, a vine scroll in relief on its sides and a beast's head on each."""
    m = "lectern_limestone_rom"
    parts = [kit.box(-0.35, 0.35, -0.35, 0.35, 0, 0.12, m),
             translate(kit.tapered_block(0.70, 0.70, 0.64, 0.64, 0.03, m), 0, 0, 0.12)]
    z0, cap_top = 0.15, 0.77
    shafts = [(0.0, 0.0, 0.08, 0.15, 0.12)] + [(sx * 0.22, sy * 0.22, 0.045, 0.095, 0.09) for sx in (-1, 1) for sy in (-1, 1)]
    for x, y, r, side, ch in shafts:
        parts.append(kit.lathe([(0, z0 - 0.01), (r * 1.45, z0 - 0.01), (r * 1.45, z0 + 0.012), (r * 1.2, z0 + 0.03),
                                (r, z0 + 0.045), (0, z0 + 0.045)], 16, m, (x, y)))
        parts.append(kit.lathe([(0, z0 + 0.04), (r, z0 + 0.04), (r, cap_top - ch + 0.005), (0, cap_top - ch + 0.005)], 16, m, (x, y)))
        parts.append(translate(cushion(r, side, ch, m), x, y, cap_top - ch))
    parts.append(kit.box(-0.28, 0.28, -0.28, 0.28, cap_top, cap_top + 0.05, m))
    base = cap_top + 0.05  # 0.82
    front, back, half_x, half_y, sunk = 0.16, 0.37, 0.25, 0.33, 0.015
    block = prism([(-half_x, base), (half_x, base), (half_x, base + back - sunk), (-half_x, base + front - sunk)], -half_y, half_y, m)

    def rule(pts, n):
        if abs(n[1]) > 0.999:
            return "lectern_vine_side", [((p[0] + half_x) / (2 * half_x), (p[2] - base) / 0.37) for p in pts]
        if n[0] < -0.999:
            return "lectern_vine_front", [((half_y - p[1]) / (2 * half_y), (p[2] - base) / (front - sunk)) for p in pts]
        return None

    parts += split_faces(block, rule)
    tilt = math.atan2(back - front, 2 * half_x)
    h = base + (front + back) / 2 - sunk  # the centre of the sunk bed
    length = 2 * half_x / math.cos(tilt)
    rim, out = 0.035, 0.004  # the rim stands a little proud of the block's faces
    for u0, u1, v0, v1 in ((-length / 2 - out, -length / 2 + rim, -half_y - out, half_y + out),
                           (length / 2 - rim, length / 2 + out, -half_y - out, half_y + out),
                           (-length / 2 + rim, length / 2 - rim, -half_y - out, -half_y + rim),
                           (-length / 2 + rim, length / 2 - rim, half_y - rim, half_y + out)):
        parts.append(on_desk(kit.box(u0, u1, v0, v1, -0.012, sunk, m), h, tilt))
    # beasts' heads: a boss with a snout on the front and on each side
    head_z = base + 0.07
    parts.append(sphere(0.034, (-half_x - 0.012, 0, head_z), m, 12, 8))
    parts.append(translate(rotate_y(kit.lathe([(0, 0), (0.02, 0), (0.008, 0.045), (0, 0.046)], 8, m), math.pi / 2), -half_x - 0.03, 0, head_z - 0.006))
    for sy in (-1, 1):
        zc = base + 0.13
        parts.append(sphere(0.034, (0.0, sy * (half_y + 0.012), zc), m, 12, 8))
        snout = rotate_x(kit.lathe([(0, 0), (0.02, 0), (0.008, 0.045), (0, 0.046)], 8, m), -sy * math.pi / 2)
        parts.append(translate(snout, 0, sy * (half_y + 0.03), zc - 0.006))
    return finish(Lectern(parts, (0.0, 0.0, h), tilt, (length - 2 * rim, 2 * (half_y - rim))))


def gothic():
    """A brass eagle lectern (research F46, F48 to F50, F52): a moulded round base on three couchant
    lions, a stem octagonal below and round above with bands of widely projecting mouldings, an orb,
    and on it the eagle whose spread wings make the desk, head toward the church (east). The desk stands
    at about 1.43 m, as on the real eagles; the book and the camera's lean follow the model's desk."""
    m = "lectern_brass"
    parts = []
    for a in range(3):  # couchant lions, one toward the reader
        ang = math.pi + a * TAU / 3
        lion = [kit.box(0.10, 0.27, -0.045, 0.045, 0, 0.09, m), sphere(0.05, (0.27, 0, 0.1), m, 12, 8),
                sphere(0.03, (0.315, 0, 0.09), m, 10, 6)]
        parts += [rotate_z(p, ang) for p in lion]
    parts.append(kit.lathe([(0, 0.08), (0.28, 0.08), (0.28, 0.11), (0.25, 0.135), (0.18, 0.155), (0.11, 0.18),
                            (0.075, 0.2), (0, 0.2)], 32, m))
    parts.append(rotate_z(kit.lathe([(0, 0.19), (0.075, 0.19), (0.075, 0.22), (0.06, 0.235), (0.06, 0.45),
                                     (0.075, 0.465), (0, 0.48)], 8, m), math.pi / 8))
    parts.append(kit.lathe([(0, 0.46), (0.04, 0.46), (0.04, 1.09), (0, 1.09)], 16, m))
    for z in (0.5, 0.67, 0.84, 1.0):
        parts.append(kit.lathe([(0, z - 0.016), (0.055, z - 0.016), (0.085, z - 0.004), (0.085, z + 0.004),
                                (0.055, z + 0.016), (0, z + 0.016)], 20, m))
    parts.append(kit.lathe([(0, 1.06), (0.05, 1.06), (0.07, 1.1), (0.05, 1.12), (0, 1.12)], 16, m))
    parts.append(sphere(0.10, (0, 0, 1.2), m, 20, 12))
    for sy in (-1, 1):  # legs gripping the orb
        parts.append(kit.lathe([(0, 1.27), (0.02, 1.27), (0.018, 1.34), (0, 1.34)], 8, m, (0.0, sy * 0.04)))
    tilt = math.radians(25)
    h = 1.43
    body = translate(rotate_y(scale(sphere(1.0, (0, 0, 0), m, 18, 10), 0.225, 0.085, 0.085), tilt), 0.02, 0, 1.32)
    parts.append(body)
    parts.append(translate(rotate_y(kit.lathe([(0, 0), (0.05, 0), (0.038, 0.28), (0, 0.29)], 12, m), -0.5), 0.17, 0, 1.37))
    parts.append(sphere(0.062, (0.31, 0, 1.62), m, 14, 10))
    parts.append(translate(rotate_y(kit.lathe([(0, 0), (0.026, 0), (0.01, 0.06), (0, 0.075)], 10, m), -1.77), 0.355, 0, 1.615))
    for k in (-1, 0, 1):  # the tail, under the desk's lower edge
        feather = plate([(0, -0.03), (0, 0.03), (-0.17, 0.055), (-0.2, 0.0), (-0.17, -0.055)], 0.012, m)
        parts.append(translate(rotate_y(rotate_z(feather, k * 0.3), math.radians(35)), -0.15, 0, 1.27))
    wing = [(-0.21, 0.015), (0.2, 0.015), (0.19, 0.16), (0.12, 0.3), (0.0, 0.36), (-0.15, 0.36), (-0.21, 0.3)]
    for sy in (-1, 1):
        w = translate(plate(wing, 0.03, m), 0, 0, -0.03)
        if sy < 0:
            w = scale(w, 1, -1, 1)

        def rule(pts, n):
            if n[2] > 0.999:
                return "lectern_brass_wing", [((p[0] + 0.21) / 0.45, abs(p[1]) / 0.40) for p in pts]
            return None

        parts += [on_desk(p, h, tilt) for p in split_faces(w, rule)]
    parts.append(on_desk(kit.box(-0.225, -0.2, -0.36, 0.36, -0.012, 0.025, m), h, tilt))  # the book's ledge
    return finish(Lectern(parts, (0.0, 0.0, h), tilt, (0.41, 0.72)))


def renaissance():
    """A Florentine walnut lectern after V&A 633-1902 (research F70, F71): three lion's-paw feet under a
    triangular base of volute scrolls, a baluster column with a gilt collar, a turning plate, and a head
    of two sloping desks back to back under a scrolled pediment; intarsia of light wood on the desks
    and on the head's end panels."""
    w, g = "lectern_walnut", "lectern_gilt"
    parts = [kit.lathe([(0, 0.1), (0.19, 0.1), (0.19, 0.27), (0.15, 0.3), (0, 0.3)], 3, w)]
    for a in range(3):
        ang = a * TAU / 3
        arm = [prism([(0.06, 0.1), (0.29, 0.1), (0.31, 0.2), (0.06, 0.28)], -0.05, 0.05, w)]
        arm += [translate(p, 0.31, 0, 0.17) for p in _volute(0.075, 1.3, 0.1, w)]
        arm.append(sphere(0.055, (0.33, 0, 0.055), w, 12, 8))
        arm += [sphere(0.022, (0.375, dy, 0.022), w, 8, 6) for dy in (-0.028, 0.0, 0.028)]
        parts += [rotate_z(p, ang) for p in arm]
    bal = [(0, 0.3), (0.09, 0.3), (0.09, 0.33), (0.06, 0.36), (0.07, 0.4), (0.1, 0.52), (0.1, 0.6), (0.08, 0.7),
           (0.055, 0.82), (0.05, 0.92), (0.05, 1.0), (0.05, 1.06), (0.08, 1.08), (0, 1.1)]
    parts.append(kit.lathe(bal, 28, w))
    parts.append(kit.lathe([(0, 0.935), (0.065, 0.935), (0.075, 0.95), (0.065, 0.965), (0, 0.965)], 28, g))
    parts.append(kit.lathe([(0, 1.09), (0.14, 1.09), (0.14, 1.13), (0, 1.13)], 32, w))  # the turning plate
    parts.append(kit.lathe([(0, 1.103), (0.144, 1.103), (0.144, 1.117), (0, 1.117)], 32, g))
    tilt = math.radians(25)
    c, s = math.cos(tilt), math.sin(tilt)
    depth, width, thick = 0.46, 0.62, 0.025
    xl = -depth * c  # the west desk's lower edge, its top at 1.20 m
    head = prism([(-0.40, 1.13), (0.40, 1.13), (0.40, 1.17), (0.0, 1.36), (-0.40, 1.17)], -0.29, 0.29, w)

    def ends(pts, n):
        if abs(n[1]) > 0.999:
            return "lectern_intarsia_end", [((p[0] + 0.40) / 0.80, (p[2] - 1.13) / 0.23) for p in pts]
        return None

    parts += split_faces(head, ends)
    x0, h = xl + depth / 2 * c, 1.20 + depth / 2 * s
    west = board(h, tilt, x0, depth, width, thick, w, "lectern_intarsia_board")
    parts += west + [rotate_z(p, math.pi) for p in west]
    # the pediment: a rail along the ridge and two opposed scrolls on it, a gilt knob between
    ridge = 1.20 + depth * s
    parts.append(kit.box(-0.025, 0.025, -0.3, 0.3, ridge - 0.02, ridge + 0.02, w))
    for sy in (-1, 1):
        scroll = [rotate_z(p, math.pi / 2) for p in _volute(0.05, 1.2, 0.035, w)]
        if sy < 0:
            scroll = [scale(p, 1, -1, 1) for p in scroll]
        parts += [translate(p, 0, sy * 0.15, ridge + 0.065) for p in scroll]
    parts.append(sphere(0.03, (0, 0, ridge + 0.045), g, 12, 8))
    return finish(Lectern(parts, (x0, 0.0, h), tilt, (depth - 0.03, width)))


def _analogion(cloth, legs_mat, turned):
    """An Orthodox analogion: a tall narrow stand with a sloping top, draped in a cloth that hangs on
    every side (with a braided edge), four legs showing below it."""
    tilt = math.radians(22)
    h = 1.12
    depth, width = 0.5, 0.56
    parts = []
    leg_top = h - 0.12
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 0.17, sy * 0.2
            if turned:
                prof = [(0, 0), (0.035, 0), (0.035, 0.05), (0.024, 0.09), (0.03, 0.2), (0.02, 0.45), (0.03, 0.62),
                        (0.022, 0.7), (0.022, leg_top), (0, leg_top)]
                parts.append(kit.lathe(prof, 12, legs_mat, (x, y)))
            else:
                parts.append(kit.box(x - 0.022, x + 0.022, y - 0.022, y + 0.022, 0, leg_top, legs_mat))
    parts.append(kit.box(-0.19, 0.19, -0.22, 0.22, 0.14, 0.17, legs_mat))  # stretcher shelf
    # the desk box under the cloth
    parts += desk(h - 0.004, tilt, depth, width, 0.08, legs_mat, ledge=0.0)
    # the cloth: over the desk's top, then hanging straight down on all four sides in soft folds
    parts += drape(h, tilt, depth + 0.05, width + 0.05, 0.55, cloth)
    return finish(Lectern(parts, (0.0, 0.0, h + 0.004), tilt, (depth, width)))


def drape(h, tilt, depth, width, hang, material, folds=4):
    """A cloth lying on a desk (top centre (0, 0, h), rising toward +x) and hanging `hang` metres
    below the desk's centre on every side, its sides in soft folds that fade out at the corners; a
    braided band above the hem. Single sheets (the material is double sided)."""
    c, s = math.cos(tilt), math.sin(tilt)
    lift = 0.004

    def top_pt(u, v):  # u along the slope, v across
        return (u * c - lift * s, v, h + u * s + lift * c)

    b = kit.Builder()

    def quad(builder, p0, p1, p2, p3):  # two triangles: the cloth's quads are not planar
        builder.face((p0, p1, p2))
        builder.face((p0, p2, p3))

    n = 8
    us = [-depth / 2 + depth * i / n for i in range(n + 1)]
    vs = [-width / 2 + width * j / n for j in range(n + 1)]
    for i in range(n):
        for j in range(n):
            quad(b, top_pt(us[i], vs[j]), top_pt(us[i + 1], vs[j]), top_pt(us[i + 1], vs[j + 1]), top_pt(us[i], vs[j + 1]))
    # one loop round the top's edge, counter-clockwise seen from above: (u, v, outward, place along its side)
    sides = [
        ([(u, -width / 2) for u in us], (0.0, -1.0)),
        ([(depth / 2, v) for v in vs], (1.0, 0.0)),
        ([(u, width / 2) for u in reversed(us)], (0.0, 1.0)),
        ([(-depth / 2, v) for v in reversed(vs)], (-1.0, 0.0)),
    ]
    loop = []
    for k, (edge, (ox, oy)) in enumerate(sides):
        fine = []
        for i in range(len(edge) - 1):
            for t in range(4):
                a = t / 4
                fine.append((edge[i][0] * (1 - a) + edge[i + 1][0] * a, edge[i][1] * (1 - a) + edge[i + 1][1] * a))
        m = len(fine)
        for i, (u, v) in enumerate(fine):
            along = i / m
            if i == 0:  # a corner: outward along the diagonal, between this side and the one before
                px, py = sides[k - 1][1]
                d = math.hypot(ox + px, oy + py)
                loop.append((u, v, ((ox + px) / d, (oy + py) / d), 0.0))
            else:
                loop.append((u, v, (ox, oy), along))
    rows = 7
    grid = []
    for r in range(rows + 1):
        d = r / rows
        row = []
        for u, v, (ox, oy), along in loop:
            tx, ty, tz = top_pt(u, v)
            env = math.sin(math.pi * along) ** 0.7
            wave = math.sin(along * folds * TAU) * 0.02 * d * env
            out = 0.016 * min(1.0, d * 5) + 0.025 * d * d + wave
            z = tz - d * (hang + (tz - h))  # every hem at the same height
            row.append((tx + ox * out, ty + oy * out, z))
        grid.append(row)
    k = len(loop)
    for r in range(rows):
        for i in range(k):
            j = (i + 1) % k
            quad(b, grid[r][i], grid[r + 1][i], grid[r + 1][j], grid[r][j])
    hem = kit.Builder()

    def lerp(p, q, t):
        return tuple(p[a] + (q[a] - p[a]) * t for a in range(3))

    for i in range(k):
        j = (i + 1) % k
        ox, oy = loop[i][2]
        push = (ox * 0.003, oy * 0.003, 0.0)
        band = [lerp(grid[rows][i], grid[rows - 1][i], 0.05), lerp(grid[rows][i], grid[rows - 1][i], 0.5),
                lerp(grid[rows][j], grid[rows - 1][j], 0.5), lerp(grid[rows][j], grid[rows - 1][j], 0.05)]
        quad(hem, *[tuple(p[a] + push[a] for a in range(3)) for p in band])
    return [b.mesh(material), hem.mesh("lectern_braid")]


def byzantine():
    return _analogion("lectern_cloth_byzantine", "lectern_walnut", turned=False)


def russian_orthodox():
    return _analogion("lectern_cloth_rus", "lectern_oak", turned=True)


def pre_romanesque():
    """A stone reading desk on a block pier whose west face carries a carved panel of three-strand
    interlace (the plutei of the period), under a moulded cornice."""
    m = "lectern_limestone"
    parts = [kit.box(-0.3, 0.3, -0.36, 0.36, 0, 0.1, m)]
    parts.append(kit.box(-0.2, 0.2, -0.28, 0.28, 0.1, 0.86, m))
    # the carved panel, its own material and uvs (the interlace image)
    panel = kit.box(-0.215, -0.2, -0.23, 0.23, 0.18, 0.8, "lectern_interlace")
    # its own uvs: the west face shows the whole image (u from the viewer's left, north, to the right);
    # the other faces take a texel of the plain frame
    uvs = []
    for f in panel.faces:
        pts = [panel.verts[k] for k in f]
        if all(abs(x + 0.215) < 1e-9 for x, _, _ in pts):
            uvs.append([((0.23 - y) / 0.46, (z - 0.18) / 0.62) for _, y, z in pts])
        else:
            uvs.append([(0.01, 0.01)] * len(f))
    panel.uvs = uvs
    parts.append(panel)
    parts.append(kit.box(-0.24, 0.24, -0.32, 0.32, 0.86, 0.92, m))
    tilt = math.radians(20)
    h = 0.92 + 0.05 + 0.1
    parts.append(translate(kit.tapered_block(0.48, 0.64, 0.46, 0.7, 0.06, m), 0, 0, 0.92))
    parts += desk(h, tilt, DESK[0], DESK[1], 0.07, m)
    return finish(Lectern(parts, (0.0, 0.0, h), tilt, DESK, {"interlace": panel}))


def _volute(r0, turns, width, material):
    """A scroll: a flat spiral band in the x-z plane (width along y) winding inward from radius r0 and
    thinning as it goes, swept as one closed mesh so its edges run smooth. Returns a list of one mesh."""
    n = int(turns * 44)
    ring = []
    for i in range(n + 1):
        a = TAU * turns * i / n
        r = r0 * (1 - 0.72 * i / n)
        th = 0.022 * (0.5 + r / r0)
        c, s = math.cos(a), math.sin(a)
        ring.append(((r - th / 2) * c, (r - th / 2) * s, (r + th / 2) * c, (r + th / 2) * s))
    b = kit.Builder()
    y0, y1 = -width / 2, width / 2
    for i in range(n):
        ix0, iz0, ox0, oz0 = ring[i]
        ix1, iz1, ox1, oz1 = ring[i + 1]
        b.face(((ix0, y0, iz0), (ox0, y0, oz0), (ox1, y0, oz1), (ix1, y0, iz1)))
        b.face(((ix1, y1, iz1), (ox1, y1, oz1), (ox0, y1, oz0), (ix0, y1, iz0)))
        b.face(((ox0, y0, oz0), (ox0, y1, oz0), (ox1, y1, oz1), (ox1, y0, oz1)))
        b.face(((ix1, y0, iz1), (ix1, y1, iz1), (ix0, y1, iz0), (ix0, y0, iz0)))
    for (ix, iz, ox, oz), first in ((ring[0], True), (ring[-1], False)):
        cap = ((ix, y0, iz), (ix, y1, iz), (ox, y1, oz), (ox, y0, oz))
        b.face(cap if first else tuple(reversed(cap)))
    m = b.mesh(material)
    if signed_volume(m) < 0:
        m = Mesh(m.verts, [tuple(reversed(f)) for f in m.faces], material)
    return [m]


def baroque():
    """A Baroque choir lectern: a triangular base on three scrolled (volute) feet, a heavy turned
    baluster with gilt rings, and a broad desk; walnut with gilt mouldings."""
    w = "lectern_walnut"
    g = "lectern_gilt"
    parts = [kit.lathe([(0, 0.12), (0.17, 0.12), (0.17, 0.2), (0.14, 0.24), (0, 0.24)], 3, w)]
    for a in range(3):
        ang = a * TAU / 3 + math.pi
        foot = []
        foot.append(prism([(0.0, 0.0), (0.2, 0.0), (0.2, 0.11), (0.0, 0.2)], -0.045, 0.045, w))
        foot += [translate(p, 0.24, 0, 0.08) for p in _volute(0.08, 1.4, 0.07, w)]
        for p in foot:
            parts.append(rotate_z(p, ang))
    bal = [(0, 0.24), (0.1, 0.24), (0.1, 0.28), (0.07, 0.31), (0.12, 0.4), (0.15, 0.48), (0.13, 0.56),
           (0.08, 0.64), (0.06, 0.7), (0.06, 0.76), (0.09, 0.8), (0, 0.8)]
    parts.append(kit.lathe(bal, 28, w))
    for z, r in ((0.3, 0.085), (0.65, 0.07), (0.79, 0.095)):
        parts.append(kit.lathe([(0, z - 0.012), (r, z - 0.012), (r + 0.008, z), (r, z + 0.012), (0, z + 0.012)], 28, g))
    parts.append(square_lathe([(0, 0.8), (0.16, 0.8), (0.2, 0.85), (0.2, 0.9), (0, 0.9)], w))
    tilt = math.radians(26)
    h = 1.08
    parts.append(translate(kit.tapered_block(0.38, 0.38, 0.46, 0.76, 0.08, w), 0, 0, 0.9))
    parts += desk(h, tilt, 0.54, 0.78, 0.08, w, ledge=0.04)
    # gilt edge mouldings on the desk's sides
    for y in (-0.39, 0.39):
        bar = kit.box(-0.27, 0.27, y - 0.012, y + 0.012, -0.075, 0.006, g)
        parts.append(on_desk(bar, h, tilt))
    return finish(Lectern(parts, (0.0, 0.0, h), tilt, (0.54, 0.78)))


def protestant():
    """The desk of the precentor who led the psalms (research/periods/protestant.md F15): oak, a turned
    baluster on a cross foot, a panelled desk with brass knobs. Its form is our own; F15 names only the desk."""
    w, g = "lectern_oak_dutch", "lectern_brass"
    parts = []
    for a in range(4):
        foot = [prism([(0.0, 0.03), (0.27, 0.03), (0.29, 0.07), (0.27, 0.1), (0.0, 0.2)], -0.04, 0.04, w),
                sphere(0.036, (0.25, 0, 0.036), w, 12, 8)]
        parts += [rotate_z(p, a * TAU / 4 + TAU / 8 + a * 1e-4) for p in foot]
    parts.append(square_lathe([(0, 0.08), (0.075, 0.08), (0.075, 0.24), (0.06, 0.26), (0, 0.26)], w))
    parts.append(kit.lathe([(0, 0.25), (0.055, 0.25), (0.065, 0.28), (0.04, 0.31), (0.045, 0.34), (0.085, 0.43), (0.09, 0.49), (0.065, 0.58),
                            (0.038, 0.7), (0.034, 0.78), (0.055, 0.8), (0.055, 0.83), (0.04, 0.85), (0.06, 0.9), (0, 0.9)], 28, w))
    parts.append(translate(kit.tapered_block(0.16, 0.16, 0.34, 0.52, 0.09, w), 0, 0, 0.88))
    tilt, h = math.radians(25), 1.1
    parts += desk(h, tilt, 0.48, 0.68, 0.05, w, ledge=0.035)
    parts.append(on_desk(kit.box(-0.2, 0.2, -0.3, 0.3, -0.085, -0.045, w), h, tilt))
    for y in (-0.3, 0.3):
        parts.append(on_desk(sphere(0.02, (0.225, y, 0.012), g, 12, 8), h, tilt))
    return finish(Lectern(parts, (0.0, 0.0, h), tilt, (0.48, 0.68)))


def neoclassical():
    """A stand of about 1825 in the taste of ancient furniture: a round marble foot, a slender fluted
    column with gilt base and capital, a plain mahogany desk with a gilt edge and rosettes. Its form is
    our own; no source describes one (research/periods/neoclassical.md)."""
    w, g, m = "lectern_mahogany", "lectern_gilt", "lectern_marble"
    parts = [kit.lathe([(0, 0), (0.27, 0), (0.27, 0.07), (0.25, 0.09), (0.2, 0.1), (0.2, 0.14), (0, 0.14)], 40, m),
             kit.lathe([(0, 0.13), (0.1, 0.13), (0.11, 0.155), (0.09, 0.18), (0.075, 0.2), (0.085, 0.215), (0.07, 0.235), (0, 0.235)], 32, g),
             kit.lathe([(0, 0.22), (0.052, 0.22), (0.042, 0.85), (0, 0.85)], 24, w)]
    for k in range(12):  # the ridges between the flutes
        a = k * TAU / 12
        parts.append(translate(kit.lathe([(0, 0.23), (0.009, 0.23), (0.007, 0.84), (0, 0.84)], 6, w), 0.046 * math.cos(a), 0.046 * math.sin(a), 0))
    parts.append(kit.lathe([(0, 0.83), (0.056, 0.83), (0.062, 0.845), (0.054, 0.86), (0.06, 0.89), (0.1, 0.93), (0.1, 0.95), (0, 0.95)], 32, g))
    tilt, h = math.radians(24), 1.1
    parts.append(translate(kit.tapered_block(0.18, 0.18, 0.32, 0.5, 0.07, w), 0, 0, 0.94))
    parts += desk(h, tilt, 0.48, 0.68, 0.05, w, ledge=0.03)
    for y in (-0.34, 0.34):
        parts.append(on_desk(kit.box(-0.235, 0.235, y - 0.008, y + 0.008, -0.034, -0.016, g), h, tilt))
    parts.append(on_desk(kit.box(-0.248, -0.232, -0.345, 0.345, -0.034, -0.016, g), h, tilt))
    for y in (-0.27, 0.27):
        parts.append(on_desk(sphere(0.018, (-0.24, y, 0.005), g, 12, 8), h, tilt))
    return finish(Lectern(parts, (0.0, 0.0, h), tilt, (0.48, 0.68)))


def modern():
    """An ambo of about 1965 (research/periods/modern.md F20, a lectern from which the readings can be
    seen and heard): a plain upright slab of board-marked concrete, set off its foot by a shadow gap,
    and a sloping desk of pale wood. Its form is our own; no source describes one."""
    c, w = "lectern_concrete", "lectern_ash"
    tilt, h = math.radians(22), 1.1
    parts = [kit.box(-0.2, 0.2, -0.32, 0.32, 0.0, 0.05, c), kit.box(-0.12, 0.12, -0.24, 0.24, 0.04, 0.1, c),
             kit.box(-0.15, 0.15, -0.28, 0.28, 0.09, 0.98, c)]
    parts += desk(h, tilt, 0.46, 0.66, 0.05, w, ledge=0.03)
    return finish(Lectern(parts, (0.0, 0.0, h), tilt, (0.46, 0.66)))


DESIGNS = {
    "protestant": protestant, "neoclassical": neoclassical,
    "early_christian": early_christian,
    "byzantine": byzantine,
    "pre_romanesque": pre_romanesque,
    "romanesque": romanesque,
    "gothic": gothic,
    "renaissance": renaissance,
    "baroque": baroque,
    "russian_orthodox": russian_orthodox,
    "modern": modern,
}


def build(period):
    if period not in DESIGNS:
        raise KeyError(f"no lectern for {period!r}; add one to lecterns.DESIGNS")
    return DESIGNS[period]()


def manifest(lec):
    """The lectern's numbers for the game (three.js axes: x east, y up, z south): the desk's top
    centre and tilt (about z, rising toward +x), the desk's size and the collider footprint."""
    x, y, z = lec.desk
    x0, x1, y0, y1 = lec.footprint
    return {
        "desk": {"center": [round(x, 4), round(z, 4), round(-y, 4)], "tilt": round(lec.tilt, 4),
                 "size": [round(v, 3) for v in lec.desk_size]},
        "footprint": {"x0": round(x0, 3), "x1": round(x1, 3), "z0": round(-y1, 3), "z1": round(-y0, 3)},
        "height": round(max(b[1][2] for b in (bounds(m) for m in lec.meshes)), 3),
    }


HERE = os.path.dirname(os.path.abspath(__file__))
# the code a lectern's textures and build depend on (textures.py's generators, the scans they load)
SOURCE_FILES = ("build_lectern.py", "textures.py", "scanload.py")


def source_hash(period):
    """What a built lectern was made from: its geometry (rounded to 0.1 mm, so the last bit of a
    platform's trig cannot change it), its materials' recipes and the texture code."""
    h = hashlib.sha256()
    lec = build(period)
    used = sorted({m.material for m in lec.meshes})
    for m in lec.meshes:
        h.update(m.material.encode())
        for v in m.verts:
            h.update(("%d,%d,%d;" % tuple(round(c * 1e4) for c in v)).encode())
        for f in m.faces:
            h.update((",".join(map(str, f)) + ";").encode())
        if m.uvs is not None:
            for f in m.uvs:
                h.update(("%s;" % [(round(a * 1e4), round(b * 1e4)) for a, b in f]).encode())
    for name in used:
        h.update(repr((name, MATERIALS[name])).encode())
    for fn in SOURCE_FILES:
        with open(os.path.join(HERE, fn), "rb") as f:
            h.update(hashlib.sha256(f.read()).digest())
    return h.hexdigest()[:16]
