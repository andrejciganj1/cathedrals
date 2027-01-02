"""Idealised Neoclassical church, about 1825: a Catholic town church of the Pantheon family. A six-column
Ionic temple portico and a vestibule block stand before a round room under a coffered dome with a round
opening at its crown; a ring of free-standing Corinthian columns carries a straight entablature and a gallery
that can be walked; a barrel-vaulted chancel and an apse lie to the east.

Facts: research/periods/neoclassical.md (F ids below); the choices are explained in
docs/superpowers/specs/2026-12-23-neoclassical-design.md. Axes: x east, y north, z up, origin on the axis at the
back of the west wall's face, on the ground; heights in the comments are above the church floor, which lies
FL above the ground. Existing material recipes only.
"""
from __future__ import annotations

import math
from dataclasses import replace

import altarpiece_layout
import belltower as BT
import church as ch
import furnish
import kit
from churches import baroque as BAR
from churches import pre_romanesque as PRE
from churches import renaissance as REN
from church import Church, Window, cut, extrude, half_lathe, interior_split, opening_window, place, placed_wall
from geom import Mesh, box_uv, merge, mirror_y, polygon_area, rotate_z, signed_volume, translate
from kit import Opening, box

# --- Materials (existing recipes only) ---
STONE = "stone_gothic"                # pale dressed stone of the walls outside
TRIM = "stone_gothic_pier"            # columns, entablatures and frames outside
WALL = "limewash"                     # walls inside: plain and white
WHITE = "plaster_early_christian"     # white stucco: entablatures, vaults, dome
MARBLE = "marble_column"              # white marble: shafts, steps, floor bands
CARVED = "stone_gothic_carved"        # capital leaves
RED = "marble_red"
GREY = "pietra_serena"                # grey floor bands
FLOOR = "floor_marble"
REVET = "marble_revetment"
ROOF = "roof_lead"
GILT = "metal_brass"
TIN = "metal_tin"
WOOD = "wood_furniture"
DOOR = "wood_door"
ALTAR_MAT = "altar"
LINEN = "cloth_linen"
AP = altarpiece_layout.NEOCLASSICAL
CANVAS = AP.MATERIAL

E = 0.05                              # how far added geometry reaches into what it stands on

# --- Levels ---
STEP = 0.15
N_STEPS = 5
FL = N_STEPS * STEP                   # 0.75: the church stands on a podium of five steps
COL_H = 7.5                           # the ring's columns, floor to abacus
ENT_H = 1.30                          # their entablature
GAL = FL + 8.84                       # gallery floor (50 risers above the church floor)
GAL_T = 0.34
SPRING = FL + 15.0                    # springing of the dome
WALL_TOP = SPRING + 0.1

# --- Round room ---
CX = 21.2                             # centre
R = 13.5                              # inner radius: 27 m across, 28.5 m high, close to a sphere (F21)
RT = 1.7
RO = R + RT                           # 15.2
LAYER = 0.6                           # the wall is built in two layers: niches stop at the outer one
RC = 10.6                             # the ring of columns
COL_R = 0.38
COL_STEP = 15.0
COL_ANGLES = tuple(22.5 + COL_STEP * k for k in range(22))   # open towards the altar (east)
A_END = math.degrees(math.asin(4.06 / RC))                   # 22.5: the ring's ends
SEG = 5.0                             # degrees per facet of the round walls and rings
OC_R = 2.6                            # round opening at the crown (F28: about a third of the width; ours is smaller)

# --- Chancel ---
CH = 3.75                             # half width
CH_T = 1.0
ARCH_X = (CX + 12.45, CX + 13.6)      # the arch between the round room and the chancel
AX = CX + 18.5                        # 39.7: centre of the apse
APSE_T = 1.0
PLAT = 0.30                           # chancel platform: two steps
PLAT_X = CX + 10.9

# --- Vestibule block and portico ---
FT = 1.2                              # west wall x -1.2..0
OUT = 10.5                            # outer face of the block
IN = 9.5
VEST = 4.2                            # half width of the vestibule
PART = 0.4                            # partitions
PCOL_H = 10.4                         # portico columns
PCOL_R = 0.58
PX = -8.6                             # axis of the front columns
PCOL_Y = (2.0, 6.0, 10.0)
RCOL_X = -4.9                         # columns behind the corner ones
PENT = 2.2                            # portico entablature
EAVE = FL + PCOL_H + PENT             # 13.35
RIDGE = EAVE + 3.1
PODIUM_X = -9.8
DOOR_W, DOOR_H = 2.6, 5.0
IN_DOOR = (2.4, 4.6)

# --- Stairs (north one; the south one mirrors it) ---
ST_X = (0.35, 5.45)
ST_Y = (VEST + PART, IN)              # 4.6..9.5
ST_W = 1.25                           # flight width
RISE = (GAL - FL) / 50

AMB_DOORS = (150.0, 210.0)            # doors from the stairs to the gallery
PASS_Y = 6.62                         # the passage from the stairs to the gallery ends beside its door
PASS_TOP = EAVE - 0.5                 # inside the ceiling slab over the passages
GDOOR = (1.1, 2.3)
WIN_ANGLES = (30.0, 60.0, 90.0, 120.0, 240.0, 270.0, 300.0, 330.0)
WIN = (3.6, FL + 10.5, FL + 11.0)     # semicircular windows: width, sill, springing
LOW_ANGLES = (45.0, 75.0, 105.0, 255.0, 285.0, 315.0)
LOW_WIN = (1.5, FL + 2.6, FL + 5.2)     # round-headed windows under the gallery (F16: Sainte-Geneviève had lower windows)
NICHES = {60.0: (1.7, 0.6, 3.0), 120.0: (2.3, 0.0, 2.5), 240.0: (2.3, 0.0, 2.5), 300.0: (1.7, 0.6, 3.0)}  # width, sill, spring
ORGAN_OP = (3.4, GAL, FL + 11.4)


def _tag(m, name):
    return replace(m, tag=name)


def _flip(m):
    return replace(m, faces=[tuple(reversed(f)) for f in m.faces])


def _out(m):
    return m if signed_volume(m) > 0 else _flip(m)


def pol(r, deg, z=None):
    a = math.radians(deg)
    p = (CX + r * math.cos(a), r * math.sin(a))
    return p if z is None else (*p, z)


# --- Curved work ---

def _angles(a0, a1, step=SEG):
    n = max(1, int(math.ceil((a1 - a0) / step - 1e-9)))
    return [a0 + (a1 - a0) * k / n for k in range(n + 1)]


def ring(stages, material, a0=0.0, a1=360.0, step=SEG, tag=None, center=None):
    """Rings about the round room's axis (or `center`), one closed piece per stage: (z0, z1, inner radius,
    outer radius[, inner and outer radius at the top]), from angle a0 to a1 (degrees)."""
    cx, cy = center or (CX, 0.0)
    whole = a1 - a0 >= 360.0 - 1e-9
    parts = []
    for z0, z1, ri, ro, *top in stages:
        ti, to = top or (ri, ro)
        prof = [(ri, z0), (ro, z0), (to, z1), (ti, z1)]
        angs = _angles(a0, a1, step)
        if whole:
            angs = angs[:-1]
        pts = [[(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)), z) for r, z in prof] for a in angs]
        b = kit.Builder()
        n = len(angs)
        for i in range(n if whole else n - 1):
            p, q = pts[i], pts[(i + 1) % n]
            for j in range(4):
                k = (j + 1) % 4
                b.face((p[j], q[j], q[k], p[k]))
        if not whole:
            b.face(pts[0])
            b.face(list(reversed(pts[-1])))
        parts.append(_out(b.mesh(material)))
    return _tag(merge(parts, material=material), tag)


def disc(r, z0, z1, material, step=SEG):
    return kit.lathe([(0, z0), (r, z0), (r, z1), (0, z1)], int(round(360 / step)), material, center=(CX, 0.0))


def _slice(m, xs):
    """Cut every face of a flat wall at the planes x = xs, so that it can be bent."""
    b = kit.Builder()
    for f in m.faces:
        pts = [m.verts[k] for k in f]
        lo, hi = min(p[0] for p in pts), max(p[0] for p in pts)
        cuts = [x for x in xs if lo + 1e-6 < x < hi - 1e-6]
        if not cuts:
            b.face(pts)
            continue
        for xa, xb in zip([lo] + cuts, cuts + [hi]):
            poly = pts
            for sgn, lim in ((-1, xa), (1, xb)):
                out = []
                for p, q in zip(poly, poly[1:] + poly[:1]):
                    dp, dq = sgn * (p[0] - lim), sgn * (q[0] - lim)
                    if dp <= 1e-9:
                        out.append(p)
                    if (dp < -1e-9 and dq > 1e-9) or (dq < -1e-9 and dp > 1e-9):
                        t = dp / (dp - dq)
                        out.append((lim, *(p[k] + t * (q[k] - p[k]) for k in (1, 2))))
                poly = out
            b.face(poly)
    return b.mesh(m.material, m.tag)


def bend(m, a0, r=R, own=True, step=SEG):
    """Bend a flat piece (x along the wall, front face y = 0) round the axis: the front lies on radius r and
    x runs clockwise from angle a0. Keeps the flat piece's uvs. `own`: cut also at the piece's own vertices."""
    lo, hi = min(v[0] for v in m.verts), max(v[0] for v in m.verts)
    pitch = math.radians(step) * r
    xs = {round(k * pitch, 7) for k in range(int(lo / pitch) - 1, int(hi / pitch) + 2)}
    if own:
        xs |= {round(v[0], 7) for v in m.verts}
    keep = []
    for x in sorted(xs):
        if not keep or x - keep[-1] > 1e-5:
            keep.append(x)
    m = box_uv(_slice(m, keep), 2.0)

    def at(p):
        a = math.radians(a0) - p[0] / r
        return (CX + (r + p[1]) * math.cos(a), (r + p[1]) * math.sin(a), p[2])
    verts = [at(v) for v in m.verts]
    faces, uvs = [], []
    for f, uv in zip(m.faces, m.uvs):
        if len(f) > 3 and not _planar([verts[k] for k in f]):
            n = len(f)
            # fan from the corner that leaves no triangle without area (faces may hold points along an edge)
            s = max(range(n), key=lambda j: min(polygon_area([verts[f[j]], verts[f[(j + i) % n]], verts[f[(j + i + 1) % n]]])
                                                for i in range(1, n - 1)))
            for i in range(1, n - 1):
                tri = (s, (s + i) % n, (s + i + 1) % n)
                faces.append(tuple(f[k] for k in tri))
                uvs.append([uv[k] for k in tri])
        else:
            faces.append(f)
            uvs.append(uv)
    return Mesh(verts, faces, m.material, m.tag, uvs)


def _planar(pts):
    a, b, c = pts[0], pts[1], pts[2]
    n = kit._cross(kit._sub(b, a), kit._sub(c, a))
    ln = math.sqrt(kit._dot(n, n))
    if ln < 1e-12:
        return False
    return all(abs(kit._dot(n, kit._sub(p, a))) / ln < 5e-7 for p in pts)


def _arc_op(width, sill, spring, kind, u_mid, r=R):
    return Opening(u_mid - width / 2, width, sill, spring, kind)


def _band(op, w, d, material, sill=False, n=12):
    """A flat frame band round an opening (jambs and arch or lintel) standing d in front of the wall, w wide,
    as one sweep; with `sill` the band also runs under it."""
    pts = ch.opening_outline(op, n)              # counter-clockwise: sill left, sill right, up and over
    path = pts[1:] + [pts[0]]                    # right foot, up, over, left foot
    cu = op.u0 + op.width / 2
    if op.kind == "rect":
        path = [pts[1], (op.u0 + op.width, ch.opening_top(op)), (op.u0, ch.opening_top(op)), pts[0]]
    b = kit.Builder()
    rings = []
    m = len(path)
    for i, (u, z) in enumerate(path):
        if op.kind == "rect":
            ou, oz = u + (w if u > cu else -w), z + (w if 0 < i < m - 1 else 0.0)
        elif z <= op.spring + 1e-9:
            ou, oz = u + (w if u > cu else -w), z
        else:
            h = op.width / 2
            ou, oz = cu + (u - cu) * (h + w) / h, op.spring + (z - op.spring) * (h + w) / h
        rings.append([(u, -d, z), (ou, -d, oz), (ou, E, oz), (u, E, z)])
    kit._sweep(b, rings, [(0, 1, 2, 3)])
    out = [_out(b.mesh(material))]
    if sill:
        out.append(box(op.u0 - w - 0.08, op.u0 + op.width + w + 0.08, -d - 0.05, E, op.sill - 0.18, op.sill + 0.02, material))
    return merge(out, material=material)


# --- Coffers ---

def coffered(S, a_lines, b_lines, material, depth=0.15, inset=0.26, outer=0.5, wrap=False):
    """A coffered shell. S(a, b, d) is the point at parameters a, b and depth d behind the inner face;
    a_lines and b_lines are lists of (from, to, field?): where both are fields a coffer is sunk in two steps.
    `outer` is the shell's thickness, `wrap` closes it round a. Returns (mesh, coffer centres)."""
    b = kit.Builder()
    centres = []

    def quad(p, q, r, s):
        pts = [p, q, r, s]
        u = [x for i, x in enumerate(pts) if math.dist(x, pts[i - 1]) > 1e-7]
        if len(u) == 4 and not _planar(u):
            b.face((u[0], u[1], u[2]))
            b.face((u[0], u[2], u[3]))
        elif len(u) >= 3:
            b.face(u)
    for a0, a1, fa in a_lines:
        for b0, b1, fb in b_lines:
            if not (fa and fb):
                quad(S(a0, b0, 0), S(a0, b1, 0), S(a1, b1, 0), S(a1, b0, 0))
                continue
            A0, A1, B0, B1, d = a0, a1, b0, b1, 0.0
            for _ in range(2):
                c = [(A0, B0), (A0, B1), (A1, B1), (A1, B0)]
                for (p, q), (r, s) in zip(c, c[1:] + c[:1]):
                    quad(S(p, q, d), S(r, s, d), S(r, s, d + depth), S(p, q, d + depth))
                d += depth
                if _ == 0:
                    ia, ib = inset * (A1 - A0) / 2, inset * (B1 - B0) / 2
                    c2 = [(A0 + ia, B0 + ib), (A0 + ia, B1 - ib), (A1 - ia, B1 - ib), (A1 - ia, B0 + ib)]
                    for k in range(4):
                        n = (k + 1) % 4
                        quad(S(*c[k], d), S(*c[n], d), S(*c2[n], d), S(*c2[k], d))
                    A0, A1, B0, B1 = A0 + ia, A1 - ia, B0 + ib, B1 - ib
            quad(S(A0, B0, d), S(A0, B1, d), S(A1, B1, d), S(A1, B0, d))
            centres.append(((A0 + A1) / 2, (B0 + B1) / 2, d))
    for a0, a1, _ in a_lines:                      # the back
        for b0, b1, _ in b_lines:
            quad(S(a0, b0, outer), S(a1, b0, outer), S(a1, b1, outer), S(a0, b1, outer))
    bs, be = b_lines[0][0], b_lines[-1][1]
    for a0, a1, _ in a_lines:                      # the two edges along a
        quad(S(a0, bs, 0), S(a1, bs, 0), S(a1, bs, outer), S(a0, bs, outer))
        quad(S(a1, be, 0), S(a0, be, 0), S(a0, be, outer), S(a1, be, outer))
    if not wrap:
        as_, ae = a_lines[0][0], a_lines[-1][1]
        for b0, b1, _ in b_lines:
            quad(S(as_, b1, 0), S(as_, b0, 0), S(as_, b0, outer), S(as_, b1, outer))
            quad(S(ae, b0, 0), S(ae, b1, 0), S(ae, b1, outer), S(ae, b0, outer))
    return _out(b.mesh(material)), centres


def lines(a0, a1, n, rib, edge=None):
    """n fields between ribs `rib` wide, filling a0..a1, with half ribs (or `edge`) at the ends."""
    edge = rib / 2 if edge is None else edge
    w = (a1 - a0 - 2 * edge - (n - 1) * rib) / n
    out, x = [(a0, a0 + edge, False)], a0 + edge
    for k in range(n):
        out.append((x, x + w, True))
        x += w
        last = k == n - 1
        out.append((x, a1 if last else x + rib, False))
        x += rib
    return out


def rosette(p, inward, up, r, material=GILT):
    """A gilded flower on the bottom of a coffer: an eight-petalled shallow cone, its back in the stone."""
    n = kit._unit(inward)
    s = kit._unit(kit._cross(up, n))
    t = kit._cross(n, s)
    b = kit.Builder()
    at = lambda u, v, w: tuple(p[k] + s[k] * u + t[k] * v + n[k] * w for k in range(3))
    rim = [at(rr * math.cos(math.pi * i / 8), rr * math.sin(math.pi * i / 8), 0.02) for i, rr in ((i, r if i % 2 == 0 else 0.62 * r) for i in range(16))]
    tip, back = at(0, 0, 0.10), at(0, 0, -0.03)
    for i in range(16):
        q = rim[(i + 1) % 16]
        b.face((rim[i], q, tip))
        b.face((q, rim[i], back))
    return _out(b.mesh(material))


# --- Orders ---

def corinthian():
    """A column of the ring on z = 0: straight on the pavement, without a pedestal (F8), its capital with two rows
    of acanthus leaves and corner scrolls (F48). Returns (shaft and bell, leaves)."""
    plinth, base_h, cap_h, aba = (1.06, 0.14), 0.24, 0.86, (1.18, 0.12)
    shaft = COL_H - 0.14 - base_h - cap_h - 0.12
    col = kit.column(COL_R, shaft, MARBLE, segments=20, taper=0.86, plinth=plinth, base_h=base_h, capital_h=cap_h, abacus=aba)
    leaves = REN._corinthian(COL_H - 0.12 - cap_h, cap_h, COL_R * 0.86)
    parts = leaves if isinstance(leaves, list) else [leaves]
    return col, merge([replace(m, material=CARVED) for m in parts], material=CARVED)


def ionic(h=PCOL_H, r=PCOL_R):
    """An Ionic column of the portico, front to the west, as one mesh: a square plinth, a turned base of two rolls,
    a smooth tapering shaft, a cushion with a pair of scrolls on each front, a thin abacus."""
    rt = 0.85 * r
    zc = h - 0.16 - 0.36
    parts = [box(-1.32 * r, 1.32 * r, -1.32 * r, 1.32 * r, 0.0, 0.20, TRIM)]
    parts.append(kit.lathe([(0, 0.2), (1.28 * r, 0.2), (1.33 * r, 0.27), (1.28 * r, 0.34), (1.10 * r, 0.38), (1.10 * r, 0.43),
                            (1.17 * r, 0.48), (1.12 * r, 0.54), (1.03 * r, 0.57), (0, 0.57)], 24, TRIM))
    n = 6
    prof = [(0, 0.57)] + [(r + (rt - r) * (k / n) ** 1.6, 0.57 + (zc - 0.57) * k / n) for k in range(n + 1)] + [(0, zc)]
    parts.append(kit.lathe(prof, 24, TRIM))
    parts.append(kit.lathe([(0, zc - 0.02), (rt * 1.06, zc - 0.02), (rt * 1.30, zc + 0.2), (0, zc + 0.2)], 24, TRIM))
    parts.append(box(-1.05 * rt, 1.05 * rt, -1.25 * rt, 1.25 * rt, zc + 0.12, zc + 0.37, TRIM))
    rv = 0.29
    for s in (-1, 1):
        y, z = s * (rt + 0.17), zc + 0.10
        circ = [(y + rv * math.cos(2 * math.pi * i / 16), z + rv * math.sin(2 * math.pi * i / 16)) for i in range(16)]
        parts.append(extrude(circ, "x", -1.08 * rt, 1.08 * rt, TRIM))
        for q, w in ((0.19, 0.035), (0.085, 0.07)):
            circ = [(y + q * math.cos(2 * math.pi * i / 12), z + q * math.sin(2 * math.pi * i / 12)) for i in range(12)]
            parts.append(extrude(circ, "x", -1.08 * rt - w, 1.08 * rt + w, TRIM))
    parts.append(box(-1.22 * rt, 1.22 * rt, -1.42 * rt, 1.42 * rt, h - 0.16, h, TRIM))
    return merge(parts, material=TRIM)


# entablature profiles: (z0, z1, how far the face stands out)
INNER_ENT = ((0.0, 0.20, 0.0), (0.20, 0.42, 0.025), (0.42, 0.48, 0.07), (0.48, 0.90, 0.0), (0.90, 1.0, 0.09), (1.0, 1.14, 0.22), (1.14, ENT_H, 0.32))
OUTER_ENT = ((0.0, 0.35, 0.0), (0.35, 0.68, 0.03), (0.68, 0.78, 0.09), (0.78, 1.42, 0.0), (1.42, 1.56, 0.14), (1.56, 1.92, 0.46), (1.92, PENT, 0.60))
UPPER_ENT = ((0.0, 0.10, 0.06), (0.10, 0.45, 0.02), (0.45, 0.55, 0.10), (0.55, 0.68, 0.22), (0.68, 0.80, 0.30))


# --- The round room ---

def _wall_u(angle, a0):
    return math.radians(a0 - angle) * R


CH_A = math.degrees(math.asin(4.15 / R))      # half angle of the opening to the chancel (behind the arch)


ARCH_PIL = 18.0      # upper pilaster beside the chancel arch: nearer (16.9), its corner came through the arch's soffit


def _round_wall(c, seed):
    """The wall in two layers with the west door, the organ opening, the gallery doors, the niches and the
    semicircular windows; the part over the chancel arch apart."""
    a0, a1 = 360.0 - 20.1, 20.1
    L = math.radians(a0 - a1) * R
    through = [_arc_op(IN_DOOR[0], FL, FL + IN_DOOR[1], "rect", _wall_u(180.0, a0)),
               _arc_op(ORGAN_OP[0], ORGAN_OP[1], ORGAN_OP[2], "round", _wall_u(180.0, a0))]
    through += [_arc_op(GDOOR[0], GAL, GAL + GDOOR[1], "rect", _wall_u(a, a0)) for a in AMB_DOORS]
    wins = {a: _arc_op(*WIN, "round", _wall_u(a, a0)) for a in WIN_ANGLES}
    lows = {a: _arc_op(*LOW_WIN, "round", _wall_u(a, a0)) for a in LOW_ANGLES}
    niches = {a: _arc_op(w, FL + s, FL + sp, "round", _wall_u(a, a0)) for a, (w, s, sp) in NICHES.items()}
    ops = through + list(wins.values()) + list(lows.values())
    inner = kit.wall(L, WALL_TOP, LAYER, ops + list(niches.values()), STONE)
    outer = translate(kit.wall(L, WALL_TOP, RT - LAYER + E, ops, STONE), 0.0, LAYER - E, 0.0)
    # the outer layer is the stair passages' wall up to their ceiling and the drum over the block's roof above it
    for m in (bend(inner, a0), cut(bend(outer, a0), 2, PASS_TOP)):
        c.add(m, collide=False)
    # over the chancel arch
    La = math.radians(2 * a1) * R
    half = math.radians(CH_A) * R
    c.add(bend(kit.wall(La, WALL_TOP, RT, [Opening(La / 2 - half, 2 * half, 0.0, GAL + 0.1, "round")], STONE), a1), collide=False)
    # frames
    for m in (_band(through[0], 0.26, 0.09, WHITE), _band(through[1], 0.30, 0.10, WHITE)):
        c.add(bend(m, a0, own=False), collide=False)
    for op in through[2:]:
        c.add(bend(_band(op, 0.18, 0.07, WHITE), a0, own=False), collide=False)
    for a, op in niches.items():
        c.add(bend(_band(op, 0.16, 0.06, WHITE), a0, own=False), collide=False)
    # windows: clear panes in the middle of the wall, two stone mullions (a semicircular bath window)
    for a, op in [*wins.items(), *lows.items()]:
        low = a in lows and op is lows[a]
        c.add(_tag(bend(_band(op, 0.24, 0.09, WHITE, sill=True), a0, own=False), None), collide=False)
        c.add(_outer_frame(a, LOW_WIN if low else WIN), collide=False)
        d = R + 0.9
        th = lambda u: (u - (op.u0 + op.width / 2)) / R
        poly = [(math.tan(th(u)) * d, z) for u, z in ch.opening_outline(op)]
        cz = sum(z for _, z in poly) / len(poly)
        poly = [(u - 0.006 * (1 if u > 0 else -1), z - 0.006 * (1 if z > cz else -1)) for u, z in poly]
        org = (*pol(d, a), 0.0)
        c.add(place(extrude(poly, "y", -0.02, 0.02, "glass_clear"), a - 90, org), collide=False)
        bars = [box(s * 0.62 - 0.08, s * 0.62 + 0.08, -0.14, 0.14, op.sill - 0.03, op.spring + math.sqrt((op.width / 2) ** 2 - 0.62 ** 2) + 0.02, TRIM)
                for s in (-1, 1)] if not low else [
            box(-0.04, 0.04, -0.06, 0.06, op.sill - 0.03, op.spring + op.width / 2 + 0.02, TRIM),
            *(box(-op.width / 2 - 0.12, op.width / 2 + 0.12, -0.05, 0.05, z - 0.035, z + 0.035, TRIM) for z in (op.sill + 1.3, op.spring))]
        c.add(place(merge(bars, material=TRIM), a - 90, org), collide=False)
        top = ch.opening_top(op)
        ang = lambda u: a - math.degrees(th(u))
        u0, u1 = op.u0, op.u0 + op.width
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        c.windows.append(Window(f"{'low' if low else 'round'}-{int(a)}", [pol(R, ang(u0), op.sill), pol(R, ang(u1), op.sill), pol(R, ang(u1), top), pol(R, ang(u0), top)],
                                (round(-ca, 12) + 0.0, round(-sa, 12) + 0.0, 0.0), "clear", seed, "round"))
        seed += 1
    return seed


def _outer_frame(a, win=WIN):
    """The stone frame of a window on the outer face of the round wall."""
    w = win[0] * RO / R
    op = Opening(-w / 2, w, win[1], win[2], "round")
    m = _band(op, 0.32 if win is WIN else 0.2, 0.10, TRIM, sill=True)
    # the band stands on the outer side: mirror it through the wall face and bend it on radius RO
    m = _out(Mesh([(x, -y, z) for x, y, z in m.verts], m.faces, m.material))
    return bend(m, a, r=RO, own=False)


def _colliders_round(c):
    """The round wall as two thin shells (inside and outside) of small boxes, open at the doors."""
    def shell(r0, r1, step, skip, bottom=None, top=None):
        n = int(round(360 / step))
        for k in range(n):
            a, b = k * step, (k + 1) * step
            if skip((a + b) / 2):
                continue
            p = [pol(r, x) for r in (r0, r1) for x in (a, b)]
            xs, ys = [q[0] for q in p], [q[1] for q in p]
            box_ = (min(xs), max(xs), min(ys), max(ys))
            c.colliders.append(box_ if top is None and bottom is None else (*box_, top if top is not None else 99.0, bottom or 0.0))
    off = lambda a, b: abs((a - b + 180) % 360 - 180)
    hd = math.degrees(IN_DOOR[0] / 2 / R)
    gd = math.degrees(GDOOR[0] / 2 / R)
    chan = math.degrees(math.asin(CH / R))
    door = lambda a: off(a, 180) < hd + 0.4
    gal = lambda a: min(off(a, x) for x in AMB_DOORS) < gd + 0.9
    east = lambda a: off(a, 0) < chan
    for r0, r1, st in ((R, R + 0.15, 1.5), (RO - 0.2, RO, 2.0)):
        shell(r0, r1, st, lambda a: door(a) or gal(a) or east(a))
        shell(r0, r1, st, lambda a: not gal(a), top=GAL - 0.05)                      # under the gallery doors
        shell(r0, r1, st, lambda a: not gal(a), bottom=GAL + GDOOR[1], top=GAL + 6)  # over them
        shell(r0, r1, st, lambda a: not door(a), bottom=FL + IN_DOOR[1], top=GAL + 6)
    y = IN_DOOR[0] / 2                                                               # jambs of the west door
    for s in (-1, 1):
        ya, yb = sorted((s * y, s * (y + 0.35)))
        c.colliders.append((CX - RO, CX - R + 0.05, ya, yb))
    for a in AMB_DOORS:                                                              # jambs of the gallery doors
        for s in (-1, 1):
            for k in range(6):  # to the wall's outer corner: one short, the eye stepped into the stone
                x, yy = pol(R + 0.1 + (RT - 0.1) * k / 5, a + s * (gd + 0.95))  # their edge lies at the jamb's face
                c.colliders.append((x - 0.16, x + 0.16, yy - 0.16, yy + 0.16, GAL + 6, GAL - 0.05))
    # the gallery's balustrade
    for k in range(216):
        a0 = k * 360 / 216
        if off(a0 + 0.83, 0) < A_END - 0.5:
            continue
        p = [pol(r, x) for r in (RC - 0.35, RC - 0.2) for x in (a0, a0 + 360 / 216)]
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        c.colliders.append((min(xs), max(xs), min(ys), max(ys), GAL + 1.05, GAL - 0.3))


def _rows(ri, ro, z0, top, dy, y_min=0.0):
    """Collider rows of an annulus (or disc, ri = 0) about the room's axis, both halves."""
    out = []
    n = int(round((ro - y_min) / dy))
    for k in range(n):
        y0 = y_min + (ro - y_min) * k / n
        y1 = y_min + (ro - y_min) * (k + 1) / n
        xo = math.sqrt(max(0.0, ro * ro - y0 * y0))
        xi = math.sqrt(ri * ri - y1 * y1) if y1 < ri else 0.0
        for s in (-1, 1):
            ya, yb = sorted((s * y0, s * y1))
            if xi > 0:
                out += [(CX - xo, CX - xi, ya, yb, top, z0), (CX + xi, CX + xo, ya, yb, top, z0)]
            else:
                out.append((CX - xo, CX + xo, ya, yb, top, z0))
    return out


def _colonnade(c):
    """The ring of columns with its straight entablature (F8, F10), the gallery behind it and its railing."""
    col, leaves = corinthian()
    cols, caps = [], []
    for a in COL_ANGLES:
        x, y = pol(RC, a)
        cols.append(translate(rotate_z(col, a), x, y, FL))
        caps.append(translate(rotate_z(leaves, a), x, y, FL))
        c.colliders.append((x - 0.42, x + 0.42, y - 0.42, y + 0.42, FL + COL_H))
    c.add(_tag(merge(cols, material=MARBLE), "colonnade"), collide=False)
    c.add(merge(caps, material=CARVED), collide=False)
    c.marks["capital"] = [tuple(tuple(v) for v in _box_at(pol(RC, a), 0.65, FL + COL_H - 1.0, FL + COL_H)) for a in (37.5, 322.5)]
    hw = 0.34
    z = FL + COL_H
    c.add(ring([(z + z0, z + z1, RC - hw - o, RC + hw + o * 0.6) for z0, z1, o in INNER_ENT], MARBLE, A_END, 360 - A_END, tag="entablature"), collide=False)
    # straight returns to the piers of the chancel arch
    x0, x1 = CX + 9.7, ARCH_X[0] + 0.1
    ym = 4.06
    for s in (1, -1):
        parts = [box(x0, x1, ym - hw - o, ym + hw + o * 0.6, z + z0, z + z1, MARBLE) for z0, z1, o in INNER_ENT]
        # a round knuckle over the last column covers the joint of the ring and the return
        kx, ky = pol(RC, A_END)
        parts += [kit.lathe([(0, z + z0 + 0.002), (hw + o + 0.03, z + z0 + 0.002), (hw + o + 0.03, z + z1 + 0.002), (0, z + z1 + 0.002)], 24, MARBLE, center=(kx, ky))
                  for z0, z1, o in INNER_ENT[:-1]]
        z0, z1, o = INNER_ENT[-1]
        parts.append(kit.lathe([(0, z + z0 + 0.002), (hw + o + 0.03, z + z0 + 0.002), (hw + o + 0.03, z + z1 - 0.004), (0, z + z1 - 0.004)], 24, MARBLE, center=(kx, ky)))
        m = merge(parts, material=MARBLE)
        c.add(m if s > 0 else mirror_y(m), collide=False)
    # gallery floor: the ring, and the pieces cut along the returns
    zs, zt = GAL - GAL_T, GAL
    ri, ro = RC - 0.55, R + E
    # its underside lies level with a moulding of the entablature (both baked black where they overlapped,
    # 2026-12-23), so the slab's lower part stops inside the entablature and only a thin top reaches its edge
    zm, inset = zt - 0.09, 0.27
    c.add(ring([(zs, zt - 0.02, ri + inset, ro), (zm, zt, ri, ro)], FLOOR, 25.0, 335.0, tag="gallery"), collide=False)
    for s in (1, -1):
        for a0, a1 in ((15.0, 17.5), (17.5, 20.0), (20.0, 22.5), (22.5, 25.0)):
            for r, y, z0, z1 in ((ri + inset, ym - hw + 0.07, zs, zt - 0.02), (ri, ym - hw - 0.2, zm, zt)):
                poly = kit.clip_convex([pol(r, a0), pol(ro, a0), pol(ro, a1), pol(r, a1)], 0.0, -1.0, -y)
                if len(poly) >= 3:
                    m = extrude(poly, "z", z0, z1, FLOOR)
                    c.add(m if s > 0 else mirror_y(m), collide=False)
    # its ceiling side is white: a thin skin under the slab
    c.add(ring([(zs - 0.08, zs + 0.02, RC + 0.3, ro)], WHITE, 21.0, 339.0), collide=False)
    # railing: low piers over the columns, crossed iron bars between them
    piers, bars = [], []
    rr = RC - 0.28
    for a in COL_ANGLES:
        m = merge([box(-0.17, 0.17, -0.2, 0.2, GAL - 0.03, GAL + 1.02, MARBLE), box(-0.21, 0.21, -0.24, 0.24, GAL + 0.98, GAL + 1.08, MARBLE)], material=MARBLE)
        x, y = pol(rr, a)
        piers.append(translate(rotate_z(m, a), x, y, 0.0))
    for a, b in zip(COL_ANGLES, COL_ANGLES[1:]):
        half = rr * math.sin(math.radians((b - a) / 2)) - 0.15
        org = (*pol(rr * math.cos(math.radians((b - a) / 2)), (a + b) / 2), GAL)
        bars.append(place(railing(half), (a + b) / 2 - 90, org))
    for s in (1, -1):                              # along the returns, towards the chancel
        xa, xb = pol(rr, A_END)[0] + 0.2, ARCH_X[0] + 0.35
        bars.append(translate(railing((xb - xa) / 2), (xa + xb) / 2, s * (ym - 0.1), GAL))
        c.colliders.append((xa - 0.3, xb + 0.4, *sorted((s * (ym - 0.2), s * ym)), GAL + 1.05, GAL - 0.3))
    c.add(merge(piers, material=MARBLE), collide=False)
    c.add(merge(bars, material=GILT), collide=False)


def _box_at(p, h, z0, z1):
    return (p[0] - h, p[1] - h, z0), (p[0] + h, p[1] + h, z1)


def railing(half):
    """A run of the gallery railing, x -half..half: two rails and crossed bars with a ring where they meet."""
    out = [PRE._rod_u(-half, half, 0.0, 0.94, 1.0, 0.03), PRE._rod_u(-half, half, 0.0, 0.10, 0.15, 0.022)]
    n = max(1, round(2 * half / 0.85))
    w = 2 * half / n
    for k in range(n):
        xa, xb = -half + w * k, -half + w * (k + 1)
        out.append(PRE._rod((xa, -0.007, 0.13), (xb, -0.007, 0.96), 0.014))
        out.append(PRE._rod((xa, 0.007, 0.96), (xb, 0.007, 0.13), 0.014))
        if k:
            out.append(PRE._rod((xa, 0.0, 0.13), (xa, 0.0, 0.96), 0.017))
        out.append(translate(kit.lathe([(0, -0.03), (0.055, 0.0), (0, 0.03)], 8, GILT), (xa + xb) / 2, 0.0, 0.545))
    return merge([replace(m, material=GILT) for m in out], material=GILT)


ALTAR_ANGLES = {90.0: "side_n", 270.0: "side_s"}


def _wall_order(c):
    """Flat pilasters behind the columns (as at Naples, S14), a cornice under the gallery, short pilasters
    between the windows and the cornice under the dome."""
    def pil(a, z0, z1, w, base=0.3, cap=0.34):
        h = math.degrees(w / 2 / R)
        k = 1.13
        return [ring([(z0 + base - 0.02, z1 - cap + 0.02, R - 0.12, R + E)], WHITE, a - h, a + h),
                ring([(z0 - 0.02, z0 + base, R - 0.17, R + E)], WHITE, a - h * k, a + h * k),
                ring([(z1 - cap, z1 - 0.12, R - 0.15, R + E), (z1 - 0.12, z1 + 0.02, R - 0.21, R + E)], WHITE, a - h * k, a + h * k)]
    low, high = [], []
    zc = GAL - GAL_T - 0.95
    for a in COL_ANGLES:
        if min(abs(a - x) for x in ALTAR_ANGLES) < 8:
            continue
        low += pil(a, FL, zc, 0.62)
    c.add(merge(low, material=WHITE), collide=False)
    c.add(ring([(zc, zc + 0.35, R - 0.10, R + E), (zc + 0.35, zc + 0.70, R - 0.06, R + E), (zc + 0.70, zc + 0.9, R - 0.22, R + E)],
               WHITE, 20.0, 340.0), collide=False)
    zu = SPRING - 0.80
    for a in list(range(45, 331, 30)) + [ARCH_PIL, 360 - ARCH_PIL]:
        high += pil(float(a), GAL, zu, 0.70)
    c.add(merge(high, material=WHITE), collide=False)
    c.add(ring([(zu + z0, zu + z1, R - 0.05 - o, R + E) for z0, z1, o in UPPER_ENT], WHITE), collide=False)


def _dome(c):
    """The coffered hemisphere (F22: five rings of coffers; here 24 to a ring) with gilded rosettes (F13 asks for
    restraint: one flower to a coffer), its round opening with an iron frame, and the outside: an attic, three
    steps and a low lead dome."""
    a_lines = []
    for k in range(24):
        a_lines += [(15 * k - 1.3, 15 * k + 1.3, False), (15 * k + 1.3, 15 * (k + 1) - 1.3, True)]
    b_lines, ph = [(0.0, 3.6, False)], 3.6
    for k in range(5):
        h = 12.4
        for _ in range(20):
            h = 12.4 * math.cos(math.radians(ph + h / 2))
        b_lines.append((ph, ph + h, True))
        ph += h
        rib = 2.6 * math.cos(math.radians(ph)) if k < 4 else 0.0
        if rib:
            b_lines.append((ph, ph + rib, False))
            ph += rib
    top = math.degrees(math.acos((OC_R + 0.06) / R))
    mid = (ph + top) / 2
    b_lines += [(ph, mid, False), (mid, top, False)]

    def S(a, b, d):
        r, a, b = R + d, math.radians(a), math.radians(b)
        return (CX + r * math.cos(b) * math.cos(a), r * math.cos(b) * math.sin(a), SPRING + r * math.sin(b))
    m, cen = coffered(S, a_lines, b_lines, WHITE, depth=0.15, outer=0.52, wrap=True)
    c.add(_tag(m, "dome"), collide=False)
    ros = []
    for a, b, d in cen:
        p = S(a, b, d)
        q = S(a, b, d - 1.0)
        ros.append(rosette(p, tuple(q[k] - p[k] for k in range(3)), (0.0, 0.0, 1.0), 0.40 * math.cos(math.radians(b))))
    c.add(merge(ros, material=GILT), collide=False)
    # the eye: a curb through both shells, a moulded ring below, iron bars
    zi = SPRING + math.sqrt(R * R - (OC_R + 0.06) ** 2)
    RL = 14.26
    zo = SPRING + math.sqrt(RL * RL - 3.0 ** 2)
    c.add(ring([(zi - 0.10, zo + 0.55, OC_R, OC_R + 0.42)], WHITE), collide=False)
    c.add(ring([(zi - 0.20, zi + 0.02, OC_R + 0.04, OC_R + 0.36), (zi - 0.13, zi + 0.02, OC_R + 0.34, OC_R + 0.62)], GILT, tag="oculus"), collide=False)
    c.add(ring([(zo + 0.50, zo + 0.68, OC_R - 0.02, OC_R + 0.55)], ROOF), collide=False)
    zb = zo + 0.35
    bars = [box(-OC_R - 0.1, OC_R + 0.1, -0.035, 0.035, zb - 0.05, zb + 0.05, ROOF)]
    bars = [translate(rotate_z(bars[0], 45 * k), CX, 0.0, 0.004 * k) for k in range(4)]
    bars.append(ring([(zb - 0.04, zb + 0.06, 1.25, 1.32)], ROOF, step=15.0))
    c.add(merge(bars, material=ROOF), collide=False)
    # outside
    # the plinth and the lower string stop in the walls of the block and the chancel (run round in full they
    # crossed the stair passage and hung across the chancel)
    low = [(0.0, FL + 0.55, RO - E, RO + 0.22), (FL + 0.5, FL + 0.68, RO - E, RO + 0.14),
           (GAL - 0.45, GAL - 0.15, RO - E, RO + 0.12), (GAL - 0.17, GAL + 0.05, RO - E, RO + 0.22)]
    c.add(merge([ring(low, TRIM, a, b) for a, b in ((16.5, 138.5), (221.5, 343.5))], material=TRIM), collide=False)
    c.add(ring([(WALL_TOP - 1.55, WALL_TOP - 1.35, RO - E, RO + 0.10), (WALL_TOP - 0.75, WALL_TOP - 0.55, RO - E, RO + 0.16),
                (WALL_TOP - 0.57, WALL_TOP - 0.2, RO - E, RO + 0.48), (WALL_TOP - 0.22, WALL_TOP + 0.06, R + 0.3, RO + 0.62)], TRIM,
               tag="rotunda"), collide=False)
    zz = SPRING
    c.add(ring([(zz + 0.1, zz + 2.0, 14.1, 15.0)], STONE), collide=False)
    c.add(ring([(zz + 1.95, zz + 2.2, 13.8, 15.12), (zz + 2.2, zz + 2.9, 13.5, 14.72), (zz + 2.9, zz + 3.6, 13.2, 14.32), (zz + 3.6, zz + 4.3, 12.9, 13.92)],
               TRIM), collide=False)
    n = 14
    p0, p1 = math.asin(4.2 / RL), math.acos((OC_R + 0.3) / RL)
    st = []
    for k in range(n):
        u, v = p0 + (p1 - p0) * k / n, p0 + (p1 - p0) * (k + 1) / n
        st.append((u, v))
    b = kit.Builder()
    angs = [math.radians(5 * i) for i in range(72)]
    P = lambda r, ph_, a: (CX + r * math.cos(ph_) * math.cos(a), r * math.cos(ph_) * math.sin(a), zz + r * math.sin(ph_))
    for i in range(72):
        a, a2 = angs[i], angs[(i + 1) % 72]
        for u, v in st:
            b.face((P(RL, u, a), P(RL, u, a2), P(RL, v, a2), P(RL, v, a)))
            b.face((P(RL - 0.12, v, a), P(RL - 0.12, v, a2), P(RL - 0.12, u, a2), P(RL - 0.12, u, a)))
        b.face((P(RL - 0.12, p0, a), P(RL - 0.12, p0, a2), P(RL, p0, a2), P(RL, p0, a)))
        b.face((P(RL, p1, a), P(RL, p1, a2), P(RL - 0.12, p1, a2), P(RL - 0.12, p1, a)))
    c.add(_out(b.mesh(ROOF)), collide=False)
    c.marks["outer-dome"] = [((CX - 14.3, -14.3, zz + 2.0), (CX + 14.3, 14.3, zo + 0.7))]


def _floor(c):
    """The marble pavement: rings and radial bands about the centre (F33: geometric patterns in coloured marble)."""
    z0, z1 = FL - 0.2, FL
    c.add(disc(1.0, z0, z1, RED, step=15.0), collide=False)
    c.add(ring([(z0, z1, 1.0, 1.5)], MARBLE, step=7.5), collide=False)
    c.add(ring([(z0, z1, 1.5, 1.75)], GREY, step=7.5), collide=False)
    bands, fields, reds = [], [], []
    for k in range(24):
        a = 7.5 + 15 * k
        bands.append(ring([(z0, z1, 1.75, 9.2)], GREY, a - 1.1, a + 1.1))
        fields.append(ring([(z0, z1, 1.75, 5.2), (z0, z1, 5.6, 9.2)], FLOOR, a + 1.1, a + 13.9, step=3.2))
        reds.append(ring([(z0, z1, 5.2, 5.6)], RED, a + 1.1, a + 13.9, step=3.2))
    c.add(merge(bands, material=GREY), collide=False)
    c.add(_tag(merge(fields, material=FLOOR), "marble-floor"), collide=False)
    c.add(merge(reds, material=RED), collide=False)
    c.add(ring([(z0, z1, 9.2, 9.5)], RED), collide=False)
    c.add(ring([(z0, z1, 9.5, 11.7)], MARBLE), collide=False)
    c.add(ring([(z0, z1, 11.7, 11.95)], GREY), collide=False)
    c.add(ring([(z0, z1, 11.95, R + E)], FLOOR), collide=False)
    c.colliders += [(*r[:4], FL) for r in _rows(0.0, RO - 0.3, 0.0, FL, 1.0)]
    c.colliders += _rows(RC - 0.5, R + 0.1, GAL - GAL_T, GAL, 0.35, y_min=4.06)
    c.colliders += [(x0, x1, y0, y1, t, b) for x0, x1, y0, y1, t, b in _west_gallery()]


def _west_gallery():
    """The gallery's floor on the west side, over the door (|y| < 4.06): the east side is open to the chancel."""
    out = []
    n = 12
    for k in range(n):
        y0, y1 = 4.06 * k / n, 4.06 * (k + 1) / n
        xo, xi = math.sqrt((R + 0.1) ** 2 - y0 ** 2), math.sqrt((RC - 0.5) ** 2 - y1 ** 2)
        for s in (-1, 1):
            ya, yb = sorted((s * y0, s * y1))
            out.append((CX - xo, CX - xi, ya, yb, GAL, GAL - GAL_T))
    return out


# --- The chancel ---

def _chancel(c, seed):
    x0, x1 = CX + 13.3, AX
    zs = GAL                                                      # springing of arch, vault and semi-dome
    zp = FL + PLAT
    # walls with a window each
    L = AX + 0.3 - (CX + 13.0)
    op = Opening(L / 2 - 0.5, 1.7, FL + 3.4, FL + 6.0, "round")
    top = FL + 13.0
    for s in (1, -1):
        deg, org = 0, (CX + 13.0, CH, 0.0)
        wall, fps = placed_wall(L, top, CH_T, [op], STONE, deg, org)
        win, pane = opening_window("chancel-n" if s > 0 else "chancel-s", op, CH_T, deg, org, "front", seed=seed)
        seed += 1
        fr = translate(_band(op, 0.2, 0.07, WHITE, sill=True), *org)
        fo = translate(_out(Mesh([(x, CH_T - y, z) for x, y, z in _band(op, 0.24, 0.09, TRIM, sill=True).verts], _band(op, 0.24, 0.09, TRIM, sill=True).faces, TRIM)), *org)
        if s < 0:
            wall, pane, fr, fo = (mirror_y(m) for m in (wall, pane, fr, fo))
            win = ch.mirror_window(win, "chancel-s")
            fps = [ch.mirror_footprint(f) for f in fps]
        for m in (wall, pane, fr, fo):
            c.add(m, collide=False)
        c.windows.append(win)
        c.colliders += [(x0_, x1_, y0_, y1_) for x0_, x1_, y0_, y1_ in fps]
    # the arch to the round room, on two piers under the returns of the ring's entablature
    ax0, ax1 = ARCH_X
    for s in (1, -1):
        ya, yb = sorted((s * (CH - 0.04), s * 4.72))
        yo = sorted((s * (CH - 0.04), s * 4.90))     # out to the wall's last pilaster: a 12 cm slit between them baked black
        c.add(merge([box(ax0, ax1, *yo, FL - 0.1, FL + COL_H + 0.05, WHITE),
                     box(ax0 - 0.07, ax1, ya - 0.07, yb + 0.07, FL - 0.1, FL + 0.35, WHITE),
                     box(ax0 - 0.06, ax1, ya - 0.06, yb + 0.06, FL + COL_H - 0.3, FL + COL_H + 0.02, WHITE)], material=WHITE), collide=False)
        c.colliders.append((ax0 - 0.05, ax1 + 0.1, ya - 0.04, yb + 0.1))
        c.colliders.append((ax0, ax1, *sorted((s * CH, s * 5.4))))
    z = FL + COL_H
    arch = translate(BAR._vault_band(ax0, ax1, CH - 0.10, 4.72, WHITE, n=24), 0.0, 0.0, zs - 0.02)
    lip = translate(BAR._vault_band(ax0 - 0.09, ax0 + 0.1, 4.45, 4.84, WHITE, n=24), 0.0, 0.0, zs - 0.02)
    c.add(_tag(merge([arch, lip], material=WHITE), None), collide=False)
    # entablature along the walls and round the apse
    for s in (1, -1):
        parts = [box(ax0 + 0.05, AX + 0.02, CH - 0.03 - o * 0.6, CH + E, z + z0, z + z1 + (0.02 if z1 == ENT_H else 0), WHITE) for z0, z1, o in INNER_ENT]
        parts += [box(xp - 0.32, xp + 0.32, CH - 0.10, CH + E, zp - 0.02, z + 0.02, WHITE) for xp in (CX + 14.2, AX - 0.45)]
        parts += [box(xp - 0.37, xp + 0.37, CH - 0.15, CH + E, za, zb, WHITE) for xp in (CX + 14.2, AX - 0.45) for za, zb in ((zp - 0.02, zp + 0.3), (z - 0.3, z + 0.01))]
        m = merge(parts, material=WHITE)
        c.add(m if s > 0 else mirror_y(m), collide=False)
    # above the springing the semi-dome closes the room: the wall there stands behind its shell
    apse = [half_lathe([(CH, 0.0), (CH + APSE_T, 0.0), (CH + APSE_T, zs + 0.05), (CH, zs + 0.05)], 24, STONE, center=(AX, 0.0)),
            half_lathe([(CH + 0.45, zs), (CH + APSE_T, zs), (CH + APSE_T, FL + 11.4), (CH + 0.45, FL + 11.4)], 24, STONE, center=(AX, 0.0))]
    for m in apse:
        c.add(m, collide=False)
    c.add(merge([half_lathe([(CH - 0.03 - o * 0.6, z + z0), (CH + E, z + z0), (CH + E, z + z1), (CH - 0.03 - o * 0.6, z + z1)], 24, WHITE, center=(AX, 0.0))
                 for z0, z1, o in INNER_ENT], material=WHITE), collide=False)
    # coffered barrel vault and semi-dome
    Sb = lambda a, b, d: (a, (CH + d) * math.cos(math.radians(b)), zs + (CH + d) * math.sin(math.radians(b)))
    # it starts 5 cm inside the arch, whose soffit is 10 cm lower: the vault's flat panels reached through it
    m, cen = coffered(Sb, lines(ax1 - E, AX + 0.02, 4, 0.28), lines(0.0, 180.0, 7, 4.5, edge=5.0), WHITE, depth=0.09, outer=0.42)
    c.add(_tag(m, "chancel-vault"), collide=False)
    ros = []
    for a, b, d in cen:
        p, q = Sb(a, b, d), Sb(a, b, d - 1)
        ros.append(rosette(p, tuple(q[k] - p[k] for k in range(3)), (1.0, 0.0, 0.0), 0.22))
    Sd = lambda a, b, d: (AX + (CH + d) * math.cos(math.radians(b)) * math.cos(math.radians(a)), (CH + d) * math.cos(math.radians(b)) * math.sin(math.radians(a)),
                          zs + (CH + d) * math.sin(math.radians(b)))
    bl = [(0.0, 5.0, False), (5.0, 24.0, True), (24.0, 28.0, False), (28.0, 45.0, True), (45.0, 49.0, False), (49.0, 63.0, True), (63.0, 78.0, False), (78.0, 90.0, False)]
    m, cen = coffered(Sd, lines(-90.0, 90.0, 9, 3.2), bl, WHITE, depth=0.09, outer=0.42)
    c.add(m, collide=False)
    for a, b, d in cen:
        p, q = Sd(a, b, d), Sd(a, b, d - 1)
        ros.append(rosette(p, tuple(q[k] - p[k] for k in range(3)), (0.0, 0.0, 1.0), 0.24 * math.cos(math.radians(b)) + 0.03))
    c.add(merge(ros, material=GILT), collide=False)
    # east wall over the apse, roofs, cornices
    # its ends stop inside the side walls: flush with their outer faces they baked as a black strip beside the apse
    Le = 2 * (CH + CH_T - E)
    c.add(place(kit.wall(Le, top, 0.6, [Opening(Le / 2 - CH - 0.1, 2 * CH + 0.2, 0.0, zs, "round")], STONE), 90, (AX + 0.4, -Le / 2, 0.0)), collide=False)
    W = CH + CH_T
    gz = top + 1.7
    c.add(extrude([(-W, top - 0.02), (W, top - 0.02), (0.0, gz - 0.05)], "x", AX - 0.18, AX + 0.38, STONE), collide=False)
    xw = CX + 14.3
    c.add(kit.gable_roof(xw, AX + 0.4, -W, W, top + 0.18, gz + 0.18, 0.42, ROOF, thickness=0.22), collide=False)
    cor = []
    for s in (1, -1):
        for z0, z1, o in ((top - 1.1, top - 0.95, 0.07), (top - 0.45, top - 0.25, 0.14), (top - 0.27, top + 0.03, 0.34)):
            m = box(xw, AX + 0.4 + o * 0.9, W - E, W + o, z0, z1, TRIM)
            cor.append(m if s > 0 else mirror_y(m))
    cor += [box(xw, AX + 0.4, W - E, W + 0.18, 0.0, FL + 0.55, TRIM), mirror_y(box(xw, AX + 0.4, W - E, W + 0.18, 0.0, FL + 0.55, TRIM))]
    for z0, z1, o in ((0.0, FL + 0.55, 0.18), (GAL - 0.45, GAL - 0.15, 0.1), (FL + 10.95, FL + 11.15, 0.14), (FL + 11.13, FL + 11.42, 0.32)):
        cor.append(half_lathe([(W - E, z0), (W + o, z0), (W + o, z1), (W - E, z1)], 24, TRIM, center=(AX + 0.38, 0.0)))
    c.add(merge(cor, material=TRIM), collide=False)
    zr = FL + 11.45
    c.add(half_lathe([(0.0, zr + 2.35), (0.0, zr + 2.6), (W + 0.4, zr + 0.2), (W + 0.4, zr - 0.05)], 24, ROOF, center=(AX + 0.38, 0.0)), collide=False)
    # floor: two steps up across the chancel, a third under the altar
    for k, xs in enumerate((PLAT_X, PLAT_X + 0.38)):
        zt = FL + STEP * (k + 1)
        c.add(box(xs, AX, -CH + 0.02 if xs > ARCH_X[0] else -3.70, 3.70, zt - STEP - 0.1, zt, MARBLE if k == 0 else FLOOR), collide=False)
        c.colliders.append((xs, AX + CH, -CH, CH, zt))
    c.add(half_lathe([(0.0, FL - 0.1), (CH + E, FL - 0.1), (CH + E, zp), (0.0, zp)], 24, FLOOR, center=(AX, 0.0)), collide=False)
    # apse colliders
    for k in range(24):
        a, b = math.radians(-90 + 7.5 * k), math.radians(-82.5 + 7.5 * k)
        p = [(AX + r * math.cos(t), r * math.sin(t)) for r in (CH, CH + 0.25) for t in (a, b)]
        q = [(AX + r * math.cos(t), r * math.sin(t)) for r in (W - 0.25, W) for t in (a, b)]
        for g in (p, q):
            c.colliders.append((min(v[0] for v in g), max(v[0] for v in g), min(v[1] for v in g), max(v[1] for v in g)))
    c.colliders.append((AX, AX + 0.4, CH, W))
    c.colliders.append((AX, AX + 0.4, -W, -CH))
    # pane and rail of the communion: a low rail across the arch with a gate
    for s in (1, -1):
        y0, y1 = 0.75, CH - 0.05
        xr = CX + 12.0
        parts = [box(xr - 0.11, xr + 0.11, y0, y1, zp - 0.03, zp + 0.12, ALTAR_MAT), box(xr - 0.14, xr + 0.14, y0, y1, zp + 0.72, zp + 0.84, ALTAR_MAT)]
        parts += [box(xr - 0.13, xr + 0.13, y - 0.12, y + 0.12, zp + 0.08, zp + 0.76, ALTAR_MAT) for y in (y0 + 0.12, y1 - 0.12)]
        nb = 8
        for k in range(nb):
            yb = y0 + 0.24 + (k + 0.5) * (y1 - y0 - 0.48) / nb
            parts.append(kit.lathe([(0.0, zp + 0.1), (0.075, zp + 0.1), (0.05, zp + 0.2), (0.085, zp + 0.36), (0.045, zp + 0.62), (0.075, zp + 0.74), (0.0, zp + 0.74)],
                                   8, ALTAR_MAT, center=(xr, yb)))
        m = merge(parts, material=ALTAR_MAT)
        c.add(_tag(m if s > 0 else mirror_y(m), "communion-rail"), collide=False)
        c.colliders.append((xr - 0.14, xr + 0.14, *sorted((s * y0, s * y1))))
    return seed


# --- Altars ---

def aedicule(slot, col_h, mat_shaft, base_h=1.15, back=E):
    """An altar frame like a small temple front, in a local frame against a wall at y = 0, facing -y: a base, two
    free columns, a straight entablature and a pediment (F7: column, entablature, pediment) round the canvas of
    `slot`. Returns (meshes with the canvas last, half width, top)."""
    cw, chh = AP.canvas(slot)
    r = col_h / 20
    hw = cw / 2 + 0.16 + 0.16 + r * 1.4
    ent = base_h + col_h
    out = [box(-hw - r * 1.6, hw + r * 1.6, -0.62, back, 0.0, base_h, REVET),
           box(-hw - r * 1.6 - 0.05, hw + r * 1.6 + 0.05, -0.67, back, base_h - 0.1, base_h + 0.02, ALTAR_MAT)]
    out.append(box(-hw - r, hw + r, -0.16, back, base_h, ent + 0.02, WHITE))
    zc = (base_h + ent) / 2
    out.append(box(-cw / 2 - 0.13, cw / 2 + 0.13, -0.27, -0.14, zc - chh / 2 - 0.13, zc + chh / 2 + 0.13, GILT))
    parts = dict(plinth=(2.7 * r, 0.09), base_h=0.12, capital_h=0.34, abacus=(2.9 * r, 0.07))
    for s in (-1, 1):
        out.append(translate(kit.column(r, col_h - 0.62, mat_shaft, segments=16, **parts), s * hw, -0.40, base_h))
    w = hw + r * 1.5
    for z0, z1, o in ((0.0, 0.18, 0.0), (0.18, 0.40, -0.02), (0.40, 0.48, 0.07), (0.48, 0.58, 0.14)):
        out.append(box(-w - o, w + o, -0.40 - r * 1.3 - o, back, ent + z0, ent + z1, WHITE))
    zt = ent + 0.58
    rise = (w + 0.14) * 0.42
    out.append(extrude([(-w, zt - 0.02), (w, zt - 0.02), (0.0, zt + rise - 0.03)], "y", -0.40 - r, back, WHITE))
    for s in (-1, 1):
        out.append(extrude([(s * (w + 0.16), zt - 0.02), (s * (w + 0.16), zt + 0.10), (0.0, zt + rise + 0.10), (0.0, zt + rise - 0.03)],
                           "y", -0.40 - r * 1.3 - 0.14, back, WHITE))
    out.append(translate(rotate_x_disc(0.17), 0.0, -0.40 - r - 0.0, zt + rise * 0.36))
    out.append(furnish.altar_canvas(AP, slot, zc, y_front=-0.31, y_back=-0.26))
    return out, w, zt + rise


def rotate_x_disc(r, material=GILT):
    """A gilded roundel facing -y, its back at y = 0."""
    m = kit.lathe([(0, -0.03), (r, -0.03), (r, 0.03), (0.72 * r, 0.05), (0, 0.035)], 16, material)
    return Mesh([(x, -z, y) for x, y, z in m.verts], m.faces, material)


def _mensa(w, d, top, y0=-0.55):
    """An altar in front of an aedicule: stone, a linen cloth, a marble-panelled front with a gilded cross."""
    st = merge([box(-w / 2, w / 2, y0 - d, y0, 0.0, top - 0.1, ALTAR_MAT), box(-w / 2 - 0.07, w / 2 + 0.07, y0 - d - 0.07, y0, top - 0.12, top - 0.02, ALTAR_MAT)], material=ALTAR_MAT)
    cl = box(-w / 2 - 0.08, w / 2 + 0.08, y0 - d - 0.08, y0, top - 0.03, top, LINEN)
    fr = box(-w / 2 + 0.1, w / 2 - 0.1, y0 - d - 0.03, y0 - d + 0.02, 0.1, top - 0.18, REVET)
    yf = y0 - d - 0.06
    cr = merge([box(-0.035, 0.035, yf, yf + 0.05, 0.25, top - 0.28, GILT), box(-0.17, 0.17, yf + 0.004, yf + 0.05, top - 0.52, top - 0.45, GILT)], material=GILT)
    return [st, cl, fr, cr]


def _altars(c):
    zp = FL + PLAT + 0.15
    # high altar in the apse: the painting in its frame, the altar before it with a small round temple as tabernacle
    xb = AX + 2.35
    c.add(box(xb - 3.3, xb + 0.3, -2.3, 2.3, zp - 0.2, zp, MARBLE), collide=False)
    c.colliders.append((xb - 3.3, xb + 0.3, -2.3, 2.3, zp))
    ms, hw, top = aedicule("high", 4.35, RED, base_h=1.5, back=0.5)
    for m in ms[:-1]:
        c.add(place(m, -90, (xb, 0.0, zp)), collide=False)
    c.add(_tag(place(ms[-1], -90, (xb, 0.0, zp)), AP.TAGS["high"]), collide=False)
    c.colliders.append((xb - 0.7, xb + 0.6, -hw - 0.1, hw + 0.1))
    alt = _mensa(2.7, 0.95, 1.05, y0=-0.6)
    for m in alt:
        c.add(_tag(place(m, -90, (xb, 0.0, zp)), "high-altar"), collide=False)
    c.colliders.append((xb - 1.65, xb - 0.55, -1.45, 1.45, zp + 1.05))
    za = zp + 1.05
    grad = box(xb - 0.95, xb - 0.55, -1.38, 1.38, za - 0.03, za + 0.2, REVET)
    c.add(grad, collide=False)
    zt, xt = za, xb - 1.08
    tab = [kit.lathe([(0, zt - 0.02), (0.30, zt - 0.02), (0.30, zt + 0.07), (0.26, zt + 0.07), (0.26, zt + 0.12), (0, zt + 0.12)], 32, GILT, center=(xt, 0.0)),
           kit.lathe([(0, zt + 0.1), (0.14, zt + 0.1), (0.14, zt + 0.5), (0, zt + 0.5)], 24, GILT, center=(xt, 0.0)),
           kit.lathe([(0, zt + 0.48), (0.24, zt + 0.48), (0.24, zt + 0.515), (0.25, zt + 0.52), (0.25, zt + 0.545), (0.285, zt + 0.565), (0.285, zt + 0.585), (0.215, zt + 0.59), (0.215, zt + 0.605)]
                     + [(0.2 * math.cos(t * math.pi / 16), zt + 0.605 + 0.185 * math.sin(t * math.pi / 16)) for t in range(8)] + [(0, zt + 0.79)], 32, GILT, center=(xt, 0.0))]
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        tab.append(kit.lathe([(0, zt + 0.1), (0.025, zt + 0.1), (0.02, zt + 0.5), (0, zt + 0.5)], 8, GILT, center=(xt + 0.215 * math.cos(a), 0.215 * math.sin(a))))
    c.add(_tag(merge(tab, material=GILT), "high-altar"), collide=False)
    c.add(translate(rotate_z(furnish.altar_cross(0.45), 90), xt, 0.0, zt + 0.77), collide=False)
    cands = []
    for y in (0.52, 0.86, 1.2):
        for s in (1, -1):
            m, p = furnish.candlestick(0.62)
            c.add(translate(m, xb - 0.76, s * y, za + 0.2), collide=False)
            cands.append((xb - 0.76, s * y, za + 0.2 + p[2]))
    c.candles = sorted(cands)
    m, p = furnish.hanging_lamp(FL + 4.2, GAL + CH - 0.2)
    c.add(translate(m, CX + 15.4, 0.0, 0.0), collide=False)
    c.lamps.append((CX + 15.4, 0.0, p[2]))
    c.sanctuary = [(AX - 0.8, 0.0), (AX - 2.0, 0.0)]
    # side altars on the cross axis of the round room
    for a, slot in ALTAR_ANGLES.items():
        deg = a - 90
        org = (*pol(R, a), FL)
        ms, hw, top = aedicule(slot, 3.5, RED, base_h=1.35, back=0.12)
        for m in ms[:-1]:
            c.add(place(m, deg, org), collide=False)
        c.add(_tag(place(ms[-1], deg, org), AP.TAGS[slot]), collide=False)
        c.add(place(box(-1.7, 1.7, -2.0, 0.05, -0.05, STEP, MARBLE), deg, org), collide=False)
        s = 1 if a < 180 else -1
        yy = lambda d0, d1: sorted((s * (R - d0), s * (R - d1)))
        c.colliders.append((CX - 1.7, CX + 1.7, *yy(0, 2.0), FL + STEP))
        c.colliders.append((CX - hw - 0.1, CX + hw + 0.1, *yy(-0.1, 0.72), GAL - 0.4))
        for m in _mensa(2.1, 0.7, 1.0, y0=-0.6):
            c.add(_tag(place(translate(m, 0.0, 0.0, STEP), deg, org), None), collide=False)
        c.colliders.append((CX - 1.15, CX + 1.15, *yy(0.5, 1.4), FL + STEP + 1.0))
        for x in (-0.85, 0.85):
            m, p = furnish.candlestick(0.5)
            q = translate(m, x, -0.85, STEP + 1.0)
            c.add(place(q, deg, org), collide=False)
            c.candles.append(ch.place_point((x, -0.85, STEP + 1.0 + p[2]), deg, org))


# --- Stations, pulpit, bells (research/topics/added-furnishings.md) ---

# On the pilasters of the wall, two between the altar side and the door left out on each side; the first on the
# north, the Gospel side, beside the altar, and round by the west to the south (F1, F3)
STATION_ANGLES = tuple(a for a in COL_ANGLES if min(abs(a - x) for x in ALTAR_ANGLES) >= 8 and 30 < a < 330 and abs(a - 180) > 10)
PULPIT_C = (CX + 6.45, 6.85)           # before a column on the north side, facing the middle of the room


def _stations(c):
    """The fourteen Stations of the Cross: wooden crosses with gilt numbers (F1 to F3)."""
    assert len(STATION_ANGLES) == 14
    for n, a in enumerate(STATION_ANGLES, 1):
        for m in BT.station(n, 0.62, WOOD, GILT, FL + 1.80, FL + 1.52, 0.11):
            c.add(place(m, a - 90, (*pol(R - 0.12, a), 0.0)), collide=False)


def _pulpit(c):
    """A wooden pulpit with its sounding board (F4), backed by a column of the ring, its steps to the west."""
    px, py = PULPIT_C
    stone, wood, cols = furnish.pulpit(px, py, height=1.65, radius=1.05, stone=WOOD, wood=WOOD)
    # its foot and steps reach 5 cm into the floor
    stone, wood = (Mesh([(x, y, -E if abs(z) < 1e-6 else z) for x, y, z in m.verts], m.faces, m.material) for m in (stone, wood))
    for m in (stone, wood):                                       # built facing +y with its steps to +x: turned half round
        c.add(_tag(place(translate(m, -px, -py, 0.0), 180, (px, py, FL)), None), collide=False)
    for x0, x1, y0, y1, *z in cols:
        c.colliders.append((2 * px - x1, 2 * px - x0, 2 * py - y1, 2 * py - y0, *(v + FL for v in z)))


BELFRY_X, BELFRY_HALF = AX - 1.3, 1.1  # between the round room's top cornice and the apse


def _belfry(c):
    """A small belfry on the chancel's roof ridge, before the apse (F5); the form is ours."""
    z0 = FL + 13.0
    x, h = BELFRY_X, BELFRY_HALF
    z1 = z0 + 3.0
    for m in BT.shaft(x, 0.0, h, z0, z1, STONE, TRIM, pier=0.4):
        c.add(m, collide=False)
    m, z = BT.cornice(x, 0.0, h, z1, TRIM, steps=((0.10, 0.14), (0.22, 0.16)))
    c.add(m, collide=False)
    for m in BT.chamber(x, 0.0, h - 0.08, z - E, z + 3.2, STONE, TRIM, GILT, 1.0, 0.5, 1.9, t=0.35, pier=0.38, bell_r=0.42, beam=DOOR):
        c.add(m, collide=False)
    m, z = BT.cornice(x, 0.0, h - 0.08, z + 3.2, TRIM, steps=((0.11, 0.3), (0.24, 0.12), (0.34, 0.14)))
    c.add(m, collide=False)
    c.add(translate(kit.spire(h + 0.22, 0.95, ROOF, sides=4), x, 0.0, z - E), collide=False)
    for m in BT.cross(x, 0.0, z + 0.8, 1.1, GILT):
        c.add(m, collide=False)


# --- Furnishings of the round room ---

def candelabrum(h=2.1):
    """A tall gilded candelabrum after ancient ones: a three-sided foot, a slender turned stem, a wide pan."""
    foot = kit.spire(0.26, 0.5, GILT, sides=3)
    foot = Mesh([(x, y, z + 0.02) for x, y, z in foot.verts], foot.faces, GILT)
    prof = [(0, 0.3), (0.075, 0.32), (0.05, 0.45), (0.10, 0.58), (0.045, 0.72), (0.035, 1.2), (0.055, 1.3), (0.03, 1.4), (0.028, h - 0.18),
            (0.07, h - 0.12), (0.17, h - 0.03), (0.17, h), (0, h)]
    return merge([foot, kit.lathe(prof, 12, GILT)], material=GILT), (0.0, 0.0, h)


def _furnishings(c):
    for a in (120.0, 240.0):                                      # confessionals in the west niches
        wood, brass, _ = BAR.confessional(2.05, 0.9, 2.45)
        org = (*pol(R + 0.42, a), FL)
        c.add(_tag(place(wood, a - 90, org), "confessional"), collide=False)
        c.add(place(brass, a - 90, org), collide=False)
        for u in (-0.8, -0.4, 0.0, 0.4, 0.8):
            x, y = pol(R - 0.15, a - math.degrees(u / R))
            c.colliders.append((x - 0.28, x + 0.28, y - 0.28, y + 0.28, FL + 2.5))
    for a in (60.0, 300.0):                                       # candelabra before the east niches
        m, p = candelabrum()
        org = (*pol(R + 0.28, a), FL + NICHES[a][1])
        c.add(place(m, a - 90, org), collide=False)
        c.lamps.append((org[0], org[1], org[2] + p[2]))
    x, y = pol(12.3, 210.0)                                       # the font near the entrance
    for m in furnish.font("tub", 0.55, 1.0, stone=MARBLE, segments=24):
        c.add(_tag(translate(m, x, y, FL), None), collide=False)
    c.colliders.append((x - 0.5, x + 0.5, y - 0.5, y + 0.5, FL + 1.1))
    for a in (135.0, 225.0, 45.0, 315.0, 75.0, 105.0):            # benches along the wall
        m = translate(furnish.bench(1.6, 0.45, 0.36), -0.8, -0.5, 0.0)
        c.add(place(m, a - 90, (*pol(R, a), FL)), collide=False)
        for u in (-0.6, 0.0, 0.6):
            bx, by = pol(R - 0.3, a - math.degrees(u / R))
            c.colliders.append((bx - 0.22, bx + 0.22, by - 0.22, by + 0.22, FL + 0.45))


def _organ(c):
    """The organ behind the opening over the entrance (its place in a round church is plausible, not attested)."""
    w = ORGAN_OP[0] + 0.3
    wood, gilt, tin = [], [], []
    wood.append(box(-w / 2, w / 2, 0.0, 0.7, -0.05, 1.05, WHITE))
    wood.append(box(-w / 2, w / 2, 0.45, 0.7, 1.0, 4.6, WHITE))
    for x in (-w / 2 + 0.2, -0.62, 0.62, w / 2 - 0.2):
        wood.append(box(x - 0.09, x + 0.09, 0.0, 0.5, 1.0, 3.35, WHITE))
        gilt.append(box(x - 0.11, x + 0.11, -0.02, 0.5, 3.2, 3.34, GILT))
        gilt.append(box(x - 0.11, x + 0.11, -0.02, 0.5, 1.03, 1.13, GILT))
    wood.append(box(-w / 2, w / 2, -0.05, 0.5, 3.33, 3.5, WHITE))
    gilt.append(box(-w / 2, w / 2, -0.09, 0.5, 3.48, 3.56, GILT))
    wood.append(extrude([(-1.1, 3.54), (1.1, 3.54), (0.0, 4.05)], "y", 0.0, 0.5, WHITE))
    for x0, x1, n in ((-w / 2 + 0.3, -0.72, 5), (-0.52, 0.52, 9), (0.72, w / 2 - 0.3, 5)):
        for k in range(n):
            xc = x0 + (x1 - x0) * (k + 0.5) / n
            r = 0.42 * (x1 - x0) / n
            t = 3.12 - 0.5 * abs(k - (n - 1) / 2) / (n / 2)
            tin.append(kit.lathe([(0, 1.08), (0.3 * r, 1.1), (r, 1.38), (r, t), (0, t)], 8, TIN, center=(xc, 0.2)))
    org = (CX - R - 0.18, 0.0, GAL)
    for m in (merge(wood, material=WHITE), merge(gilt, material=GILT), merge(tin, material=TIN)):
        c.add(_tag(place(m, 90, org), None), collide=False)
    c.colliders.append((CX - R - 0.9, CX - R + 0.05, -w / 2, w / 2, GAL + 6, GAL - 0.05))


# --- Vestibule, stairs and portico ---

def _drum_x(y, r=14.4):
    return CX - math.sqrt(r * r - y * y)


def _strips(x0, y0, y1, n, z0, z1, material, r=14.4):
    """A slab from x0 to the round wall between y0 and y1, in n strips."""
    out = []
    for k in range(n):
        ya, yb = y0 + (y1 - y0) * k / n, y0 + (y1 - y0) * (k + 1) / n
        out.append(box(x0, _drum_x((ya + yb) / 2, r), ya, yb, z0, z1, material))
    return merge(out, material=material)


def _block(c, seed):
    """The vestibule block between the portico and the round room: west wall, side walls, vestibule, two stairs."""
    top = EAVE - 0.3
    ops = [Opening(OUT - DOOR_W / 2, DOOR_W, FL, FL + DOOR_H, "rect")]
    wall, _ = placed_wall(2 * OUT, EAVE - PENT + 0.02, FT, ops, STONE, -90, (-FT, OUT, 0.0))
    # placed at -90 degrees the wall's front (local y = 0) faces west
    c.add(wall, collide=False)
    for s in (-1, 1):
        c.colliders.append((-FT, 0.0, *sorted((s * DOOR_W / 2, s * OUT))))
    c.colliders.append((-FT, 0.0, -DOOR_W / 2, DOOR_W / 2, EAVE, FL + DOOR_H))
    c.add(box(-FT + 0.04, -0.04, -OUT + 0.04, OUT - 0.04, EAVE - PENT, top, STONE), collide=False)
    # portal: architrave and a cornice on consoles, two open leaves
    y = DOOR_W / 2
    fr = [box(-FT - 0.12, -FT + E, s * y if s > 0 else -y - 0.36, y + 0.36 if s > 0 else -y, FL - 0.02, FL + DOOR_H + 0.05, TRIM) for s in (1, -1)]
    fr += [box(-FT - 0.12, -FT + E, -y - 0.36, y + 0.36, FL + DOOR_H, FL + DOOR_H + 0.36, TRIM),
           box(-FT - 0.08, -FT + E, -y - 0.36, y + 0.36, FL + DOOR_H + 0.34, FL + DOOR_H + 0.74, TRIM),
           box(-FT - 0.42, -FT + E, -y - 0.62, y + 0.62, FL + DOOR_H + 0.72, FL + DOOR_H + 0.95, TRIM)]
    for s in (1, -1):
        ya, yb = sorted((s * (y + 0.38), s * (y + 0.56)))
        fr.append(extrude([(-FT - 0.36, FL + DOOR_H + 0.74), (-FT + E, FL + DOOR_H + 0.74), (-FT + E, FL + DOOR_H - 0.1), (-FT - 0.12, FL + DOOR_H)], "y", ya, yb, TRIM))
    c.add(_tag(merge(fr, material=TRIM), None), collide=False)
    leaves = []
    for s in (1, -1):
        ya, yb = sorted((s * (y + 0.02), s * (y + 0.10)))
        leaf = [box(0.02, 1.3, ya, yb, FL + 0.02, FL + DOOR_H - 0.02, DOOR)]
        for za, zb in ((0.25, 1.5), (1.75, 3.2), (3.45, 4.75)):
            yc = sorted((s * (y - 0.015), s * (y + 0.05)))
            leaf.append(box(0.2, 1.12, *yc, FL + za, FL + zb, DOOR))
        leaves += leaf
        c.colliders.append((0.0, 1.32, *sorted((s * y, s * (y + 0.12)))))
    c.add(merge(leaves, material=DOOR), collide=False)
    # framed fields of the west wall beside the door
    for s in (1, -1):
        op = Opening(s * 6.0 - 1.15, 2.3, FL + 1.3, FL + 5.4, "rect")
        m = _band(op, 0.2, 0.08, TRIM, sill=True)
        m = merge([m, box(op.u0 - 0.35, op.u0 + op.width + 0.35, -0.2, E, FL + 5.62, FL + 5.82, TRIM)], material=TRIM)
        c.add(place(m, -90, (-FT, 0.0, 0.0)), collide=False)
    c.add(merge([box(-FT - 0.10, -FT + E, *sorted((s * (y + 0.9), s * (OUT - 1.1))), FL + 7.6, FL + 7.85, TRIM) for s in (1, -1)], material=TRIM), collide=False)
    c.add(merge([box(-FT - 0.14, -FT + E, *sorted((s * (y + 0.36), s * (OUT + 0.0))), FL - 0.02, FL + 0.6, TRIM) for s in (1, -1)], material=TRIM), collide=False)
    # side walls with the stair windows, plinth, string course
    xs1 = 10.42
    wst = Opening(1.55 + 0.6, 1.7, FL + 3.9, FL + 6.7, "round")   # above the flight that passes it
    wup = Opening(6.6 + 0.6, 1.7, GAL + 0.15, GAL + 0.38, "round")   # wide: the passage has no other window
    LS = xs1 + 0.6
    for s in (1, -1):
        org = (-0.6, IN, 0.0)
        wall, _ = placed_wall(LS, EAVE - PENT + 0.02, OUT - IN, [wst, wup], STONE, 0, org)
        ms = [wall]
        for name, op in (("stair", wst), ("passage", wup)):
            win, pane = opening_window(f"{name}-n", op, OUT - IN, 0, org, "front", seed=seed)
            seed += 1
            b = _band(op, 0.2, 0.08, TRIM, sill=True)
            ms += [pane, translate(_out(Mesh([(x, OUT - IN - y_, z) for x, y_, z in b.verts], b.faces, TRIM)), *org)]
            c.windows.append(win if s > 0 else ch.mirror_window(win, f"{name}-s"))
        # inside, a plain lining hides the back of the entablature
        ms.append(box(-0.02, _drum_x(IN - 0.1, RO) + 0.15, IN - 0.10, IN + 0.02, GAL + 1.42, EAVE - 0.32, WALL))
        ms.append(merge([box(-FT, xs1, OUT - E, OUT + 0.14, 0.0, FL + 0.6, TRIM), box(-FT, xs1, OUT - E, OUT + 0.10, FL + 7.6, FL + 7.85, TRIM)], material=TRIM))
        for m in ms:
            c.add(m if s > 0 else mirror_y(m), collide=False)
        c.colliders.append((-0.6, xs1, *sorted((s * IN, s * OUT))))
    # partitions between vestibule and stairs, with a door at the back
    for s in (1, -1):
        L = _drum_x(VEST + 0.2)
        dop = Opening(4.32, 1.05, FL, FL + 2.3, "rect")
        m = translate(kit.wall(L, top, PART, [dop], WALL), 0.0, VEST, 0.0)
        c.add(m if s > 0 else mirror_y(m), collide=False)
        fr = translate(_band(dop, 0.16, 0.05, WHITE), 0.0, VEST, 0.0)
        c.add(fr if s > 0 else mirror_y(fr), collide=False)
        ya, yb = sorted((s * VEST, s * (VEST + PART)))
        c.colliders += [(0.0, 4.32, ya, yb), (5.37, L, ya, yb), (4.32, 5.37, ya, yb, EAVE, FL + 2.3)]
    # vestibule: floor, coffered flat ceiling, pilaster strips
    c.add(box(-FT, 0.0, -DOOR_W / 2 - 0.04, DOOR_W / 2 + 0.04, FL - 0.2, FL + 0.005, MARBLE), collide=False)
    c.add(_strips(0.0, -VEST - 0.02, VEST + 0.02, 6, FL - 0.2, FL, FLOOR), collide=False)
    c.add(ring([(FL - 0.1, FL + 0.005, R - 0.02, RO + 0.05)], MARBLE, 180 - 5.15, 180 + 5.15), collide=False)
    c.add(_strips(-0.03, -VEST - 0.02, VEST + 0.02, 6, FL + 7.0, FL + 7.3, WHITE), collide=False)
    beams = [box(x - 0.18, x + 0.18, -VEST - 0.02, VEST + 0.02, FL + 6.72, FL + 7.05, WHITE) for x in (0.18, 2.1, 4.0, 5.95)]
    beams += [box(-0.02, 6.2, yy - 0.18, yy + 0.18, FL + 6.735, FL + 7.05, WHITE) for yy in (-VEST + 0.18, -1.4, 1.4, VEST - 0.18)]
    beams += [box(-0.02, 6.3, *sorted((s * (VEST - 0.10), s * (VEST + 0.03))), FL + 6.2, FL + 6.74, WHITE) for s in (1, -1)]
    beams += [box(-0.02, 6.3, *sorted((s * (VEST - 0.22), s * (VEST + 0.03))), FL + 6.5, FL + 6.72, WHITE) for s in (1, -1)]
    c.add(merge(beams, material=WHITE), collide=False)
    # organ room over it
    c.add(_strips(-0.03, -VEST - 0.02, VEST + 0.02, 6, GAL - 0.3, GAL, WHITE), collide=False)
    c.add(_strips(-0.05, -IN - 0.02, IN + 0.02, 16, top - 0.35, top - 0.05, WHITE), collide=False)
    # floors: podium colliders
    c.colliders.append((-FT, 7.5, -IN, IN, FL))
    _stairs(c)
    return seed


def _stairs(c):
    """A square stair round an open well on each side: from the vestibule's side door up five flights of ten rises
    to the gallery (F33: tribunes above the columns; the stairs are the game's)."""
    X0, X1 = ST_X
    Y0, Y1 = ST_Y
    w = ST_W
    cx0, cx1, cy0, cy1 = X0 + w, X1 - w, Y0 + w, Y1 - w
    corners = {"SE": (cx1, X1, Y0, cy0), "NE": (cx1, X1, cy1, Y1), "NW": (X0, cx0, cy1, Y1), "SW": (X0, cx0, Y0, cy0)}
    order = ("SE", "NE", "NW", "SW", "SE", "NE")
    treads = []                                                   # (x0, x1, y0, y1, top)
    n = 10
    for f in range(5):
        z0 = FL + f * n * RISE
        a = order[f]
        run = (cy1 - cy0) if a in ("SE", "NW") else (cx1 - cx0)
        t = run / (n - 1)
        for k in range(n - 1):
            z = z0 + (k + 1) * RISE
            if a == "SE":
                treads.append((cx1, X1, cy0 + k * t, cy0 + (k + 1) * t, z))
            elif a == "NE":
                treads.append((cx1 - (k + 1) * t, cx1 - k * t, cy1, Y1, z))
            elif a == "NW":
                treads.append((X0, cx0, cy1 - (k + 1) * t, cy1 - k * t, z))
            else:
                treads.append((cx0 + k * t, cx0 + (k + 1) * t, Y0, cy0, z))
        treads.append((*corners[order[f + 1]], z0 + n * RISE))
    parts = [box(a, b, y0, y1, max(FL - 0.1, z - 0.36), z, MARBLE) for a, b, y0, y1, z in treads]
    stair = merge([_grow(m, 0.02) for m in parts], material=MARBLE)
    # an open well, so that the light of the one window reaches every flight; an iron rail along its edge
    rail, e = [], 0.07
    ends = {"SE": ((cx1 + e, cy0), (cx1 + e, cy1)), "NE": ((cx1, cy1 + e), (cx0, cy1 + e)),
            "NW": ((cx0 - e, cy1), (cx0 - e, cy0)), "SW": ((cx0, cy0 - e), (cx1, cy0 - e))}
    for f in range(5):
        z0 = FL + f * n * RISE
        (xa, ya), (xb, yb) = ends[order[f]]
        at = lambda t: (xa + (xb - xa) * t, ya + (yb - ya) * t)
        rail.append(_rod((*at(-0.03), z0 + RISE + 0.88), (*at(1.03), z0 + n * RISE + 0.88), 0.03))
        for k in range(n - 1):
            q = at((k + 0.5) / (n - 1))
            zt_ = z0 + (k + 1) * RISE
            rail.append(PRE._rod((*q, zt_ - 0.05), (*q, z0 + RISE + 0.88 + (n - 1) * RISE * (k + 0.5) / (n - 1)), 0.014))
    rail = merge([replace(m, material=GILT) for m in rail], material=GILT)
    # the room's other two walls: linings on the west wall, and a wall between the stair and the passage
    zt = EAVE - 0.35
    end = translate(rotate_z(kit.wall(Y1 - Y0 + 0.04, zt, 0.35, [Opening(cy1 - Y0 + 0.1, w - 0.2, GAL, GAL + 2.3, "rect")], WALL), 90), X1 + 0.35, Y0 - 0.02, 0.0)
    lin = box(-0.03, X0, Y0 - 0.02, Y1 + 0.02, 0.0, zt, WALL)
    fl = box(X0 - 0.02, X1 + 0.02, Y0 - 0.02, Y1 + 0.02, FL - 0.3, FL - 0.003, FLOOR)
    side = box(cx1, X1, Y0, cy0, FL - 0.1, FL + 0.004, MARBLE)
    # above the last landing the shaft of the second flight is closed off by a thin wall
    shut = box(cx1 - 0.12, cx1 + 0.01, cy1 - 0.02, Y1 + 0.02, GAL - 0.45, EAVE - 0.4, WALL)
    psl = _strips(X1 + 0.33, Y0 - 0.02, Y1 + 0.02, 6, GAL - 0.35, GAL + 0.004, FLOOR)   # 4 mm over the door sill
    # the passage stops beside the gallery door: run on to the vestibule's wall, it ended in a dark corner
    stop = box(X1 + 0.33, _drum_x(PASS_Y - 0.12, RO) + 0.3, PASS_Y - 0.12, PASS_Y, GAL - 0.1, PASS_TOP, WALL)
    x0d = X1 + 0.35
    for s in (1, -1):
        for m, tag in ((stair, None), (rail, None), (end, None), (lin, None), (fl, None), (side, None), (shut, None), (psl, None), (stop, None)):
            c.add(_tag(m if s > 0 else mirror_y(m), tag), collide=False)
        flip = lambda y0, y1: (y0, y1) if s > 0 else (-y1, -y0)
        for a, b, y0, y1, z in treads:
            c.colliders.append((a, b, *flip(y0, y1), z, max(0.0, z - 0.36) if z > FL + 0.5 else 0.0))
        c.colliders.append((cx0, cx1, *flip(cy0, cy1)))
        c.colliders.append((0.0, X0, *flip(Y0, Y1)))
        c.colliders.append((cx1 - 0.12, cx1, *flip(cy1, Y1), EAVE, GAL - 0.45))
        c.colliders += [(X1, x0d, *flip(Y0, Y0 + cy1 - Y0 + 0.1)), (X1, x0d, *flip(Y1 - 0.1, Y1)),
                        (X1, x0d, *flip(cy1 + 0.1, Y1 - 0.1), GAL - 0.05), (X1, x0d, *flip(cy1 + 0.1, Y1 - 0.1), GAL + 6, GAL + 2.3)]
        c.colliders.append((X1, _drum_x(PASS_Y - 0.12, RO) + 0.3, *flip(PASS_Y - 0.12, PASS_Y), EAVE, GAL - 0.05))  # not into the doorway
        for k in range(10):                                        # passage floor to the gallery door
            y0 = Y0 + (Y1 - Y0) * k / 10
            y1 = Y0 + (Y1 - Y0) * (k + 1) / 10
            c.colliders.append((X1, _drum_x(y1, R - 0.1), *flip(y0, y1), GAL, GAL - 0.35))


def _rod(p, q, r):
    """PRE._rod for a rail along x or along y (that one keeps to a plane of constant y)."""
    if abs(q[0] - p[0]) > 1e-6:
        return PRE._rod(p, q, r)
    m = PRE._rod((p[1], -p[0], p[2]), (q[1], -q[0], q[2]), r)
    return Mesh([(-y, x, z) for x, y, z in m.verts], m.faces, m.material)


def _grow(m, e):
    """Widen a tread by e in plan, so that its ends stand in the walls."""
    xs, ys = [v[0] for v in m.verts], [v[1] for v in m.verts]
    xm, ym = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    return Mesh([(x + (e if x > xm else -e), y + (e if y > ym else -e), z) for x, y, z in m.verts], m.faces, m.material)


def _portico(c):
    """The temple front: six Ionic columns and one behind each corner one, a straight entablature, a pediment
    (F7, F34), on a podium of five steps."""
    c.add(box(PODIUM_X, -FT, -OUT - 0.5, OUT + 0.5, 0.0, FL, TRIM), collide=False)
    c.colliders.append((PODIUM_X, -FT, -OUT - 0.5, OUT + 0.5, FL))
    st = []
    for k in range(1, N_STEPS):
        x = PODIUM_X - 0.38 * k
        st.append(box(x, PODIUM_X + 0.05, -OUT - 0.5 + 0.002 * k, OUT + 0.5 - 0.002 * k, 0.0, FL - STEP * k, TRIM))
        c.colliders.append((x, PODIUM_X, -OUT - 0.5, OUT + 0.5, FL - STEP * k))
    c.add(merge(st, material=TRIM), collide=False)
    col = ionic()
    cols = [translate(col, PX, s * y, FL) for y in PCOL_Y for s in (1, -1)] + [translate(col, RCOL_X, s * PCOL_Y[2], FL) for s in (1, -1)]
    c.add(_tag(merge(cols, material=TRIM), "portico"), collide=False)
    for x, y in [(PX, s * y) for y in PCOL_Y for s in (1, -1)] + [(RCOL_X, s * PCOL_Y[2]) for s in (1, -1)]:
        c.colliders.append((x - 0.62, x + 0.62, y - 0.62, y + 0.62))
    # flat piers on the west wall and along the sides, answering the corner columns
    c.colliders += [(-FT - 0.22, -FT, *sorted((s * (OUT - 1.02), s * (OUT + 0.10)))) for s in (1, -1)]
    ant = []
    for s in (1, -1):
        for x0, x1, y0, y1 in ((-FT - 0.22, -FT + E, OUT - 1.02, OUT - E), (-FT - 0.22, -FT + 0.9, OUT - E, OUT + 0.10)):
            for z0, z1, o in ((FL - 0.02, FL + 0.5, 0.08), (FL + 0.45, FL + PCOL_H - 0.4, 0.0), (FL + PCOL_H - 0.45, FL + PCOL_H - 0.15, 0.06), (FL + PCOL_H - 0.17, FL + PCOL_H + 0.02, 0.12)):
                m = box(x0 - o, x1 + (o if x1 > -1 else 0), y0 - (o if y0 < OUT - 0.5 else 0), y1 + (o if y1 > OUT else 0), z0, z1, TRIM)
                ant.append(m if s > 0 else mirror_y(m))
    c.add(merge(ant, material=TRIM), collide=False)
    z = FL + PCOL_H
    fx = PX - 0.5
    front, sides = [], []
    for z0, z1, o in OUTER_ENT:
        front.append(box(fx - o, PX + 0.5 + min(o, 0.05), -OUT - o, OUT + o, z + z0, z + z1, TRIM))
        for s in (1, -1):
            xe = 10.42 if o < 0.2 else 10.75
            m = box(PX + 0.45, xe, OUT - 1.0 - (min(o, 0.05) if z1 < 1.5 else 0), OUT + o - 0.001, z + z0, z + z1, TRIM)
            sides.append(m if s > 0 else mirror_y(m))
    c.add(_tag(merge(front, material=TRIM), "straight-entablature"), collide=False)
    c.add(merge(sides, material=TRIM), collide=False)
    # ceiling of the porch with three deep beams
    ceil = [box(PX + 0.4, -FT + 0.1, -IN - 0.02, IN + 0.02, z + 1.45, z + 1.75, TRIM)]
    ceil += [box(PX + 0.4, -FT + 0.02, y - 0.3, y + 0.3, z + 0.9, z + 1.5, TRIM) for y in (-6.0, -2.0, 2.0, 6.0)]
    c.add(merge(ceil, material=TRIM), collide=False)
    # pediment: field, raking cornices, a wreath with a cross
    hw = OUT + 0.60
    sl = (RIDGE - EAVE) / hw
    c.add(extrude([(-hw + 1.2, EAVE - 0.03), (hw - 1.2, EAVE - 0.03), (0.0, RIDGE - 0.6)], "x", fx + 0.02, fx + 0.5, STONE), collide=False)
    rake = []
    for s in (1, -1):
        for lo, hi, o in ((-0.62, -0.42, 0.12), (-0.44, -0.18, 0.40), (-0.20, 0.06, 0.60)):
            pts = [(s * hw, EAVE + max(lo, -0.02) if lo > -0.02 else EAVE - 0.02), (s * hw, EAVE + hi + 0.02), (0.0, RIDGE + hi), (0.0, RIDGE + lo)]
            if hi < 0:
                yb = hw + hi / sl
                ya = hw + lo / sl
                pts = [(s * ya, EAVE - 0.02), (s * yb, EAVE - 0.02), (0.0, RIDGE + hi), (0.0, RIDGE + lo)]
            rake.append(extrude(pts, "x", fx - o, fx + 0.45 + 0.004 * o, TRIM))
    c.add(_tag(merge(rake, material=TRIM), "pediment"), collide=False)
    wr = []
    zc, xf = EAVE + 1.08, fx + 0.04
    for r_, w_, d_ in ((0.72, 0.17, 0.12), (0.66, 0.05, 0.17)):
        b = kit.Builder()
        rings = []
        for k in range(24):
            t = 2 * math.pi * k / 24
            rings.append([(x, r * math.cos(t), zc + r * math.sin(t)) for r, x in ((r_ - w_ / 2, xf), (r_ - w_ / 2, xf - d_), (r_ + w_ / 2, xf - d_), (r_ + w_ / 2, xf))])
        kit._sweep(b, rings + [rings[0]], [])
        wr.append(_out(b.mesh(TRIM)))
    wr += [box(xf - 0.12, xf, -0.06, 0.06, zc - 0.5, zc + 0.5, TRIM), box(xf - 0.115, xf, -0.32, 0.32, zc + 0.08, zc + 0.20, TRIM)]
    c.add(merge(wr, material=TRIM), collide=False)
    # stone cross on the ridge
    xm = fx + 0.1
    c.add(merge([box(xm - 0.3, xm + 0.3, -0.3, 0.3, RIDGE - 0.15, RIDGE + 0.45, TRIM), box(xm - 0.09, xm + 0.09, -0.09, 0.09, RIDGE + 0.4, RIDGE + 1.75, TRIM),
                 box(xm - 0.085, xm + 0.085, -0.42, 0.42, RIDGE + 1.12, RIDGE + 1.30, TRIM)], material=TRIM), collide=False)
    # lead roof in strips that follow the round wall
    roof = []
    n = 10
    for s in (1, -1):
        for k in range(n):
            ya, yb = hw * k / n, hw * (k + 1) / n
            xe = _drum_x(min((ya + yb) / 2, 11.0), 14.9)
            poly = [(fx + 0.3, s * ya), (xe, s * ya), (xe, s * yb), (fx + 0.3, s * yb)]
            roof.append(kit.sloped_slab(poly, (0.0, -s * sl, RIDGE), 0.22, ROOF))
    c.add(merge(roof, material=ROOF), collide=False)
    c.add(box(fx + 0.4, 6.3, -0.12, 0.12, RIDGE - 0.1, RIDGE + 0.07, ROOF), collide=False)


# --- All of it ---

def _round_boxes(r, z0, z1, cx=CX, half=False):
    """Boxes filling a circle of radius r (or its eastern half) without reaching far through its wall."""
    out = []
    ys = (0.0, 0.42, 0.68, 0.86, 1.0)
    for k, (a, b) in enumerate(zip(ys, ys[1:])):
        x = r * math.sqrt(1 - ((a * 0.35 + b * 0.65) if k else a) ** 2) if b < 1 else r * math.sqrt(1 - 0.93 ** 2)
        for s in ((1,) if k == 0 else (1, -1)):
            y0, y1 = (-b * r, b * r) if k == 0 else sorted((s * a * r, s * b * r))
            out.append(((cx if half else cx - x, y0, z0), (cx + x, y1, z1)))
    return out


def compose():
    c = Church(id="neoclassical", era=10)
    c.door = (-FT, 0.0, DOOR_W)
    c.panel = (-14.5, -7.0, 0.0)
    seed = 1000
    seed = _round_wall(c, seed)
    _colliders_round(c)
    _wall_order(c)
    _colonnade(c)
    _dome(c)
    _floor(c)
    seed = _chancel(c, seed)
    _altars(c)
    _furnishings(c)
    _stations(c)
    _pulpit(c)
    _belfry(c)
    _organ(c)
    seed = _block(c, seed)
    _portico(c)
    c.artwork = {CANVAS: AP.IMAGE}
    c.interiors = _round_boxes(R, FL, SPRING)
    # the dome: boxes that stay inside its curve, so the closed space between its two shells counts as unseen
    # (one box up to the crown took 1,200 m2 of lightmap for the back of the coffers)
    for z1, h in ((SPRING + 0.45 * R, 0.62 * R), (SPRING + 0.86 * R, 0.34 * R)):
        c.interiors.append(((CX - h, -h, SPRING), (CX + h, h, z1)))
    c.interiors += [((0.0, -VEST, FL), (_drum_x(0.0, RO), VEST, FL + 7.0)),
                    ((-FT, -DOOR_W / 2, FL), (0.0, DOOR_W / 2, FL + DOOR_H)),
                    ((_drum_x(0.0, RO) - 0.1, -1.2, FL), (CX - R + 0.1, 1.2, FL + IN_DOOR[1])),
                    ((ARCH_X[0], -CH, FL), (AX, CH, GAL + CH))]
    c.interiors += _round_boxes(CH, FL, GAL + CH, cx=AX, half=True)
    for s in (1, -1):
        c.interiors.append(((0.0, *sorted((s * ST_Y[0], s * ST_Y[1]))[:1], FL), (ST_X[1] + 0.35, sorted((s * ST_Y[0], s * ST_Y[1]))[1], EAVE - 0.6)))
        c.interiors.append(((ST_X[1], min(s * PASS_Y, s * ST_Y[1]), GAL), (_drum_x(ST_Y[1], R), max(s * PASS_Y, s * ST_Y[1]), EAVE - 0.6)))
        # the gallery beside that door, which the round room's boxes leave out
        c.interiors.append(((8.6, min(s * ST_Y[0], s * PASS_Y), GAL), (_drum_x(ST_Y[1], R), max(s * ST_Y[0], s * PASS_Y), EAVE - 0.6)))
        c.interiors.append(((3.9, min(s * VEST, s * ST_Y[0]), FL), (5.45, max(s * VEST, s * ST_Y[0]), FL + 2.3)))
    return c


def _inside(p):
    """Stone faces that belong to a room take the wall colour."""
    x, y, z = p
    r = math.hypot(x - CX, y)
    if FL - 0.3 < z < WALL_TOP - 0.02 and r < R + 0.75:
        return True
    if x > CX and abs(y) < CH + 0.5 and x < AX + 0.02 and FL - 0.3 < z < GAL + CH + 0.3 and r > R:
        return True
    if x >= AX and math.hypot(x - AX, y) < CH + 0.05 and FL - 0.3 < z < GAL + 0.2:
        return True
    if -0.02 <= x < 10.5 and abs(y) < IN + 0.5 and FL - 0.3 < z < EAVE and r > R + 0.7:
        return abs(y) < IN + 0.45 and not (r < RO - 0.01 and abs(y) > IN)
    return False


NIGHT_LANTERNS = ((-FT, 2.6, FL + 3.2),)


def build():
    c = compose()
    c.night_lanterns(*NIGHT_LANTERNS)
    meshes = [m if m.uvs is not None else box_uv(m, 2.0) for m in c.meshes]
    c.meshes = interior_split(meshes, c.interiors, {STONE: WALL}, inside=_inside)
    return c
