"""Idealised Italian Renaissance church (15th–16th century, Brunelleschi / Alberti / High Renaissance).

A Latin-cross basilica built on a 6 m modular grid: a 5-bay nave on pietra serena columns with
entablature blocks (F4, F5) under a flat coffered ceiling (F6), side aisles with sail vaults (F15),
a domed crossing on pendentives with a 16-window drum, a double-shell dome with 16 ribs and a
lantern (F11, F26, F27), barrel-vaulted transepts and choir, a raised sanctuary with a plain altar
and semicircular apse, a stone pulpit projecting from a nave column on corbels (F14), and a
classical temple-front west facade with paired pilasters, triangular pediment and scroll volutes.
Eight plain altars along the aisles and a bell tower beside the choir (added-furnishings.md). Six side altars against the transept walls, each under a pietra serena frame with a public-domain
Florentine chapel altarpiece (research/topics/renaissance-altarpieces.md; altarpiece_layout.RENAISSANCE),
as chapels with altars lined the transepts of San Lorenzo and Santo Spirito; each altar has a velvet
frontal and two candlesticks (research/topics/renaissance-altar-furnishings.md). In the choir bay one row of
walnut stalls along each wall, at the end of the north transept a marble tabernacle for the sacrament, a
marble pulpit partly gilded (research/topics/renaissance-choir-furnishings.md, "choir file" below). No pews,
communion rail or high altar retable: none is attested for the period in the opened sources (Open questions).

Research: research/periods/05-renaissance.md ("F" ids below are its facts).
Coordinates: +x east, +y north, +z up, floor at z = 0, facade inner face at x = 0.
"""
import math
from dataclasses import replace

import altarpiece_layout
import belltower as BT
import church as ch
import furnish
import geom
import kit
import renaissance_frontal as rf
from kit import Opening
from geom import box_uv, merge, mirror_y, rotate_z, translate
from geom import signed_volume as geom_volume
from church import Church, extrude, interior_split, opening_window, place, place_point, placed_wall

# --- Materials (all existing textures.RECIPES entries so other churches stay fresh) ---
PLASTER = "plaster_early_christian"  # warm white Florentine stucco
CARVED = "pietra_serena_carved"      # the capitals' leaves and scrolls: the same stone with its own light map
TRIM = "pietra_serena"               # blue-grey pietra serena: columns, arches, pilasters, entablatures (F4; choir file F28, F29)
OUTER_TRIM = "stone_gothic_pier"   # front, drum, dome ribs and lantern outside: grey limestone (F4 gives pietra serena for interiors only)
FACADE = "stone_gothic"              # dressed limestone/travertine exterior ashlar
MARBLE = "marble_column"             # white marble: lantern (F21), sanctuary steps
FLOOR_NAVE = "floor_marble"          # Italian marble floor slabs
FLOOR_CROSS = FLOOR_NAVE             # same plain floor (polychrome pavements are not attested, F36)
ROOF = "roof_tile"                   # Italian terracotta clay roof tiles
WOOD = "wood_furniture"              # dark walnut coffer beams
INLAY = "timber_early_christian"     # lighter wood of the stalls' inlaid panels
COFFER = "coffer_gilded"             # ceiling panels between the beams, gilded mouldings (choir file F36)
BRASS = "metal_brass"                # gilded lantern orb/cross, coffer rosettes, candlesticks
ALTAR_MAT = "altar"
LINEN = "cloth_linen"
DOOR = "wood_door"
FRONTAL = rf.MATERIAL               # side altar frontals: one drawn velvet paliotto (tools/murals.py)
AP = altarpiece_layout.RENAISSANCE
CANVAS = AP.MATERIAL                 # altarpiece canvases: public-domain paintings from one atlas

# --- Modular dimensions (M = 6.0 m, Brunelleschi 1 : 2 aisle-to-nave ratio; F3) ---
BAY = 6.0
N_BAYS = 5
X_NAVE1 = N_BAYS * BAY               # 30.0 (west edge of crossing)
CROSS_SPAN = 12.0                    # 12 x 12 m crossing square (2M x 2M)
X_CROSS1 = X_NAVE1 + CROSS_SPAN      # 42.0 (east edge of crossing)
CX = X_NAVE1 + CROSS_SPAN / 2        # 36.0 (crossing centre)
X_CHOIR1 = X_CROSS1 + BAY            # 48.0 (start of semicircular apse)
NAVE_HALF = 6.0                      # nave width 12.0 m
AISLE_W = 6.0                        # each aisle 6.0 m wide
Y_AISLE = NAVE_HALF + AISLE_W        # 12.0 (inner face of aisle outer wall)
Y_TRANS = NAVE_HALF + 2 * BAY        # 18.0 (inner face of transept end wall)

WALL_T = 0.9                         # aisle, transept, choir wall thickness
FACADE_T = 1.4                       # west facade thickness (x = -1.4..0.0)
ARCADE_T = 0.85                      # nave arcade & clerestory wall thickness
PIER_W = 1.8                         # crossing pier width (1.8 x 1.8 m)
APSE_R = 5.4                         # semicircular apse inner radius
APSE_T = 0.9

# --- Vertical heights ---
FLOOR_TOP = 0.02                     # 2 cm above bake ground plane (z = 0) to prevent coplanar black bake
COL_TOP = 6.8                        # top of marble column capital
DADO_TOP = 7.6                       # top of Brunelleschi's impost block (dado; F5)
ARCADE_CROWN = DADO_TOP + 2.5        # 10.1 (semicircular arch crown)
ENTAB_Z0 = 10.5                      # bottom of continuous interior entablature
ENTAB_Z1 = 11.5                      # top of interior entablature
CLER_TOP = 16.2                      # flat coffered nave ceiling height (F6)
NAVE_RIDGE = 20.6                    # exterior nave gable roof ridge
AISLE_TOP = 10.4                     # aisle outer wall top
AISLE_ROOF_TOP = 12.2                # aisle lean-to roof top against clerestory

# Crossing dome, drum and lantern (F11)
TRANS_SPRING = 10.6                  # transept & choir barrel vault springing
CROSS_ARCH_TOP = 15.8                # top of crossing triumphal arches
PEND_Z0 = 10.6                       # pendentive base (pier entablature)
PEND_Z1 = 16.6                       # circular drum base
DRUM_R = 5.8                         # inner radius of circular drum
DRUM_T = 0.85                        # drum wall thickness
DOME_RIBS = 16                       # Michelangelo's St Peter's: sixteen stone ribs (F26)
DRUM_FACETS = DOME_RIBS              # 16-sided drum, one window per facet, a rib over each corner
DRUM_Z0 = PEND_Z1                    # 16.6
DRUM_Z1 = 22.6                       # 22.6 (6 m tall drum)
DOME_Z0 = DRUM_Z1                    # 22.6 (inner shell springing)
# Double shell (F12, F26, F27): an inner shell and a taller outer shell with a closed void between.
DOME_IN_H = 6.4                      # inner shell intrados rise
DOME_IN_T = 0.30
DOME_OUT_R = DRUM_R + 0.55           # 6.35 outer shell intrados radius at its springing
DOME_OUT_T = 0.30
DOME_OUT_H = 7.7                     # raised outer profile (F28)
DOME_OUT_Z0 = DOME_Z0 + 0.10
DOME_TOP = DOME_Z0 + DOME_IN_H       # 29.0 (inner crown, for the interior box)
OCULUS_R = 1.55                      # eye radius at the top of the inner shell
LANTERN_Z0 = 30.35                   # lantern base, on the outer shell's eye
LANTERN_Z1 = LANTERN_Z0 + 4.35       # lantern cornice
LANTERN_CAP = LANTERN_Z1 + 2.1       # lantern spire cap

# Sanctuary platform & furniture
SANCT_Z = 0.45                       # 3 marble steps (0.15 m each)
SANCT_X0 = X_CROSS1 - 0.1            # 41.9
ALTAR_X = X_CROSS1 + 4.4             # 46.4
HIGH_CANDLES = (-1.3, 1.3)           # y of the high altar's two candlesticks, near the mensa's ends
HIGH_CANDLESTICK_H = 0.52

# Openings: (width, sill, spring)
PORTAL_MAIN = (3.4, 0.0, 3.2)        # crown at 4.9
PORTAL_SIDE = (2.0, 0.0, 2.5)        # crown at 3.5
AISLE_WIN = (1.8, 2.8, 5.4)          # crown at 6.3
CLER_WIN = (2.0, 12.3, 14.3)         # crown at 15.3
DRUM_WIN = (1.25, 1.0, 3.85)         # relative to DRUM_Z0; crown at 4.48
TRANS_WIN = (2.4, 3.2, 6.6)          # crown at 7.8
APSE_WIN = (1.6, 3.4, 6.2)           # crown at 7.0

OVERHANG = 0.45
ROOF_T = 0.32


def _tag(mesh, name):
    return replace(mesh, tag=name)


def _window(name, spec, z0, u_mid, thickness, deg, origin, side, seed, glass="clear"):
    w, sill, spring = spec
    op = Opening(u_mid - w / 2, w, sill, spring, "round")
    win, pane = opening_window(name, op, thickness, deg, origin, side, glass=glass, seed=seed)
    return op, win, pane


def _dome_shell_open(r_in, thickness, height, r_oculus, material, segments=24, rings=12):
    """Closed shell of a Renaissance dome with a circular oculus of radius `r_oculus` at the apex."""
    r_out = r_in + thickness
    phi_max = math.acos(min(0.99, r_oculus / r_in))
    b = kit.Builder()
    in_rings, out_rings = [], []
    for j in range(rings + 1):
        phi = phi_max * j / rings
        ri = r_in * math.cos(phi)
        zi = height * math.sin(phi)
        ro = r_out * math.cos(phi)
        zo = (height + thickness * 0.9) * math.sin(phi)
        rin, rout = [], []
        for k in range(segments):
            a = 2 * math.pi * k / segments
            ca, sa = math.cos(a), math.sin(a)
            rin.append((ri * ca, ri * sa, zi))
            rout.append((ro * ca, ro * sa, zo))
        in_rings.append(rin)
        out_rings.append(rout)

    def quad(p0, p1, p2, p3):
        b.face([p0, p1, p2])
        b.face([p0, p2, p3])

    for j in range(rings):
        for k in range(segments):
            kn = (k + 1) % segments
            # Inner dome face (facing inward/downward)
            quad(in_rings[j][kn], in_rings[j][k], in_rings[j + 1][k], in_rings[j + 1][kn])
            # Outer dome face (facing outward/upward)
            quad(out_rings[j][k], out_rings[j][kn], out_rings[j + 1][kn], out_rings[j + 1][k])
    # Bottom ring cap (at z = 0) & top oculus ring cap
    for k in range(segments):
        kn = (k + 1) % segments
        quad(in_rings[0][k], in_rings[0][kn], out_rings[0][kn], out_rings[0][k])
        quad(out_rings[-1][k], out_rings[-1][kn], in_rings[-1][kn], in_rings[-1][k])
    return b.mesh(material)


def _drum_plinth(cx, cy, r_in, half_out, z0, z1, material, segments=24):
    """Closed ring transitioning the square crossing top (half_out) to the circular drum opening (r_in)."""
    b = kit.Builder()
    for k in range(segments):
        a0 = 2 * math.pi * k / segments
        a1 = 2 * math.pi * (k + 1) / segments
        i0 = (cx + r_in * math.cos(a0), cy + r_in * math.sin(a0))
        i1 = (cx + r_in * math.cos(a1), cy + r_in * math.sin(a1))
        s0 = half_out / max(abs(math.cos(a0)), abs(math.sin(a0)))
        s1 = half_out / max(abs(math.cos(a1)), abs(math.sin(a1)))
        o0 = (cx + s0 * math.cos(a0), cy + s0 * math.sin(a0))
        o1 = (cx + s1 * math.cos(a1), cy + s1 * math.sin(a1))
        b.face([(o0[0], o0[1], z1), (o1[0], o1[1], z1), (i1[0], i1[1], z1), (i0[0], i0[1], z1)])
        b.face([(i0[0], i0[1], z0), (i1[0], i1[1], z0), (o1[0], o1[1], z0), (o0[0], o0[1], z0)])
        b.face([(o0[0], o0[1], z0), (o1[0], o1[1], z0), (o1[0], o1[1], z1), (o0[0], o0[1], z1)])
        b.face([(i1[0], i1[1], z0), (i0[0], i0[1], z0), (i0[0], i0[1], z1), (i1[0], i1[1], z1)])
    return b.mesh(material)


def _pendentives(cx, cy, half_c, half_out, z0, z1, material, n_rings=6, n_ang=6):
    """Four closed spherical-triangle pendentives transitioning from the crossing square to the circular drum."""
    r_sphere = half_c * math.sqrt(2.0)
    meshes = []
    for q in range(4):
        a_start = q * math.pi / 2
        b = kit.Builder()
        rings_in, rings_out = [], []
        for j in range(n_rings + 1):
            t = j / n_rings
            frac = 0.08 + 0.92 * t
            z = z0 + frac * (z1 - z0)
            dz = z - z0
            r_h = math.sqrt(max(half_c * half_c, r_sphere * r_sphere - dz * dz))
            cos_max = min(1.0, half_c / r_h)
            ang_min = math.acos(cos_max)
            ang_max = math.pi / 2 - ang_min
            row_in, row_out = [], []
            for i in range(n_ang + 1):
                u = i / n_ang
                a = a_start + ang_min + u * (ang_max - ang_min)
                ca, sa = math.cos(a), math.sin(a)
                row_in.append((cx + r_h * ca, cy + r_h * sa, z))
                s = half_out / max(abs(ca), abs(sa))
                row_out.append((cx + s * ca, cy + s * sa, z))
            rings_in.append(row_in)
            rings_out.append(row_out)

        def quad(p0, p1, p2, p3):
            b.face([p0, p1, p2])
            b.face([p0, p2, p3])

        for j in range(n_rings):
            for i in range(n_ang):
                quad(rings_in[j][i + 1], rings_in[j][i], rings_in[j + 1][i], rings_in[j + 1][i + 1])
                quad(rings_out[j][i], rings_out[j][i + 1], rings_out[j + 1][i + 1], rings_out[j + 1][i])
            quad(rings_in[j][0], rings_out[j][0], rings_out[j + 1][0], rings_in[j + 1][0])
            quad(rings_out[j][-1], rings_in[j][-1], rings_in[j + 1][-1], rings_out[j + 1][-1])
        for i in range(n_ang):
            quad(rings_in[0][i], rings_in[0][i + 1], rings_out[0][i + 1], rings_out[0][i])
            quad(rings_out[-1][i], rings_out[-1][i + 1], rings_in[-1][i + 1], rings_in[-1][i])
        meshes.append(b.mesh(material))
    return meshes


def _pilaster(x0, x1, y0, y1, z0, z1, material=TRIM):
    """Classical pilaster with plinth base, shaft and stepped capital."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hx, hy = (x1 - x0) / 2, (y1 - y0) / 2
    parts = [
        kit.box(cx - hx - 0.04, cx + hx + 0.04, cy - hy - 0.04, cy + hy + 0.04, z0, z0 + 0.45, material),
        kit.box(x0, x1, y0, y1, z0 + 0.45, z1 - 0.42, material),
        kit.box(cx - hx - 0.06, cx + hx + 0.06, cy - hy - 0.06, cy + hy + 0.06, z1 - 0.42, z1, material),
    ]
    return merge(parts, material=material)


def _entablature(c, x0, x1, yi, d):
    """Architrave and cornice along a wall's face yi, `d` its inward direction; the wall shows between them."""
    for depth, z0, z1 in ((0.14, ENTAB_Z0, ENTAB_Z0 + 0.30), (0.20, ENTAB_Z0 + 0.30, ENTAB_Z0 + 0.38),
                          (0.18, ENTAB_Z0 + 0.72, ENTAB_Z0 + 0.82), (0.34, ENTAB_Z0 + 0.82, ENTAB_Z1)):
        y0, y1 = sorted((yi - d * 0.05, yi + d * depth))
        c.add(_tag(kit.box(x0, x1, y0, y1, z0, z1, TRIM), "pietra-serena"), collide=False)


def _leaf(r, z, h, w):
    """One acanthus leaf standing at angle 0 on a bell of radius r: a strip with a midrib that leans out and
    curls over. Front and back meet in sharp edges, so the light map gets few islands to a leaf."""
    front = ((r + 0.035, 0.0), (r + 0.075, 0.45), (r + 0.135, 0.80), (r + 0.21, 1.0), (r + 0.255, 0.90))
    edge = ((r + 0.005, 0.0), (r + 0.045, 0.45), (r + 0.10, 0.81), (r + 0.18, 0.97), (r + 0.235, 0.88))
    back = ((r - 0.05, 0.0), (r - 0.02, 0.45), (r + 0.05, 0.80), (r + 0.14, 0.91), (r + 0.21, 0.85))
    half = (0.80, 1.0, 0.92, 0.62, 0.30)
    b = kit.Builder()
    F, B = [[(x, 0.0, z + t * h) for x, t in line] for line in (front, back)]
    L, R = [[(x, s * w * k, z + t * h) for (x, t), k in zip(edge, half)] for s in (-1, 1)]
    n = len(F) - 1
    for i in range(n):
        for p, q in ((L, F), (F, R), (R, B), (B, L)):
            b.face((p[i], q[i], q[i + 1]))
            b.face((p[i], q[i + 1], p[i + 1]))
    for p, q, r_ in ((L, B, F), (F, B, R)):
        b.face((p[0], q[0], r_[0]))
    for p, q, r_ in ((L, F, B), (F, R, B)):
        b.face((p[n], q[n], r_[n]))
    return b.mesh(CARVED)


def _corinthian(z0, h, rt):
    """Leaves and volutes round the bell of a kit.column capital of height h on a shaft of radius rt
    (San Lorenzo's columns are Corinthian, choir file F32): two rows of eight leaves, a scroll under
    each corner of the abacus."""
    parts = []
    for z, lh, r, turn in ((z0 + 0.12 * h, 0.38 * h, rt, 0.0), (z0 + 0.20 * h, 0.55 * h, rt * 1.12, 22.5)):
        for k in range(8):
            parts.append(rotate_z(_leaf(r, z, lh, 0.115), turn + 45 * k))
    zc, rv = z0 + h - 0.115, 0.10
    for k in range(4):
        ring = [(rt * 1.95 + rv * math.cos(math.pi * i / 5), zc + rv * math.sin(math.pi * i / 5)) for i in range(10)]
        parts.append(rotate_z(extrude(ring, "y", -0.055, 0.055, CARVED), 45 + 90 * k))
        stem = [(rt * 1.05, z0 + 0.55 * h), (rt * 1.30, z0 + 0.55 * h), (rt * 1.95, zc - 0.02), (rt * 1.80, zc + 0.06)]
        parts.append(rotate_z(extrude(stem, "y", -0.04, 0.04, CARVED), 45 + 90 * k))
    return parts


# --- Sail vaults over the square aisle bays (F15) ---
# A sail vault is a spherical surface cut by four vertical planes, springing from the bay corners.
# This one is segmental (sphere centre SAIL_DROP below the springing) so it stays above the nave
# arcade arches and below the lean-to aisle roof.
SAIL_HALF = BAY / 2                  # 3.0: half the 6 x 6 m bay, axis to axis
SAIL_DROP = 0.85                     # sphere centre below the springing (DADO_TOP)
SAIL_R = math.sqrt(2 * SAIL_HALF ** 2 + SAIL_DROP ** 2)
SAIL_T = 0.15                        # shell thickness (vertical)
BAND_W = 0.28                        # half width of the pietra serena transverse arches
BAND_D = 0.18                        # their depth below the vault edge


def sail_z(u, v):
    """Intrados height above DADO_TOP at (u, v) from the bay centre (the corners are at 0)."""
    return -SAIL_DROP + math.sqrt(max(0.0, SAIL_R ** 2 - u * u - v * v))


def _sail_vault(u0, u1, v0, v1, material, n=12):
    """Closed sail vault shell over u [u0, u1], v [v0, v1] (bay-centre coordinates), springing at
    z = 0, intrados sail_z, SAIL_T thick upward. Triangles only (the surface is curved)."""
    us = [u0 + (u1 - u0) * i / n for i in range(n + 1)]
    vs = [v0 + (v1 - v0) * j / n for j in range(n + 1)]
    I = [[(u, v, sail_z(u, v)) for v in vs] for u in us]
    E = [[(u, v, z + SAIL_T) for u, v, z in row] for row in I]
    b = kit.Builder()
    for i in range(n):
        for j in range(n):
            a, c, d, e = (i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)
            for tri in ((a, c, d), (a, d, e)):
                b.face([I[p][q] for p, q in tri])
                b.face([E[p][q] for p, q in reversed(tri)])
    for i in range(n):
        b.face((I[i][0], I[i + 1][0], E[i + 1][0], E[i][0]))
        b.face((I[i + 1][n], I[i][n], E[i][n], E[i + 1][n]))
    for j in range(n):
        b.face((I[0][j + 1], I[0][j], E[0][j], E[0][j + 1]))
        b.face((I[n][j], I[n][j + 1], E[n][j + 1], E[n][j]))
    return b.mesh(material)


def _sail_band(x0, x1, v0, v1, material, n=16):
    """Transverse pietra serena arch under the edge shared by two sail vaults (or a vault and a
    wall), x [x0, x1], along v [v0, v1]: underside BAND_D below the vault edge, top 5 cm up into
    the vault beside it."""
    b = kit.Builder()
    rings = []
    for j in range(n + 1):
        v = v0 + (v1 - v0) * j / n
        zb = sail_z(SAIL_HALF, v) - BAND_D
        zt = sail_z(SAIL_HALF - BAND_W, v) + 0.05
        rings.append([(x0, v, zb), (x0, v, zt), (x1, v, zt), (x1, v, zb)])
    kit._sweep(b, rings, [(0, 1, 2, 3)])
    return b.mesh(material)


def _meridian_beam(r0, h, ang, out, embed, width, material, phi_max, n, center, z0):
    """Rib along a meridian of the half-ellipse r = r0 cos(phi), z = h sin(phi) (phi 0..phi_max)
    at plan angle `ang`: `embed` into the surface and `out` out of it along its normal (negative
    values reverse the side), `width` wide."""
    ca, sa = math.cos(ang), math.sin(ang)
    tx, ty = -sa, ca
    rings = []
    for j in range(n + 1):
        phi = phi_max * j / n
        r, z = r0 * math.cos(phi), h * math.sin(phi)
        nr, nz = h * math.cos(phi), r0 * math.sin(phi)
        ln = math.hypot(nr, nz)
        nr, nz = nr / ln, nz / ln
        pts = []
        for d in (-embed, out):
            rr, zz = r + d * nr, z + d * nz
            pts.append((center[0] + rr * ca, center[1] + rr * sa, z0 + zz))
        (ax, ay, az), (bx, by, bz) = pts
        w = width / 2
        rings.append([(ax - w * tx, ay - w * ty, az), (ax + w * tx, ay + w * ty, az),
                      (bx + w * tx, by + w * ty, bz), (bx - w * tx, by - w * ty, bz)])
    b = kit.Builder()
    kit._sweep(b, rings, [(0, 1, 2, 3)])
    m = b.mesh(material)
    if geom_volume(m) < 0:
        b = kit.Builder()
        kit._sweep(b, [list(reversed(r)) for r in rings], [(0, 1, 2, 3)])
        m = b.mesh(material)
    return m


def _plastered(boxes):
    """Interior plaster test (interior_split `inside`): the rectangular rooms, and the round drum
    by radius (a square box around it reaches through the drum wall to its outer face)."""
    r_drum = DRUM_R / math.cos(math.pi / DRUM_FACETS) + 0.1
    tol = 0.05

    def inside(p):
        x, y, z = p
        if math.hypot(x - CX, y) <= r_drum and PEND_Z1 - 0.6 <= z <= DOME_TOP + 0.5:
            return True
        return any(lo[0] - tol <= x <= hi[0] + tol and lo[1] - tol <= y <= hi[1] + tol
                   and lo[2] - tol <= z <= hi[2] + tol for lo, hi in boxes)
    return inside


def _facade(c, seed):
    """Classical temple-front west facade (F2, F8): two storeys, paired pilasters, continuous
    entablatures, triangular pediment, central circular oculus, and Alberti scroll volutes."""
    total_w = 2 * (Y_AISLE + WALL_T)     # 25.8 m (-12.9..+12.9)
    y_start = -(Y_AISLE + WALL_T)        # -12.9
    u_mid = total_w / 2                  # 12.9 -> y = 0

    # Lower facade storey (z = 0..AISLE_TOP = 10.4) with 3 semicircular portals
    pm_w, pm_s, pm_sp = PORTAL_MAIN
    ps_w, ps_s, ps_sp = PORTAL_SIDE
    ops_lo = [
        Opening(u_mid - pm_w / 2, pm_w, pm_s, pm_sp, "round"),
        Opening(u_mid - 9.0 - ps_w / 2, ps_w, ps_s, ps_sp, "round"),
        Opening(u_mid + 9.0 - ps_w / 2, ps_w, ps_s, ps_sp, "round"),
    ]
    w_lo, fps = placed_wall(total_w, AISLE_TOP, FACADE_T, ops_lo, FACADE, 90, (0.0, y_start, 0.0), n=16)
    c.add(_tag(w_lo, "facade"), collide=False)
    c.colliders.extend(fps)

    # Open wooden door leaves folded inside the central portal
    for sgn in (-1, 1):
        dy0, dy1 = sgn * (pm_w / 2 + 0.05), sgn * (pm_w / 2 + 1.55)
        c.add(kit.box(0.02, 0.14, min(dy0, dy1), max(dy0, dy1), 0.02, 3.6, DOOR), collide=False)

    # Upper facade storey over the nave (y = -6.6..+6.6, z = AISLE_TOP..CLER_TOP + 1.4 = 17.6)
    up_half = NAVE_HALF + 0.6            # 6.6
    up_w = 2 * up_half                   # 13.2
    up_h = CLER_TOP + 1.4 - AISLE_TOP    # 7.2
    oc_d = 3.2
    oc_op = Opening(up_w / 2 - oc_d / 2, oc_d, 0.0, 3.4, "circle")
    win_oc, pane_oc = opening_window("west-oculus", oc_op, FACADE_T, 90, (0.0, -up_half, AISLE_TOP),
                                     "front", glass="clear", seed=seed, n=24)
    c.windows.append(win_oc)
    c.add(_tag(pane_oc, "oculus"), collide=False)
    w_hi, _ = placed_wall(up_w, up_h, FACADE_T, [oc_op], FACADE, 90, (0.0, -up_half, AISLE_TOP), n=24)
    c.add(_tag(w_hi, "facade"), collide=False)

    # Classical pilasters on west face (x = -FACADE_T - 0.18 .. -FACADE_T + 0.05)
    xf = -FACADE_T
    for y in (-12.2, -6.2, -5.2, -2.5, 2.5, 5.2, 6.2, 12.2):
        c.add(_tag(_pilaster(xf - 0.22, xf + 0.05, y - 0.32, y + 0.32, 0.0, AISLE_TOP - 0.5, OUTER_TRIM), "pilasters"),
              collide=False)
        c.colliders.append((xf - 0.27, xf, y - 0.37, y + 0.37))  # relief colliders stop at the wall face
    # Lower continuous entablature & projecting cornice
    c.add(_tag(kit.box(xf - 0.30, xf + 0.05, y_start - 0.15, -y_start + 0.15, AISLE_TOP - 0.5, AISLE_TOP + 0.15, OUTER_TRIM),
               "facade"), collide=False)
    c.add(_tag(kit.box(xf - 0.48, xf + 0.05, y_start - 0.30, -y_start + 0.30, AISLE_TOP + 0.15, AISLE_TOP + 0.45, OUTER_TRIM),
               "facade"), collide=False)

    # Central portal classical pediment hood + flanking engaged stone columns (triumphal-arch motif; F22)
    c.add(_tag(kit.box(xf - 0.55, xf + 0.05, -2.35, 2.35, 5.1, 5.45, OUTER_TRIM), "portal"), collide=False)
    ped_p = [(-2.45, 5.45), (2.45, 5.45), (0.0, 6.60)]
    c.add(_tag(extrude(ped_p, "x", xf - 0.62, xf + 0.05, OUTER_TRIM), "portal"), collide=False)
    for sy in (-2.05, 2.05):
        pcol = kit.column(0.22, 3.85, FACADE, segments=12, plinth=(0.62, 0.42), base_h=0.22,
                          capital_h=0.45, abacus=(0.64, 0.16))
        c.add(_tag(translate(pcol, xf - 0.32, sy, 0.0), "portal"), collide=False)
        c.colliders.append((xf - 0.65, xf, sy - 0.33, sy + 0.33))
    # Flanking side portal cornice hoods & west oculus moulded stone ring
    for sy in (-9.0, 9.0):
        c.add(_tag(kit.box(xf - 0.30, xf + 0.05, sy - 1.35, sy + 1.35, 3.65, 3.92, OUTER_TRIM), "portal"), collide=False)
        c.add(_tag(extrude([(sy - 1.40, 3.92), (sy + 1.40, 3.92), (sy, 4.55)], "x", xf - 0.34, xf + 0.05, OUTER_TRIM),
                   "portal"), collide=False)
    oc_zc = AISLE_TOP + 3.4
    for k in range(20):
        a0, a1 = 2 * math.pi * k / 20, 2 * math.pi * (k + 1) / 20
        r0, r1 = oc_d / 2 - 0.02, oc_d / 2 + 0.24
        q = [(r0 * math.cos(a0), oc_zc + r0 * math.sin(a0)), (r1 * math.cos(a0), oc_zc + r1 * math.sin(a0)),
             (r1 * math.cos(a1), oc_zc + r1 * math.sin(a1)), (r0 * math.cos(a1), oc_zc + r0 * math.sin(a1))]
        c.add(_tag(extrude(q, "x", xf - 0.22, xf + 0.05, OUTER_TRIM), "oculus"), collide=False)

    # Upper storey paired pilasters (z = AISLE_TOP + 0.45 .. CLER_TOP + 0.8; clear of oculus triangle centroids at y=±4.93)
    for y in (-6.2, -5.4, 5.4, 6.2):
        c.add(_tag(_pilaster(xf - 0.22, xf + 0.05, y - 0.26, y + 0.26, AISLE_TOP + 0.45, CLER_TOP + 0.85, OUTER_TRIM),
                   "pilasters"), collide=False)
    # Upper entablature & grand triangular temple pediment (F2, F8)
    z_e = CLER_TOP + 0.85
    c.add(_tag(kit.box(xf - 0.30, xf + 0.05, -up_half - 0.15, up_half + 0.15, z_e, z_e + 0.55, OUTER_TRIM), "facade"),
          collide=False)
    c.add(_tag(kit.box(xf - 0.52, xf + 0.05, -up_half - 0.35, up_half + 0.35, z_e + 0.55, z_e + 0.90, OUTER_TRIM), "facade"),
          collide=False)
    z_ped0 = z_e + 0.90
    z_ped1 = NAVE_RIDGE + 0.65
    ped_back = [(-up_half, z_ped0), (up_half, z_ped0), (0.0, z_ped1)]
    c.add(_tag(extrude(ped_back, "x", xf, 0.0, FACADE), "pediment"), collide=False)
    # Raking cornice edges of the pediment
    for sgn in (-1, 1):
        dy = sgn * (up_half + 0.35)
        dz = z_ped1 - z_ped0
        rc = [(0.0, z_ped1), (dy, z_ped0), (dy, z_ped0 + 0.36), (0.0, z_ped1 + 0.36)]
        if sgn < 0:
            rc.reverse()
        c.add(_tag(extrude(rc, "x", xf - 0.52, xf + 0.05, OUTER_TRIM), "pediment"), collide=False)

    # Alberti scroll volutes bridging upper nave storey down to aisle entablature (F8)
    # Built as convex trapezoid slices so every cap face is strictly convex.
    vol_y0, vol_y1 = up_half - 0.05, Y_AISLE + WALL_T - 0.3
    vol_z0, vol_z1 = AISLE_TOP + 0.45, z_e + 0.1
    n_vol = 10
    vol_curve = []
    for i in range(n_vol + 1):
        t = i / n_vol
        vy = vol_y0 + t * (vol_y1 - vol_y0)
        vz = vol_z0 + (vol_z1 - vol_z0) * (0.5 + 0.5 * math.cos(math.pi * t))
        vol_curve.append((vy, vz))
    for i in range(n_vol):
        (ya, za), (yb, zb) = vol_curve[i], vol_curve[i + 1]
        if max(za, zb) - vol_z0 < 0.05:
            continue
        quad = [(ya, vol_z0), (yb, vol_z0), (yb, max(vol_z0 + 0.05, zb)), (ya, max(vol_z0 + 0.05, za))]
        sl = extrude(quad, "x", xf - 0.10, xf + 0.85, OUTER_TRIM)
        c.add(_tag(sl, "volutes"), collide=False)
        c.add(_tag(mirror_y(sl), "volutes"), collide=False)
    # Cylindrical scroll end-rolls (volute eyes) at top & bottom of Alberti's volutes
    for vy, vz, vr in ((vol_y0 + 0.35, vol_z1 - 0.45, 0.48), (vol_y1 - 0.40, vol_z0 + 0.48, 0.48)):
        poly = [(vy + vr * math.cos(2 * math.pi * k / 12), vz + vr * math.sin(2 * math.pi * k / 12)) for k in range(12)]
        eye = extrude(poly, "x", xf - 0.20, xf + 0.90, OUTER_TRIM)
        c.add(_tag(eye, "volutes"), collide=False)
        c.add(_tag(mirror_y(eye), "volutes"), collide=False)
    return seed + 1


def _nave_and_aisles(c, seed):
    """5-bay modular nave and side aisles (F3 to F7, F15): pietra serena columns with entablature
    blocks, semicircular arcades, continuous pietra serena entablature, round-headed clerestory,
    flat coffered timber ceiling, and sail-vaulted aisles with pietra serena transverse arches."""
    nave_len = X_NAVE1  # 30.0 m

    # 1. Pietra serena columns (F4) + entablature blocks from which the arches spring (F5), x = 6..24
    for sgn in (-1, 1):
        yc = sgn * NAVE_HALF
        for i in range(1, N_BAYS):
            xc = i * BAY
            col = kit.column(0.42, 5.06, TRIM, segments=16, plinth=(1.22, 0.55), base_h=0.35,
                             capital_h=0.70, abacus=(1.24, 0.14))
            c.add(_tag(translate(col, xc, yc, 0.0), "orders"), collide=False)
            leaves = merge(_corinthian(COL_TOP - 0.14 - 0.70, 0.70, 0.88 * 0.42), material=CARVED)
            c.add(_tag(translate(leaves, xc, yc, 0.0), "orders"), collide=False)
            # Entablature block (pietra serena)
            dado = merge([
                kit.box(-0.48, 0.48, -0.48, 0.48, COL_TOP, COL_TOP + 0.55, TRIM),
                kit.box(-0.56, 0.56, -0.56, 0.56, COL_TOP + 0.55, DADO_TOP, TRIM),
            ], material=TRIM)
            c.add(_tag(translate(dado, xc, yc, 0.0), "orders"), collide=False)
            c.colliders.append((xc - 0.62, xc + 0.62, yc - 0.62, yc + 0.62))

        # Pilaster responds at the west wall (x = 0)
        c.add(_tag(_pilaster(-0.05, 0.42, yc - 0.45, yc + 0.45, 0.0, DADO_TOP, TRIM), "pietra-serena"), collide=False)
        c.colliders.append((0.0, 0.47, yc - 0.50, yc + 0.50))

    # 2. Nave arcade spandrels & clerestory walls starting cleanly at z = DADO_TOP (7.6 m)
    # so the monolithic marble columns and Brunelleschi's dadi stand completely free below.
    # In two stacked walls: the arcade up to the crossing pier tops (TRANS_SPRING) over the full
    # length, the clerestory above it stopping 5 cm inside the transept west wall (running on inside
    # it, its outer face baked a dark slit in the corner above the aisle roof).
    arc_ops = [Opening(i * BAY + 0.5, BAY - 1.0, 0.0, 0.05, "round") for i in range(N_BAYS)]
    cler_ops = []
    for i in range(N_BAYS):
        w, sill, spring = CLER_WIN
        cler_ops.append(Opening(i * BAY + BAY / 2 - w / 2, w, sill - TRANS_SPRING, spring - TRANS_SPRING, "round"))
    cler_len = X_NAVE1 - PIER_W / 2 + 0.06 + 0.05   # the transept wall's west face is 6 cm inside the pier's

    # North arcade/clerestory wall (y = NAVE_HALF - ARCADE_T/2 .. NAVE_HALF + ARCADE_T/2)
    y_na = NAVE_HALF - ARCADE_T / 2
    nw_low, _ = placed_wall(nave_len, TRANS_SPRING - DADO_TOP, ARCADE_T, arc_ops, PLASTER, 0, (0.0, y_na, DADO_TOP), n=16)
    nw, _ = placed_wall(cler_len, CLER_TOP - TRANS_SPRING, ARCADE_T, cler_ops, PLASTER, 0, (0.0, y_na, TRANS_SPRING), n=16)
    for m in (nw_low, nw):
        c.add(m, collide=False)
        c.add(mirror_y(m), collide=False)
    # Hidden filler where the clerestory, the transept west wall and the crossing arch wall meet
    fill = kit.box(cler_len - 0.05, X_NAVE1, NAVE_HALF - 0.05, NAVE_HALF + ARCADE_T / 2 - 0.025,
                   TRANS_SPRING - 0.05, CLER_TOP - 0.05, PLASTER)
    c.add(fill, collide=False)
    c.add(mirror_y(fill), collide=False)
    # Clerestory window records & clear glass panes (north & south)
    for i, op in enumerate(cler_ops):
        win_n, pane_n = opening_window(f"cler-n-{i}", op, ARCADE_T, 0, (0.0, y_na, TRANS_SPRING), "front", glass="clear", seed=seed)
        seed += 1
        c.windows.append(win_n)
        c.add(_tag(pane_n, "clerestory"), collide=False)
        c.windows.append(ch.mirror_window(win_n, f"cler-s-{i}"))
        c.add(_tag(mirror_y(pane_n), "clerestory"), collide=False)

    # Continuous pietra serena entablature & pilasters along both sides of nave (F4)
    for sgn in (-1, 1):
        yi = sgn * (NAVE_HALF - ARCADE_T / 2)
        d = -sgn  # inward toward nave centre
        # Architrave and projecting cornice in stone, the frieze between them plain wall (choir file F33)
        _entablature(c, 0.0, nave_len, yi, d)
        # Upper cornice at ceiling line
        c.add(_tag(kit.box(0.0, nave_len, min(yi, yi + d * 0.25), max(yi, yi + d * 0.25), CLER_TOP - 0.35, CLER_TOP, TRIM),
                   "pietra-serena"), collide=False)
        # Clerestory pilasters between windows
        for i in range(1, N_BAYS):
            xc = i * BAY
            c.add(_tag(_pilaster(xc - 0.28, xc + 0.28, min(yi, yi + d * 0.14), max(yi, yi + d * 0.14),
                                 ENTAB_Z1, CLER_TOP - 0.35, TRIM), "pietra-serena"), collide=False)
        # Moulded pietra serena archivolts over every semicircular nave arcade arch (Brunelleschi San Lorenzo; F4)
        for i in range(N_BAYS):
            xc_a = (i + 0.5) * BAY
            r_in, r_out = 2.48, 2.74
            for k in range(12):
                a0, a1 = math.pi * k / 12, math.pi * (k + 1) / 12
                q = [(xc_a + r_in * math.cos(a0), DADO_TOP + 0.05 + r_in * math.sin(a0)),
                     (xc_a + r_out * math.cos(a0), DADO_TOP + 0.05 + r_out * math.sin(a0)),
                     (xc_a + r_out * math.cos(a1), DADO_TOP + 0.05 + r_out * math.sin(a1)),
                     (xc_a + r_in * math.cos(a1), DADO_TOP + 0.05 + r_in * math.sin(a1))]
                y_a0, y_a1 = sorted((yi - d * 0.04, yi + d * 0.10))
                c.add(_tag(extrude(q, "y", y_a0, y_a1, TRIM), "pietra-serena"), collide=False)
        # Circular pietra serena spandrel medallions above columns (Brunelleschi / Donatello motif; F16)
        for i in range(1, N_BAYS):
            xc_m = i * BAY
            zc_m = DADO_TOP + 2.05
            med = [(xc_m + 0.42 * math.cos(2 * math.pi * k / 12), zc_m + 0.42 * math.sin(2 * math.pi * k / 12))
                   for k in range(12)]
            y_m0, y_m1 = sorted((yi - d * 0.04, yi + d * 0.09))
            c.add(_tag(extrude(med, "y", y_m0, y_m1, TRIM), "pietra-serena"), collide=False)

    # 3. Flat coffered timber ceiling over the nave (z = CLER_TOP = 16.2; F6)
    c.add(_tag(kit.box(0.0, nave_len, -NAVE_HALF, NAVE_HALF, CLER_TOP + 0.22, CLER_TOP + 0.45, COFFER),
               "coffered-ceiling"), collide=False)
    # Longitudinal & transverse walnut coffer beams forming a crisp 2 m x 2 m recessed grid
    beam_parts = []
    ros_parts = []
    for ix in range(N_BAYS * 3 + 1):
        bx = ix * 2.0
        beam_parts.append(kit.box(bx - 0.16, bx + 0.16, -NAVE_HALF, NAVE_HALF, CLER_TOP - 0.08, CLER_TOP + 0.22, WOOD))
    for iy in range(-3, 4):
        by = iy * 2.0
        beam_parts.append(kit.box(0.0, nave_len, by - 0.16, by + 0.16, CLER_TOP - 0.08, CLER_TOP + 0.22, WOOD))
    # Gilded brass rosettes in the centre of each coffer
    for ix in range(N_BAYS * 3):
        cx_r = (ix + 0.5) * 2.0
        for iy in range(-3, 3):
            cy_r = (iy + 0.5) * 2.0
            ros_parts.append(kit.box(cx_r - 0.22, cx_r + 0.22, cy_r - 0.22, cy_r + 0.22,
                                     CLER_TOP + 0.14, CLER_TOP + 0.23, BRASS))
    c.add(_tag(merge(beam_parts, material=WOOD), "coffered-ceiling"), collide=False)
    c.add(_tag(merge(ros_parts, material=BRASS), "coffered-ceiling"), collide=False)

    # Nave exterior terracotta gable roof (stops cleanly outside crossing drum)
    c.add(kit.gable_roof(-FACADE_T * 0.2, nave_len - 0.35, -(NAVE_HALF + ARCADE_T / 2), NAVE_HALF + ARCADE_T / 2,
                         CLER_TOP + 0.35, NAVE_RIDGE, 0.0, ROOF, thickness=ROOF_T), collide=False)

    # 4. Outer aisle walls (y = ±12.0..±12.9) with round-headed clear windows & pietra serena pilasters
    a_ops = []
    for i in range(N_BAYS):
        w, sill, spring = AISLE_WIN
        a_ops.append(Opening(i * BAY + BAY / 2 - w / 2, w, sill, spring, "round"))
    aw_n, aw_fps = placed_wall(nave_len + WALL_T, AISLE_TOP, WALL_T, a_ops, PLASTER, 0, (0.0, Y_AISLE, 0.0), n=14)
    c.add(aw_n, collide=False)
    c.add(mirror_y(aw_n), collide=False)
    c.colliders.append((0.0, nave_len + WALL_T, Y_AISLE, Y_AISLE + WALL_T))
    c.colliders.append((0.0, nave_len + WALL_T, -(Y_AISLE + WALL_T), -Y_AISLE))
    for i, op in enumerate(a_ops):
        win_a, pane_a = opening_window(f"aisle-n-{i}", op, WALL_T, 0, (0.0, Y_AISLE, 0.0), "front", glass="clear", seed=seed)
        seed += 1
        c.windows.append(win_a)
        c.add(pane_a, collide=False)
        c.windows.append(ch.mirror_window(win_a, f"aisle-s-{i}"))
        c.add(mirror_y(pane_a), collide=False)

    # Interior pietra serena pilasters along aisle walls + aisle sail vaults & lean-to roofs
    for sgn in (-1, 1):
        for i in range(1, N_BAYS):
            xc = i * BAY
            ya = sgn * Y_AISLE
            d = -sgn
            c.add(_tag(_pilaster(xc - 0.30, xc + 0.30, min(ya, ya + d * 0.18), max(ya, ya + d * 0.18),
                                 0.0, DADO_TOP, TRIM), "pietra-serena"), collide=False)
            c.colliders.append((xc - 0.34, xc + 0.34, min(ya, ya + d * 0.24), max(ya, ya + d * 0.24)))
    # Sail vaults over the square aisle bays (F15), built north and mirrored. The bay's v runs
    # from the nave arcade (v = -3, inside the arcade wall) to 5 cm into the outer aisle wall; the
    # first bay reaches 5 cm into the facade. Pietra serena transverse arches under every joint.
    vcy = NAVE_HALF + AISLE_W / 2
    for i in range(N_BAYS):
        u0 = -SAIL_HALF - (0.05 if i == 0 else 0.0)
        sv = translate(_sail_vault(u0, SAIL_HALF, -SAIL_HALF, SAIL_HALF + 0.05, PLASTER), (i + 0.5) * BAY, vcy, DADO_TOP)
        c.add(_tag(sv, "sail-vault"), collide=False)
        c.add(_tag(mirror_y(sv), "sail-vault"), collide=False)
    for i in range(N_BAYS + 1):
        xb = i * BAY
        x0 = xb - BAND_W if i > 0 else -0.05
        x1 = xb + BAND_W if i < N_BAYS else xb + 0.10
        band = translate(_sail_band(x0 - xb, x1 - xb, -SAIL_HALF, SAIL_HALF + 0.05, TRIM), xb, vcy, DADO_TOP)
        c.add(_tag(band, "pietra-serena"), collide=False)
        c.add(_tag(mirror_y(band), "pietra-serena"), collide=False)
    # Aisle terracotta lean-to roofs (starts strictly outside the clerestory wall so nothing pokes inside)
    sec = [(NAVE_HALF + ARCADE_T / 2 + 0.02, AISLE_ROOF_TOP + ROOF_T),
           (Y_AISLE + WALL_T + OVERHANG, AISLE_TOP + 0.15),
           (Y_AISLE + WALL_T + OVERHANG, AISLE_TOP - ROOF_T + 0.15),
           (NAVE_HALF + ARCADE_T / 2 + 0.02, AISLE_ROOF_TOP)]
    ar_n = extrude(sec, "x", -0.2, nave_len - 0.1, ROOF)
    c.add(ar_n, collide=False)
    c.add(mirror_y(ar_n), collide=False)
    return seed


def _crossing_and_dome(c, seed):
    """Domed crossing (F11, F12, F26, F27): 4 piers, crossing arches, spherical pendentives,
    16-window drum with paired engaged columns, double-shell dome with 16 ribs, and a marble
    lantern with gilded orb and cross."""
    # 1. Four massive crossing piers at (30, ±6) and (42, ±6)
    pw = PIER_W / 2  # 0.9 m half-width
    for px in (X_NAVE1, X_CROSS1):
        for py in (-NAVE_HALF, NAVE_HALF):
            stair = (px, py) == STAIR_PIER
            if stair:
                _stair_pier(c)
            else:
                c.add(kit.box(px - pw, px + pw, py - pw, py + pw, 0.0, TRANS_SPRING, PLASTER))
                c.colliders.append((px - pw - 0.2, px + pw + 0.2, py - pw - 0.2, py + pw + 0.2))  # plinth, pilasters
                # Pietra serena plinth wrapping the pier
                c.add(_tag(kit.box(px - pw - 0.12, px + pw + 0.12, py - pw - 0.12, py + pw + 0.12, 0.0, 0.55, TRIM),
                           "pietra-serena"), collide=False)
            c.add(_tag(kit.box(px - pw - 0.18, px + pw + 0.18, py - pw - 0.18, py + pw + 0.18,
                               ENTAB_Z0, ENTAB_Z1, TRIM), "pietra-serena"), collide=False)
            # Paired pilasters on inner faces of crossing piers
            for d in (-0.42, 0.42):
                sx = 1 if px == X_NAVE1 else -1
                sy = 1 if py == -NAVE_HALF else -1
                xa, xb = px + sx * (pw - 0.04), px + sx * (pw + 0.14)
                ya, yb = py + sy * (pw - 0.04), py + sy * (pw + 0.14)
                c.add(_tag(_pilaster(min(xa, xb), max(xa, xb), py + d - 0.22, py + d + 0.22,
                                     0.55, ENTAB_Z0, TRIM), "pietra-serena"), collide=False)
                if not stair:  # the stair pier's north face carries the pulpit instead
                    c.add(_tag(_pilaster(px + d - 0.22, px + d + 0.22, min(ya, yb), max(ya, yb),
                                         0.55, ENTAB_Z0, TRIM), "pietra-serena"), collide=False)

    # 2. Four triumphal arches framing the crossing square (z = TRANS_SPRING..PEND_Z1 = 10.6..16.6)
    span_clear = CROSS_SPAN - 2 * pw  # 10.2 m clear arch span
    arch_op = Opening(pw, span_clear, 0.0, 0.1, "round")
    arch_h = PEND_Z1 - TRANS_SPRING   # 6.0 m
    for deg, origin in ((0, (X_NAVE1, NAVE_HALF - pw, TRANS_SPRING)),
                        (0, (X_NAVE1, -NAVE_HALF - pw, TRANS_SPRING)),
                        (90, (X_NAVE1 + pw, -NAVE_HALF, TRANS_SPRING)),
                        (90, (X_CROSS1 + pw, -NAVE_HALF, TRANS_SPRING))):
        aw, _ = placed_wall(CROSS_SPAN, arch_h, PIER_W, [arch_op], PLASTER, deg, origin, n=20)
        c.add(_tag(aw, "pendentives"), collide=False)

    # 3. Spherical pendentives & circular drum plinth (F11; inset 10 cm from the triumphal arch outer
    # faces: at 6 cm their sides lay in the transept and choir walls' faces and z-fought, a dark slit
    # in the corners above the aisle roofs)
    half_c = DRUM_R
    half_out = CROSS_SPAN / 2 + pw - 0.10
    # Top 3 cm above the crossing arch walls' tops (flush, they baked black); sides 1 cm outside the
    # pendentives' so the two never share a face plane where they overlap
    c.add(_drum_plinth(CX, 0.0, DRUM_R, half_out + 0.01, PEND_Z1 - 0.4, DRUM_Z0 + 0.03, PLASTER, segments=24), collide=False)
    for pm in _pendentives(CX, 0.0, half_c, half_out, PEND_Z0, PEND_Z1, PLASTER):
        c.add(_tag(pm, "pendentives"), collide=False)
    # Interior pietra serena cornice ring at base of drum
    ring_in = kit.lathe([(DRUM_R - 0.30, DRUM_Z0 - 0.22), (DRUM_R + 0.05, DRUM_Z0 - 0.22),
                         (DRUM_R + 0.05, DRUM_Z0 + 0.18), (DRUM_R - 0.30, DRUM_Z0 + 0.18),
                         (DRUM_R - 0.30, DRUM_Z0 - 0.22)], 24, TRIM, center=(CX, 0.0))
    c.add(_tag(ring_in, "pendentives"), collide=False)

    # 4. 16-window drum (z = 16.6..22.6) with exterior paired engaged columns and interior pilasters
    n = DRUM_FACETS
    r_v = DRUM_R / math.cos(math.pi / n)
    verts = [(CX + r_v * math.cos(2 * math.pi * k / n + math.pi / n),
              r_v * math.sin(2 * math.pi * k / n + math.pi / n)) for k in range(n)]
    drum_h = DRUM_Z1 - DRUM_Z0
    col_z0, col_z1 = DRUM_Z0 + 0.50, DRUM_Z1 - 0.45   # 5 cm into the plinth and entablature blocks
    for k in range(n):
        ax, ay = verts[(k + 1) % n]
        bx, by = verts[k]
        length = math.hypot(bx - ax, by - ay)
        deg = math.degrees(math.atan2(by - ay, bx - ax))
        op, win, pane = _window(f"drum-{k}", DRUM_WIN, DRUM_Z0, length / 2, DRUM_T, deg, (ax, ay, DRUM_Z0), "front", seed)
        seed += 1
        c.windows.append(win)
        c.add(pane, collide=False)
        facet, _ = placed_wall(length, drum_h, DRUM_T, [op], FACADE, deg, (ax, ay, DRUM_Z0), n=12)
        c.add(_tag(facet, "dome"), collide=False)
        # Outside each drum corner: a projecting plinth, paired engaged columns and an entablature
        # block (St Peter's drum, completed by Michelangelo; F26)
        ang = 2 * math.pi * k / n + math.pi / n
        nx, ny = math.cos(ang), math.sin(ang)
        tx, ty = -ny, nx
        vx, vy = verts[k]
        px, py = vx + (DRUM_T + 0.16) * nx, vy + (DRUM_T + 0.16) * ny
        plinth_blk = kit.box(-0.30, 0.30, -0.46, 0.46, DRUM_Z0, DRUM_Z0 + 0.55, OUTER_TRIM)
        entab_blk = kit.box(-0.32, 0.32, -0.48, 0.48, DRUM_Z1 - 0.50, DRUM_Z1, OUTER_TRIM)
        c.add(_tag(translate(rotate_z(plinth_blk, math.degrees(ang)), px, py, 0.0), "dome"), collide=False)
        c.add(_tag(translate(rotate_z(entab_blk, math.degrees(ang)), px, py, 0.0), "dome"), collide=False)
        parts = dict(plinth=(0.38, 0.22), base_h=0.14, capital_h=0.38, abacus=(0.40, 0.11))
        shaft = (col_z1 - col_z0) - (0.22 + 0.14 + 0.38 + 0.11)
        for off in (-0.22, 0.22):
            cx_c = vx + (DRUM_T + 0.18) * nx + off * tx
            cy_c = vy + (DRUM_T + 0.18) * ny + off * ty
            dcol = kit.column(0.14, shaft, FACADE, segments=10, **parts)
            c.add(_tag(translate(dcol, cx_c, cy_c, col_z0), "dome"), collide=False)
        # Interior pietra serena pilaster
        ipx, ipy = vx - 0.08 * nx, vy - 0.08 * ny
        ipil = kit.box(-0.16, 0.16, -0.16, 0.16, DRUM_Z0, DRUM_Z1, TRIM)
        c.add(_tag(translate(rotate_z(ipil, math.degrees(ang)), ipx, ipy, 0.0), "dome"), collide=False)
        # Cornice hood over each drum window
        mx, my = (ax + bx) / 2, (ay + by) / 2
        f_ang = math.radians(deg + 90)
        fnx, fny = math.cos(f_ang), math.sin(f_ang)
        hx, hy = mx + (DRUM_T + 0.12) * fnx, my + (DRUM_T + 0.12) * fny
        hood = kit.box(-0.68, 0.68, -0.22, 0.22, DRUM_Z0 + 4.70, DRUM_Z0 + 4.98, OUTER_TRIM)
        c.add(_tag(translate(rotate_z(hood, deg), hx, hy, 0.0), "dome"), collide=False)

    # Exterior & interior drum entablature cornice
    c_r0, c_r1 = DRUM_R - 0.25, r_v + DRUM_T + 0.45
    drum_cornice = kit.lathe([(c_r0, DRUM_Z1 - 0.25), (c_r1, DRUM_Z1 - 0.25),
                              (c_r1, DRUM_Z1 + 0.25), (c_r0, DRUM_Z1 + 0.25),
                              (c_r0, DRUM_Z1 - 0.25)], 32, OUTER_TRIM, center=(CX, 0.0))
    c.add(_tag(drum_cornice, "dome"), collide=False)

    # 5. Double-shell dome (F12, F26, F27): plastered inner shell, taller tiled outer shell, a closed
    # void between them, a ring closing the void at the eye, and 16 stone ribs inside and outside.
    segs, rings = 2 * DOME_RIBS, 14
    dome_in = translate(_dome_shell_open(DRUM_R, DOME_IN_T, DOME_IN_H, OCULUS_R, PLASTER, segments=segs, rings=rings),
                        CX, 0.0, DOME_Z0)
    c.add(_tag(dome_in, "dome"), collide=False)
    oc_out = OCULUS_R + 0.10
    dome_out = translate(_dome_shell_open(DOME_OUT_R, DOME_OUT_T, DOME_OUT_H, oc_out, ROOF, segments=segs, rings=rings),
                         CX, 0.0, DOME_OUT_Z0)
    c.add(_tag(dome_out, "dome"), collide=False)
    eye_z0 = DOME_Z0 + DOME_IN_H * math.sin(math.acos(OCULUS_R / DRUM_R)) - 0.07
    eye_z1 = DOME_OUT_Z0 + DOME_OUT_H * math.sin(math.acos(oc_out / DOME_OUT_R)) + 0.12
    eye = kit.lathe([(OCULUS_R - 0.05, eye_z0), (OCULUS_R + 0.25, eye_z0), (OCULUS_R + 0.25, eye_z1),
                     (OCULUS_R - 0.05, eye_z1), (OCULUS_R - 0.05, eye_z0)], segs, TRIM, center=(CX, 0.0))
    c.add(_tag(eye, "dome"), collide=False)
    # Ribs on the shells' meridians at the drum corners (shell vertices, so no facet gap under them)
    phi_in = math.acos(min(0.99, OCULUS_R / DRUM_R))
    phi_out = math.acos(min(0.99, oc_out / DOME_OUT_R))
    r_ext, h_ext = DOME_OUT_R + DOME_OUT_T, DOME_OUT_H + DOME_OUT_T * 0.9   # outer shell extrados
    for k in range(DOME_RIBS):
        ang = 2 * math.pi * k / DOME_RIBS + math.pi / DOME_RIBS
        c.add(_tag(_meridian_beam(r_ext, h_ext, ang, 0.22, 0.05, 0.30, OUTER_TRIM, phi_out, rings, (CX, 0.0), DOME_OUT_Z0),
                   "dome"), collide=False)
        c.add(_tag(_meridian_beam(DRUM_R, DOME_IN_H, ang, -0.14, -0.05, 0.24, TRIM, phi_in, rings, (CX, 0.0), DOME_Z0),
                   "dome"), collide=False)

    # Gables closing the roof spaces where the nave, transept and choir roofs stop at the drum (seen
    # from outside as dark holes between the roofs). Each stands 5 cm down in the top of a crossing
    # arch wall (z 16.6), its sloping edges parallel to the roof and inside the roof slab.
    zg0, zg1 = PEND_Z1 - 0.05, NAVE_RIDGE - 0.15
    tri = lambda c0, half: [(c0 - half, zg0), (c0 + half, zg0), (c0, zg1)]
    c.add(extrude(tri(0.0, 6.0), "x", X_NAVE1 - 0.80, X_NAVE1 - 0.40, FACADE), collide=False)   # nave roof
    c.add(extrude(tri(0.0, 6.5), "x", X_CROSS1 + 0.40, X_CROSS1 + 0.80, FACADE), collide=False)  # choir roof
    for sgn in (-1, 1):                                                                           # transept roofs
        y0, y1 = sorted((sgn * (NAVE_HALF + 0.45), sgn * (NAVE_HALF + 0.85)))
        c.add(extrude(tri(CX, 6.5), "y", y0, y1, FACADE), collide=False)

    # 6. Lantern with 8 marble columns (F21), conical cap & brass orb/cross (F11)
    lan_base = kit.lathe([(OCULUS_R - 0.05, LANTERN_Z0 - 0.25), (OCULUS_R + 0.55, LANTERN_Z0 - 0.25),
                          (OCULUS_R + 0.55, LANTERN_Z0 + 0.35), (OCULUS_R - 0.05, LANTERN_Z0 + 0.35),
                          (OCULUS_R - 0.05, LANTERN_Z0 - 0.25)], 16, OUTER_TRIM, center=(CX, 0.0))
    c.add(_tag(lan_base, "dome"), collide=False)
    for k in range(8):
        a = 2 * math.pi * k / 8
        ca, sa = math.cos(a), math.sin(a)
        lx = CX + (OCULUS_R + 0.22) * ca
        ly = (OCULUS_R + 0.22) * sa
        l_shaft = (LANTERN_Z1 - LANTERN_Z0 - 0.60) - (0.25 + 0.15 + 0.35 + 0.08)
        lcol = kit.column(0.18, l_shaft, MARBLE, segments=10, plinth=(0.54, 0.25), base_h=0.15,
                          capital_h=0.35, abacus=(0.54, 0.08))
        c.add(_tag(translate(lcol, lx, ly, LANTERN_Z0 + 0.30), "dome"), collide=False)
        # Brunelleschi-style radial volute buttress connecting lantern pier down onto dome crown (F21)
        butt = extrude([(OCULUS_R + 0.38, LANTERN_Z0 - 0.30), (OCULUS_R + 1.15, LANTERN_Z0 - 0.45),
                        (OCULUS_R + 0.50, LANTERN_Z0 + 1.75), (OCULUS_R + 0.38, LANTERN_Z0 + 1.75)],
                       "y", -0.14, 0.14, OUTER_TRIM)
        c.add(_tag(translate(rotate_z(butt, math.degrees(a)), CX, 0.0, 0.0), "dome"), collide=False)
    lan_top = kit.lathe([(0.0, LANTERN_Z1 - 0.35), (OCULUS_R + 0.55, LANTERN_Z1 - 0.35),
                         (OCULUS_R + 0.55, LANTERN_Z1), (0.0, LANTERN_CAP)], 16, OUTER_TRIM, center=(CX, 0.0))
    c.add(_tag(lan_top, "dome"), collide=False)
    # Spherical gilded brass orb & cross finial (lathe sphere instead of box)
    orb_r = 0.34
    orb_zc = LANTERN_CAP + 0.28
    orb_prof = [(max(0.0, orb_r * math.sin(math.pi * j / 10)), orb_zc - orb_r * math.cos(math.pi * j / 10))
                for j in range(11)]
    c.add(kit.lathe(orb_prof, 14, BRASS, center=(CX, 0.0)), collide=False)
    c.add(kit.box(CX - 0.07, CX + 0.07, -0.07, 0.07, orb_zc + orb_r - 0.05, orb_zc + orb_r + 1.45, BRASS), collide=False)
    c.add(kit.box(CX - 0.07, CX + 0.07, -0.55, 0.55, orb_zc + orb_r + 0.72, orb_zc + orb_r + 0.90, BRASS), collide=False)
    return seed


def _transepts_and_choir(c, seed):
    """North/south transept arms and eastern choir with coffered classical barrel vaults (F10),
    semicircular apse with half-dome conch, and terracotta gable roofs."""
    # 1. Transept arms (x = X_NAVE1..X_CROSS1 = 30..42, y = ±6..±18)
    arm_len = Y_TRANS - NAVE_HALF  # 12.0 m
    for sgn in (-1, 1):
        y0 = NAVE_HALF if sgn > 0 else -Y_TRANS
        y1 = Y_TRANS if sgn > 0 else -NAVE_HALF
        # West & east transept side walls (inset 6 cm from pier outer faces so zero coplanar overlap)
        for xw, deg in ((X_NAVE1 + 0.06, 90), (X_CROSS1 + WALL_T - 0.06, 90)):
            # On the west side, cut an open arch connecting the side aisle (y = 6..12) into the transept
            ops = []
            if xw < CX:
                # From 0.4 m inside the outer aisle wall to 2 cm inside the crossing pier, so the whole
                # arch shows and springs from the pier face; crown under the aisle vault
                w_arch = AISLE_W - 0.4 - (PIER_W / 2 - 0.02)
                u_aisle = (PIER_W / 2 - 0.02) if sgn > 0 else (arm_len - AISLE_W + 0.4)
                ops.append(Opening(u_aisle, w_arch, 0.0, DADO_TOP - 0.6, "round"))
            if xw < CX:
                # Two stacked walls: the arch below the vault springing, a plain wall above it. In one
                # wall the face above the arch was cut into strips at the arch's sample points, and the
                # narrowest baked dark outside, above the aisle roof (backlog). The south-west one
                # stops 5 cm into the stair pier's south shell (the stair runs where it met the pier).
                cut = NAVE_HALF + PIER_W / 2 - 0.05
                low_len = Y_TRANS - cut if sgn < 0 else arm_len
                tw, fps = placed_wall(low_len, TRANS_SPRING, WALL_T, ops, PLASTER, deg, (xw, y0, 0.0), n=14)
                # The upper wall stops 5 cm inside the clerestory wall (running on inside it, its face
                # baked a dark slit in the corner); beyond it the clerestory and crossing arch walls close.
                inner = NAVE_HALF + ARCADE_T / 2 - 0.05
                top_y0 = y0 if sgn < 0 else inner
                top, _ = placed_wall(arm_len - (inner - NAVE_HALF), CLER_TOP - TRANS_SPRING, WALL_T, [], PLASTER, deg,
                                     (xw, top_y0, TRANS_SPRING))
                c.add(top, collide=False)
            else:
                tw, fps = placed_wall(arm_len, CLER_TOP, WALL_T, ops, PLASTER, deg, (xw, y0, 0.0), n=14)
            c.add(tw, collide=False)
            c.colliders.extend(fps)

        # Transept end wall (y = ±18.0) with tall round-headed classical window
        ye = Y_TRANS if sgn > 0 else -(Y_TRANS + WALL_T)
        op_t, win_t, pane_t = _window(f"trans-{'n' if sgn > 0 else 's'}", TRANS_WIN, 0.0, CROSS_SPAN / 2,
                                      WALL_T, 0, (X_NAVE1, ye, 0.0), "front" if sgn > 0 else "back", seed)
        seed += 1
        c.windows.append(win_t)
        c.add(pane_t, collide=False)
        tw_w, tw_sill, tw_spring = TRANS_WIN
        ew, efps = placed_wall(CROSS_SPAN + 2 * WALL_T, CLER_TOP, WALL_T,
                               [Opening(WALL_T + CROSS_SPAN / 2 - tw_w / 2, tw_w, tw_sill, tw_spring, "round")],
                               PLASTER, 0, (X_NAVE1 - WALL_T, ye, 0.0), n=16)
        c.add(ew, collide=False)
        c.colliders.extend(efps)
        # Transept gable triangle & terracotta roof (stops cleanly outside crossing drum)
        g_tri = [(X_NAVE1 - WALL_T, CLER_TOP), (X_CROSS1 + WALL_T, CLER_TOP), (CX, NAVE_RIDGE)]
        c.add(extrude(g_tri, "y", ye, ye + WALL_T, FACADE), collide=False)
        tr_roof = kit.gable_roof(-arm_len / 2 + 0.4, arm_len / 2 - 0.4, -(CROSS_SPAN / 2 + WALL_T), CROSS_SPAN / 2 + WALL_T,
                                 CLER_TOP + 0.25, NAVE_RIDGE, 0.0, ROOF, thickness=ROOF_T)
        c.add(translate(rotate_z(tr_roof, 90), CX, sgn * (NAVE_HALF + arm_len / 2 + 0.35), 0.0), collide=False)

        # Coffered classical barrel vault over transept arm (Alberti Sant'Andrea & Trogir; F10, F35)
        bv = kit.barrel_vault(CROSS_SPAN - 0.2, arm_len, 0.45, "round", PLASTER, n=24)
        c.add(_tag(translate(rotate_z(bv, 90), CX, y0, TRANS_SPRING), "barrel-vault"),
              collide=False)
        # Coffer grid: 5 transverse pietra serena ribs + 5 longitudinal ribs along the semicircular arc
        r_v = (CROSS_SPAN - 0.2) / 2
        for dy in (1.2, 3.6, 6.0, 8.4, 10.8):
            rib = kit.barrel_vault(CROSS_SPAN - 0.36, 0.36, 0.22, "round", TRIM, n=24)
            c.add(_tag(translate(rotate_z(rib, 90), CX, y0 + dy - 0.18, TRANS_SPRING - 0.04), "barrel-vault"),
                  collide=False)
        for k_a in range(1, 6):
            ang_c = math.pi * k_a / 6
            rx = CX + (r_v - 0.08) * math.cos(ang_c)
            rz = TRANS_SPRING + (r_v - 0.08) * math.sin(ang_c)
            c.add(_tag(kit.box(rx - 0.14, rx + 0.14, y0, y0 + arm_len, rz - 0.14, rz + 0.14, TRIM), "barrel-vault"),
                  collide=False)

    # 2. Choir bay (x = X_CROSS1..X_CHOIR1 = 42..48, y = ±5.94..±6.84; inset 6 cm from pier outer face)
    choir_len = X_CHOIR1 - X_CROSS1  # 6.0 m
    for sgn in (-1, 1):
        yc = NAVE_HALF - 0.06 if sgn > 0 else -(NAVE_HALF + WALL_T) + 0.06
        cw, cfps = placed_wall(choir_len, CLER_TOP, WALL_T, [], PLASTER, 0, (X_CROSS1, yc, 0.0))
        c.add(cw, collide=False)
        c.colliders.extend(cfps)
        # Interior pietra serena entablature in choir
        _entablature(c, X_CROSS1, X_CHOIR1, sgn * NAVE_HALF, -sgn)
    # Coffered choir barrel vault + terracotta gable roof (barrel_vault runs x = 0..choir_len)
    cbv = kit.barrel_vault(CROSS_SPAN - 0.2, choir_len, 0.45, "round", PLASTER, n=24)
    c.add(_tag(translate(cbv, X_CROSS1, 0.0, TRANS_SPRING), "barrel-vault"), collide=False)
    r_v = (CROSS_SPAN - 0.2) / 2
    for dx in (1.5, 3.0, 4.5):
        crib = kit.barrel_vault(CROSS_SPAN - 0.36, 0.36, 0.22, "round", TRIM, n=24)
        c.add(_tag(translate(crib, X_CROSS1 + dx - 0.18, 0.0, TRANS_SPRING - 0.04), "barrel-vault"), collide=False)
    for k_a in range(1, 6):
        ang_c = math.pi * k_a / 6
        ry = (r_v - 0.08) * math.cos(ang_c)
        rz = TRANS_SPRING + (r_v - 0.08) * math.sin(ang_c)
        c.add(_tag(kit.box(X_CROSS1, X_CHOIR1, ry - 0.14, ry + 0.14, rz - 0.14, rz + 0.14, TRIM), "barrel-vault"),
              collide=False)
    c.add(kit.gable_roof(X_CROSS1 + 0.4, X_CHOIR1 + 0.2, -(NAVE_HALF + WALL_T), NAVE_HALF + WALL_T,
                         CLER_TOP + 0.25, NAVE_RIDGE, 0.0, ROOF, thickness=ROOF_T), collide=False)

    # 3. Semicircular apse (x = 48.0..53.4, R = 5.4 m, 5 facets with 3 clear windows + half-dome conch)
    n_ap = 5
    angs = [-math.pi / 2 + math.pi * i / n_ap for i in range(n_ap + 1)]
    V = [(X_CHOIR1 + APSE_R * math.cos(a), APSE_R * math.sin(a)) for a in angs]
    V[0], V[-1] = (X_CHOIR1, -APSE_R), (X_CHOIR1, APSE_R)
    apse_h = TRANS_SPRING + 0.4
    normals = []
    for i in range(n_ap):
        (ax, ay), (bx, by) = V[i + 1], V[i]
        length = math.hypot(bx - ax, by - ay)
        normals.append((-(by - ay) / length, (bx - ax) / length))
        deg = math.degrees(math.atan2(by - ay, bx - ax))
        ops = []
        if i in (1, 2, 3):
            op, win, pane = _window(f"apse-{i}", APSE_WIN, 0.0, length / 2, APSE_T, deg, (ax, ay, 0.0), "front", seed)
            seed += 1
            ops.append(op)
            c.windows.append(win)
            c.add(pane, collide=False)
        aw, fps = placed_wall(length, apse_h, APSE_T, ops, PLASTER, deg, (ax, ay, 0.0), n=12)
        c.add(aw, collide=False)
        c.colliders.extend(fps)
    # Corner masonry wedges closing the outer joints between adjacent apse facets
    for i in range(1, n_ap):
        n0, n1 = normals[i - 1], normals[i]
        p = V[i]
        wedge = [p, (p[0] + APSE_T * n0[0], p[1] + APSE_T * n0[1]),
                 (p[0] + APSE_T * n1[0], p[1] + APSE_T * n1[1])]
        c.add(extrude(wedge, "z", 0.0, apse_h, PLASTER), collide=False)
    # Polygonal apse floor strictly inside the apse polygon (never protrudes outside the facets)
    c.add(extrude(V, "z", -0.35, SANCT_Z, MARBLE), collide=False)
    c.colliders.append((X_CHOIR1, X_CHOIR1 + APSE_R, -APSE_R, APSE_R, SANCT_Z))
    # Close the shoulder gaps between NAVE_HALF (6.0) and APSE_R (5.4) at x = X_CHOIR1
    for sgn in (-1, 1):
        c.add(kit.box(X_CHOIR1 - 0.1, X_CHOIR1 + WALL_T, min(sgn * APSE_R, sgn * (NAVE_HALF + WALL_T)),
                      max(sgn * APSE_R, sgn * (NAVE_HALF + WALL_T)), 0.0, CLER_TOP, PLASTER))
    # Apse half-dome conch & exterior conical terracotta roof
    hd = kit.half_dome(APSE_R + 0.1, PLASTER, n=16, thickness=0.45)
    c.add(translate(hd, X_CHOIR1, 0.0, TRANS_SPRING), collide=False)
    ap_roof = kit.half_dome(APSE_R + APSE_T + OVERHANG, ROOF, n=16, thickness=0.35)
    c.add(translate(ap_roof, X_CHOIR1, 0.0, TRANS_SPRING + 0.35), collide=False)
    return seed


def _floors_and_furnishings(c):
    """Stone floors, raised sanctuary with a plain high altar, and a stone pulpit on corbels (F14, F38)."""
    # Main marble floor (nave, aisles, transepts)
    c.add(kit.box(-FACADE_T, X_NAVE1, -(Y_AISLE + WALL_T), Y_AISLE + WALL_T, -0.35, FLOOR_TOP, FLOOR_NAVE),
          collide=False)
    c.add(kit.box(X_NAVE1, X_CROSS1, -(Y_TRANS + WALL_T), Y_TRANS + WALL_T, -0.35, FLOOR_TOP, FLOOR_CROSS),
          collide=False)
    c.add(kit.box(X_CROSS1, X_CHOIR1, -(NAVE_HALF + WALL_T), NAVE_HALF + WALL_T,
                  -0.35, FLOOR_TOP, FLOOR_CROSS), collide=False)
    # West parvis apron (1.5 cm above bake ground plane so it never overlaps ground_z = 0)
    c.add(kit.box(-5.0, -FACADE_T, -(Y_AISLE + WALL_T), Y_AISLE + WALL_T, -0.20, 0.015, FACADE), collide=False)

    # Raised sanctuary platform (3 marble steps: 0.15, 0.30, 0.45 m, stopping cleanly at apse chord X_CHOIR1)
    for k in range(3):
        top = (k + 1) * 0.15
        sx0 = SANCT_X0 - (2 - k) * 0.38
        c.add(kit.box(sx0, X_CHOIR1, -NAVE_HALF, NAVE_HALF, top - 0.15, top, MARBLE), collide=False)
        c.colliders.append((sx0, X_CHOIR1, -NAVE_HALF, NAVE_HALF, top))

    # High altar on a 2-step predella. No rail or retable: communion rails and altar tabernacles
    # spread after the Council of Trent (Open questions).
    for k in range(2):
        pt = SANCT_Z + (k + 1) * 0.14
        c.add(kit.box(ALTAR_X - 1.4 + k * 0.3, ALTAR_X + 1.3, -2.4 + k * 0.3, 2.4 - k * 0.3,
                      pt - 0.14, pt, MARBLE), collide=False)
        c.colliders.append((ALTAR_X - 1.4 + k * 0.3, ALTAR_X + 1.3, -2.4 + k * 0.3, 2.4 - k * 0.3, pt))
    az0 = SANCT_Z + 0.28
    c.add(kit.box(ALTAR_X - 0.65, ALTAR_X + 0.65, -1.55, 1.55, az0 - 0.05, az0 + 1.02, ALTAR_MAT))
    c.add(kit.box(ALTAR_X - 0.72, ALTAR_X + 0.72, -1.62, 1.62, az0 + 1.02, az0 + 1.10, LINEN), collide=False)
    # two brass candlesticks at the ends of the mensa: two candles were usual until the 16th century
    # (research/topics/renaissance-altar-furnishings.md F12, F13); two lights also keep the frame cheap
    # with the side altars' twelve
    c.candles = []
    for dy in HIGH_CANDLES:
        m, p = furnish.placed(furnish.candlestick(HIGH_CANDLESTICK_H), 0, (ALTAR_X, dy, az0 + 1.10))
        c.add(m, collide=False)
        c.candles.append(p)

    # the altar's cross between them (choir file F16: a crucifix; here a plain cross)
    c.add(place(furnish.altar_cross(0.85), 90, (ALTAR_X, 0.0, az0 + 1.10)), collide=False)

    # Pulpit on corbels from the stair pier (Benedetto da Maiano's at Santa Croce; F14, F38)
    _pulpit(c)
    _stalls(c)
    _tabernacle(c)
    _side_altars(c)
    _aisle_altars(c)
    _bell_tower(c)


# --- Side altars with altarpieces (research/topics/renaissance-altarpieces.md) ---
EMBED = 0.05                          # how far a piece reaches into the wall or what it stands on
ALTAR_BASE_TOP = 1.30                 # top of the pietra serena base behind the altar
CANVAS_Z0 = 1.45                      # every canvas starts here; its height follows the painting
FRAME = 0.14                          # gilded frame round the canvas
PIL_GAP, PIL_W = 0.10, 0.36           # gap between frame and pilaster, pilaster width
# slot -> (inner wall face x, y of the altar's axis, rotation): two altars on the east wall of each
# transept arm, facing west, and one on the arm's west wall beyond the aisle arch, facing east.
SIDE_ALTARS = {
    "east_n0": (X_CROSS1 - 0.06, 9.6, -90), "east_n1": (X_CROSS1 - 0.06, 15.2, -90),
    "west_n": (X_NAVE1 + 0.06, 15.0, 90),
    "east_s0": (X_CROSS1 - 0.06, -9.6, -90), "east_s1": (X_CROSS1 - 0.06, -15.2, -90),
    "west_s": (X_NAVE1 + 0.06, -15.0, 90),
}


def retable_width(slot):
    """Width of a slot's frame between the pilasters' outer faces (m)."""
    cw, _ = AP.canvas(slot)
    return cw + 2 * (FRAME + PIL_GAP + PIL_W)


def _altar_frame(slot):
    """A Florentine altar frame in a local frame against a wall at y = 0, facing -y, centred on x = 0:
    a pietra serena base, the canvas of `slot` in a gilded frame, two pilasters with capitals, an
    entablature, a cornice and a triangular pediment. Every piece reaches EMBED into the wall and into
    what it stands on. Returns (meshes with the canvas last, top z)."""
    cw, chh = AP.canvas(slot)
    zc1 = CANVAS_Z0 + chh
    w = retable_width(slot)
    ent0 = zc1 + FRAME + 0.10
    out = [kit.box(-w / 2, w / 2, -0.32, EMBED, 0.0, ALTAR_BASE_TOP, TRIM)]
    out.append(kit.box(-cw / 2 - FRAME, cw / 2 + FRAME, -0.22, EMBED, ALTAR_BASE_TOP - EMBED, zc1 + FRAME, BRASS))
    for sx in (-1, 1):
        x0, x1 = sorted((sx * (cw / 2 + FRAME + PIL_GAP), sx * (w / 2)))
        out.append(kit.box(x0, x1, -0.36, EMBED, ALTAR_BASE_TOP - EMBED, ent0 + EMBED, TRIM))
        out.append(kit.box(x0 - 0.05, x1 + 0.05, -0.42, EMBED, ent0 - 0.22, ent0 + 0.03, TRIM))
    out.append(kit.box(-w / 2 - 0.08, w / 2 + 0.08, -0.47, EMBED, ent0, ent0 + 0.42, TRIM))
    out.append(kit.box(-w / 2 - 0.18, w / 2 + 0.18, -0.57, EMBED, ent0 + 0.37, ent0 + 0.52, TRIM))
    top = ent0 + 0.52 + 0.62
    out.append(extrude([(-w / 2 - 0.12, ent0 + 0.47), (w / 2 + 0.12, ent0 + 0.47), (0.0, top)], "y", -0.45, EMBED, TRIM))
    out.append(furnish.altar_canvas(AP, slot, CANVAS_Z0 + chh / 2, y_front=-0.26, y_back=-0.21))
    return out, top


SIDE_MENSA = 1.05                     # top of the side altars' cloth, where the candlesticks stand
SIDE_FRONT = -1.0                     # y of the side altar support's front face (local frame)
# two candlesticks at the back corners of each side altar's mensa, in front of the pietra serena base
# (research/topics/renaissance-altar-furnishings.md F12, F13, F15: two were usual, at the corners)
SIDE_CANDLESTICK_H = 0.45
SIDE_CANDLES = ((-0.98, -0.52), (0.98, -0.52))  # local (x, y) on the mensa


def _side_altar_block():
    """Altar in front of the frame (same local frame): a stone support and mensa under a linen cloth,
    on a marble step, with a velvet frontal on the support's front. Returns ([step, stone, cloth,
    frontal], footprints (x0, x1, y0, y1, top) local)."""
    step = kit.box(-1.5, 1.5, -1.75, -0.28, 0.0, 0.14, MARBLE)
    stone = merge([kit.box(-1.1, 1.1, SIDE_FRONT, -0.28, 0.0, 0.92, ALTAR_MAT),
                   kit.box(-1.16, 1.16, -1.06, -0.28, 0.92, 1.02, ALTAR_MAT)], material=ALTAR_MAT)
    cloth = kit.box(-1.18, 1.18, -1.08, -0.28, 1.0, SIDE_MENSA, LINEN)
    frontal = rf.frontal(SIDE_FRONT)
    return [step, stone, cloth, frontal], [(-1.5, 1.5, -1.75, -0.28, 0.14), (-1.18, 1.18, -1.08, 0.0, SIDE_MENSA)]


def side_candlesticks(deg, org):
    """The two candlesticks of a side altar placed at `org` turned by `deg`: [(mesh, candle point)]."""
    out = []
    for x, y in SIDE_CANDLES:
        m, p = furnish.candlestick(SIDE_CANDLESTICK_H)
        out.append(furnish.placed((translate(m, x, y, SIDE_MENSA), (p[0] + x, p[1] + y, p[2] + SIDE_MENSA)),
                                  deg, org))
    return out


def _side_altars(c):
    """Eight plain altars along the aisles and a bell tower beside the choir (added-furnishings.md). Six side altars against the transept walls, each with its painting (altarpiece_layout.RENAISSANCE)."""
    for slot, (xw, yc, deg) in SIDE_ALTARS.items():
        org = (xw, yc, 0.0)
        frame, _ = _altar_frame(slot)
        for m in frame[:-1]:
            c.add(place(m, deg, org), collide=False)
        c.add(_tag(place(frame[-1], deg, org), AP.TAGS[slot]), collide=False)  # the painting's quiz box
        parts, fps = _side_altar_block()
        c.add(place(parts[0], deg, org), collide=False)
        for m in parts[1:]:
            c.add(_tag(place(m, deg, org), "side-altar"), collide=False)
        for m, p in side_candlesticks(deg, org):  # live candle lights on each painting
            c.add(m, collide=False)
            c.candles.append(p)
        for x0, x1, y0, y1, top in fps:
            pts = [place_point((x, y, 0.0), deg, org) for x in (x0, x1) for y in (y0, y1)]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            c.colliders.append((min(xs), max(xs), min(ys), max(ys), top))


# x of the plain altars under the aisle windows, on both sides; the first bay, inside the side doors, stays free
AISLE_ALTARS = tuple(BAY * (i + 0.5) for i in range(1, N_BAYS))
AISLE_ALTAR_BACK = 0.33               # the block's own back is 0.28 off its frame: 5 cm into the wall without one


def _aisle_altars(c):
    """Altars along both aisles, one in a bay under its window (renaissance-altarpieces.md F1 to F3): the same
    altar, velvet frontal and two candlesticks as in the transepts, with a cross between them and the wall
    behind left plain (choir file F38). Flames only: sixteen more live lights would cost too much frame time."""
    for s in (1, -1):
        for x in AISLE_ALTARS:
            deg, org = (0 if s > 0 else 180), (x, s * (Y_AISLE + AISLE_ALTAR_BACK), 0.0)
            parts, fps = _side_altar_block()
            c.add(place(parts[0], deg, org), collide=False)
            for m in parts[1:]:
                c.add(_tag(place(m, deg, org), "side-altar"), collide=False)
            for m, p in side_candlesticks(deg, org):
                c.add(m, collide=False)
                c.lamps.append(p)
            c.add(place(furnish.altar_cross(0.6), deg, (x, s * (Y_AISLE - 0.19), SIDE_MENSA)), collide=False)
            for x0, x1, y0, _, top in fps:
                c.colliders.append((x + x0, x + x1, *sorted((org[1] + s * y0, s * Y_AISLE)), top))


TOWER = (46.4, 10.6)                  # in the corner of north transept and choir, away from the cloister
TOWER_HALF = 2.2


def _bell_tower(c):
    """A free-standing bell tower beside the choir, as Santo Spirito in Florence got one from 1503
    (added-furnishings.md F6); rendered walls between grey stone piers and cornices, three stages, an open
    bell chamber and a pyramid roof. The form is ours."""
    x, y = TOWER
    h = TOWER_HALF
    c.add(kit.box(x - h - 0.2, x + h + 0.2, y - h - 0.2, y + h + 0.2, -0.3, 0.9, OUTER_TRIM))
    z = 0.9
    for k, z1 in enumerate((9.2, 16.8)):
        for m in BT.shaft(x, y, h - 0.12 * k, z - E_T, z1, PLASTER, OUTER_TRIM, pier=0.6):
            c.add(m, collide=False)
        m, z = BT.cornice(x, y, h - 0.12 * k, z1, OUTER_TRIM)
        c.add(m, collide=False)
        for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):   # a slit in each face, blind
            d, zs = h - 0.12 * k, (z1 - 3.4)
            b = (x - 0.2, x + 0.2, *sorted((y + sy * (d - 0.1), y + sy * (d + 0.04)))) if sy else (*sorted((x + sx * (d - 0.1), x + sx * (d + 0.04))), y - 0.2, y + 0.2)
            c.add(kit.box(*b, zs, zs + 1.5, OUTER_TRIM), collide=False)
    h -= 0.24
    for m in BT.chamber(x, y, h, z - E_T, z + 5.4, PLASTER, OUTER_TRIM, BRASS, 1.5, 0.9, 3.4, t=0.5, pier=0.6, bell_r=0.62, beam=DOOR):
        c.add(m, collide=False)
    m, z = BT.cornice(x, y, h, z + 5.4, OUTER_TRIM)
    c.add(m, collide=False)
    c.add(translate(kit.spire(h + 0.3, 3.6, ROOF, sides=4), x, y, z - E_T), collide=False)
    for m in BT.cross(x, y, z + 3.4, 1.3, BRASS):
        c.add(m, collide=False)


E_T = BT.E


# Pulpit on the north face of the south-west crossing pier, reached by a stair inside the pier, as
# Benedetto da Maiano built the steps to his Santa Croce pulpit in the thickness of its pier (F38).
# The pier is a shell with a stair: a door from the south aisle on its west face, a straight flight
# east, a corner landing, a flight north along its east side, a landing, and a door on its north face onto the pulpit.
STAIR_PIER = (X_NAVE1, -NAVE_HALF)
SHELL = 0.10                         # pier shell wall thickness
STAIR_RISE = 0.24                    # 8 rises from the floor to the pulpit (under TUNING.player.stepUp)
STAIR_TOP = 4.2                      # stairwell ceiling (the solid pier above)
PULPIT_FLOOR = 8 * STAIR_RISE        # 1.92 (stair tops count from the ground, z = 0)
PULPIT_TOP = PULPIT_FLOOR + 1.02
PULPIT_X = X_NAVE1 - 0.40            # tub centre, in front of the north door
PULPIT_R = 0.90                      # octagonal tub circumradius
PULPIT_Y = -NAVE_HALF + PIER_W / 2 + 0.80   # its back side 3 cm into the pier's north shell
AISLE_DOOR = (0.8, 2.6)              # width, height (the Santa Croce door is 0.62 x 1.81 m; wider here for play)
PULPIT_DOOR = (0.8, 2.05)            # on the north face, sill 2 cm above the landing


def _stair_treads():
    """(x0, x1, y0, y1, top) of the stair blocks inside the pier, from the aisle door up."""
    px, py = STAIR_PIER
    pw = PIER_W / 2
    ix0, ix1, iy0, iy1 = px - pw + SHELL, px + pw - SHELL, py - pw + SHELL, py + pw - SHELL
    xm, ym = px, py                  # flight 1 along y in [iy0, ym]; flight 2 along x in [xm, ix1]
    z = lambda k: k * STAIR_RISE
    out = [(ix0, ix0 + 0.25, iy0, ym, z(1)), (ix0 + 0.25, ix0 + 0.50, iy0, ym, z(2)), (ix0 + 0.50, xm, iy0, ym, z(3))]
    out.append((xm, ix1, iy0, ym, z(4)))    # corner landing
    q = (iy1 - ym) / 3
    out += [(xm, ix1, ym + k * q, ym + (k + 1) * q, z(5 + k)) for k in range(3)]
    out.append((ix0, xm, ym, iy1, z(8)))    # landing at the pulpit door
    return out


def _stair_pier(c):
    px, py = STAIR_PIER
    pw = PIER_W / 2
    x0, x1, y0, y1 = px - pw, px + pw, py - pw, py + pw
    ix0, ix1, iy0, iy1 = x0 + SHELL, x1 - SHELL, y0 + SHELL, y1 - SHELL
    dw, dh = AISLE_DOOR
    pdw, pdh = PULPIT_DOOR
    sill = PULPIT_FLOOR + 0.02
    # Shell: the north wall spans the full width, the west and east walls run between it and the
    # south wall's outer face; the south wall stands between them.
    north, _ = placed_wall(PIER_W, STAIR_TOP, SHELL, [Opening(SHELL, pdw, sill, sill + pdh, "rect")],
                           PLASTER, 0, (x0, iy1, 0.0))
    west, _ = placed_wall(iy1 - y0, STAIR_TOP, SHELL, [Opening(SHELL, dw, 0.0, dh, "rect")], PLASTER, 90, (ix0, y0, 0.0))
    east, _ = placed_wall(iy1 - y0, STAIR_TOP, SHELL, [], PLASTER, 90, (x1, y0, 0.0))
    south, _ = placed_wall(ix1 - ix0, STAIR_TOP, SHELL, [], PLASTER, 0, (ix0, y0, 0.0))
    for m in (north, west, east, south):
        c.add(m, collide=False)
    c.add(kit.box(x0, x1, y0, y1, STAIR_TOP, TRANS_SPRING, PLASTER), collide=False)
    # Stair blocks, solid from the floor; a screen over the landing's edge above the first flight
    parts = [kit.box(a, b, c0, c1, 0.0, t, TRIM) for a, b, c0, c1, t in _stair_treads()]
    parts.append(kit.box(ix0, px, py, py + 0.06, PULPIT_FLOOR - 0.05, STAIR_TOP + 0.05, PLASTER))
    c.add(merge(parts[:-1], material=TRIM), collide=False)
    c.add(parts[-1], collide=False)
    # Pietra serena plinth round the pier, open at the aisle door
    e = 0.12
    for b in ((x0 - e, x1 + e, y1, y1 + e), (x0 - e, x1 + e, y0 - e, y0), (x1, x1 + e, y0, y1),
              (x0 - e, x0, y0, iy0), (x0 - e, x0, iy0 + dw, y1)):
        c.add(_tag(kit.box(*b, 0.0, 0.55, TRIM), "pietra-serena"), collide=False)
    # Colliders: shell (with the plinth and the east pilasters), door heads, solid pier above
    m = 0.2
    c.colliders += [
        (x0 - e, ix0, y0 - m, iy0),                    # west wall, south of the aisle door
        (x0 - e, ix0, iy0 + dw, y1 + e),               # west wall, north of it
        (x0, ix0, iy0, iy0 + dw, STAIR_TOP, dh),       # aisle door head
        (ix0, x1 + m, y0 - m, iy0),                    # south wall
        (ix1, x1 + m, iy0, y1 + e),                    # east wall and pilasters
        (ix0, ix0 + pdw, iy1, y1 + e, sill),           # north wall below the pulpit door: its sill
        (ix0 + pdw, ix1, iy1, y1 + e),                 # north wall east of the door
        (ix0, ix0 + pdw, iy1, y1, STAIR_TOP, sill + pdh),   # pulpit door head
        (x0, x1, y0, y1, TRANS_SPRING, STAIR_TOP),     # the solid pier above the stairwell
        (ix0, px, py, py + 0.06, STAIR_TOP, PULPIT_FLOOR - 0.05),   # screen over the first flight
    ]
    c.colliders += [t for t in _stair_treads()]


def _pulpit_gilding(x, y, k, ring):
    """Gilded mouldings on parapet panel k: a band above and below, and a wreath round a boss."""
    j = k + 1
    out, inn = ring(PULPIT_R + 0.018), ring(PULPIT_R - 0.05)
    parts = [extrude([out[k], out[j], inn[j], inn[k]], "z", z0, z1, BRASS)
             for z0, z1 in ((PULPIT_FLOOR + 0.05, PULPIT_FLOOR + 0.10), (PULPIT_TOP - 0.19, PULPIT_TOP - 0.14))]
    apothem, zc = PULPIT_R * math.cos(math.pi / 8), (PULPIT_FLOOR + PULPIT_TOP - 0.08) / 2
    for i in range(12):
        a0, a1 = 2 * math.pi * i / 12, 2 * math.pi * (i + 1) / 12
        q = [(r * math.cos(a), zc + r * math.sin(a)) for r, a in ((0.17, a0), (0.22, a0), (0.22, a1), (0.17, a1))]
        parts.append(place(extrude(q, "y", -apothem - 0.02, -apothem + 0.05, BRASS), 45 * j, (x, y, 0.0)))
    boss = [(0.08 * math.cos(math.pi * i / 6), zc + 0.08 * math.sin(math.pi * i / 6)) for i in range(12)]
    parts.append(place(extrude(boss, "y", -apothem - 0.035, -apothem + 0.05, BRASS), 45 * j, (x, y, 0.0)))
    return merge(parts, material=BRASS)


def _pulpit(c):
    """Octagonal tub of white marble, partly gilded (choir file F25), on stepped corbels (F14), open towards
    the pier door (F38)."""
    x, y = PULPIT_X, PULPIT_Y
    rad = math.pi / 8

    def ring(r):
        # Octagon with a flat side facing the pier (-y), vertex k at angle -90 deg + (k + 0.5) * 45 deg
        return [(x + r * math.cos(-math.pi / 2 + (2 * k + 1) * rad), y + r * math.sin(-math.pi / 2 + (2 * k + 1) * rad))
                for k in range(8)]

    face = -NAVE_HALF + PIER_W / 2    # the pier's north face
    base = [extrude(ring(PULPIT_R + 0.05), "z", PULPIT_FLOOR - 0.16, PULPIT_FLOOR, MARBLE)]   # floor slab with lip
    # Stepped corbels, each narrower and set back towards the pier, 5 cm into it and into the one above
    z_top = PULPIT_FLOOR - 0.16 + 0.05
    for k, (hw, front, h) in enumerate(((0.62, 0.55, 0.33), (0.46, 0.15, 0.35), (0.30, -0.25, 0.32))):
        base.append(kit.box(x - hw, x + hw, face - 0.05 - 0.01 * k, y + front, z_top - h, z_top, MARBLE))
        z_top -= h - 0.05
    c.add(_tag(merge(base, material=MARBLE), "pulpit"), collide=False)
    outer, inner = ring(PULPIT_R), ring(PULPIT_R - 0.12)
    lip_o, lip_i = ring(PULPIT_R + 0.06), ring(PULPIT_R - 0.16)
    # Seven parapet panels, one mesh each; the side against the pier (k = 7) stays open
    for k in range(7):
        j = k + 1
        panel = [extrude([outer[k], outer[j], inner[j], inner[k]], "z", PULPIT_FLOOR - 0.05, PULPIT_TOP - 0.02, MARBLE),
                 extrude([lip_o[k], lip_o[j], lip_i[j], lip_i[k]], "z", PULPIT_TOP - 0.10, PULPIT_TOP, MARBLE)]
        if k == 3:  # book rest on the nave side
            panel.append(kit.box(x - 0.30, x + 0.30, y + PULPIT_R - 0.40, y + PULPIT_R - 0.08,
                                 PULPIT_TOP - 0.06, PULPIT_TOP + 0.08, MARBLE))
        c.add(_tag(merge(panel, material=MARBLE), "pulpit"), collide=False)
        c.add(_tag(_pulpit_gilding(x, y, k, ring), "pulpit"), collide=False)
    # Colliders: the floor (on corbels, nobody walks under it) and the parapet round it
    r = PULPIT_R + 0.06
    lo_z = z_top - 0.05              # bottom of the lowest corbel
    c.colliders.append((x - r, x + r, face, y + r, PULPIT_FLOOR, lo_z))
    inn = PULPIT_R * math.cos(rad) - 0.12   # inner face of the straight panels
    for b in ((x - r, x + r, y + inn, y + r), (x - r, x - inn, face, y + r), (x + inn, x + r, face, y + r),
              (x - r, x - 0.5, y + 0.5, y + r), (x + 0.5, x + r, y + 0.5, y + r),
              (x - r, x - 0.5, face, y - 0.5), (x + 0.5, x + r, face, y - 0.5)):
        c.colliders.append((*b, PULPIT_TOP, PULPIT_FLOOR))



# One row of walnut stalls along each wall of the choir bay: the canons' stalls of San Lorenzo stood in the
# high altar's chapel (choir file F2 to F4); height, pilasters and entablature after F10, depth after F12
STALLS = (43.0, 47.9, 7, 0.60, 2.35)  # x0, x1, seats, depth, height
CHOIR_WALL = NAVE_HALF - 0.06


def _stalls(c):
    x0, x1, seats, depth, top = STALLS
    length, z = x1 - x0, SANCT_Z
    y0 = CHOIR_WALL + 0.05 - depth
    yb = depth - furnish.STALL_BACK_T
    row = furnish.stall_row(length, seats, depth, back_h=top - 0.30, wood=WOOD)
    trim = [kit.box(-0.03, length + 0.03, yb - 0.10, depth - 0.01, top - 0.35, top - 0.12, WOOD),
            kit.box(-0.07, length + 0.07, yb - 0.18, depth - 0.02, top - 0.12, top, WOOD)]
    w = (length - 2 * furnish.STALL_END_T) / seats
    inlay = []
    for i in range(seats + 1):
        xm = furnish.STALL_END_T + i * w
        if 0 < i < seats:
            trim.append(kit.box(xm - 0.055, xm + 0.055, yb - 0.045, yb + 0.02, 0.60, top - 0.33, WOOD))
        if i < seats:
            inlay.append(kit.box(xm + 0.12, xm + w - 0.12, yb - 0.012, yb + 0.02, 1.02, top - 0.47, INLAY))
    for m in (merge([row] + trim, material=WOOD), merge(inlay, material=INLAY)):
        m = _tag(translate(m, x0, y0, z), "choir-stalls")
        c.add(m, collide=False)
        c.add(_tag(mirror_y(m), "choir-stalls"), collide=False)
    c.colliders.append((x0, x1, y0, CHOIR_WALL, z + top))
    c.colliders.append((x0, x1, -CHOIR_WALL, -y0, z + top))


# The sacrament's wall tabernacle at the end of the north (left) transept arm, as the inventory of 1507 has
# Desiderio's at San Lorenzo (choir file F19); size after F21, the architecture is a plain idealisation
TABERNACLE = (CX, Y_TRANS, 0.78, 3.12)  # x, wall face, foot, top (under the window's sill)


def _tabernacle(c):
    x, yw, z0, z1 = TABERNACLE

    def b(hw, d, za, zb, mat=MARBLE, dx=0.0, back=0.05):
        return kit.box(x + dx - hw, x + dx + hw, yw - d, yw + back, za, zb, mat)
    zb, zt = z0 + 0.50, z1 - 0.52  # the pilasters' foot and top
    parts = [b(0.24, 0.12, z0, z0 + 0.20), b(0.36, 0.20, z0 + 0.20, z0 + 0.36), b(0.47, 0.27, z0 + 0.36, zb),
             b(0.40, 0.06, zb - 0.03, zt + 0.03)]
    for s in (-1, 1):
        parts += [b(0.065, 0.16, zb - 0.01, zt + 0.01, dx=s * 0.335), b(0.085, 0.18, zb - 0.02, zb + 0.08, dx=s * 0.335),
                  b(0.085, 0.18, zt - 0.10, zt + 0.02, dx=s * 0.335)]
    parts += [b(0.44, 0.19, zt, zt + 0.16), b(0.49, 0.26, zt + 0.16, zt + 0.23)]
    arc = [(x - 0.40, zt + 0.21), (x + 0.40, zt + 0.21)] + [(x + 0.40 * math.cos(math.pi * k / 12), zt + 0.23 + 0.29 * math.sin(math.pi * k / 12))
                                                          for k in range(13)]
    parts.append(extrude(arc, "y", yw - 0.15, yw + 0.05, MARBLE))
    # the recess drawn in perspective: two steps in, a barrel arch over the small gilded door
    arch = [(x - 0.20, zb + 0.10), (x + 0.20, zb + 0.10)] + [(x + 0.20 * math.cos(math.pi * k / 10), zt - 0.32 + 0.20 * math.sin(math.pi * k / 10))
                                                          for k in range(11)]
    parts.append(extrude(arch, "y", yw - 0.09, yw + 0.05, MARBLE))
    c.add(_tag(merge(parts, material=MARBLE), "tabernacle"), collide=False)
    gilt = [b(0.12, 0.105, zb + 0.16, zb + 0.56, BRASS), b(0.42, 0.20, zt + 0.055, zt + 0.095, BRASS),
            extrude([(x + 0.13 * math.cos(math.pi * k / 6), zt + 0.36 + 0.09 * math.sin(math.pi * k / 6)) for k in range(12)],
                    "y", yw - 0.165, yw + 0.0, BRASS)]
    c.add(_tag(merge(gilt, material=BRASS), "tabernacle"), collide=False)
    m, p = furnish.hanging_lamp(3.45, TRANS_SPRING + (CROSS_SPAN - 0.36) / 2 - 0.10, radius=0.13)
    c.add(translate(m, x, yw - 1.2, 0.0), collide=False)
    c.lamps = [(x, yw - 1.2, p[2])]


DRUM_BOX = ((CX - (DRUM_R - 0.15), -(DRUM_R - 0.15), PEND_Z1 - 0.5), (CX + (DRUM_R - 0.15), DRUM_R - 0.15, DOME_TOP))


def compose():
    c = Church(id="renaissance", era=5)
    c.door = (-FACADE_T, 0.0, PORTAL_MAIN[0])
    c.panel = (-7.5, -5.0, 0.0)
    seed = 500
    seed = _facade(c, seed)
    seed = _nave_and_aisles(c, seed)
    seed = _crossing_and_dome(c, seed)
    seed = _transepts_and_choir(c, seed)
    _floors_and_furnishings(c)
    c.artwork = {CANVAS: AP.IMAGE, FRONTAL: rf.IMAGE}

    # Interior boxes (for exposure, acoustics, glass light shafts & interior plaster split; <= 24)
    c.interiors = [
        ((0.0, -NAVE_HALF, 0.0), (X_NAVE1, NAVE_HALF, CLER_TOP)),              # nave
        ((0.0, NAVE_HALF, 0.0), (X_NAVE1, Y_AISLE, AISLE_TOP)),                # north aisle
        ((0.0, -Y_AISLE, 0.0), (X_NAVE1, -NAVE_HALF, AISLE_TOP)),              # south aisle
        ((X_NAVE1, -NAVE_HALF, 0.0), (X_CROSS1, NAVE_HALF, DRUM_Z0)),          # crossing lower
        DRUM_BOX,                                                             # drum & dome
        ((X_NAVE1, NAVE_HALF, 0.0), (X_CROSS1, Y_TRANS, CLER_TOP)),            # north transept
        ((X_NAVE1, -Y_TRANS, 0.0), (X_CROSS1, -NAVE_HALF, CLER_TOP)),          # south transept
        ((X_CROSS1, -NAVE_HALF, 0.0), (X_CHOIR1 + APSE_R, NAVE_HALF, CLER_TOP)),  # choir & apse
    ]
    return c


# night: lanterns on the facade between the main portal's frame and the next pilaster (wall face x,
# y off the axis, flame height)
NIGHT_LANTERNS = ((-FACADE_T, 3.75, 3.0),)


def build():
    c = compose()
    c.night_lanterns(*NIGHT_LANTERNS)
    meshes = [m if m.uvs is not None else box_uv(m, 2.0) for m in c.meshes]
    rooms = [b for b in c.interiors if b is not DRUM_BOX]
    c.meshes = interior_split(meshes, c.interiors, {FACADE: PLASTER}, inside=_plastered(rooms))
    return c
