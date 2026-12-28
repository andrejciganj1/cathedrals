"""Rus' and Muscovy: an idealised five-domed Muscovite cross-in-square church of the 16th century, with
a free-standing tent-roofed bell tower.

Whitewashed walls divided by flat pilaster strips into three bays a side, each bay finished above by a
zakomara (the semicircular wall top that follows the vault behind it) and the roof laid over the
zakomary (F12, F13, F37); four piers carry the central drum on pendentives (the cross-in-square plan,
F16) and, above the roof, a square base with two shrinking tiers of keel-shaped kokoshniki (F20, F37);
the windowed central drum and four blind corner drums carry gilt onion domes (five domes, F15, F17,
F18, F19); three apses close the east end (F16); a vaulted porch stands before the west portal. Inside,
a high iconostasis of five tiers (local row with the Royal Doors and deacon doors, Deesis, Festivals,
Prophets, Forefathers; F29 to F32) stands on a raised solea with a semicircular ambo before the Royal
Doors. The bell tower is a square base, an open octagon of bells and an octagonal tent pierced by small
"ears", crowned by a little onion (F21, F25, F27).

Research: research/periods/russian-orthodox.md ("F" ids). Blender axes, metres; origin at the centre
of the porch's west door threshold at floor level; the main axis runs toward +x (east).
The icon panels use the material ICON with uvs into the icon atlas (iconostasis.py, made by
tools/icons.py): Church.artwork makes the atlas that material's colour map, embedded in the glb.
"""
from __future__ import annotations

import math

import furnish
import iconostasis as I
import kit
import rus_frescoes as F
from church import Church, _fix_orientation, cut, extrude, half_lathe, interior_split, opening_window, placed_wall
from churches.byzantine import _dome_shell, _drum_plinth, _pendentives, chain, pieces
from geom import Mesh, box_uv, merge, mirror_y, rotate_z, translate
from kit import Opening

# --- materials (existing textures.py recipes only) ---
WALL = "plaster_early_christian"  # whitewash outside (F24)
WALL_IN = "plaster_romanesque"  # plaster inside (interior_split)
TRIM = "stone_gothic"  # white limestone details (F24)
ROOF = "roof_lead"
GILT = "metal_brass"  # gilt domes and crosses (F18), gilt work of the iconostasis, bells
WOOD = furnish.WOOD
DOOR_WOOD = "wood_door"
FLOOR = "floor_flag"
ATLAS = "assets/icons/atlas.webp"
ICON = "icons"  # icon panels: the icon atlas as colour map (Church.artwork)
CLOTH = furnish.CLOTH

# --- plan ---
FACADE_T = 0.9
X0 = FACADE_T / 2  # porch west wall inner face (0.45)
PORCH_D = 4.0
X_PORCH_E = X0 + PORCH_D  # church west wall outer face (4.45)
PORCH_HALF_OUT, PORCH_HALF_IN = 5.0, 4.1
WALL_T = 1.2
X_N0 = X_PORCH_E + WALL_T  # naos west inner face (5.65)
ARM_D = 4.4
PIER_W = 1.4
HALF_C = 3.6  # central bay clear half-span
X_P0 = X_N0 + ARM_D  # 10.05
X_P1 = X_P0 + PIER_W  # 11.45
CX = X_P1 + HALF_C  # 15.05: central dome axis
X_P2 = CX + HALF_C  # 18.65
X_P3 = X_P2 + PIER_W  # 20.05
X_E = X_P3 + ARM_D  # 24.45: naos east inner face
XA = X_E + WALL_T  # 25.65: east outer face, apse chord
Y_P0 = HALF_C  # 3.6
Y_P1 = Y_P0 + PIER_W  # 5.0
Y_IN = Y_P1 + ARM_D  # 9.4
Y_OUT = Y_IN + WALL_T  # 10.6
X_W = X_PORCH_E  # church body west outer face
FLOOR_TOP = 0.02

# Facade bays (pilaster strips at their boundaries): three a side, the middle one over the cross arm
BAY_EDGE = PIER_W / 2  # the bay boundaries run through the piers' middles
BAYS_X = [(X_W, X_P0 + BAY_EDGE), (X_P0 + BAY_EDGE, X_P2 + BAY_EDGE), (X_P2 + BAY_EDGE, XA)]  # 6.3, 8.6, 6.3 m
BAYS_Y = [(-Y_OUT, -(Y_P0 + BAY_EDGE)), (-(Y_P0 + BAY_EDGE), Y_P0 + BAY_EDGE), (Y_P0 + BAY_EDGE, Y_OUT)]

# --- elevation ---
PIER_TOP = 10.0  # arches and cross-arm barrel vaults spring here
VAULT_CROWN = PIER_TOP + HALF_C  # 13.6
VAULT_T = 0.5
ARCH_T = 0.65
CORNER_SPRING = 7.6
CORNER_CROWN = CORNER_SPRING + ARM_D / 2  # 9.8
SPANDREL_TOP = 11.0
WALL_TOP = 12.0  # springing of the zakomary
ROOF_T = 0.3
OVERHANG = 0.25
TUCK = 0.15
ROOF_STEP = 0.3  # heightfield grid of the roof

# --- drum, kokoshniki, domes ---
BASE_HALF = 5.3  # square base over the crossing, above the roof
BASE_TOP = 16.4
TIER2_HALF = 4.75
DRUM_Z0 = 18.4
DRUM_Z1 = 23.4
DRUM_FACETS = 12
R_DRUM = HALF_C  # inner apothem 3.6
DRUM_T = 0.7
DRUM_WIN = (0.9, 2.6, 19.3)  # width, height, sill
DOME_T = 0.4
DOME_TOP = DRUM_Z1 + R_DRUM  # 27.0 (inner)
KOKOSHNIK_H = (1.9, 1.7)  # keel rise of the two tiers
CORNER_DOMES = [(sum(bx) / 2, sum(by) / 2) for bx in (BAYS_X[0], BAYS_X[2]) for by in (BAYS_Y[0], BAYS_Y[2])]
CORNER_DRUM_R, CORNER_DRUM_Z = 1.75, (14.0, 19.6)

# --- porch ---
PORCH_SPRING, PORCH_CROWN = 4.4, 6.2
PORCH_WALL_TOP = 6.6
PORCH_RIDGE = 9.0
DOOR_W, DOOR_H = 2.6, 4.0
PORTAL_W, PORTAL_H = 2.4, 4.2

# --- apses & sanctuary ---
APSE_R = 3.6
APSE_FACETS = 9
APSE_SPRING = 6.6
APSE_WALL_TOP = 8.4
SIDE_APSE_Y = (Y_P1 + Y_IN) / 2  # 7.2
SIDE_APSE_R = 1.8
SIDE_APSE_FACETS = 5
SIDE_APSE_SPRING = 4.0
SIDE_APSE_TOP = 6.0
SIDE_APSE_T = 0.9
APSE_DOME_T = 0.35  # the half domes' shells
APSE_BOX = ((X_E, -APSE_R, 0.0), (XA + APSE_R, APSE_R, APSE_SPRING + APSE_R))
DRUM_BOX = ((CX - (R_DRUM - 0.15), -(R_DRUM - 0.15), VAULT_CROWN - 0.5),
            (CX + (R_DRUM - 0.15), R_DRUM - 0.15, DOME_TOP))
# Walkable places the room boxes leave out (the exposure reads the interiors: a spot in none of them
# is lit as out of doors, 2026-12-13): the side apses with the arches into them (two boxes each,
# inside the half disc) and the west doorway from the porch. Not rooms for the plaster split (build).
_SA_TOP = SIDE_APSE_SPRING + SIDE_APSE_R
PASSAGE_BOXES = [
    *[((X_E, s * SIDE_APSE_Y - b * SIDE_APSE_R, 0.0), (XA + a * SIDE_APSE_R, s * SIDE_APSE_Y + b * SIDE_APSE_R, _SA_TOP))
      for s in (1, -1) for a, b in ((0.5, 0.86), (0.86, 0.5))],
    ((X_PORCH_E, -DOOR_W / 2, 0.0), (X_N0, DOOR_W / 2, DOOR_H)),
]

BEMA_STEP_H = 0.18
BEMA_Z = I.Z0  # solea and sanctuary floor (0.36)
SOLEA_X = (16.0, 16.4)  # first and second step
SCREEN_X0, SCREEN_X1 = 17.9, 18.35  # the iconostasis (nave face, sanctuary face)
PANEL_PROUD = 0.035
AMBO_R = (1.5, 1.1)
ALTAR = (22.2, 23.4, -0.6, 0.6, BEMA_Z + 1.0)
CANDLESTICK_H = 1.15
PANEL = (-12.0, 6.0, 0.0)

# --- bell tower (F27) ---
BELL_C = (1.5, 17.5)
BELL_BASE_HALF, BELL_BASE_TOP = 3.2, 7.5
BELL_OCT = 2.6  # apothem of the open octagon
BELL_OCT_TOP = 13.0
BELL_TENT_H = 11.0


def _tag(m, tag):
    m.tag = tag
    return m


def _merge(parts, material, tag=None):
    return merge(parts, material=material, tag=tag)


# --- facade helpers ---

def facade_prism(face, poly, d0, d1, material, centre=(CX, 0.0)):
    """Prism from a convex (u, z) polygon on a facade, swept outward from distance d0 to d1 off the
    centre: face "E"/"W" are the planes x = cx +/- d (u along +y / -y), "N"/"S" the planes y = cy +/- d
    (u along +x / -x), so u runs left to right seen from outside on every face."""
    cx, cy = centre
    if face == "E":
        return extrude([(cy + u, z) for u, z in poly], "x", cx + d0, cx + d1, material)
    if face == "W":
        return extrude([(cy - u, z) for u, z in poly], "x", cx - d1, cx - d0, material)
    if face == "N":
        return extrude([(cx - u, z) for u, z in poly], "y", cy + d0, cy + d1, material)
    if face == "S":
        return extrude([(cx + u, z) for u, z in poly], "y", cy - d1, cy - d0, material)
    raise ValueError(face)


def keel(t):
    """Keel-arch outline (F37) for t in [-1, 1]: 0 at the springings, 1 at the pointed top."""
    a = min(1.0, abs(t))
    return math.sqrt(max(0.0, 1 - a * a)) * (1 - 0.3 * (1 - a)) + 0.3 * (1 - a) ** 2


def strip_band(face, u0, u1, z_bot, z_top, d0, d1, material, n=14, centre=(CX, 0.0)):
    """Closed strips (merged) on a facade between the lower curve z_bot(u) and the upper z_top(u)."""
    parts = []
    for i in range(n):
        ua, ub = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        poly = [(ua, z_bot(ua)), (ub, z_bot(ub)), (ub, z_top(ub)), (ua, z_top(ua))]
        if min(poly[3][1] - poly[0][1], poly[2][1] - poly[1][1]) < 0.01:
            continue
        parts.append(facade_prism(face, poly, d0, d1, material, centre))
    return _merge(parts, material)


def kokoshnik(face, u0, u1, z0, rise, d0, d1, centre=(CX, 0.0)):
    """A keel-shaped kokoshnik (F37) between u0 and u1 on a facade: a plaster field 0.15 m above its
    base rising to `rise` more at the top, and a limestone frame band 0.1 m proud of it along the
    keel outline."""
    mid, half = (u0 + u1) / 2, (u1 - u0) / 2

    def top(u):
        return z0 + 0.15 + rise * keel((u - mid) / half)
    field = strip_band(face, u0, u1, lambda u: z0, top, d0, d1, WALL, n=16, centre=centre)
    frame = strip_band(face, u0 + 0.02, u1 - 0.02, lambda u: max(z0 + 0.05, top(u) - 0.24),
                       lambda u: top(u) + 0.03, d1 - 0.05, d1 + 0.1, TRIM, n=16, centre=centre)
    return [_tag(field, "kokoshniki"), _tag(frame, "kokoshniki")]


def square_ring(cx, cy, h_in, h_out, z0, z1, material):
    """Closed square ring from z0 to z1 between the squares of half widths h_in and h_out."""
    b = kit.Builder()
    corners = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    for k in range(4):
        (ax, ay), (bx, by) = corners[k], corners[(k + 1) % 4]
        oa, ob = (cx + ax * h_out, cy + ay * h_out), (cx + bx * h_out, cy + by * h_out)
        ia, ib = (cx + ax * h_in, cy + ay * h_in), (cx + bx * h_in, cy + by * h_in)
        b.face([(oa[0], oa[1], z1), (ob[0], ob[1], z1), (ib[0], ib[1], z1), (ia[0], ia[1], z1)])
        b.face([(ia[0], ia[1], z0), (ib[0], ib[1], z0), (ob[0], ob[1], z0), (oa[0], oa[1], z0)])
        b.face([(oa[0], oa[1], z0), (ob[0], ob[1], z0), (ob[0], ob[1], z1), (oa[0], oa[1], z1)])
        b.face([(ib[0], ib[1], z0), (ia[0], ia[1], z0), (ia[0], ia[1], z1), (ib[0], ib[1], z1)])
    return _fix_orientation(b, material)


# --- roof over the zakomary ---

def _bay(v, bays):
    """(centre, half width) of the bay that holds v (clamped to the outer bays)."""
    for a, b in bays:
        if v <= b + 1e-9:
            return (a + b) / 2, (b - a) / 2
    a, b = bays[-1]
    return (a + b) / 2, (b - a) / 2


def roof_top(x, y):
    """Top of the roof over the zakomary: per bay the higher of two crossing half-cylinders, one
    along y over the bay's x span (its arc shows on the north and south facades) and one along x
    (shown on the west and east facades), each springing from WALL_TOP - TUCK + ROOF_T at its
    bay's edges, so the roof's underside meets the walls' tympana (F12, F37)."""
    bx, rx = _bay(x, BAYS_X)
    by, ry = _bay(y, BAYS_Y)
    a = math.sqrt(max(0.0, rx * rx - (x - bx) ** 2))
    b = math.sqrt(max(0.0, ry * ry - (y - by) ** 2))
    return WALL_TOP - TUCK + ROOF_T + max(a, b)


def roof_under(x, y):
    return roof_top(x, y) - ROOF_T


def _breaks(lo, hi, must):
    pts = {round(lo, 6), round(hi, 6)}
    n = math.ceil((hi - lo) / ROOF_STEP)
    pts |= {round(lo + (hi - lo) * i / n, 6) for i in range(n + 1)}
    pts |= {round(m, 6) for m in must if lo <= m <= hi}
    out = sorted(pts)
    clean = [out[0]]
    for p in out[1:]:
        if p - clean[-1] > 0.02:
            clean.append(p)
    clean[-1] = round(hi, 6)
    return clean


def zakomara_roof(hole_half):
    """The roof as one closed heightfield shell, ROOF_T thick, over the church body plus OVERHANG,
    with a square hole of half width `hole_half` round the crossing (where the drum's base stands)."""
    x0, x1 = X_W - OVERHANG, XA + OVERHANG
    y0, y1 = -Y_OUT - OVERHANG, Y_OUT + OVERHANG
    must_x = [a for a, b in BAYS_X] + [b for a, b in BAYS_X] + [sum(b) / 2 for b in BAYS_X] + \
        [CX - hole_half, CX + hole_half]
    must_y = [a for a, b in BAYS_Y] + [b for a, b in BAYS_Y] + [sum(b) / 2 for b in BAYS_Y] + [-hole_half, hole_half]
    xs, ys = _breaks(x0, x1, must_x), _breaks(y0, y1, must_y)

    def inside(i, j):  # cell (i, j) is roof (not the hole)
        xm, ym = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
        return not (abs(xm - CX) < hole_half and abs(ym) < hole_half)
    b = kit.Builder()
    T = {}

    def top(i, j):
        k = (i, j)
        if k not in T:
            T[k] = (xs[i], ys[j], roof_top(xs[i], ys[j]))
        return T[k]

    def bot(i, j):
        x, y, z = top(i, j)
        return (x, y, z - ROOF_T)
    nx, ny = len(xs) - 1, len(ys) - 1
    for i in range(nx):
        for j in range(ny):
            if not inside(i, j):
                continue
            p00, p10, p11, p01 = top(i, j), top(i + 1, j), top(i + 1, j + 1), top(i, j + 1)
            b.face([p00, p10, p11])
            b.face([p00, p11, p01])
            q00, q10, q11, q01 = bot(i, j), bot(i + 1, j), bot(i + 1, j + 1), bot(i, j + 1)
            b.face([q00, q11, q10])
            b.face([q00, q01, q11])
            # side walls where the neighbour is outside the grid or in the hole
            for (di, dj), (a, c) in (((0, -1), ((i, j), (i + 1, j))), ((1, 0), ((i + 1, j), (i + 1, j + 1))),
                                     ((0, 1), ((i + 1, j + 1), (i, j + 1))), ((-1, 0), ((i, j + 1), (i, j)))):
                ni, nj = i + di, j + dj
                if 0 <= ni < nx and 0 <= nj < ny and inside(ni, nj):
                    continue
                b.face([bot(*a), bot(*c), top(*c), top(*a)])
    return _fix_orientation(b, ROOF)


def tympanum_poly(u_c, r, n=14):
    """(u, z) outline of a zakomara tympanum of half width r centred on u_c: from just under the wall
    top up into the roof slab (TUCK above its underside)."""
    pts = [(u_c - r, WALL_TOP - 0.05), (u_c + r, WALL_TOP - 0.05)]
    for i in range(n - 1, 0, -1):
        u = -r + 2 * r * i / n
        pts.append((u_c + u, WALL_TOP - TUCK + math.sqrt(max(0.0, r * r - u * u)) + TUCK))
    return pts


def _window(wid, size, z0, u_mid, thickness, deg, origin, inner, seed, splay=0.25):
    w, h, sill = size
    op = Opening(u_mid - w / 2, w, sill - z0, sill - z0 + h - w / 2, "round", splay=splay)
    win, pane = opening_window(wid, op, thickness, deg, origin, inner, glass="clear", seed=seed)
    return op, win, pane


def onion(cx, cy, z0, r_base, r_max, h, material, thickness=None, segments=24, rings=14):
    """Onion dome (F17) from z0 (radius r_base) swelling to r_max at 0.38 h and drawing in to a point
    at z0 + h, as a solid, or as a closed shell `thickness` thick (horizontally) over a dome inside."""
    prof = []
    for k in range(rings + 1):
        t = k / rings
        if t <= 0.38:
            s = t / 0.38
            r = r_base + (r_max - r_base) * math.sin(math.pi / 2 * s)
        else:
            s = (t - 0.38) / 0.62
            r = r_max * math.cos(math.pi / 2 * s) ** 1.6
        prof.append((r, z0 + h * t))
    prof[-1] = (0.0, z0 + h)
    if thickness is None:
        return kit.lathe([(0.0, z0)] + prof, segments, material, center=(cx, cy))
    inner = [(max(0.0, r - thickness), z) for r, z in reversed(prof[:-1])]
    inner[0] = (0.0, z0 + h - thickness * 1.6)
    return kit.lathe(prof + inner + [prof[0]], segments, material, center=(cx, cy))


def orthodox_cross(cx, cy, z0, height, material=GILT):
    """Gilt cross of three bars (the lowest slanting), broad face toward the west, on a ball."""
    w = 0.08 * height / 3.0 + 0.04
    parts = [kit.lathe([(0, z0 - 0.1), (0.18, z0 + 0.05), (0.2, z0 + 0.2), (0.12, z0 + 0.36), (0, z0 + 0.42)],
                       12, material, center=(cx, cy))]
    parts.append(kit.box(cx - w / 2, cx + w / 2, cy - w / 2, cy + w / 2, z0 + 0.35, z0 + height, material))
    za = z0 + 0.72 * height
    parts.append(kit.box(cx - w / 2, cx + w / 2, cy - 0.32 * height, cy + 0.32 * height, za - w / 2, za + w / 2, material))
    zt = z0 + 0.9 * height
    parts.append(kit.box(cx - w / 2 + 0.01, cx + w / 2 - 0.01, cy - 0.16 * height, cy + 0.16 * height,
                         zt - w * 0.4, zt + w * 0.4, material))
    zf, hf = z0 + 0.32 * height, 0.22 * height
    foot = [(cy - hf, zf + 0.12 * hf - w * 0.4), (cy + hf, zf - 0.12 * hf * 3 - w * 0.4),
            (cy + hf, zf - 0.12 * hf * 3 + w * 0.4), (cy - hf, zf + 0.12 * hf + w * 0.4)]
    parts.append(extrude(foot, "x", cx - w / 2 + 0.005, cx + w / 2 - 0.005, material))
    return _merge(parts, material)


# --- composition ---

def _porch(c, seed):
    """Vaulted porch before the west portal: door, side windows, groin vault, gable roof."""
    door = Opening(PORCH_HALF_OUT - DOOR_W / 2, DOOR_W, 0.0, DOOR_H - DOOR_W / 2, "round")
    w, fps = placed_wall(2 * PORCH_HALF_OUT, PORCH_WALL_TOP, FACADE_T, [door], WALL, 90, (X0, -PORCH_HALF_OUT, 0.0))
    c.add(w, collide=False)
    c.colliders.extend(fps)
    for side in (1, -1):
        origin = (X0, PORCH_HALF_IN if side > 0 else -PORCH_HALF_OUT, 0.0)
        op, win, pane = _window(f"porch-{'n' if side > 0 else 's'}", (0.9, 1.8, 2.2), 0.0, PORCH_D / 2,
                                FACADE_T, 0, origin, "front" if side > 0 else "back", seed, splay=0.0)
        seed += 1
        c.windows.append(win)
        c.add(pane, collide=False)
        m, fps = placed_wall(PORCH_D, PORCH_WALL_TOP, FACADE_T, [op], WALL, 0, origin)
        c.add(m, collide=False)
        c.colliders.extend(fps)
    v = kit.cross_vault(2 * PORCH_HALF_IN, PORCH_D, PORCH_CROWN - PORCH_SPRING, "round", WALL, n=14)[0]
    c.add(translate(v, X0, 0.0, PORCH_SPRING), collide=False)
    c.add(kit.gable_roof(-X0, X_PORCH_E + 0.1, -PORCH_HALF_OUT, PORCH_HALF_OUT, PORCH_WALL_TOP, PORCH_RIDGE,
                         0.3, ROOF), collide=False)
    gable = [(-PORCH_HALF_OUT, PORCH_WALL_TOP - 0.05), (PORCH_HALF_OUT, PORCH_WALL_TOP - 0.05),
             (0.0, PORCH_RIDGE - TUCK)]
    c.add(extrude(gable, "x", -X0, X0, WALL), collide=False)
    # open door leaves swung back against the porch's inner west face beside the doorway
    r_d = DOOR_W / 2 - 0.02
    spr = DOOR_H - DOOR_W / 2
    leaf = [(DOOR_W / 2 + 0.02, FLOOR_TOP), (DOOR_W, FLOOR_TOP)]
    leaf += [(DOOR_W + r_d * math.cos(a), spr + r_d * math.sin(a)) for a in (math.pi / 2 * (1 + k / 6) for k in range(7))]
    leaf[-1] = (DOOR_W / 2 + 0.02, spr)
    dl = extrude(leaf, "x", X0 + 0.02, X0 + 0.10, DOOR_WOOD)
    c.add(dl)
    c.add(mirror_y(dl))
    return seed


def _walls(c, seed):
    """West, north, south and east walls of the church body with windows, portal and apse arches;
    tympana of the zakomary above, plastered pilaster strips, a limestone plinth and archivolts outside."""
    span = 2 * Y_OUT
    # west wall (portal from the porch, corner-bay windows, upper window over the porch roof)
    ops = [Opening(Y_OUT - PORTAL_W / 2, PORTAL_W, 0.0, PORTAL_H - PORTAL_W / 2, "round")]
    for name, y, size in (("w-n", sum(BAYS_Y[2]) / 2, (0.9, 2.0, 4.35)), ("w-s", sum(BAYS_Y[0]) / 2, (0.9, 2.0, 4.35)),
                          ("w-hi", 0.0, (0.9, 2.2, 9.5))):
        op, win, pane = _window(f"west-{name}", size, 0.0, y + Y_OUT, WALL_T, 90, (X_N0, -Y_OUT, 0.0), "front", seed)
        seed += 1
        ops.append(op)
        c.windows.append(win)
        c.add(pane, collide=False)
    m, fps = placed_wall(span, WALL_TOP, WALL_T, ops, WALL, 90, (X_N0, -Y_OUT, 0.0))
    # its outer face is the porch's back wall and the facade beside it and over it: divided where the
    # porch's side walls and vault meet it, or the facade there takes the porch's inside plaster
    for s in (1, -1):
        m = cut(m, 1, s * (PORCH_HALF_IN + PORCH_HALF_OUT) / 2)
    m = cut(m, 2, PORCH_CROWN)
    c.add(m, collide=False)
    c.colliders.extend(fps)
    # north and south walls: lower and upper windows in each bay
    length = X_E - X_N0
    for side in (1, -1):
        # north: runs +x from the west, front face at y = Y_IN; south: runs -x from the east (180
        # degrees), front face at y = -Y_IN; the front faces (where the windows splay) are inside
        origin, deg = ((X_N0, Y_IN, 0.0), 0) if side > 0 else ((X_E, -Y_IN, 0.0), 180)
        tag = "n" if side > 0 else "s"
        ops = []
        wins = []
        for bi, (a, b) in enumerate(BAYS_X):
            um = (max(a, X_N0) + min(b, X_E)) / 2 - X_N0
            if bi == 1:
                wins += [(f"{tag}-mid-lo-w", um - 1.5, (0.95, 2.4, 4.35)), (f"{tag}-mid-lo-e", um + 1.5, (0.95, 2.4, 4.35)),
                         (f"{tag}-mid-hi", um, (0.9, 2.2, 9.5))]
            else:
                wins += [(f"{tag}-{bi}-lo", um, (0.9, 1.5, 4.35)), (f"{tag}-{bi}-hi", um, (0.8, 1.1, 6.4))]
        for wid, u, size in wins:
            u = u if side > 0 else length - u
            op, win, pane = _window(f"side-{wid}", size, 0.0, u, WALL_T, deg, origin, "front", seed)
            seed += 1
            ops.append(op)
            c.windows.append(win)
            c.add(pane, collide=False)
        m, fps = placed_wall(length, WALL_TOP, WALL_T, ops, WALL, deg, origin)
        c.add(m, collide=False)
        c.colliders.extend(fps)
    # east wall with the arches into the three apses
    ops = [Opening(Y_OUT - APSE_R, 2 * APSE_R, 0.0, APSE_SPRING, "round")]
    for s in (1, -1):
        ops.append(Opening(Y_OUT + s * SIDE_APSE_Y - SIDE_APSE_R, 2 * SIDE_APSE_R, 0.0, SIDE_APSE_SPRING, "round"))
    m, fps = placed_wall(span, WALL_TOP, WALL_T, ops, WALL, 90, (XA, -Y_OUT, 0.0))
    c.add(m, collide=False)
    c.colliders.extend(fps)

    # tympana of the zakomary (one per bay and facade) and their limestone archivolts
    for bays, faces in ((BAYS_Y, (("W", X_W, X_N0), ("E", X_E, XA))), (BAYS_X, (("N", Y_IN, Y_OUT), ("S", -Y_OUT, -Y_IN)))):
        for a, b in bays:
            u_c, r = (a + b) / 2, (b - a) / 2
            for face, d_in, d_out in faces:
                poly = [(u_c + u, z) for u, z in tympanum_poly(0.0, r)]
                if face in ("W", "E"):
                    m = extrude(poly, "x", d_in, d_out, WALL)
                    centre, uu = (CX, 0.0), (u_c if face == "E" else -u_c)
                    d = XA - CX if face == "E" else CX - X_W
                else:
                    m = extrude(poly, "y", d_in, d_out, WALL)
                    centre, uu, d = (0.0, 0.0), (-u_c if face == "N" else u_c), Y_OUT
                c.add(_tag(m, "zakomary"), collide=False)

                def lo(u, r=r, uu=uu):
                    return max(WALL_TOP - 0.05, WALL_TOP + math.sqrt(max(0.0, (r - 0.45) ** 2 - (u - uu) ** 2)))

                def hi(u, r=r, uu=uu):
                    return WALL_TOP - 0.1 + math.sqrt(max(0.0, (r - 0.08) ** 2 - (u - uu) ** 2))
                band = strip_band(face, uu - r + 0.08, uu + r - 0.08, lo, hi, d - 0.05, d + 0.1, TRIM, n=24, centre=centre)
                c.add(_tag(band, "zakomary"), collide=False)

    # pilaster strips at the bay boundaries and corners, a plinth and a cornice band under the zakomary
    for face in ("N", "S"):
        ys, sgn = (Y_OUT, 1) if face == "N" else (-Y_OUT, -1)
        for x in (BAYS_X[0][1], BAYS_X[1][1]):
            y0, y1 = sorted((ys - sgn * 0.05, ys + sgn * 0.14))
            c.add(kit.box(x - 0.45, x + 0.45, y0, y1, 0.55, WALL_TOP - 0.02, WALL))
    for face in ("W", "E"):
        xs, sgn = (X_W, -1) if face == "W" else (XA, 1)
        for y in (BAYS_Y[0][1], BAYS_Y[1][1]):
            if face == "W" and abs(y) < PORCH_HALF_OUT + 0.5:
                continue
            x0, x1 = sorted((xs - sgn * 0.05, xs + sgn * 0.14))
            c.add(kit.box(x0, x1, y - 0.45, y + 0.45, 0.55, WALL_TOP - 0.02, WALL))
    for xc, sx in ((X_W, -1), (XA, 1)):
        for sy in (1, -1):
            x0, x1 = sorted((xc - sx * 0.9, xc + sx * 0.14))
            y0, y1 = sorted((sy * (Y_OUT - 0.9), sy * (Y_OUT + 0.14)))
            c.add(kit.box(x0, x1, y0, y1, 0.55, WALL_TOP - 0.02, WALL))
    # plinth: west and east full width, north and south between them, 1 cm higher
    for xc, sx in ((X_W, -1), (XA, 1)):
        x0, x1 = sorted((xc - sx * 0.05, xc + sx * 0.2))
        for y0, y1 in ((-Y_OUT - 0.2, -PORCH_HALF_OUT + 0.05), (PORCH_HALF_OUT - 0.05, Y_OUT + 0.2)) if sx < 0 else \
                ((-Y_OUT - 0.2, Y_OUT + 0.2),):
            c.add(kit.box(x0, x1, y0, y1, 0.0, 0.6, TRIM))
    for sy in (1, -1):
        y0, y1 = sorted((sy * (Y_OUT - 0.05), sy * (Y_OUT + 0.2)))
        c.add(kit.box(X_W, XA, y0, y1, 0.0, 0.61, TRIM))
    return seed


def _interior(c):
    """Piers, triumphal arches, cross-arm barrel vaults, spandrel walls and corner groin vaults."""
    for px0, px1 in ((X_P0, X_P1), (X_P2, X_P3)):
        for py0, py1 in ((Y_P0, Y_P1), (-Y_P1, -Y_P0)):
            c.add(kit.box(px0, px1, py0, py1, 0.0, PIER_TOP + 0.05, WALL))  # no plinth or impost: painted from the floor into the arches
    for px0 in (X_P0, X_P2):
        c.add(translate(kit.barrel_vault(2 * HALF_C, PIER_W, ARCH_T, "round", WALL, n=24), px0, 0.0, PIER_TOP),
              collide=False)
    for py in (Y_P0, -Y_P1):
        arch = kit.barrel_vault(2 * HALF_C, PIER_W, ARCH_T, "round", WALL, n=24)
        c.add(translate(rotate_z(arch, 90), CX, py, PIER_TOP), collide=False)
    for vx0 in (X_N0, X_P3):
        c.add(translate(kit.barrel_vault(2 * HALF_C, ARM_D, VAULT_T, "round", WALL, n=24), vx0, 0.0, PIER_TOP),
              collide=False)
    for vy0 in (Y_P1, -Y_IN):
        v = kit.barrel_vault(2 * HALF_C, ARM_D, VAULT_T, "round", WALL, n=24)
        c.add(translate(rotate_z(v, 90), CX, vy0, PIER_TOP), collide=False)
    arm_op = [Opening(0.2, ARM_D - 0.4, 0.0, CORNER_SPRING, "round")]
    for sx in (X_N0, X_P3):
        for py0 in (Y_P0, -Y_P1):
            m, fps = placed_wall(ARM_D, SPANDREL_TOP, PIER_W, arm_op, WALL, 0, (sx, py0, 0.0))
            c.add(m, collide=False)
            c.colliders.extend(fps)
    for sy in (Y_P1, -Y_IN):
        for px1 in (X_P1, X_P3):
            m, fps = placed_wall(ARM_D, SPANDREL_TOP, PIER_W, arm_op, WALL, 90, (px1, sy, 0.0))
            c.add(m, collide=False)
            c.colliders.extend(fps)
    for bx0 in (X_N0, X_P3):
        for by0 in (Y_P1, -Y_IN):
            v = kit.cross_vault(ARM_D, ARM_D, CORNER_CROWN - CORNER_SPRING, "round", WALL, n=12)[0]
            c.add(translate(v, bx0, by0 + ARM_D / 2, CORNER_SPRING), collide=False)


def _drum_and_domes(c, seed):
    """Pendentives, the square base with two tiers of kokoshniki, the windowed drum, the inner dome and
    gilt onion, and the four blind corner drums with their onions and crosses."""
    for pm in _pendentives(CX, 0.0, HALF_C, HALF_C + PIER_W * 0.75, PIER_TOP, VAULT_CROWN, WALL):
        c.add(pm, collide=False)
    # inner skin of the base (circular inside, the base of the drum) and the stepped square outside
    c.add(_drum_plinth(CX, 0.0, R_DRUM, TIER2_HALF, VAULT_CROWN, DRUM_Z0, WALL, segments=24), collide=False)
    c.add(square_ring(CX, 0.0, TIER2_HALF - 0.05, BASE_HALF, VAULT_CROWN, BASE_TOP, WALL), collide=False)
    c.add(square_ring(CX, 0.0, R_DRUM + 0.3, TIER2_HALF + 0.12, DRUM_Z0 - 0.05, DRUM_Z0 + 0.1, ROOF), collide=False)
    c.add(square_ring(CX, 0.0, TIER2_HALF - 0.05, BASE_HALF + 0.12, BASE_TOP - 0.05, BASE_TOP + 0.08, ROOF),
          collide=False)
    # two tiers of kokoshniki (F20, F37): three a face below, two above; north and south ones stop
    # 1 cm short of the east and west ones and stand 1 cm higher (no coplanar faces at the corners)
    for half, n, rise, z0 in ((BASE_HALF, 3, KOKOSHNIK_H[0], BASE_TOP + 0.08), (TIER2_HALF, 2, KOKOSHNIK_H[1], DRUM_Z0 + 0.1)):
        for face in ("E", "W", "N", "S"):
            ew = face in ("E", "W")
            u_half = half + 0.25 if ew else half + 0.24 - 0.26
            zz = z0 if ew else z0 + 0.01
            for k in range(n):
                u0 = -u_half + 2 * u_half * k / n + 0.005
                u1 = -u_half + 2 * u_half * (k + 1) / n - 0.005
                for m in kokoshnik(face, u0, u1, zz - 0.05, rise, half - 0.05, half + 0.2):
                    c.add(m, collide=False)

    # the windowed drum (12 facets)
    n = DRUM_FACETS
    r_vertex = R_DRUM / math.cos(math.pi / n)
    verts = [(CX + r_vertex * math.cos(2 * math.pi * k / n + math.pi / n),
              r_vertex * math.sin(2 * math.pi * k / n + math.pi / n)) for k in range(n)]
    for k in range(n):
        ax, ay = verts[(k + 1) % n]
        bx, by = verts[k]
        length = math.hypot(bx - ax, by - ay)
        deg = math.degrees(math.atan2(by - ay, bx - ax))
        op, win, pane = _window(f"drum-{k}", DRUM_WIN, DRUM_Z0, length / 2, DRUM_T, deg, (ax, ay, DRUM_Z0),
                                "front", seed, splay=0.0)
        seed += 1
        c.windows.append(win)
        c.add(pane, collide=False)
        facet, _ = placed_wall(length, DRUM_Z1 - DRUM_Z0, DRUM_T, [op], WALL, deg, (ax, ay, DRUM_Z0))
        c.add(facet, collide=False)
        ang = 2 * math.pi * k / n + math.pi / n
        px, py = verts[k][0] + (DRUM_T + 0.06) * math.cos(ang), verts[k][1] + (DRUM_T + 0.06) * math.sin(ang)
        pil = translate(rotate_z(kit.box(-0.16, 0.16, -0.16, 0.16, DRUM_Z0, DRUM_Z1 - 0.02, TRIM), math.degrees(ang)),
                        px, py, 0.0)
        c.add(pil, collide=False)
    r_out = r_vertex + DRUM_T
    c.add(kit.lathe([(R_DRUM + 0.3, DRUM_Z1 - 0.3), (r_out + 0.3, DRUM_Z1 - 0.3), (r_out + 0.3, DRUM_Z1 - 0.02),
                     (R_DRUM + 0.3, DRUM_Z1 - 0.02), (R_DRUM + 0.3, DRUM_Z1 - 0.3)], 24, TRIM, center=(CX, 0.0)),
          collide=False)
    c.add(translate(_dome_shell(R_DRUM, DOME_T, WALL, segments=24, rings=12), CX, 0.0, DRUM_Z1), collide=False)
    # gilt onion over the inner dome, a hollow shell clear of it (F17, F18)
    on = onion(CX, 0.0, DRUM_Z1 - 0.05, r_out + 0.15, r_out + 1.05, 9.6, GILT, thickness=0.3)
    c.add(_tag(on, "onion-domes"), collide=False)
    tip = DRUM_Z1 - 0.05 + 9.6
    c.add(orthodox_cross(CX, 0.0, tip - 0.15, 3.6), collide=False)

    # four blind corner drums (five domes: Christ and the four evangelists, F19)
    for x, y in CORNER_DOMES:
        z0, z1 = CORNER_DRUM_Z
        r = CORNER_DRUM_R
        c.add(kit.lathe([(0, z0), (r, z0), (r, z1), (0, z1)], 20, WALL, center=(x, y)), collide=False)
        for k in range(8):
            a = 2 * math.pi * k / 8
            pil = translate(rotate_z(kit.box(r - 0.05, r + 0.1, -0.12, 0.12, z0 + 0.6, z1 - 0.02, TRIM), math.degrees(a)),
                            x, y, 0.0)
            c.add(pil, collide=False)
        c.add(kit.lathe([(r - 0.1, z1 - 0.25), (r + 0.25, z1 - 0.25), (r + 0.25, z1 - 0.02), (r - 0.1, z1 - 0.02),
                         (r - 0.1, z1 - 0.25)], 20, TRIM, center=(x, y)), collide=False)
        c.add(_tag(onion(x, y, z1 - 0.05, r + 0.1, r + 0.6, 4.6, GILT, segments=20), "onion-domes"), collide=False)
        c.add(orthodox_cross(x, y, z1 - 0.05 + 4.6 - 0.12, 2.3), collide=False)
    return seed


def _apse(c, x_chord, y_mid, r_in, wall_t, facets, win_facets, win_size, z_spring, z_wall_top, prefix, seed,
          splay=0.08):
    """Polygonal apse with windows, half dome and lead half-cone roof; walls collide as small cells;
    floor at the sanctuary's level."""
    angs = [math.radians(-90 + 180 * i / facets) for i in range(facets + 1)]
    V = [(x_chord + r_in * math.cos(a), y_mid + r_in * math.sin(a)) for a in angs]
    V[0], V[-1] = (x_chord, y_mid - r_in), (x_chord, y_mid + r_in)
    normals = []
    for i in range(facets):
        (ax, ay), (bx, by) = V[i + 1], V[i]
        ln = math.hypot(bx - ax, by - ay)
        normals.append((-(by - ay) / ln, (bx - ax) / ln))

    def out(p, nn):
        return (p[0] + wall_t * nn[0], p[1] + wall_t * nn[1])
    setback = r_in + APSE_DOME_T + 0.02 - r_in * math.cos(math.pi / (2 * facets))
    wn = 0
    for i, nrm in enumerate(normals):
        (ax, ay), (bx, by) = V[i + 1], V[i]
        ln = math.hypot(bx - ax, by - ay)
        deg = math.degrees(math.atan2(by - ay, bx - ax))
        ops = []
        if i in win_facets:
            op, win, pane = _window(f"{prefix}-{wn}", win_size, 0.0, ln / 2, wall_t, deg, (ax, ay, 0.0), "front", seed,
                                    splay=splay)
            wn += 1
            seed += 1
            ops.append(op)
            c.windows.append(win)
            c.add(pane, collide=False)
        facet, _ = placed_wall(ln, z_spring, wall_t, ops, WALL, deg, (ax, ay, 0.0))
        c.add(facet, collide=False)
        # over the springing the wall stands behind the half dome: the flat facets run inside its circle,
        # and their upper parts came through the dome in a zigzag
        upper, _ = placed_wall(ln, z_wall_top - z_spring, wall_t - setback, [], WALL, deg,
                               (ax + setback * nrm[0], ay + setback * nrm[1], z_spring))
        c.add(upper, collide=False)
        c.colliders.extend(pieces((ax, ay), (bx, by), wall_t, nrm))
    wedges = [[V[i], out(V[i], normals[i - 1]), out(V[i], normals[i])] for i in range(1, facets)]
    for v, nn in ((V[0], normals[0]), (V[-1], normals[-1])):
        q = out(v, nn)
        wedges.append([v, q, (x_chord, q[1])])
    for v, qa, qb in wedges:
        c.add(extrude([v, qa, qb], "z", 0.0, z_spring, WALL), collide=False)
        ex, ey = qb[0] - qa[0], qb[1] - qa[1]
        el = math.hypot(ex, ey)
        if el > 1e-9:
            nx, ny = -ey / el, ex / el
            mx, my = (qa[0] + qb[0]) / 2, (qa[1] + qb[1]) / 2
            if (v[0] - mx) * nx + (v[1] - my) * ny < 0:
                nx, ny = -nx, -ny
            c.colliders.extend(pieces(qa, qb, 0.2, (nx, ny), step=0.1))
    for i in range(1, facets):
        a, b = normals[i], normals[i - 1]
        c.add(extrude([(V[i][0] + setback * a[0], V[i][1] + setback * a[1]), out(V[i], a), out(V[i], b),
                       (V[i][0] + setback * b[0], V[i][1] + setback * b[1])], "z", z_spring, z_wall_top, WALL), collide=False)
    for v, nn in ((V[0], normals[0]), (V[-1], normals[-1])):
        q, s0 = out(v, nn), (v[0] + setback * nn[0], v[1] + setback * nn[1])
        c.add(extrude([(x_chord, s0[1]), s0, q, (x_chord, q[1])], "z", z_spring, z_wall_top, WALL), collide=False)
    dome = translate(kit.half_dome(r_in + APSE_DOME_T, WALL, n=2 * facets, thickness=APSE_DOME_T), x_chord, y_mid, z_spring)
    c.add(dome, collide=False)
    r_o = r_in + wall_t + OVERHANG
    z_eave = z_wall_top + 0.35
    z_apex = z_spring + r_in + 1.2
    roof = half_lathe([(0.0, z_apex - ROOF_T), (r_o, z_eave - ROOF_T), (r_o, z_eave), (0.0, z_apex)],
                      2 * facets, ROOF, center=(x_chord, y_mid))
    c.add(roof, collide=False)
    c.add(half_lathe([(r_in + wall_t - 0.05, z_wall_top - 0.3), (r_in + wall_t + 0.14, z_wall_top - 0.3),
                      (r_in + wall_t + 0.14, z_wall_top - 0.02), (r_in + wall_t - 0.05, z_wall_top - 0.02)],
                     2 * facets, TRIM, center=(x_chord, y_mid)), collide=False)
    floor = [(x_chord - WALL_T, y_mid - r_in)] + V + [(x_chord - WALL_T, y_mid + r_in)]
    c.add(extrude(floor, "z", -0.3, BEMA_Z + FLOOR_TOP, FLOOR), collide=False)
    return seed


def icon_panel(name, y_n, y_s, z0, z1, x_front, depth=PANEL_PROUD + 0.05, tag=None, rects=None, u_part=(0.0, 1.0)):
    """A board of `name` on the nave face of the iconostasis: its west face at x_front, `depth` deep,
    from y_n (left, seen from the nave) to y_s and z0 to z1; the west face maps the icon's atlas
    rectangle (u_part of its width), every other face the rectangle's bottom left corner."""
    m = kit.box(x_front, x_front + depth, y_s, y_n, z0, z1, ICON)
    u0, v0, u1, v1 = I.uv_rect(name, rects)
    ua, ub = u0 + (u1 - u0) * u_part[0], u0 + (u1 - u0) * u_part[1]
    uvs = []
    for f in m.faces:
        pts = [m.verts[k] for k in f]
        if all(abs(p[0] - x_front) < 1e-9 for p in pts):
            uvs.append([(ua + (ub - ua) * (y_n - p[1]) / (y_n - y_s), v0 + (v1 - v0) * (p[2] - z0) / (z1 - z0))
                        for p in pts])
        else:
            uvs.append([(ua, v0)] * len(pts))
    return Mesh(m.verts, m.faces, ICON, tag, uvs)


TIER_TAGS = {"local": "iconostasis", "doors": "royal-doors", "deesis": "deesis", "feasts": "feasts",
             "prophets": "prophets", "forefathers": "patriarchs"}


def _rod(pts, r, material=GILT, sides=6):
    """A round bar through pts (bends in one upright plane), pointed at both ends so that it unwraps as
    one island; the ends are buried in what it joins."""
    d = (pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1])
    ln = math.hypot(*d) or 1.0
    side = (-d[1] / ln, d[0] / ln, 0.0)
    rings = []
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        t = kit._unit(tuple(b[k] - a[k] for k in range(3)))
        up = kit._cross(t, side)
        rings.append([tuple(p[k] + r * (math.cos(w) * side[k] + math.sin(w) * up[k]) for k in range(3))
                      for w in (2 * math.pi * (j + 0.5) / sides for j in range(sides))])
    ends = [tuple(e[k] + 1.5 * r * kit._unit(tuple(e[j] - n[j] for j in range(3)))[k] for k in range(3))
            for e, n in ((pts[0], pts[1]), (pts[-1], pts[-2]))]
    b = kit._Builder()
    for j in range(sides):
        k = (j + 1) % sides
        for p, q in zip(rings, rings[1:]):
            b.face((p[j], p[k], q[k]))
            b.face((p[j], q[k], q[j]))
        b.face((ends[0], rings[0][k], rings[0][j]))
        b.face((ends[1], rings[-1][j], rings[-1][k]))
    return _fix_orientation(b, material)


def _casting(outline, x0, x1, material=GILT):
    """A flat plate with the (y, z) outline (any simple polygon, counterclockwise or not), x0 to x1:
    its two faces cut into triangles, since an outline with hollows is no convex face."""
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (b[0] - o[0]) * (a[1] - o[1])
    pts = list(outline)
    if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1])) < 0:
        pts.reverse()
    b = kit._Builder()
    left = list(range(len(pts)))
    while len(left) > 2:
        for k in range(len(left)):
            i, j, m = left[k - 1], left[k], left[(k + 1) % len(left)]
            p, q, t = pts[i], pts[j], pts[m]
            if cross(p, q, t) > 1e-9 and not any(cross(p, q, pts[o]) >= 0 and cross(q, t, pts[o]) >= 0 and cross(t, p, pts[o]) >= 0
                                                 for o in left if o not in (i, j, m)):
                break
        else:
            raise ValueError("outline crosses itself")
        b.face([(x1, *p), (x1, *q), (x1, *t)])
        b.face([(x0, *t), (x0, *q), (x0, *p)])
        left.pop(k)
    for p, q in zip(pts, pts[1:] + pts[:1]):
        b.face([(x0, *p), (x0, *q), (x1, *q), (x1, *p)])
    return _fix_orientation(b, material)


def _chandelier(x, z, z_hook):
    """Branched brass chandelier (panikadilo) about 1.5 m across with a two-headed eagle on top
    (russian-furnishings-painting.md F48, F49; size ours): its lowest knob at z, hung from z_hook.
    Returns (parts, candle points)."""
    prof = [(0.0, z), (0.07, z + 0.05), (0.03, z + 0.12), (0.20, z + 0.26), (0.24, z + 0.38), (0.18, z + 0.50), (0.05, z + 0.60),
            (0.10, z + 0.70), (0.045, z + 0.80), (0.045, z + 1.0), (0.12, z + 1.10), (0.04, z + 1.22), (0.04, z + 1.32), (0.0, z + 1.34)]
    parts = [kit.lathe(prof, 12, GILT, center=(x, 0.0))]
    flames = []
    for n, r0, reach, z0, z1, off in ((8, 0.16, 0.75, z + 0.44, z + 0.60, 0.0), (6, 0.06, 0.46, z + 1.08, z + 1.18, 0.5)):
        for k in range(n):
            a = 2 * math.pi * (k + off) / n
            u = (math.cos(a), math.sin(a))
            path = []
            for i in range(9):  # an S: out of the ball, down, and up to the cup
                t = i / 8
                rr = r0 + (reach - r0) * t
                zz = z0 + (z1 - z0) * t * t - 0.42 * (reach - r0) * math.sin(math.pi * t) * (1 - 0.35 * t)
                path.append((x + rr * u[0], rr * u[1], zz))
            parts.append(_rod(path, 0.014))
            cx, cy = x + reach * u[0], reach * u[1]
            parts.append(kit.lathe([(0.0, z1 - 0.035), (0.025, z1 - 0.02), (0.055, z1 + 0.02), (0.055, z1 + 0.03),
                                    (0.018, z1 + 0.035), (0.018, z1 + 0.06), (0.0, z1 + 0.06)], 8, GILT, center=(cx, cy)))
            flames.append((cx, cy, z1 + 0.05))
    # the eagle: a flat casting seen from the nave
    half = [(0.0, 0.30), (0.03, 0.30), (0.05, 0.37), (0.10, 0.36), (0.075, 0.32), (0.07, 0.25), (0.12, 0.27), (0.20, 0.36),
            (0.24, 0.30), (0.23, 0.18), (0.18, 0.08), (0.10, 0.10), (0.07, 0.03), (0.09, -0.06), (0.0, -0.10)]
    ze = z + 1.42
    outline = [(y, ze + h) for y, h in half] + [(-y, ze + h) for y, h in half[-2:0:-1]]
    parts.append(_casting(outline, x - 0.012, x + 0.012))
    parts.extend(chain((x, 0.0, ze + 0.28), (x, 0.0, z_hook), GILT))
    return parts, flames


def _candle_stand(x, y, h):
    """Turned and painted wooden stand of one big candle before an icon, with a metal pan (F50, F52, F53).
    Returns (meshes, candle point)."""
    z = BEMA_Z
    wood = kit.lathe([(0.0, z - 0.03), (0.16, z - 0.03), (0.16, z + 0.05), (0.07, z + 0.12), (0.035, z + 0.30), (0.065, z + 0.42),
                      (0.035, z + 0.54), (0.032, z + h - 0.36), (0.055, z + h - 0.26), (0.032, z + h - 0.16), (0.07, z + h - 0.05),
                      (0.0, z + h - 0.05)], 12, WOOD, center=(x, y))
    pan = kit.lathe([(0.0, z + h - 0.08), (0.08, z + h - 0.055), (0.13, z + h - 0.02), (0.13, z + h), (0.0, z + h)], 12, GILT, center=(x, y))
    return (wood, pan), (x, y, z + h)


KLIROS_X = (X_P1, X_P1 + 2.6)
KLIROS_Y = (Y_P0 + 0.04, Y_P1 - 0.04)  # |y|: as wide as the pier behind
KLIROS_FLOOR, KLIROS_TOP = 0.17, 1.15


def _kliros(c):
    """The singers' two places (added-furnishings.md F15 to F17): low wooden enclosures on their own feet against
    the east faces of the western piers, each with a step, a bench along the pier and a lectern in the middle; open
    towards the side aisle. The sources give the place and the parts, not the sizes."""
    x0, x1 = KLIROS_X
    ya, yb = KLIROS_Y
    t, zt = 0.07, KLIROS_TOP
    for s in (1, -1):
        parts = [kit.box(x0 - 0.05, x1, ya, yb, -0.05, KLIROS_FLOOR, WOOD)]
        rails = [((x0 - 0.05, x1), (ya - 0.01, ya + t)), ((x1 - t, x1 + 0.01), (ya + 0.002, yb - 0.002)), ((x0 - 0.05, x0 + 0.62), (yb - t, yb + 0.01))]
        for (xa, xb), (y0, y1) in rails:                          # a panelled parapet: field, foot and hand rail
            parts.append(kit.box(xa, xb, y0, y1, 0.05, zt - 0.03, WOOD))
            parts.append(kit.box(xa - 0.02, xb + 0.03, y0 - 0.025, y1 + 0.025, zt - 0.05, zt + 0.03, WOOD))
        for xp, yp in ((x1 - t / 2, ya + t / 2), (x1 - t / 2, yb - t / 2), (x0 + 0.60, yb - t / 2)):   # turned knobs on the posts
            parts.append(kit.box(xp - 0.072, xp + 0.072, yp - 0.072, yp + 0.072, -0.05, zt + 0.08, WOOD))
            parts.append(kit.lathe([(0.0, zt + 0.05), (0.035, zt + 0.07), (0.035, zt + 0.1), (0.075, zt + 0.17), (0.05, zt + 0.24), (0.0, zt + 0.28)], 10, WOOD,
                                   center=(xp, yp)))
        for k in range(3):                                        # raised fields on the side seen from the middle
            xa = x0 + 0.12 + 0.81 * k
            parts.append(kit.box(xa, xa + 0.68, ya - 0.035, ya, 0.3, zt - 0.17, WOOD))
        for k in range(2):                                        # and on the front
            y0 = ya + 0.12 + 0.56 * k
            parts.append(kit.box(x1, x1 + 0.035, y0, y0 + 0.48, 0.3, zt - 0.17, WOOD))
        parts.append(kit.box(x0 - 0.05, x0 + 0.36, ya + t - 0.01, yb - t - 0.02, KLIROS_FLOOR + 0.40, KLIROS_FLOOR + 0.46, WOOD))   # bench
        for yp in (ya + 0.3, yb - 0.3):
            parts.append(kit.box(x0 + 0.02, x0 + 0.31, yp - 0.03, yp + 0.03, KLIROS_FLOOR - 0.02, KLIROS_FLOOR + 0.42, WOOD))
        lx, ly = x1 - 0.42, (ya + yb) / 2                         # lectern, its top sloping to the singers on the west
        parts.append(kit.lathe([(0.0, KLIROS_FLOOR - 0.02), (0.2, KLIROS_FLOOR - 0.02), (0.2, KLIROS_FLOOR + 0.05), (0.06, KLIROS_FLOOR + 0.12), (0.05, 1.22), (0.0, 1.22)], 10,
                               WOOD, center=(lx, ly)))
        parts.append(extrude([(lx - 0.24, 1.18), (lx + 0.22, 1.36), (lx + 0.22, 1.40), (lx - 0.24, 1.22)], "y", ly - 0.3, ly + 0.3, WOOD))
        m = merge(parts, material=WOOD)
        c.add(m if s > 0 else mirror_y(m), collide=False)
        sy = lambda a, b: sorted((s * a, s * b))
        c.colliders.append((x0, x1, *sy(ya, yb), KLIROS_FLOOR))
        c.colliders.append((x0, x1 + 0.05, *sy(ya - 0.05, ya + t + 0.03), zt + 0.08))
        c.colliders.append((x1 - t - 0.04, x1 + 0.05, *sy(ya - 0.05, yb + 0.05), zt + 0.08))
        c.colliders.append((x0, x0 + 0.67, *sy(yb - t - 0.03, yb + 0.05), zt + 0.08))
        c.colliders.append((x0, x0 + 0.36, *sy(ya, yb), KLIROS_FLOOR + 0.46))
        c.colliders.append((lx - 0.25, lx + 0.24, *sy(ly - 0.3, ly + 0.3), 1.4))


def _iconostasis(c):
    """The high iconostasis (F29 to F32) on the solea, with the semicircular ambo, deacon doors open
    and Royal Doors closed; the sanctuary floor, holy table, candlesticks."""
    # steps of the solea and the raised sanctuary across the whole width (into the side walls)
    for s, x0 in enumerate(SOLEA_X):
        c.add(kit.box(x0, X_E + 0.2, -(Y_IN + 0.05), Y_IN + 0.05, 0.0, (s + 1) * BEMA_STEP_H, FLOOR))
    for r, top in zip(AMBO_R, (BEMA_STEP_H, BEMA_Z)):
        # each half disc ends where the step of its height begins (tops running over one another bake black)
        back = SOLEA_X[1] - SOLEA_X[0] if top == BEMA_STEP_H else 0.0
        a0 = math.asin(back / r)
        half = [(SOLEA_X[1] - r * math.sin(a), r * math.cos(a)) for a in (a0 + (math.pi - 2 * a0) * k / 16 for k in range(17))]
        c.add(extrude(half, "z", 0.0, top, FLOOR), collide=False)
        n_strip = 24  # in strips following the curve: one box would stand out of it as an invisible step
        for i in range(n_strip):
            u0, u1 = r * i / n_strip, r * (i + 1) / n_strip
            hw = math.sqrt(r * r - ((u0 + u1) / 2) ** 2)
            c.colliders.append((SOLEA_X[1] - u1, SOLEA_X[1] - u0, -hw, hw, top))
    c.colliders.append((X_E, XA, -APSE_R, APSE_R, BEMA_Z))
    for ym, r in ((0.0, APSE_R), (SIDE_APSE_Y, SIDE_APSE_R), (-SIDE_APSE_Y, SIDE_APSE_R)):
        c.colliders.append((X_E, XA, ym - r, ym + r, BEMA_Z))
        n_strip = 16
        for i in range(n_strip):
            u0, u1 = r * i / n_strip, r * (i + 1) / n_strip
            half = math.sqrt(r * r - u0 * u0)
            c.colliders.append((XA + u0, XA + u1, ym - half, ym + half, BEMA_Z))

    # the screen: wood, full width (5 cm into the side walls) up to TOP_FULL, the forefathers above the
    # crossing; open deacon doors, the Royal Doors' opening closed by their two leaves
    zb = BEMA_Z - 0.05
    ops = [Opening(I.HALF - I.DOORS_HALF, 2 * I.DOORS_HALF, 0.0, I.DOORS_TOP - zb, "rect")]
    for s in (1, -1):
        ops.append(Opening(I.HALF + s * I.DEACON_Y - I.DEACON_HALF, 2 * I.DEACON_HALF, 0.0,
                           I.DEACON_TOP - zb - I.DEACON_HALF, "round"))
    depth = SCREEN_X1 - SCREEN_X0
    screen, fps = placed_wall(2 * I.HALF, I.TOP_FULL - zb, depth, ops, WOOD, 90, (SCREEN_X1, -I.HALF, zb))
    c.add(screen, collide=False)  # untagged: a box round it would hold the doorways
    c.colliders.extend(fps)
    c.add(_tag(kit.box(SCREEN_X0 + 0.02, SCREEN_X1 - 0.02, -I.FOREFATHERS_HALF, I.FOREFATHERS_HALF,
                       I.TOP_FULL - 0.05, I.TOP_CENTRE, WOOD), "patriarchs"), collide=False)
    # shelves (tyabla) under each tier, painted with flowers (F38 of the topic file), and gilt cornices on top
    for z0, z1 in I.BEAMS:
        c.add(F.board("beam", I.HALF, -I.HALF, z0, z1, SCREEN_X0 - 0.12, SCREEN_X0 + 0.05, repeat=round(2 * I.HALF / F.BEAM_REPEAT)), collide=False)
    beams = [(I.TOP_FULL - 0.02, I.TOP_FULL + 0.12, I.HALF)]
    for z0, z1, half in beams:
        c.add(kit.box(SCREEN_X0 - 0.12, SCREEN_X0 + 0.05, -half, half, z0, z1, GILT), collide=False)
    c.add(kit.box(SCREEN_X0 - 0.14, SCREEN_X0 + 0.25, -I.FOREFATHERS_HALF - 0.1, I.FOREFATHERS_HALF + 0.1,
                  I.TOP_CENTRE - 0.02, I.TOP_CENTRE + 0.16, GILT), collide=False)
    c.add(orthodox_cross(SCREEN_X0 + 0.15, 0.0, I.TOP_CENTRE + 0.1, 1.9), collide=False)
    # door frames: gilt jambs round the Royal Doors and the deacon doors
    for yc, half, top in ((0.0, I.DOORS_HALF, I.DOORS_TOP), (I.DEACON_Y, I.DEACON_HALF, I.DEACON_TOP),
                          (-I.DEACON_Y, I.DEACON_HALF, I.DEACON_TOP)):
        for s in (1, -1):
            y0, y1 = sorted((yc + s * half, yc + s * (half + 0.16)))
            c.add(kit.box(SCREEN_X0 - 0.08, SCREEN_X0 + 0.05, y0, y1, BEMA_Z - 0.05, top + 0.18, GILT))
        if yc:  # a lintel over each deacon door
            c.add(kit.box(SCREEN_X0 - 0.10, SCREEN_X0 + 0.05, yc - half - 0.20, yc + half + 0.20, top + 0.12, top + 0.26, GILT),
                  collide=False)
    # icons
    rects = I.atlas()
    for name, yn, ys, z0, z1, tier in I.panels():
        if tier == "doors":
            continue
        c.add(icon_panel(name, yn, ys, z0, z1, SCREEN_X0 - PANEL_PROUD, tag=TIER_TAGS[tier], rects=rects))
        if tier == "local":  # a velvet cloth with a Golgotha cross under each (F46, F47)
            c.add(F.board("velvet", yn - 0.02, ys + 0.02, BEMA_Z + 0.02, z0 - 0.02, SCREEN_X0 - 0.02, SCREEN_X0 + 0.05), collide=False)
    # deacon doors: painted leaves (an angel, a warrior: subjects F44, F45) swung into the sanctuary on their
    # outer jambs, so their nave faces look toward the axis
    for s, name in ((1, "michael"), (-1, "angel")):
        w = 2 * I.DEACON_HALF - 0.04
        top = I.DEACON_TOP + 0.02
        leaf = F.board(name, w / 2, -w / 2, BEMA_Z + 0.02, top, 0.0, 0.05, part=(0.16, 0.84))
        leaf = rotate_z(leaf, 90 * s)
        leaf = translate(leaf, SCREEN_X1 + 0.04 + w / 2, s * (I.DEACON_Y + I.DEACON_HALF), 0.0)
        c.add(leaf)
    # Royal Doors (F30, F32): two closed leaves in the opening, the one icon across both
    xm = (SCREEN_X0 + SCREEN_X1) / 2
    for y_n, y_s, part in ((I.DOORS_HALF - 0.005, 0.005, (0.0, 0.5)), (-0.005, -I.DOORS_HALF + 0.005, (0.5, 1.0))):
        c.add(icon_panel(I.ROYAL_DOORS, y_n, y_s, BEMA_Z + 0.01, I.DOORS_TOP - 0.01, xm - 0.05, depth=0.1,
                         tag="royal-doors", rects=rects, u_part=part))

    # holy table under a linen cover, candlesticks, the hanging chandelier
    ax0, ax1, ay0, ay1, atop = ALTAR
    # the table's outer cover reaches to the floor (5 cm into it), so the cloth is what is seen
    c.add(kit.box(ax0, ax1, ay0, ay1, BEMA_Z - 0.05, atop, CLOTH))
    # on it a cross lying flat (F55, F56) and the Gospel book
    xa, ya = (ax0 + ax1) / 2 - 0.1, 0.32
    cross = [kit.box(xa - 0.19, xa + 0.19, ya - 0.0125, ya + 0.0125, atop - 0.03, atop + 0.018, GILT)]
    for d, h in ((0.13, 0.045), (0.07, 0.09), (-0.08, 0.055)):
        for s in (1, -1):
            y0, y1 = sorted((ya + s * 0.0075, ya + s * h))
            cross.append(kit.box(xa + d - 0.0125, xa + d + 0.0125, y0, y1, atop - 0.03, atop + 0.015, GILT))
    c.add(_merge(cross, GILT), collide=False)
    c.add(kit.box(xa - 0.17, xa + 0.17, -0.32, -0.06, atop - 0.03, atop + 0.09, GILT), collide=False)
    c.candles = []
    c.lamps = []
    for y in (1.0, -1.0):
        m, p = furnish.placed(furnish.candlestick(CANDLESTICK_H), 0, (ax0 - 0.5, y, BEMA_Z))
        c.add(m)
        c.candles.append(p)
    for y in (1.78, -1.70, 3.46, -3.30):  # a candle stand before each main icon of the local row
        ms, p = _candle_stand(SCREEN_X0 - 0.75, y, 1.3)
        for m in ms:
            c.add(m)
        c.lamps.append(p)
    parts, flames = _chandelier(CX, 4.3, DOME_TOP + 0.05)
    c.add(_merge(parts, GILT), collide=False)
    c.lamps.extend(flames)
    c.marks["chandelier"] = [((CX - 0.85, -0.85, 4.25), (CX + 0.85, 0.85, 6.1))]
    # the velvet painted under the local row's icons, either side of the royal doors
    c.marks["icon-cloths"] = [((SCREEN_X0 - 0.06, y0, 0.35), (SCREEN_X0 + 0.04, y1, 0.85)) for y0, y1 in ((1.1, 4.4), (-4.2, -1.1), (7.4, 9.2), (-8.9, -7.7))]
    # the painted walls of the nave, both western piers and Christ in the dome (thin boxes on the wall faces: the
    # paintings are pieces that span the whole church)
    t = 0.05
    piers = [((X_P0 - t, s0 - t, FLOOR_TOP), (X_P1 + t, s0 + PIER_W + t, 9.0)) for s0 in (HALF_C, -HALF_C - PIER_W)]
    c.marks["wall-paintings"] = [
        ((X_N0, Y_IN - t, FLOOR_TOP), (SCREEN_X0, Y_IN + t, VAULT_CROWN)), ((X_N0, -Y_IN - t, FLOOR_TOP), (SCREEN_X0, -Y_IN + t, VAULT_CROWN)),
        ((X_N0 - t, -Y_IN, 4.5), (X_N0 + t, Y_IN, VAULT_CROWN)), *piers]
    c.marks["dome-christ"] = [((CX - 2.6, -2.6, DOME_TOP - 2.2), (CX + 2.6, 2.6, DOME_TOP + 0.1))]


def _belfry(c, seed):
    """Free-standing bell tower (F27): solid square base, open octagon of bells, octagonal tent with
    small dormer "ears", a small drum, onion and cross."""
    bx, by = BELL_C
    h = BELL_BASE_HALF
    c.add(_tag(kit.box(bx - h, bx + h, by - h, by + h, 0.0, BELL_BASE_TOP, WALL), "belfry"))
    c.add(kit.box(bx - h - 0.15, bx + h + 0.15, by - h - 0.15, by + h + 0.15, 0.0, 0.5, TRIM))
    c.add(kit.box(bx - h - 0.14, bx + h + 0.14, by - h - 0.14, by + h + 0.14, BELL_BASE_TOP - 0.3, BELL_BASE_TOP + 0.05,
                  TRIM), collide=False)
    for sx in (1, -1):
        for sy in (1, -1):
            x0, x1 = sorted((bx + sx * (h - 0.6), bx + sx * (h + 0.1)))
            y0, y1 = sorted((by + sy * (h - 0.6), by + sy * (h + 0.1)))
            c.add(kit.box(x0, x1, y0, y1, 0.45, BELL_BASE_TOP - 0.28, WALL))
    n = 8
    rv = BELL_OCT / math.cos(math.pi / n)
    t = 0.6
    verts = [(bx + rv * math.cos(2 * math.pi * k / n + math.pi / n), by + rv * math.sin(2 * math.pi * k / n + math.pi / n))
             for k in range(n)]
    zo = BELL_BASE_TOP
    for k in range(n):
        ax, ay = verts[(k + 1) % n]
        qx, qy = verts[k]
        ln = math.hypot(qx - ax, qy - ay)
        deg = math.degrees(math.atan2(qy - ay, qx - ax))
        op = Opening(ln / 2 - 0.6, 1.2, 0.9, 3.9, "round")
        m, _ = placed_wall(ln, BELL_OCT_TOP - zo, t, [op], WALL, deg, (ax, ay, zo))
        c.add(_tag(m, "belfry"), collide=False)
        ang = 2 * math.pi * k / n + math.pi / n
        px, py = verts[k][0] + (t + 0.05) * math.cos(ang), verts[k][1] + (t + 0.05) * math.sin(ang)
        c.add(translate(rotate_z(kit.box(-0.2, 0.2, -0.2, 0.2, zo, BELL_OCT_TOP - 0.02, TRIM), math.degrees(ang)),
                        px, py, 0.0), collide=False)
    oct_out = [(bx + (BELL_OCT + t + 0.35) / math.cos(math.pi / n) * math.cos(2 * math.pi * k / n + math.pi / n),
                by + (BELL_OCT + t + 0.35) / math.cos(math.pi / n) * math.sin(2 * math.pi * k / n + math.pi / n))
               for k in range(n)]
    c.add(extrude(oct_out, "z", BELL_OCT_TOP - 0.05, BELL_OCT_TOP + 0.35, TRIM), collide=False)
    # bells on a beam across the octagon
    c.add(kit.box(bx - BELL_OCT - 0.1, bx + BELL_OCT + 0.1, by - 0.12, by + 0.12, 12.0, 12.25, DOOR_WOOD), collide=False)
    for dx, r, hb in ((0.0, 0.75, 1.3), (-1.55, 0.35, 0.65), (1.55, 0.35, 0.65)):
        z1 = 12.0
        prof = [(0.0, z1 - hb), (r, z1 - hb), (r * 0.92, z1 - hb + 0.12 * hb), (r * 0.62, z1 - 0.45 * hb),
                (r * 0.5, z1 - 0.12 * hb), (r * 0.3, z1), (0.0, z1 + 0.04)]
        c.add(_tag(kit.lathe(prof, 16, GILT, center=(bx + dx, by)), "belfry"), collide=False)
    # the tent (F21, F25, F27) and its ears
    zt = BELL_OCT_TOP + 0.3
    a0 = BELL_OCT + t + 0.2
    c.add(_tag(translate(kit.spire(a0, BELL_TENT_H, ROOF, sides=8), bx, by, zt), "belfry"), collide=False)
    for level, (zm, w, hh, faces) in enumerate(((zt + 2.6, 0.75, 1.0, (0, 2, 4, 6)), (zt + 5.6, 0.55, 0.75, (1, 3, 5, 7)))):
        a = a0 * (1 - (zm - zt) / BELL_TENT_H)
        for f in faces:
            ang = 45.0 * f
            dormer = kit.box(a - 0.6, a + 0.18, -w / 2, w / 2, zm - hh / 2, zm + hh / 2, WALL)
            cap = extrude([(-w / 2 - 0.08, zm + hh / 2 - 0.02), (w / 2 + 0.08, zm + hh / 2 - 0.02), (0.0, zm + hh / 2 + 0.4)],
                          "x", a - 0.7, a + 0.24, ROOF)
            for m in (dormer, cap):
                c.add(translate(rotate_z(m, ang), bx, by, 0.0), collide=False)
    z_top = zt + BELL_TENT_H
    c.add(kit.lathe([(0, z_top - 1.4), (0.42, z_top - 1.4), (0.42, z_top + 0.2), (0, z_top + 0.2)], 12, WALL,
                    center=(bx, by)), collide=False)
    c.add(onion(bx, by, z_top + 0.15, 0.48, 0.75, 1.7, GILT, segments=16), collide=False)
    c.add(orthodox_cross(bx, by, z_top + 0.15 + 1.7 - 0.06, 1.6), collide=False)
    return seed


# --- wall paintings (rus_frescoes.py; F3 to F16 of the topic file russian-furnishings-painting.md) ---

def _ring(cx, cy, r, n, phase):
    """param of the inside of an n-sided ring with vertices at phase + k * 360 / n degrees: u along the
    facets to the right as seen from the middle, v = z."""
    step = 2 * math.pi / n
    side = 2 * r * math.tan(step / 2)

    def at(centroid):
        k = math.floor((math.atan2(centroid[1] - cy, centroid[0] - cx) - phase) / step)
        mid = phase + (k + 0.5) * step
        tx, ty = math.sin(mid), -math.cos(mid)
        return lambda p: (-(k + 0.5) * side + (p[0] - cx) * tx + (p[1] - cy) * ty, p[2])
    return at


def _walls_painted():
    """{surface: rus_frescoes.Wall}; u is seen from inside: +y on the west wall, x on the north, -x on
    the south, -y on the east."""
    t1, t2, t3 = F.T1, F.T2, F.T3
    h1 = t1[1] - t1[0]
    W = {}

    def new(key):
        W[key] = F.Wall()
        return W[key]
    w = new("west").lower().strip("band", t2[1])
    w.row(("bishop", "angel"), -4.6, -1.3, t1[0], h1).row(("michael", "bishop"), 1.3, 4.6, t1[0], h1)
    corner = ("bishop", "third", "michael")
    for y in (-7.2, 7.2):
        w.row(corner, y - 2.2, y + 2.2, t1[0], h1)
        for d, n in ((-1.45, "m_archangel"), (1.45, "m_boris")):
            w.picture(n, y + d, 4.95, 1.1)
    w.row(("birth", "virgin_child"), -3.6, 3.6, t2[0] + 0.15, 2.2)
    w.strip("ornament", 7.05).strip("band", t3[1])
    for u, n in ((-2.0, "m_boris"), (2.0, "m_gleb")):
        w.picture(n, u, 10.6, 1.5)
    for key, sgn, mid, scenes, corner in (("north", 1, ("angel", "bishop", "nestorius", "michael", "bishop"), ("cana", "jairus"), ("bishop", "third", "angel")),
                                          ("south", -1, ("angel", "bishop", "fifth", "michael"), ("banquet", "lepta"), ("michael", "third", "bishop"))):
        w = new(key).lower().strip("band", t2[1]).strip("band", t3[1])
        u = sgn * CX
        w.row(mid, u - 3.6, u + 3.6, t1[0], h1)
        w.picture("angel" if sgn > 0 else "michael", u, t2[0] + 0.1, 2.2)
        for d in (-1, 1):
            w.picture("m_cross", u + d * 2.92, t2[0] + 0.85, 1.05)
        w.row(scenes, u - 3.6, u + 3.6, t3[0], t3[1] - t3[0])
        for d, n in ((-1, "m_archangel"), (1, "m_gleb" if sgn > 0 else "m_boris")):
            w.picture(n, u + d * 1.75, 10.7, 1.4)
        for x in (X_N0 + ARM_D / 2, X_P3 + ARM_D / 2):
            w.row(corner, sgn * x - 2.2, sgn * x + 2.2, t1[0], h1)
            for d, n in ((-1.45, "m_gleb"), (1.45, "m_archangel")):
                w.picture(n, sgn * x + d, 4.95, 1.1)
    w = new("east").lower().strip("band", t2[1]).strip("band", t3[1])
    # piers and the walls over the corner arches: each pier face a saint, a medallion above
    for key, centres in (("pier_n", (X_P0 + PIER_W / 2, X_P2 + PIER_W / 2)), ("pier_s", (-X_P0 - PIER_W / 2, -X_P2 - PIER_W / 2)),
                         ("pier_e", (-Y_P0 - PIER_W / 2, Y_P0 + PIER_W / 2)), ("pier_w", (-Y_P0 - PIER_W / 2, Y_P0 + PIER_W / 2))):
        w = new(key).lower().strip("band", 6.0).strip("ornament", 9.2)
        for i, u in enumerate(centres):
            w.picture(("bishop", "michael", "angel")[(i + len(W)) % 3], u, t1[0], 2.05)
            w.picture(F.MEDALLIONS[(i + len(W)) % 4], u, 4.5, 1.15)
            w.picture(("michael", "angel", "bishop")[(i + len(W)) % 3], u, 6.5, 2.1)
    # vault slopes over the arms, v from the springing up (5.65 m to the crown); pictures 3 m high (F7)
    for key, name in (("vault_w_n", "cana"), ("vault_w_s", "jairus"), ("vault_n_w", "banquet"), ("vault_n_e", "lepta"),
                      ("vault_s_w", "birth"), ("vault_s_e", "virgin_child"), ("vault_e_n", None), ("vault_e_s", None)):
        w = new(key).strip("band", 0.1).strip("band", 3.75)
        arm, side = key.split("_")[1:]
        x_mid = {"w": X_N0 + ARM_D / 2, "e": X_P3 + ARM_D / 2, "n": Y_P1 + ARM_D / 2, "s": -Y_P1 - ARM_D / 2}[arm]
        u = {"n": x_mid, "s": -x_mid, "w": x_mid, "e": -x_mid}[side]
        if name:
            w.picture(name, u, 0.45 if name in ("birth", "virgin_child") else 0.35, width=4.0)
        for d in (-1.1, 1.1):
            w.picture("m_cross" if d < 0 else "m_boris", u + d, 4.1, 1.2)
        # the arch beside the arm: medallions (F5)
        for x in ({"w": (X_P0,), "e": (X_P2,), "n": (Y_P0,), "s": (-Y_P1,)}[arm]):
            c = x + PIER_W / 2
            c = c if side in ("n", "w") else -c
            for k in range(4):
                w.picture(F.MEDALLIONS[(k + len(W)) % 4], c, 0.15 + 1.38 * k, 1.12)
    new("corner_vault")
    for bx in (X_N0, X_P3):
        for by in (Y_P1, -Y_IN):
            W["corner_vault"].picture("m_archangel", bx + ARM_D / 2, by + ARM_D / 2 - 0.8, 1.6)
    new("pendentive").picture("m_archangel", 0.0, 11.75, 1.45)
    w = new("drum_base").strip("ornament", 13.75).strip("band", 14.3).strip("band", 17.2).strip("ornament", 17.6)
    side = 2 * R_DRUM * math.pi
    for k in range(12):
        w.picture(F.MEDALLIONS[k % 4], -side / 2 + side * (k + 0.5) / 12, 14.95, 1.6)
    new("drum").strip("band", 18.75).strip("band", 22.3)
    new("dome").picture("christ", 0.0, -2.6, 5.2)
    w = new("apse").strip("cloth", BEMA_Z).strip("band", BEMA_Z + 1.65).strip("band", 6.3)
    n_side = 2 * APSE_R * math.sin(math.pi / (2 * APSE_FACETS))
    for k in (0, 1, 3, 5, 7, 8):
        w.picture("bishop", -(k + 0.5) * n_side, BEMA_Z + 1.95, 1.9)
    new("side_apse").strip("cloth", BEMA_Z).strip("band", BEMA_Z + 1.65).strip("band", 3.8)
    w = new("conch")
    w.picture("m_cross", 0.0, 0.9, 1.7).picture("m_archangel", -1.75, 0.5, 1.4).picture("m_archangel", 1.75, 0.5, 1.4)
    new("conch_s").picture("nicholas", 0.0, 0.0, width=2 * SIDE_APSE_R)
    new("conch_n").picture("m_archangel", 0.0, 0.2, 1.4)
    new("plain")
    return W


def _painted():
    """classify() of rus_frescoes.paint: the surface of an inside plaster face, or None (window reveals
    and the porch stay plaster)."""
    W = _walls_painted()
    e = 0.02
    drum_r = R_DRUM / math.cos(math.pi / DRUM_FACETS)
    ring_base = _ring(CX, 0.0, R_DRUM * math.cos(math.pi / 24), 24, 0.0)
    ring_drum = _ring(CX, 0.0, R_DRUM, DRUM_FACETS, math.pi / DRUM_FACETS)

    def north(p):
        return (p[0], p[2])

    def south(p):
        return (-p[0], p[2])

    def west(p):
        return (p[1], p[2])

    def east(p):
        return (-p[1], p[2])

    def slope(centre, axis):
        # one facet of a cross-arm vault: v = the arc length of its two edges
        def v(p):
            return HALF_C * math.asin(max(0.0, min(1.0, (p[2] - PIER_TOP) / HALF_C)))
        return v

    def classify(c, n):
        x, y, z = c
        if x < X_N0 - e:
            return None
        rho = math.hypot(x - CX, y)
        if x > XA + e:  # the apses
            for ym, r, facets, spring, wall, conch in ((0.0, APSE_R, APSE_FACETS, APSE_SPRING, "apse", "conch"),
                                                       (SIDE_APSE_Y, SIDE_APSE_R, SIDE_APSE_FACETS, SIDE_APSE_SPRING, "side_apse", "conch_n"),
                                                       (-SIDE_APSE_Y, SIDE_APSE_R, SIDE_APSE_FACETS, SIDE_APSE_SPRING, "side_apse", "conch_s")):
                d = math.hypot(x - XA, y - ym)
                if d > r + 0.12:
                    continue
                if z > spring and abs(n[2]) > 0.05 or z > spring + 0.3:
                    return (conch, W[conch], lambda p: (-(p[1] - ym), p[2] - spring)) if n[0] < -0.03 else None
                side = math.pi / facets
                k = min(facets - 1, max(0, int((math.atan2(y - ym, x - XA) + math.pi / 2) / side)))
                a = -math.pi / 2 + (k + 0.5) * side
                if n[0] * math.cos(a) + n[1] * math.sin(a) > -0.99:
                    return None  # a window's reveal
                ln = 2 * r * math.sin(side / 2)
                return (f"{wall}{ym}", W[wall], lambda p: (-(k + 0.5) * ln + (p[0] - XA) * math.sin(a) - (p[1] - ym) * math.cos(a), p[2]))
            return None
        if z > VAULT_CROWN + 0.01 and rho < drum_r + 0.05:
            if z > DRUM_Z1 - 0.01:
                return ("dome", W["dome"], lambda p: (-p[1], CX - p[0]))  # upright for who enters from the west and looks up
            inward = (n[0] * (x - CX) + n[1] * y) / max(rho, 1e-9)
            if z < DRUM_Z0:
                return ("drum_base", W["drum_base"], ring_base(c)) if inward < -0.97 else None
            return ("drum", W["drum"], ring_drum(c)) if inward < -0.93 else None
        if abs(x - X_N0) < e and n[0] > 0.99:
            return ("west", W["west"], west)
        if abs(x - X_E) < e and n[0] < -0.99:
            return ("east", W["east"], east)
        if abs(y - Y_IN) < e and n[1] < -0.99:
            return ("north", W["north"], north)
        if abs(y + Y_IN) < e and n[1] > 0.99:
            return ("south", W["south"], south)
        if x > X_E:  # the arches into the apses
            if abs(n[2]) > 0.02:
                return ("plain", W["plain"], (lambda p: (p[0], p[2])) if abs(n[1]) > abs(n[2]) else (lambda p: (p[0], p[1])))
            return (f"arch{y:.1f}", W["side_apse"], north if n[1] < 0 else south) if abs(n[1]) > 0.99 else None
        if abs(y) > Y_IN:
            return None  # window reveals
        if z > PIER_TOP - e and abs(n[2]) > 1e-3 or z > PIER_TOP - e and (abs(abs(y) - HALF_C) < 0.03 or abs(abs(x - CX) - HALF_C) < 0.03):
            along_x = abs(n[0]) < 1e-6 and abs(y) < HALF_C + e and abs(x - CX) > HALF_C - e
            along_y = abs(n[1]) < 1e-6 and abs(x - CX) < HALF_C + e and abs(y) > HALF_C - e
            v = slope(None, None)
            if along_x and n[2] < 0.05:
                key = f"vault_{'w' if x < CX else 'e'}_{'n' if y > 0 else 's'}"
                return (key, W[key], (lambda p: (p[0], v(p))) if y > 0 else (lambda p: (-p[0], v(p))))
            if along_y and n[2] < 0.05:
                key = f"vault_{'n' if y > 0 else 's'}_{'w' if x < CX else 'e'}"
                return (key, W[key], (lambda p: (p[1], v(p))) if x < CX else (lambda p: (-p[1], v(p))))
            if abs(x - CX) < HALF_C and abs(y) < HALF_C and n[2] < 0.05:
                sx, sy = (1 if x > CX else -1), (1 if y > 0 else -1)
                return (f"pendentive{sx}{sy}", W["pendentive"],
                        lambda p: (((p[0] - CX) * sy - p[1] * sx) * math.sqrt(0.5) * 1.0, p[2]))
        if abs(n[2]) > 0.3:
            if abs(y) > Y_P1 - e and abs(x - CX) > HALF_C + PIER_W - e and z > CORNER_SPRING - e:
                return ("corner_vault", W["corner_vault"], lambda p: (p[0], p[1]))
            return ("plain", W["plain"], lambda p: (p[0], p[1]) if abs(n[2]) > 0.75 else ((p[0], p[2]) if abs(n[1]) > abs(n[0]) else (p[1], p[2])))
        if n[1] > 0.99:
            return (f"pier_s{y:.1f}", W["pier_s"], south)
        if n[1] < -0.99:
            return (f"pier_n{y:.1f}", W["pier_n"], north)
        if n[0] > 0.99:
            return (f"pier_w{x:.1f}", W["pier_w"], west)
        if n[0] < -0.99:
            return (f"pier_e{x:.1f}", W["pier_e"], east)
        return ("plain", W["plain"], (lambda p: (p[0], p[2])) if abs(n[1]) > abs(n[0]) else (lambda p: (p[1], p[2])))
    return classify


def compose():
    """The church with closed meshes (before uvs and the interior plaster split)."""
    c = Church(id="russian_orthodox", era=8)
    c.door = (0.0, 0.0, DOOR_W)
    c.panel = PANEL
    c.artwork = {ICON: ATLAS, F.MATERIAL: F.IMAGE}
    seed = 800
    seed = _porch(c, seed)
    seed = _walls(c, seed)
    _interior(c)
    seed = _drum_and_domes(c, seed)
    seed = _apse(c, XA, 0.0, APSE_R, WALL_T, APSE_FACETS, (2, 4, 6), (0.9, 2.2, 2.8), APSE_SPRING, APSE_WALL_TOP,
                 "apse", seed)
    for s in (1, -1):
        seed = _apse(c, XA, s * SIDE_APSE_Y, SIDE_APSE_R, SIDE_APSE_T, SIDE_APSE_FACETS, (2,), (0.6, 1.4, 2.2),
                     SIDE_APSE_SPRING, SIDE_APSE_TOP, f"side-apse-{'n' if s > 0 else 's'}", seed)
    c.add(zakomara_roof(BASE_HALF - 0.05), collide=False)
    # floors: porch and naos
    c.add(kit.box(-X0, X_PORCH_E, -PORCH_HALF_IN - 0.05, PORCH_HALF_IN + 0.05, -0.3, FLOOR_TOP, FLOOR), collide=False)
    c.add(kit.box(X_PORCH_E, X_E, -Y_IN - 0.05, Y_IN + 0.05, -0.3, FLOOR_TOP, FLOOR), collide=False)
    _iconostasis(c)
    _kliros(c)
    seed = _belfry(c, seed)
    c.interiors = [
        ((X0, -PORCH_HALF_IN, 0.0), (X_PORCH_E, PORCH_HALF_IN, PORCH_CROWN)),
        ((X_N0, -Y_IN, 0.0), (X_E, Y_IN, CORNER_CROWN)),
        ((X_N0, -HALF_C, 0.0), (X_E, HALF_C, VAULT_CROWN)),
        ((X_P1, -Y_IN, 0.0), (X_P2, Y_IN, VAULT_CROWN)),
        DRUM_BOX,
        APSE_BOX,
        *PASSAGE_BOXES,
    ]
    return c


def _plastered(boxes, tol=0.05):
    """Inside test for the plaster split: the rectilinear rooms, round tests for the drum and the apses
    (their boxes reach through the curved walls)."""
    rect = [tuple(a - tol for a in lo) + tuple(b + tol for b in hi) for lo, hi in boxes]
    drum_r = R_DRUM / math.cos(math.pi / DRUM_FACETS) + 0.1
    apses = [(0.0, APSE_R, APSE_SPRING + APSE_R)] + [
        (s * SIDE_APSE_Y, SIDE_APSE_R, SIDE_APSE_SPRING + SIDE_APSE_R) for s in (1, -1)]

    def inside(p):
        x, y, z = p
        if WALL_TOP <= z <= WALL_TOP + 4.5 and X_N0 - tol <= x <= X_E + tol and abs(y) <= Y_IN + tol \
                and (abs(abs(y) - Y_IN) < tol or abs(x - X_N0) < tol or abs(x - X_E) < tol):
            return True  # the arms' end walls under the vaults
        if any(b[0] <= x <= b[3] and b[1] <= y <= b[4] and b[2] <= z <= b[5] for b in rect):
            return True
        if VAULT_CROWN - 0.5 <= z <= DOME_TOP + 0.1 and math.hypot(x - CX, y) <= drum_r:
            return True
        for ym, r, top in apses:
            if z > top + tol:
                continue
            if X_E - tol <= x <= XA - 0.1 and abs(y - ym) <= r + tol:
                return True
            if x > XA + tol and math.hypot(x - XA, y - ym) <= r + 0.1:
                return True
        return False
    return inside


# night: lanterns on the porch's west wall beside the door (wall face x, y off the axis, flame height)
NIGHT_LANTERNS = ((-X0, 2.7, 2.8),)


def build():
    c = compose()
    c.night_lanterns(*NIGHT_LANTERNS)
    meshes = [m if m.uvs is not None else box_uv(m, 2.0) for m in c.meshes]
    rooms = [b for b in c.interiors if b not in (DRUM_BOX, APSE_BOX, *PASSAGE_BOXES)]
    c.meshes = interior_split(meshes, c.interiors, {WALL: WALL_IN}, inside=_plastered(rooms))
    c.meshes = F.paint(c.meshes, WALL_IN, _painted())
    return c
