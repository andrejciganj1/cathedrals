"""Byzantine cross-in-square domed church, c. 1000 (idealised middle-Byzantine quincunx):
western narthex, central square naos carried on four piers with round triumphal arches, four
spherical pendentives, a 12-windowed polygonal drum, and a gold-mosaic hemispherical dome; four
barrel-vaulted cross arms, four groin-vaulted corner bays, eastern tripartite sanctuary with a
gold-mosaic main apse and marble templon screen, brick exterior, marble revetment inside.

Research: research/periods/02-byzantine.md ("F" ids below are its facts).
Blender axes, metres; origin at the centre of the main west door threshold at floor level; the main
axis runs toward +x (east).
"""
from __future__ import annotations

import math
from dataclasses import replace

import altarpiece_layout
import byzantine_apse
import byzantine_mosaics as BM
import furnish
import kit
from church import (Church, _fix_orientation, extrude, half_lathe, interior_split, mirror_footprint, mirror_window,
                    opening_window, place, placed_wall)
from geom import bounds, box_uv, merge, mirror_y, rotate_z, signed_volume, translate
from kit import Opening

# --- materials (reuses existing textures.py recipes) ---
BRICK = "brick_early_christian"
PLASTER = "plaster_early_christian"
MARBLE = "marble_column"
RED_MARBLE = "marble_red"  # the templon's colonnettes (byzantine-interior.md F41)
TRANSENNA = "transenna"
SILK = "silk_purple"
LINEN = "cloth_linen"
SLABS = "floor_marble"
LEAD = "roof_lead"  # the vaults, shown outside, covered with lead (F5)
MOSAIC_GOLD = "mosaic_gold"
MOSAIC_APSE = byzantine_apse.MATERIAL  # the Virgin and Child of Hagia Sophia on gold (byzantine_apse.py)
DOOR_WOOD = "wood_door"
STONE = furnish.STONE
AP = altarpiece_layout.BYZANTINE
ICONS = AP.MATERIAL  # the proskynetaria icons: public-domain icons from one atlas

# --- plan ---
FACADE_T = 0.9
X0 = FACADE_T / 2  # narthex west inner face (0.45)
NARTHEX_D = 4.5
X_NAR_E = X0 + NARTHEX_D  # narthex east inner face (4.95)
DIV_T = 0.9
X_NAOS = X_NAR_E + DIV_T  # naos west inner face (5.85)
ARM_D = 4.2
PIER_W = 1.2
HALF_C = 4.8  # central bay clear half-span (9.6 m square)
X_P0 = X_NAOS + ARM_D  # west piers west face (10.05)
X_P1 = X_P0 + PIER_W  # west piers east face (11.25)
CX = X_P1 + HALF_C  # central dome axis x (16.05)
X_P2 = CX + HALF_C  # east piers west face (20.85)
X_P3 = X_P2 + PIER_W  # east piers east face (22.05)
X_EAST = X_P3 + ARM_D  # naos east inner face (26.25)
EAST_T = 1.0
XA = X_EAST + EAST_T  # apse chord / east outer face (27.25)

Y_P0 = HALF_C  # 4.8
Y_P1 = Y_P0 + PIER_W  # 6.0
Y_IN = Y_P1 + ARM_D  # 10.2 (outer wall inner face)
WALL_T = 0.9
Y_OUT = Y_IN + WALL_T  # 11.1 (outer wall outer face; church is 22.2 m wide)
FLOOR_TOP = 0.02

# --- elevation ---
CORNER_SPRING = 5.8
CORNER_CROWN = CORNER_SPRING + ARM_D / 2  # 7.9
CORNER_WALL_TOP = 8.6
NARTHEX_SPRING = 5.4
NARTHEX_CROWN = 7.4
NARTHEX_WALL_TOP = 8.0

PIER_TOP = 8.5  # triumphal arch and cross-arm barrel vault springing
VAULT_CROWN = PIER_TOP + HALF_C  # 13.3
VAULT_T = 0.55
ARM_WALL_TOP = 11.4
ROOF_T = 0.3
OVERHANG = 0.35
TUCK = 0.15  # walls and tympana reach this far up into the roof slabs
# Cross-arm roofs follow the barrel vaults outside (F5): a segmental lead roof whose underside runs
# from the wall tops (ARM_WALL_TOP - TUCK at the arm's half width Y_P1) to ARM_ROOF_CROWN at the axis,
# clear of the vault extrados (VAULT_CROWN + VAULT_T) and under the drum windows (DRUM_WIN sill).
ARM_ROOF_CROWN = 14.15  # underside at the axis
ARM_ROOF_R = (Y_P1 ** 2 + (ARM_ROOF_CROWN - ARM_WALL_TOP + TUCK) ** 2) / (2 * (ARM_ROOF_CROWN - ARM_WALL_TOP + TUCK))
ARM_RIDGE = ARM_ROOF_CROWN + ROOF_T  # roof top at the axis

# --- drum & dome ---
DRUM_FACETS = 12
R_DRUM = HALF_C  # 4.8 m clear inner radius
DRUM_T = 0.8
DRUM_Z0 = VAULT_CROWN + 0.3  # 13.6
DRUM_Z1 = 18.2
DRUM_WIN = (1.0, 2.5, 14.5)  # width, height, sill
DOME_T = 0.45
DOME_TOP = DRUM_Z1 + R_DRUM  # 23.0

# --- apses & sanctuary ---
APSE_R = 4.2
APSE_FACETS = 9
APSE_WINDOW_FACETS = (3, 4, 5)  # three lights together (byzantine-interior.md F20)
APSE_SPRING = 7.0
APSE_WALL_TOP = 8.6
APSE_R_OUT = APSE_R + EAST_T
APSE_WIN = (1.16, 2.9, 3.3)
SIDE_APSE_Y = (Y_P1 + Y_IN) / 2  # 8.1
SIDE_APSE_R = 1.8
SIDE_APSE_FACETS = 5
SIDE_APSE_SPRING = 5.4
SIDE_APSE_TOP = 6.6

# Interior boxes of the drum and the main apse (exposure); the plaster split tests them as round rooms
DRUM_BOX = ((CX - (R_DRUM - 0.15), -(R_DRUM - 0.15), VAULT_CROWN - 0.5),
            (CX + (R_DRUM - 0.15), R_DRUM - 0.15, DOME_TOP))
APSE_BOX = ((X_EAST, -APSE_R, 0.0), (XA + APSE_R, APSE_R, APSE_SPRING + APSE_R))

BEMA_STEPS = 2
BEMA_STEP_H = 0.18
BEMA_Z = BEMA_STEPS * BEMA_STEP_H  # 0.36 m
TEMPLON_X = X_P3 - 0.15  # 21.9
ALTAR = (24.8, 26.0, -0.95, 0.95, BEMA_Z + 1.0)
CANDLESTICK_H = 1.15
CANDLESTICKS = ((24.5, 1.45), (24.5, -1.45))
PANEL = (-12.0, 6.0, 0.0)
# Windows (byzantine-interior.md F20 to F25, F62): in the arms three lights together, 1.1 m wide with mullions
# of 0.2 m between; a carved slab fills the lowest SLAB_H of the large ones, a pierced slab the rest
LIGHTS = (-1.3, 0.0, 1.3)
SLAB_H = 1.0
GRILLE_T, GRILLE_PITCH, GRILLE_HOLE = 0.06, 0.24, 0.175
# Proskynetaria (the icons: altarpiece_layout.BYZANTINE): top of the marble sill, gold ground round the
# icon, and what a colonnette adds to its shaft (plinth, base, capital, abacus)
PROSK_SILL = 1.05
PROSK_MARGIN = 0.10
PROSK_COL_EXTRA = 0.12 + 0.08 + 0.18 + 0.07
DOOR_W, DOOR_H = 3.0, 4.4
# Walkable places the room boxes leave out (the exposure reads the interiors: a spot in none of them
# is lit as out of doors, 2026-12-13): the side apses with the arches into them (two boxes each,
# inside the half disc) and the three doorways through the wall between narthex and naos. They are
# not rooms for the plaster split (build).
_SA_TOP = SIDE_APSE_SPRING + SIDE_APSE_R
PASSAGE_BOXES = [
    *[((X_EAST, s * SIDE_APSE_Y - b * SIDE_APSE_R, 0.0), (XA + a * SIDE_APSE_R, s * SIDE_APSE_Y + b * SIDE_APSE_R, _SA_TOP))
      for s in (1, -1) for a, b in ((0.5, 0.86), (0.86, 0.5))],
    ((X_NAR_E, -DOOR_W / 2, 0.0), (X_NAOS, DOOR_W / 2, DOOR_H)),
    *[((X_NAR_E, s * SIDE_APSE_Y - 0.85, 0.0), (X_NAOS, s * SIDE_APSE_Y + 0.85, 2.6)) for s in (1, -1)],
]


def _tag(m, tag):
    m.tag = tag
    return m


def arm_roof_under(y):
    """Underside height of a cross-arm roof at distance y from the arm's axis (segmental arc)."""
    return ARM_ROOF_CROWN - ARM_ROOF_R + math.sqrt(ARM_ROOF_R ** 2 - y * y)


def _arm_roof(x0, x1, material, n=16):
    """Segmental lead roof along x from x0 to x1, centred on y = 0: ROOF_T thick (vertically) over
    the arc arm_roof_under, out to Y_P1 + OVERHANG on both sides."""
    w = Y_P1 + OVERHANG
    ys = [-w + 2 * w * i / n for i in range(n + 1)]
    under = [(y, arm_roof_under(y)) for y in ys]
    top = [(y, z + ROOF_T) for y, z in under]
    section = top + list(reversed(under))
    k = n + 1
    caps = [(i, i + 1, 2 * k - 2 - i, 2 * k - 1 - i) for i in range(n)]
    rings = [[(x, y, z) for y, z in section] for x in (float(x0), float(x1))]
    b = kit.Builder()
    kit._sweep(b, rings, caps)
    m = b.mesh(material)
    if signed_volume(m) < 0:
        m.faces = [tuple(reversed(f)) for f in m.faces]
    return m


def tympanum(half, n=16):
    """(u, z) outline of a cross-arm end wall above ARM_WALL_TOP, under its roof (TUCK into the slab)."""
    pts = [(-half, ARM_WALL_TOP), (half, ARM_WALL_TOP)]
    for i in range(n - 1, 0, -1):
        u = -half + 2 * half * i / n
        pts.append((u, arm_roof_under(u) + TUCK))
    return pts


def pieces(p0, p1, thickness, nrm, step=0.25):
    """Collider boxes for an oblique wall from p0 to p1 (inner face) `thickness` thick along unit
    normal `nrm`: the wall cut into cells about `step` square, each cell's bounding box, so no box
    reaches far past the wall faces (one box per facet sticks out as an invisible wall)."""
    (ax, ay), (bx, by) = p0, p1
    nl = max(1, math.ceil(math.hypot(bx - ax, by - ay) / step))
    nd = max(1, math.ceil(thickness / step))
    out = []
    for i in range(nl):
        for j in range(nd):
            pts = []
            for t in (i / nl, (i + 1) / nl):
                for d in (j / nd * thickness, (j + 1) / nd * thickness):
                    pts.append((ax + t * (bx - ax) + d * nrm[0], ay + t * (by - ay) + d * nrm[1]))
            out.append((min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts),
                        max(p[1] for p in pts)))
    return out


def chain(p0, p1, material, link=0.12, w=0.05, t=0.016):
    """A hanging chain from p0 to p1: links `link` long, alternately turned a quarter, each 1 cm
    into the next (no gaps, no coplanar ends)."""
    d = [p1[a] - p0[a] for a in range(3)]
    ln = math.sqrt(sum(v * v for v in d))
    nk = max(1, round(ln / link))
    parts = []
    for i in range(nk):
        a = [p0[c] + d[c] * max(0.0, i / nk - 0.005 / ln) for c in range(3)]
        b = [p0[c] + d[c] * min(1.0, (i + 1) / nk + 0.005 / ln) for c in range(3)]
        ww, dd = (w, t) if i % 2 == 0 else (t, w)
        parts.append(kit.arc_beam(tuple(a), tuple(b), 0.0, ww, dd, material, n=1))
    return parts


KANDILA_LINK = dict(link=0.06, w=0.022, t=0.007)  # the small chains of a hanging lamp


def hanging_lamp(x, y, z_flame, z_top):
    """A pot-shaped brass lamp (research/topics/byzantine-lamps-textiles.md F9, F10) whose flame stands
    at (x, y, z_flame), hung by three chains from its rim to a small ring 0.3 m above and by one chain
    from the ring up to z_top. Returns (parts, flame point): the point is a manifest `lamps` point
    (flame and halo in the page, no light)."""
    z0 = z_flame - 0.09
    parts = [kit.lathe([(0.0, z0), (0.025, z0), (0.055, z0 + 0.03), (0.06, z0 + 0.07), (0.045, z0 + 0.09),
                        (0.0, z0 + 0.09)], 12, "metal_brass", center=(x, y))]
    zr = z_flame + 0.30
    parts.append(kit.lathe([(0.0, zr - 0.015), (0.03, zr - 0.015), (0.03, zr + 0.015), (0.0, zr + 0.015)], 8,
                           "metal_brass", center=(x, y)))
    for k in range(3):
        a = 2 * math.pi * k / 3
        parts.extend(chain((x + 0.045 * math.cos(a), y + 0.045 * math.sin(a), z0 + 0.075), (x, y, zr), "metal_brass",
                           **KANDILA_LINK))
    parts.extend(chain((x, y, zr + 0.005), (x, y, z_top), "metal_brass", **KANDILA_LINK))
    return parts, (x, y, z_flame)


def lamp_bracket(p0, p1):
    """A brass arm from p0 (set 5 cm into the wall or beam it leaves) to p1, where a lamp hangs,
    with a brace from 0.25 m below p0 to the arm's middle."""
    mid = tuple((p0[a] + p1[a]) / 2 for a in range(3))
    return [kit.arc_beam(p0, (p1[0], p1[1], p1[2] + 0.01), 0.0, 0.03, 0.03, "metal_brass", n=1),
            kit.arc_beam((p0[0], p0[1], p0[2] - 0.25), (mid[0], mid[1], mid[2] - 0.015), 0.0, 0.02, 0.02,
                         "metal_brass", n=1)]


def _window(wid, size, z0, u_mid, thickness, deg, origin, inner, seed, slab=0.0):
    """A round-headed light: (opening, window record, [glass, pierced slab, carved slab])."""
    w, h, sill = size
    op = Opening(u_mid - w / 2, w, sill - z0, sill - z0 + h - w / 2, "round")
    win, pane = opening_window(wid, op, thickness, deg, origin, inner, glass="clear", seed=seed)
    upper = Opening(op.u0, op.width, op.sill + slab, op.spring, "round")
    grille, _ = kit.grille(upper, GRILLE_T, GRILLE_PITCH, GRILLE_HOLE, TRANSENNA, embed=0.06)
    parts = [pane, place(translate(grille, 0, thickness / 2 - GRILLE_T - 0.05, 0), deg, origin)]
    if slab:
        y1 = thickness / 2 - 0.02
        y0 = y1 - 0.12
        a, b, za, zb = op.u0 - 0.05, op.u0 + w + 0.05, op.sill - 0.05, op.sill + slab
        um, zm = op.u0 + w / 2, op.sill + slab / 2
        plate = [kit.box(a, b, y0, y1, za, zb, TRANSENNA)]
        f, e = 0.09, 0.03  # a raised frame, its bars offset where they meet, and a leaved cross in the middle
        plate += [kit.box(a, b, y0 - e, y0 + 0.05, zb - f, zb + 0.01, TRANSENNA), kit.box(a, b, y0 - e, y0 + 0.05, za, za + 0.05 + f, TRANSENNA),
                  kit.box(a, op.u0 + f, y0 - e + 0.01, y0 + 0.05, za + 0.1, zb - 0.05, TRANSENNA),
                  kit.box(op.u0 + w - f, b, y0 - e + 0.01, y0 + 0.05, za + 0.1, zb - 0.05, TRANSENNA),
                  kit.box(um - 0.04, um + 0.04, y0 - e, y0 + 0.05, zm - 0.27, zm + 0.27, TRANSENNA),
                  kit.box(um - 0.19, um + 0.19, y0 - e + 0.01, y0 + 0.05, zm + 0.03, zm + 0.11, TRANSENNA)]
        parts += [place(p, deg, origin) for p in plate]
    return op, win, parts


def _dome_shell(r_in, thickness, material, segments=24, rings=12):
    """Closed hemispherical dome shell centred at (0, 0, 0), springing at z = 0."""
    r_out = r_in + thickness
    prof = []
    # Outer profile from base (z=0) up to apex
    for k in range(rings + 1):
        a = (math.pi / 2) * k / rings
        prof.append((r_out * math.cos(a), r_out * math.sin(a)))
    # Inner profile from apex back down to base, then close back to outer base
    for k in range(rings, -1, -1):
        a = (math.pi / 2) * k / rings
        prof.append((r_in * math.cos(a), r_in * math.sin(a)))
    prof.append((r_out, 0.0))
    return kit.lathe(prof, segments, material)


def _drum_plinth(cx, cy, r_in, half_out, z0, z1, material, segments=24):
    """Square masonry ring from z0 to z1 with outer square +/-half_out and circular hole r_in."""
    b = kit.Builder()
    step = segments // 4
    # Build per quadrant in segments so every face is a clean convex quad
    pts_in = [(cx + r_in * math.cos(2 * math.pi * k / segments),
               cy + r_in * math.sin(2 * math.pi * k / segments)) for k in range(segments)]

    def sq_pt(a):
        ca, sa = math.cos(a), math.sin(a)
        s = half_out / max(abs(ca), abs(sa))
        return (cx + s * ca, cy + s * sa)

    pts_out = [sq_pt(2 * math.pi * k / segments) for k in range(segments)]
    for k in range(segments):
        k2 = (k + 1) % segments
        i0, i1 = pts_in[k], pts_in[k2]
        o0, o1 = pts_out[k], pts_out[k2]
        # Top (z1, normal +z)
        b.face([(o0[0], o0[1], z1), (o1[0], o1[1], z1), (i1[0], i1[1], z1), (i0[0], i0[1], z1)])
        # Bottom (z0, normal -z)
        b.face([(i0[0], i0[1], z0), (i1[0], i1[1], z0), (o1[0], o1[1], z0), (o0[0], o0[1], z0)])
        # Outer wall
        b.face([(o0[0], o0[1], z0), (o1[0], o1[1], z0), (o1[0], o1[1], z1), (o0[0], o0[1], z1)])
        # Inner drum face
        b.face([(i1[0], i1[1], z0), (i0[0], i0[1], z0), (i0[0], i0[1], z1), (i1[0], i1[1], z1)])
    return b.mesh(material)


BASE_LEDGE = HALF_C + PIER_W * 0.75 + 0.13  # half width of the lead ledge round the drum's foot


def _base_facing(half, n=12):
    """Four brick plates on the faces of the drum's square base (half width `half`), 5 cm into it
    and 8 cm proud, from below the arm roofs (their underside less 0.3 m, never down into the
    arches; near the axis 0.2 m below the top, inside the arches' masonry) up into the lead
    ledge. Each plate is one closed mesh of n convex strips. The east and west plates run 2 cm
    past the north and south plates' outer faces, whose ends and tops stop short of theirs (no
    coplanar faces at the corners)."""
    s0, s1 = half - 0.05, half + 0.08
    z_top = DRUM_Z0 + 0.05
    out = []
    for ew in (True, False):
        t_end = s1 + 0.02 if ew else s1 - 0.02
        top = z_top if ew else z_top + 0.01
        ts = [-t_end + 2 * t_end * i / n for i in range(n + 1)]
        bot = [min(arm_roof_under(t) - 0.3, z_top - 0.2) for t in ts]  # near the axis, in the arch
        for side in (1, -1):
            def P(t, s_, z, ew=ew, side=side):
                return (CX + side * s_, t, z) if ew else (CX + t, side * s_, z)

            def D(dt, ds, dz, ew=ew, side=side):  # a local direction in world axes
                return (side * ds, dt, dz) if ew else (dt, side * ds, dz)
            b = kit.Builder()

            def face(pts, out_dir, b=b):  # wound so its normal points along out_dir
                n_ = [0.0, 0.0, 0.0]
                for k in range(len(pts)):
                    (x0, y0, z0), (x1, y1, z1) = pts[k], pts[(k + 1) % len(pts)]
                    n_[0] += (y0 - y1) * (z0 + z1)
                    n_[1] += (z0 - z1) * (x0 + x1)
                    n_[2] += (x0 - x1) * (y0 + y1)
                b.face(pts if sum(a * c for a, c in zip(n_, out_dir)) > 0 else list(reversed(pts)))
            for i in range(n):
                ta, tb, za, zb = ts[i], ts[i + 1], bot[i], bot[i + 1]
                for s_, ds in ((s0, -1), (s1, 1)):
                    face([P(ta, s_, za), P(tb, s_, zb), P(tb, s_, top), P(ta, s_, top)], D(0, ds, 0))
                face([P(ta, s0, za), P(tb, s0, zb), P(tb, s1, zb), P(ta, s1, za)], D(0, 0, -1))
                face([P(ta, s0, top), P(tb, s0, top), P(tb, s1, top), P(ta, s1, top)], D(0, 0, 1))
            for t, z, dt in ((ts[0], bot[0], -1), (ts[-1], bot[-1], 1)):
                face([P(t, s0, z), P(t, s1, z), P(t, s1, top), P(t, s0, top)], D(dt, 0, 0))
            out.append(_fix_orientation(b, BRICK, None))
    return out


def _pendentives(cx, cy, half_c, half_out, z0, z1, material, n_rings=11, n_ang=6):
    """Four closed spherical-triangle pendentives transitioning from the square of the four piers
    (|dx|,|dy| = half_c at z0) to the circular drum base (radius half_c at z1)."""
    r_sphere = half_c * math.sqrt(2.0)
    meshes = []
    for q in range(4):
        a_start = q * math.pi / 2
        b = kit.Builder()
        # Build radial-vertical strips from the spherical inner curve out to the corner square (half_out)
        rings_in = []
        rings_out = []
        for j in range(n_rings + 1):
            # rings at equal angles of the arch, one step above its springing: with 24-sided arches their
            # ends are the arches' own corners (rings at equal heights hung lumps under the arches' crowns)
            frac = math.sin(math.pi / 2 * (j + 1) / (n_rings + 1))
            z = z0 + frac * (z1 - z0)
            dz = z - z0
            r_h = math.sqrt(max(half_c * half_c, r_sphere * r_sphere - dz * dz))
            # Clip angle where circle of radius r_h meets square |dx| = half_c, |dy| = half_c
            cos_max = min(1.0, half_c / r_h)
            ang_min = math.acos(cos_max)
            ang_max = math.pi / 2 - ang_min
            row_in = []
            row_out = []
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
                # Inner spherical face (facing toward centre)
                quad(rings_in[j][i + 1], rings_in[j][i], rings_in[j + 1][i], rings_in[j + 1][i + 1])
                # Outer backing face (facing outward)
                quad(rings_out[j][i], rings_out[j][i + 1], rings_out[j + 1][i + 1], rings_out[j + 1][i])
            # Left and right end caps along the arch edges
            quad(rings_in[j][0], rings_out[j][0], rings_out[j + 1][0], rings_in[j + 1][0])
            quad(rings_out[j][-1], rings_in[j][-1], rings_in[j + 1][-1], rings_out[j + 1][-1])
        # Bottom and top caps
        for i in range(n_ang):
            quad(rings_in[0][i], rings_in[0][i + 1], rings_out[0][i + 1], rings_out[0][i])
            quad(rings_out[-1][i], rings_out[-1][i + 1], rings_in[-1][i + 1], rings_in[-1][i])
        meshes.append(b.mesh(material))
    return meshes


def _drum_and_dome(c, seed):
    """Polygonal 12-window drum, exterior brick pilasters and cornice, gold-mosaic inner dome,
    terracotta outer dome cap, and brass finial."""
    # Square-to-circle transition plinth & four pendentives
    plinth = _drum_plinth(CX, 0.0, R_DRUM, HALF_C + PIER_W * 0.75, VAULT_CROWN, DRUM_Z0, MOSAIC_GOLD, segments=24)
    c.add(plinth, collide=False)
    for pm in _pendentives(CX, 0.0, HALF_C, HALF_C + PIER_W * 0.75, PIER_TOP, VAULT_CROWN, MOSAIC_GOLD):
        c.add(_tag(pm, "pendentives"), collide=False)
    # The square base outside: the pendentives' backs and the plinth are gold mosaic and show
    # between the arm roofs, so brick facing covers them above the roofs and a lead ledge the plinth
    for m in _base_facing(HALF_C + PIER_W * 0.75):
        c.add(m, collide=False)
    c.add(_drum_plinth(CX, 0.0, 5.3, BASE_LEDGE, DRUM_Z0 - 0.05, DRUM_Z0 + 0.12, LEAD, segments=24),
          collide=False)

    # 12-sided windowed drum
    n = DRUM_FACETS
    r_vertex = R_DRUM / math.cos(math.pi / n)
    verts = [(CX + r_vertex * math.cos(2 * math.pi * k / n + math.pi / n),
              r_vertex * math.sin(2 * math.pi * k / n + math.pi / n)) for k in range(n)]
    drum_h = DRUM_Z1 - DRUM_Z0
    for k in range(n):
        # Clockwise from inside so local +y points outward
        ax, ay = verts[(k + 1) % n]
        bx, by = verts[k]
        length = math.hypot(bx - ax, by - ay)
        deg = math.degrees(math.atan2(by - ay, bx - ax))
        op, win, pane = _window(f"drum-{k}", DRUM_WIN, DRUM_Z0, length / 2, DRUM_T, deg, (ax, ay, DRUM_Z0), "front", seed)
        seed += 1
        c.windows.append(win)
        for p in pane:
            c.add(p, collide=False)
        facet, _ = placed_wall(length, drum_h, DRUM_T, [op], BRICK, deg, (ax, ay, DRUM_Z0))
        c.add(_tag(facet, "drum-windows"), collide=False)
        # Corner wedge filler + shallow exterior pilaster strip
        ang = 2 * math.pi * k / n + math.pi / n
        nx, ny = math.cos(ang), math.sin(ang)
        vx, vy = verts[k]
        px, py = vx + (DRUM_T + 0.06) * nx, vy + (DRUM_T + 0.06) * ny
        pil = kit.box(-0.16, 0.16, -0.16, 0.16, DRUM_Z0, DRUM_Z1 + 0.1, BRICK)
        pil = translate(rotate_z(pil, math.degrees(ang)), px, py, 0.0)
        c.add(pil, collide=False)

    # Exterior drum cornice ring (closed rectangular ring)
    cornice_r_in = R_DRUM + DRUM_T * 0.5
    cornice_r_out = r_vertex + DRUM_T + 0.25
    cornice = kit.lathe([(cornice_r_in, DRUM_Z1 - 0.15), (cornice_r_out, DRUM_Z1 - 0.15),
                         (cornice_r_out, DRUM_Z1 + 0.15), (cornice_r_in, DRUM_Z1 + 0.15),
                         (cornice_r_in, DRUM_Z1 - 0.15)],
                        24, BRICK, center=(CX, 0.0))
    c.add(cornice, collide=False)

    # Gold-mosaic hemispherical inner dome shell
    dome = translate(_dome_shell(R_DRUM, DOME_T, MOSAIC_GOLD, segments=24, rings=12), CX, 0.0, DRUM_Z1)
    c.add(_tag(dome, "dome"), collide=False)

    # Outer terracotta saucer-dome roof covering the dome shell
    r_eave = r_vertex + DRUM_T + 0.4
    prof = [
        (0.0, DOME_TOP + DOME_T + 0.15),
        (r_eave * 0.55, DOME_TOP - 0.15),
        (r_eave, DRUM_Z1 + 0.05),
        (r_eave, DRUM_Z1 + 0.35),
        (r_eave * 0.55, DOME_TOP + 0.15),
        (0.0, DOME_TOP + DOME_T + 0.45),
    ]
    c.add(kit.lathe(prof, 24, LEAD, center=(CX, 0.0)), collide=False)
    # Simple geometric bronze finial at dome apex
    z_apex = DOME_TOP + DOME_T + 0.40
    c.add(kit.lathe([(0, z_apex - 0.1), (0.12, z_apex - 0.1), (0.12, z_apex + 0.6), (0.28, z_apex + 0.8),
                     (0.28, z_apex + 1.05), (0.06, z_apex + 1.25), (0, z_apex + 1.35)],
                    12, "metal_brass", center=(CX, 0.0)), collide=False)
    return seed


def _apse(c, x_chord, y_mid, r_in, wall_t, facets, win_facets, win_size, z_spring, z_wall_top,
          dome_mat, prefix, seed, floor_top=FLOOR_TOP):
    """Polygonal semicircular apse with windows, mosaic half dome, and lead half-cone roof; its
    walls collide as small cells (see pieces), its floor top is `floor_top`."""
    angs = [math.radians(-90 + 180 * i / facets) for i in range(facets + 1)]
    V = [(x_chord + r_in * math.cos(a), y_mid + r_in * math.sin(a)) for a in angs]
    V[0], V[-1] = (x_chord, y_mid - r_in), (x_chord, y_mid + r_in)
    normals = []
    for i in range(facets):
        (ax, ay), (bx, by) = V[i + 1], V[i]
        ln = math.hypot(bx - ax, by - ay)
        normals.append((-(by - ay) / ln, (bx - ax) / ln))
    out = lambda p, n: (p[0] + wall_t * n[0], p[1] + wall_t * n[1])  # noqa: E731

    wn = 0
    for i, nrm in enumerate(normals):
        (ax, ay), (bx, by) = V[i + 1], V[i]
        ln = math.hypot(bx - ax, by - ay)
        deg = math.degrees(math.atan2(by - ay, bx - ax))
        ops = []
        if i in win_facets:
            op, win, pane = _window(f"{prefix}-{wn}", win_size, 0.0, ln / 2, wall_t, deg, (ax, ay, 0.0), "front", seed,
                                    slab=SLAB_H if prefix == "apse" else 0.0)
            wn += 1
            seed += 1
            ops.append(op)
            c.windows.append(win)
            for p in pane:
                c.add(p, collide=False)
        facet, _ = placed_wall(ln, z_wall_top, wall_t, ops, BRICK, deg, (ax, ay, 0.0))
        c.add(facet, collide=False)
        c.colliders.extend(pieces((ax, ay), (bx, by), wall_t, nrm))

    # Corner wedge fillers between facets
    wedges = [[V[i], out(V[i], normals[i - 1]), out(V[i], normals[i])] for i in range(1, facets)]
    for v, n in ((V[0], normals[0]), (V[-1], normals[-1])):
        q = out(v, n)
        wedges.append([v, q, (x_chord, q[1])])
    for v, qa, qb in wedges:  # small cells along each wedge's outer edge (the facet cells cover the rest)
        c.add(extrude([v, qa, qb], "z", 0.0, z_wall_top, BRICK), collide=False)
        ex, ey = qb[0] - qa[0], qb[1] - qa[1]
        el = math.hypot(ex, ey)
        if el > 1e-9:
            nx, ny = -ey / el, ex / el
            mx, my = (qa[0] + qb[0]) / 2, (qa[1] + qb[1]) / 2
            if (v[0] - mx) * nx + (v[1] - my) * ny < 0:
                nx, ny = -nx, -ny
            c.colliders.extend(pieces(qa, qb, 0.2, (nx, ny), step=0.1))

    dome = translate(kit.half_dome(r_in + 0.35, dome_mat, n=2 * facets, thickness=0.35), x_chord, y_mid, z_spring)
    if prefix == "apse":
        dome = _tag(dome, "apse-mosaic")
    c.add(dome, collide=False)

    r_out = r_in + wall_t + OVERHANG
    z_eave = z_wall_top + 0.35
    z_apex = z_spring + r_in + 1.35
    roof = half_lathe([(0.0, z_apex - ROOF_T), (r_out, z_eave - ROOF_T), (r_out, z_eave), (0.0, z_apex)],
                      2 * facets, LEAD, center=(x_chord, y_mid))
    c.add(roof, collide=False)
    floor = [(x_chord - EAST_T, y_mid - r_in)] + V + [(x_chord - EAST_T, y_mid + r_in)]
    c.add(extrude(floor, "z", -0.3, floor_top, SLABS), collide=False)
    return seed


def _templon_and_sanctuary(c):
    """Raised bema steps, marble templon screen with open central Royal Doors, high altar under
    a four-column marble ciborium, and two brass candlesticks."""
    # Two sanctuary steps across the eastern arm (x = X_P3 - 0.9 .. X_EAST + 0.2)
    for s in range(BEMA_STEPS):
        z1 = (s + 1) * BEMA_STEP_H
        x0 = X_P3 - 0.9 + s * 0.4
        c.add(kit.box(x0, X_EAST + 0.2, -HALF_C, HALF_C, 0.0, z1, SLABS))
    # Carry the raised bema floor into the main apse (walking behind the altar never drops to 0), in
    # strips inside the apse's curve: a rectangle would stick out of the curved wall as an invisible step
    c.colliders.append((X_EAST, XA, -APSE_R, APSE_R, BEMA_Z))
    n_strip = 16
    for i in range(n_strip):
        u0, u1 = APSE_R * i / n_strip, APSE_R * (i + 1) / n_strip
        half = math.sqrt(APSE_R ** 2 - u0 * u0)
        c.colliders.append((XA + u0, XA + u1, -half, half, BEMA_Z))

    # Marble templon screen at TEMPLON_X across the east arm (y in [-HALF_C, HALF_C])
    # Open central Royal Doorway: |y| <= 1.2 (2.4 m wide, fully walkable)
    tx0, tx1 = TEMPLON_X - 0.14, TEMPLON_X + 0.14
    z0 = BEMA_Z
    screen_parts = []
    for s in (-1, 1):
        # Low marble parapet slab (0.95 m high)
        ya, yb = sorted((s * 1.25, s * HALF_C))
        slab = kit.box(tx0, tx1, ya, yb, z0, z0 + 0.95, STONE)
        c.add(_tag(slab, "templon"))
        # Two marble colonnettes per side supporting the architrave
        for yc in (s * 1.35, s * 3.15):
            col = translate(kit.column(0.14, 2.55, RED_MARBLE, segments=12, plinth=(0.42, 0.16),
                                       base_h=0.12, capital_h=0.28, abacus=(0.44, 0.10)), TEMPLON_X, yc, z0)
            screen_parts.append(col)
    # Continuous carved marble architrave beam spanning across the columns
    beam_z = z0 + kit.column_height(0.14, 2.55, plinth=(0.42, 0.16), base_h=0.12, capital_h=0.28, abacus=(0.44, 0.10))
    screen_parts.append(kit.box(TEMPLON_X - 0.22, TEMPLON_X + 0.22, -HALF_C, HALF_C, beam_z, beam_z + 0.34, STONE))
    # small crosses and leaves carved on its frieze and gilt (F42, F61), 3 cm proud and 5 cm into the beam
    zf = beam_z + 0.17
    for k in range(-7, 8):
        y = k * 0.6
        if k % 2 == 0:
            screen_parts.append(merge([kit.box(TEMPLON_X - 0.25, TEMPLON_X - 0.17, y - 0.022, y + 0.022, zf - 0.11, zf + 0.11, "metal_brass"),
                                       kit.box(TEMPLON_X - 0.245, TEMPLON_X - 0.17, y - 0.08, y + 0.08, zf + 0.015, zf + 0.055, "metal_brass")]))
        else:
            screen_parts.append(place(kit.box(-0.07, 0.07, -0.03, 0.05, -0.07, 0.07, "metal_brass"), -90, (TEMPLON_X - 0.22, y, zf)))
    # low plain gilded doors in the opening, standing open into the sanctuary (F45; the height is ours)
    for s in (-1, 1):
        ya, yb = sorted((s * 1.19, s * 1.24))
        screen_parts.append(kit.box(TEMPLON_X + 0.06, TEMPLON_X + 1.20, ya, yb, z0 + 0.04, z0 + 1.10, "metal_brass"))
        for za, zb in ((0.10, 0.18), (0.96, 1.04), (0.53, 0.61)):
            yi = s * 1.19
            screen_parts.append(kit.box(TEMPLON_X + 0.14, TEMPLON_X + 1.12, min(yi - s * 0.015, yi + s * 0.03), max(yi - s * 0.015, yi + s * 0.03),
                                        z0 + za, z0 + zb, "metal_brass"))
    for m in screen_parts:  # one quiz box each: a box round the whole screen would hold the doorway
        c.add(_tag(m, "templon"), collide=bounds(m)[0][2] < 2.0)
    # Three lamps before the middle of the templon (F12, F16, F19 of
    # research/topics/byzantine-lamps-textiles.md; the Pantokrator's Eleousa church had seven, a small
    # church three: the game's choice), hung from brackets on the beam's west face over the doorway
    zb = beam_z + 0.17
    for y in (-0.7, 0.0, 0.7):
        parts, lp = hanging_lamp(TEMPLON_X - 0.50, y, beam_z - 0.40, zb)
        c.add(_tag(merge(parts + lamp_bracket((TEMPLON_X - 0.17, y, zb), (TEMPLON_X - 0.50, y, zb)), "metal_brass"),
                   "kandila"), collide=False)
        c.lamps.append(lp)

    # High altar under a four-column marble ciborium
    ax0, ax1, ay0, ay1, atop = ALTAR
    (altar_mesh,) = furnish.altar("block", ax0, ax1, ay0, ay1, atop - BEMA_Z)
    c.add(translate(altar_mesh, 0.0, 0.0, BEMA_Z))
    # a white cloth to the floor and a purple silk over it, shorter (F48, F52)
    c.add(kit.box(ax0 - 0.03, ax1 + 0.03, ay0 - 0.03, ay1 + 0.03, BEMA_Z + 0.02, atop + 0.012, LINEN), collide=False)
    c.add(kit.box(ax0 - 0.045, ax1 + 0.045, ay0 - 0.045, ay1 + 0.045, BEMA_Z + 0.22, atop + 0.024, SILK), collide=False)
    for za, zb in ((BEMA_Z + 0.22, BEMA_Z + 0.27),):
        c.add(kit.box(ax0 - 0.052, ax1 + 0.052, ay0 - 0.052, ay1 + 0.052, za - 0.004, zb, "metal_brass"), collide=False)
    cx_a = (ax0 + ax1) / 2
    cib_half = 1.35
    cib_col_h = 3.2
    cib_top = BEMA_Z + kit.column_height(0.15, cib_col_h, plinth=(0.44, 0.18), base_h=0.12, capital_h=0.30, abacus=(0.46, 0.10))
    for sx in (-1, 1):
        for sy in (-1, 1):
            col = translate(kit.column(0.15, cib_col_h, MARBLE, segments=12, plinth=(0.44, 0.18),
                                       base_h=0.12, capital_h=0.30, abacus=(0.46, 0.10)),
                            cx_a + sx * cib_half, sy * cib_half, BEMA_Z)
            c.add(col)
    # Ciborium entablature and pyramid canopy
    c.add(kit.box(cx_a - cib_half - 0.22, cx_a + cib_half + 0.22, -cib_half - 0.22, cib_half + 0.22,
                  cib_top, cib_top + 0.28, STONE), collide=False)
    # an eight-sided pointed roof with a small globe and cross (F50, F51)
    zr = cib_top + 0.28
    c.add(translate(kit.spire(cib_half + 0.10, 1.35, MARBLE, sides=8), cx_a, 0.0, zr - 0.03), collide=False)
    za = zr + 1.22
    c.add(kit.lathe([(0.0, za)] + [(0.11 * math.sin(math.pi * k / 8), za + 0.11 - 0.11 * math.cos(math.pi * k / 8)) for k in range(1, 8)]
                    + [(0.0, za + 0.22)], 12, "metal_brass", center=(cx_a, 0.0)), collide=False)
    c.add(merge([kit.box(cx_a - 0.02, cx_a + 0.02, -0.025, 0.025, za + 0.17, za + 0.62, "metal_brass"),
                 kit.box(cx_a - 0.015, cx_a + 0.015, -0.14, 0.14, za + 0.42, za + 0.47, "metal_brass")], "metal_brass"), collide=False)

    # Two brass floor candlesticks beside the altar
    c.candles = []
    for x, y in CANDLESTICKS:
        m, p = furnish.placed(furnish.candlestick(CANDLESTICK_H), 0, (x, y, BEMA_Z))
        c.add(m)
        c.candles.append(p)
    # the trodden floor round the altar (weathering), not round the candles at the proskynetaria
    c.sanctuary = list(CANDLESTICKS)

    # Carved thorakia relief border frames on the west face of the templon parapet slabs (F9)
    for s in (-1, 1):
        ya, yb = sorted((s * 1.40, s * (HALF_C - 0.15)))
        ym = (ya + yb) / 2
        frame = merge([
            kit.box(tx0 - 0.05, tx0 + 0.04, ya, yb, z0 + 0.12, z0 + 0.22, MARBLE),
            kit.box(tx0 - 0.05, tx0 + 0.04, ya, yb, z0 + 0.74, z0 + 0.84, MARBLE),
            kit.box(tx0 - 0.05, tx0 + 0.04, ya, ya + 0.10, z0 + 0.22, z0 + 0.74, MARBLE),
            kit.box(tx0 - 0.05, tx0 + 0.04, yb - 0.10, yb, z0 + 0.22, z0 + 0.74, MARBLE),
            kit.box(tx0 - 0.06, tx0 + 0.04, ym - 0.22, ym + 0.22, z0 + 0.36, z0 + 0.60, MARBLE),
        ], material=MARBLE)
        c.add(_tag(frame, "templon"))

    # Proskynetaria: framed icons for veneration on the west faces of the two eastern piers flanking
    # the templon (F21; Gerstel 2006 / Kalopissi-Verti): the Virgin on the north, Christ on the south
    # (altarpiece_layout.BYZANTINE, research/topics/byzantine-icons.md). Carved marble sill, a gold
    # mosaic ground round the icon, flanking colonnettes, a lintel and a round-arched head.
    for s, slot in ((1, "proskynetarion_n"), (-1, "proskynetarion_s")):
        py = s * (Y_P0 + PIER_W / 2)  # ±5.4 m (centre of eastern pier)
        px = X_P2                     # 20.85 m (west face of eastern pier)
        _, icon_h = AP.canvas(slot)
        lintel = PROSK_SILL + icon_h + 2 * PROSK_MARGIN
        c.add(_tag(kit.box(px - 0.30, px + 0.05, py - 0.56, py + 0.56, 0.85, PROSK_SILL, STONE), "proskynetaria"))
        c.add(_tag(kit.box(px - 0.08, px + 0.05, py - 0.42, py + 0.42, PROSK_SILL, lintel, MOSAIC_GOLD), "proskynetaria"),
              collide=False)
        icon = furnish.altar_canvas(AP, slot, PROSK_SILL + PROSK_MARGIN + icon_h / 2, y_front=-0.11, y_back=-0.03)
        c.add(_tag(place(icon, -90, (px, py, 0.0)), AP.TAGS[slot]), collide=False)  # the icon's quiz box
        for dy in (-0.46, 0.46):
            pcol = translate(kit.column(0.07, lintel - PROSK_SILL - PROSK_COL_EXTRA, MARBLE, segments=10,
                                        plinth=(0.20, 0.12), base_h=0.08, capital_h=0.18, abacus=(0.22, 0.07)),
                             px - 0.18, py + dy, PROSK_SILL)
            c.add(_tag(pcol, "proskynetaria"))
        c.add(_tag(kit.box(px - 0.34, px + 0.05, py - 0.60, py + 0.60, lintel, lintel + 0.23, STONE), "proskynetaria"),
              collide=False)
        # round-arched head over the frame (marble frames, F21), not a classical pediment
        head = [(py + 0.60 * math.cos(math.pi * k / 12), lintel + 0.23 + 0.60 * math.sin(math.pi * k / 12))
                for k in range(13)]
        hood = extrude(head, "x", px - 0.34, px + 0.05, STONE)
        c.add(_tag(hood, "proskynetaria"), collide=False)
        # Standing brass candlestick in front of each proskynetarion, with a wax candle and its light in
        # the page (a lamp would show a bare flame on the pan); the clergy's sanctuary stays the altar's
        cm, cp = furnish.placed(furnish.candlestick(1.10), 0, (px - 0.55, py - s * 0.45, FLOOR_TOP))
        c.add(cm)
        c.candles.append(cp)
        # A lamp burning before the icon (lamps before the icons for veneration: F12, F19 of
        # research/topics/byzantine-lamps-textiles.md), hung from a bracket set in the pier above the
        # frame's arched head; the height (the flame below the faces) is the game's choice. It hangs at
        # head height, so it collides: the player stops 0.3 m short of it
        zb = lintel + 0.23 + 0.60 + 0.15
        parts, lp = hanging_lamp(px - 0.45, py, 1.45, zb)
        c.add(_tag(merge(parts + lamp_bracket((px + 0.05, py, zb), (px - 0.45, py, zb)), "metal_brass"), "kandila"))
        c.lamps.append(lp)
        # A silk podea hung below the icon over the sill's front (F22 to F25, attested from 1077, a little
        # after the church's date: the game's choice), cut from a Byzantine silk of before about 1000,
        # its back 4 cm into the sill, with a narrow gilt band round its front
        podea = f"podea_{'n' if s > 0 else 's'}"
        pw, ph = AP.canvas(podea)
        ptop = PROSK_SILL - 0.01
        cloth = furnish.altar_canvas(AP, podea, ptop - ph / 2, y_front=-0.31, y_back=-0.26)
        c.add(_tag(place(cloth, -90, (px, py, 0.0)), AP.TAGS[podea]))  # collides: the player keeps 0.3 m off it
        bx0, bx1 = px - 0.315, px - 0.305
        hw, band = pw / 2, 0.03
        bands = [kit.box(bx0, bx1, py - hw, py + hw, ptop - band, ptop, "metal_brass"),
                 kit.box(bx0, bx1, py - hw, py + hw, ptop - ph, ptop - ph + band, "metal_brass"),
                 kit.box(bx0, bx1, py - hw, py - hw + band, ptop - ph + band + 0.01, ptop - band - 0.01, "metal_brass"),
                 kit.box(bx0, bx1, py + hw - band, py + hw, ptop - ph + band + 0.01, ptop - band - 0.01, "metal_brass")]
        c.add(_tag(merge(bands, "metal_brass"), AP.TAGS[podea]), collide=False)

    # Curved stepped stone synthronon inside the main apse (F18): three benches
    # rising toward the wall (the highest against it, set 5 cm into the facets), each solid from the
    # bema floor. No throne: none is recorded in a monastery church of this kind (byzantine-interior.md F53).
    syn_parts = []
    angs = [-math.pi / 2 + math.pi * i / APSE_FACETS for i in range(APSE_FACETS + 1)]
    depth, rise = 0.34, 0.28
    r_back = APSE_R + 0.05
    for i in range(1, APSE_FACETS - 1):  # the end facets stay open as ways in beside the bema
        a0, a1 = angs[i], angs[i + 1]
        for r_out, h in [(r_back - k * depth, 3 - k) for k in range(3)]:
            r_in = r_out - depth
            quad = [
                (XA + r_in * math.cos(a0), r_in * math.sin(a0)),
                (XA + r_out * math.cos(a0), r_out * math.sin(a0)),
                (XA + r_out * math.cos(a1), r_out * math.sin(a1)),
                (XA + r_in * math.cos(a1), r_in * math.sin(a1)),
            ]
            syn_parts.append(extrude(quad, "z", BEMA_Z - 0.05, BEMA_Z + h * rise, STONE))
    for sp in syn_parts:
        c.add(_tag(sp, "synthronon"))

    # A bronze polykandelon beneath the central dome: a disc holding glass lamps in its holes, hung by
    # three chains (F23 of research/periods/02-byzantine.md; F4, F6, F8 and F14 of
    # research/topics/byzantine-lamps-textiles.md). A large choros ring is attested only from about 1110
    # (F16 to F18 there), so the church of about 1000 has the disc. 0.9 m across with twelve lamps round
    # one in the middle (the game's choice; the British Museum's has seventeen holes in about 0.4 m).
    # The glass cups sit in small brass collars on the disc; the openwork is not modelled.
    z_pk = 3.2  # low enough that the apse Virgin shows above it from the nave
    r_pk = 0.45
    pk_parts = [kit.lathe([(0.0, z_pk), (r_pk, z_pk), (r_pk, z_pk + 0.02), (0.0, z_pk + 0.02)], 32, "metal_brass",
                          center=(CX, 0.0))]
    holes = [(CX, 0.0)] + [(CX + 0.36 * math.cos(2 * math.pi * k / 12), 0.36 * math.sin(2 * math.pi * k / 12))
                           for k in range(12)]
    for hx, hy in holes:
        pk_parts.append(kit.lathe([(0.025, z_pk + 0.015), (0.035, z_pk + 0.015), (0.035, z_pk + 0.06),
                                   (0.025, z_pk + 0.06), (0.025, z_pk + 0.015)], 8, "metal_brass", center=(hx, hy)))
        c.lamps.append((hx, hy, z_pk + 0.06))
    hub = (CX, 0.0, z_pk + 1.0)
    for k in range(3):
        a = 2 * math.pi * (k + 0.25) / 3
        pk_parts.extend(chain((CX + 0.42 * math.cos(a), 0.42 * math.sin(a), z_pk + 0.012), hub, "metal_brass"))
    pk_parts.append(kit.lathe([(0.0, hub[2] - 0.06), (0.06, hub[2] - 0.06), (0.06, hub[2] + 0.06),
                               (0.0, hub[2] + 0.06)], 10, "metal_brass", center=(CX, 0.0)))
    pk_parts.extend(chain((CX, 0.0, hub[2] + 0.05), (CX, 0.0, DOME_TOP + 0.05), "metal_brass"))
    c.add(_tag(merge(pk_parts, "metal_brass"), "polycandelon"), collide=False)

    # Timber tie-beams across the four corner-bay arches (F5; Van Millingen 1912)
    for sx in (X_P0 + PIER_W / 2, X_P2 + PIER_W / 2):
        for s in (-1, 1):
            ya, yb = sorted((s * Y_P1, s * Y_IN))
            c.add(kit.box(sx - 0.09, sx + 0.09, ya - 0.05, yb + 0.05, CORNER_SPRING - 0.18, CORNER_SPRING, DOOR_WOOD),
                  collide=False)


def compose():
    """The Byzantine church with closed meshes (before UVs and interior plaster/marble split)."""
    c = Church(id="byzantine", era=2)
    c.door = (0.0, 0.0, DOOR_W)
    c.panel = PANEL
    seed = 200

    # --- 1. West facade & narthex ---
    main_door = Opening(Y_OUT - DOOR_W / 2, DOOR_W, 0.0, DOOR_H - DOOR_W / 2, "round")
    west_ops = [main_door]
    for s in (-1, 1):
        op, win, pane = _window(f"narthex-w-{'n' if s > 0 else 's'}", (1.1, 2.2, 3.0), 0.0,
                                Y_OUT + s * 6.5, FACADE_T, 90, (X0, -Y_OUT, 0.0), "front", seed)
        seed += 1
        west_ops.append(op)
        c.windows.append(win)
        for p in pane:
            c.add(p, collide=False)
    w_wall, fps = placed_wall(2 * Y_OUT, NARTHEX_WALL_TOP, FACADE_T, west_ops, BRICK, 90, (X0, -Y_OUT, 0.0))
    c.add(w_wall, collide=False)
    c.colliders.extend(fps)

    # Exterior brick blind arches & cornice on the west facade (F5; Van Millingen 1912)
    c.add(kit.box(-X0 - 0.22, -X0 + 0.05, -Y_OUT - 0.1, Y_OUT + 0.1, NARTHEX_WALL_TOP - 0.25, NARTHEX_WALL_TOP, BRICK),
          collide=False)
    west_pils = (-Y_OUT + 0.4, -4.8, -2.0, 2.0, 4.8, Y_OUT - 0.4)
    for y_pil in west_pils:
        c.add(kit.box(-X0 - 0.16, -X0 + 0.05, y_pil - 0.25, y_pil + 0.25, 0.0, NARTHEX_WALL_TOP - 0.25, BRICK))
    # Blind round brick archivolts linking adjacent pilasters on the west facade
    for ya, yb in zip(west_pils[:-1], west_pils[1:]):
        span = yb - ya
        yc = (ya + yb) / 2
        r_a = span / 2 - 0.15
        z_sp = min(NARTHEX_WALL_TOP - 0.35 - r_a, 5.4)
        n_a = 8
        for k in range(n_a):
            a0 = math.pi * k / n_a
            a1 = math.pi * (k + 1) / n_a
            quad = [
                (yc + (r_a - 0.24) * math.cos(a0), z_sp + (r_a - 0.24) * math.sin(a0)),
                (yc + r_a * math.cos(a0), z_sp + r_a * math.sin(a0)),
                (yc + r_a * math.cos(a1), z_sp + r_a * math.sin(a1)),
                (yc + (r_a - 0.24) * math.cos(a1), z_sp + (r_a - 0.24) * math.sin(a1)),
            ]
            c.add(extrude(quad, "x", -X0 - 0.15, -X0 + 0.05, BRICK), collide=False)

    # Narthex side walls (north & south), starting at X0 so they never overlap the west facade
    for s in (-1, 1):
        y_base = Y_IN if s > 0 else -Y_OUT
        m, fps = placed_wall(NARTHEX_D, NARTHEX_WALL_TOP, WALL_T, [], BRICK, 0, (X0, y_base, 0.0))
        c.add(m, collide=False)
        c.colliders.extend(fps)

    # Narthex groin vaults (3 bays: central + north + south) and lean-to roof
    for yb, span_y in ((0.0, 2 * HALF_C), (7.5, 5.4), (-7.5, 5.4)):
        v = kit.cross_vault(span_y, NARTHEX_D, NARTHEX_CROWN - NARTHEX_SPRING, "round", PLASTER, n=14)[0]
        c.add(_tag(translate(v, X0, yb, NARTHEX_SPRING), "narthex"), collide=False)
    nar_roof = [(-X0 - OVERHANG, NARTHEX_WALL_TOP), (X_NAOS + 0.1, NARTHEX_WALL_TOP + 1.2),
                (X_NAOS + 0.1, NARTHEX_WALL_TOP + 1.2 - ROOF_T), (-X0 - OVERHANG, NARTHEX_WALL_TOP - ROOF_T)]
    c.add(extrude(nar_roof, "y", -Y_OUT - OVERHANG, Y_OUT + OVERHANG, LEAD), collide=False)

    # Open west door leaves swung inside the narthex
    r_d = DOOR_W / 2 - 0.02
    spr_d = DOOR_H - DOOR_W / 2
    leaf = [(DOOR_W / 2 + 0.02, FLOOR_TOP), (DOOR_W, FLOOR_TOP)]
    leaf += [(DOOR_W + r_d * math.cos(a), spr_d + r_d * math.sin(a))
             for a in (math.pi / 2 * (1 + k / 6) for k in range(7))]
    leaf[-1] = (DOOR_W / 2 + 0.02, spr_d)
    dl = extrude(leaf, "x", X0 + 0.02, X0 + 0.10, DOOR_WOOD)
    c.add(dl)
    c.add(mirror_y(dl))

    # Dividing wall between narthex and naos (Royal Door + two side doors + upper west cross-arm windows)
    div_ops = [
        Opening(Y_OUT - DOOR_W / 2, DOOR_W, 0.0, DOOR_H - DOOR_W / 2, "round"),
        Opening(Y_OUT + SIDE_APSE_Y - 0.85, 1.7, 0.0, 2.6, "round"),
        Opening(Y_OUT - SIDE_APSE_Y - 0.85, 1.7, 0.0, 2.6, "round"),
    ]
    div_wall, fps = placed_wall(2 * Y_OUT, CORNER_WALL_TOP, DIV_T, div_ops, BRICK, 90, (X_NAOS, -Y_OUT, 0.0))
    c.add(div_wall, collide=False)
    c.colliders.extend(fps)

    # West cross-arm upper gable wall above the narthex roof (with triple round-arched clerestory windows)
    w_up_ops = []
    for dy in LIGHTS:
        op, win, pane = _window(f"west-arm-{dy:+.1f}".replace(".", "_"), (1.1, 1.9, 9.2), CORNER_WALL_TOP,
                                Y_P1 + dy, DIV_T, 90, (X_NAOS, -Y_P1, CORNER_WALL_TOP), "front", seed)
        seed += 1
        w_up_ops.append(op)
        c.windows.append(win)
        for p in pane:
            c.add(p, collide=False)
    w_up, _ = placed_wall(2 * Y_P1, ARM_WALL_TOP - CORNER_WALL_TOP, DIV_T, w_up_ops, BRICK, 90,
                          (X_NAOS, -Y_P1, CORNER_WALL_TOP))
    c.add(w_up, collide=False)
    c.add(extrude(tympanum(Y_P1), "x", X_NAR_E, X_NAOS, BRICK), collide=False)

    # --- 2. Four central piers & triumphal arches ---
    for px0, px1 in ((X_P0, X_P1), (X_P2, X_P3)):
        for py0, py1 in ((Y_P0, Y_P1), (-Y_P1, -Y_P0)):
            # marble from a low step to the cornice under the arches (byzantine-interior.md F7 to F12)
            c.add(kit.box(px0 - 0.08, px1 + 0.08, py0 - 0.08, py1 + 0.08, 0.0, 0.24, MARBLE))  # a step
            c.add(kit.box(px0 - 0.04, px1 + 0.04, py0 - 0.04, py1 + 0.04, 0.19, PIER_TOP - 0.20, PLASTER))
            c.add(kit.box(px0 - 0.12, px1 + 0.12, py0 - 0.12, py1 + 0.12, PIER_TOP - 0.25, PIER_TOP, MARBLE), collide=False)

    # Four triumphal arches spanning between the piers (forming the central square)
    # West and east arches (span along y, width along x = PIER_W)
    for px0 in (X_P0, X_P2):
        arch = translate(kit.barrel_vault(2 * HALF_C, PIER_W, 0.65, "round", MOSAIC_GOLD, n=24), px0, 0.0, PIER_TOP)
        c.add(arch, collide=False)
    # North and south arches (span along x, width along y = PIER_W)
    for py_mid in (Y_P0 + PIER_W / 2, -(Y_P0 + PIER_W / 2)):
        arch = kit.barrel_vault(2 * HALF_C, PIER_W, 0.65, "round", MOSAIC_GOLD, n=24)
        arch = translate(rotate_z(arch, 90), CX, py_mid - PIER_W / 2, PIER_TOP)
        c.add(arch, collide=False)

    # --- 3. Four cross-arm barrel vaults, walls, windows & gable roofs ---
    # West & East barrel vaults (along x)
    for vx0 in (X_NAOS, X_P3):
        v = translate(kit.barrel_vault(2 * HALF_C, ARM_D, VAULT_T, "round", MOSAIC_GOLD, n=24), vx0, 0.0, PIER_TOP)
        c.add(_tag(v, "barrel-vault"), collide=False)
    # North & South barrel vaults (along y, rotated 90 deg)
    for vy0 in (Y_P1, -Y_IN):
        v = kit.barrel_vault(2 * HALF_C, ARM_D, VAULT_T, "round", MOSAIC_GOLD, n=24)
        v = translate(rotate_z(v, 90), CX, vy0, PIER_TOP)
        c.add(_tag(v, "barrel-vault"), collide=False)

    # Cross-arm side spandrel walls (connecting piers to outer walls above the corner bay openings)
    arm_op = [Opening(0.2, ARM_D - 0.4, 0.0, CORNER_SPRING, "round")]
    for sx_start in (X_NAOS, X_P3):
        for py0 in (Y_P0, -Y_P1):
            sp, fps = placed_wall(ARM_D, ARM_WALL_TOP, PIER_W, arm_op, BRICK, 0, (sx_start, py0, 0.0))
            c.add(sp, collide=False)
            c.colliders.extend(fps)  # the jambs either side of the corner-bay arch
    for sy_start in (Y_P1, -Y_IN):
        for px1 in (X_P1, X_P3):
            sp, fps = placed_wall(ARM_D, ARM_WALL_TOP, PIER_W, arm_op, BRICK, 90, (px1, sy_start, 0.0))
            c.add(sp, collide=False)
            c.colliders.extend(fps)

    # Outer North & South naos walls (lower corner bay windows + tall triple cross-arm windows)
    for side in (1, -1):
        y_base = Y_IN if side > 0 else -Y_OUT
        deg = 0 if side > 0 else 180
        ox = X_NAOS if side > 0 else X_EAST
        oy = Y_IN if side > 0 else -Y_IN
        naos_len = X_EAST - X_NAOS
        ops = []
        # Corner bay lower windows (west and east corner bays)
        for u_c, lbl in ((ARM_D / 2, "w"), (naos_len - ARM_D / 2, "e")):
            op, win, pane = _window(f"corner-{'n' if side > 0 else 's'}-{lbl}", (1.0, 2.0, 2.6), 0.0,
                                    u_c, WALL_T, deg, (ox, oy, 0.0), "front", seed)
            seed += 1
            ops.append(op)
            c.windows.append(win)
            for p in pane:
                c.add(p, collide=False)
        # Triple lower windows in the cross-arm wall
        for dx in LIGHTS:
            op, win, pane = _window(f"arm-{'n' if side > 0 else 's'}-lo-{dx:+.1f}".replace(".", "_"),
                                    (1.1, 3.6, 1.74), 0.0, naos_len / 2 + dx, WALL_T, deg, (ox, oy, 0.0), "front", seed,
                                    slab=SLAB_H)
            seed += 1
            ops.append(op)
            c.windows.append(win)
            for p in pane:
                c.add(p, collide=False)
        wall_lo, fps = placed_wall(naos_len, CORNER_WALL_TOP, WALL_T, ops, BRICK, deg, (ox, oy, 0.0))
        c.add(wall_lo, collide=False)
        c.colliders.extend(fps)

        # Upper cross-arm wall & gable on north/south ends (with triple clerestory windows)
        up_ops = []
        arm_ox = X_P0 if side > 0 else X_P3
        for dx in LIGHTS:
            op, win, pane = _window(f"arm-{'n' if side > 0 else 's'}-hi-{dx:+.1f}".replace(".", "_"),
                                    (1.1, 1.9, 9.1), CORNER_WALL_TOP, Y_P1 + dx, WALL_T, deg,
                                    (arm_ox, oy, CORNER_WALL_TOP), "front", seed)
            seed += 1
            up_ops.append(op)
            c.windows.append(win)
            for p in pane:
                c.add(p, collide=False)
        wall_hi, _ = placed_wall(2 * Y_P1, ARM_WALL_TOP - CORNER_WALL_TOP, WALL_T, up_ops, BRICK, deg,
                                 (arm_ox, oy, CORNER_WALL_TOP))
        c.add(wall_hi, collide=False)
        gable_ns = [(CX + u, z) for u, z in tympanum(Y_P1)]
        gy0, gy1 = (Y_IN, Y_OUT) if side > 0 else (-Y_OUT, -Y_IN)
        c.add(extrude(gable_ns, "y", gy0, gy1, BRICK), collide=False)

    # Cross-arm roofs: the barrel vaults shown outside, lead over a segmental curve (F5); four
    # separate arms stopping at the drum's base, overhanging the end walls by OVERHANG
    c.add(_arm_roof(X_NAR_E - OVERHANG, X_P0 + 0.4, LEAD), collide=False)
    c.add(_arm_roof(X_P3 - 0.4, XA + OVERHANG, LEAD), collide=False)
    for vy0, vy1 in ((Y_P0 + 0.4, Y_OUT + OVERHANG), (-Y_OUT - OVERHANG, -(Y_P0 + 0.4))):
        arm_r = _arm_roof(vy0, vy1, LEAD)
        c.add(translate(rotate_z(arm_r, 90), CX, 0.0, 0.0), collide=False)

    # --- 4. Four corner bays: groin vaults & lower hipped/lean-to roofs ---
    for bx0 in (X_NAOS, X_P3):
        for by0, side in ((Y_P1, 1), (-Y_IN, -1)):
            v = kit.cross_vault(ARM_D, ARM_D, CORNER_CROWN - CORNER_SPRING, "round", PLASTER, n=12)[0]
            c.add(translate(v, bx0, by0 + ARM_D / 2, CORNER_SPRING), collide=False)
            # Flat/slightly sloped corner roof slab
            rx0, rx1 = bx0 - (OVERHANG if bx0 == X_NAOS else 0.0), bx0 + ARM_D + (OVERHANG if bx0 == X_P3 else 0.0)
            ry0 = by0 if side > 0 else by0 - OVERHANG
            ry1 = by0 + ARM_D + OVERHANG if side > 0 else by0 + ARM_D
            c.add(kit.box(rx0, rx1, ry0, ry1, CORNER_WALL_TOP - 0.1, CORNER_WALL_TOP + 0.3, LEAD), collide=False)
            # low lead pyramid over the groin vault, set 5 cm into the slab
            pyr = kit.spire(ARM_D / 2, 0.9, LEAD, sides=4)
            c.add(translate(pyr, bx0 + ARM_D / 2, by0 + ARM_D / 2, CORNER_WALL_TOP + 0.25), collide=False)

    # --- 5. East naos wall & three eastern apses ---
    # Central east wall (y in [-Y_P1, Y_P1], height ARM_WALL_TOP) with main apse arch
    e_mid, fps = placed_wall(2 * Y_P1, ARM_WALL_TOP, EAST_T,
                             [Opening(Y_P1 - APSE_R, 2 * APSE_R, 0.0, APSE_SPRING, "round")],
                             BRICK, 90, (XA, -Y_P1, 0.0))
    c.add(e_mid, collide=False)
    c.colliders.extend(fps)
    # Flanking east corner walls (|y| in [Y_P1, Y_OUT], height CORNER_WALL_TOP) with side apse arches
    side_len = Y_OUT - Y_P1
    for side in (1, -1):
        y_start = Y_P1 if side > 0 else -Y_OUT
        u_mid = (SIDE_APSE_Y - Y_P1) if side > 0 else (Y_OUT - SIDE_APSE_Y)
        op = Opening(u_mid - SIDE_APSE_R, 2 * SIDE_APSE_R, 0.0, SIDE_APSE_SPRING, "round")
        ew, fps = placed_wall(side_len, CORNER_WALL_TOP, EAST_T, [op], BRICK, 90, (XA, y_start, 0.0))
        c.add(ew, collide=False)
        c.colliders.extend(fps)
    c.add(extrude(tympanum(Y_P1), "x", X_EAST, XA, BRICK), collide=False)

    seed = _apse(c, XA, 0.0, APSE_R, EAST_T, APSE_FACETS, APSE_WINDOW_FACETS, APSE_WIN,
                 APSE_SPRING, APSE_WALL_TOP, MOSAIC_APSE, "apse", seed, floor_top=BEMA_Z + FLOOR_TOP)
    for side in (1, -1):
        seed = _apse(c, XA, side * SIDE_APSE_Y, SIDE_APSE_R, 0.75, SIDE_APSE_FACETS, (2,), (0.7, 1.5, 2.6),
                     SIDE_APSE_SPRING, SIDE_APSE_TOP, MOSAIC_GOLD, f"side-apse-{'n' if side > 0 else 's'}", seed)

    # --- 6. Windowed drum & gold-mosaic dome ---
    seed = _drum_and_dome(c, seed)

    # --- 7. Floors (marble slabs with inlaid pieces) & sanctuary furnishings ---
    c.add(kit.box(-X0, X_EAST, -Y_IN, Y_IN, -0.3, FLOOR_TOP, SLABS), collide=False)
    # inlaid pieces 5 mm proud (byzantine-interior.md F15 to F18): a white slab with a green border under the
    # dome, a round slab in each side arm, green bands along the narthex, discs before the altar
    z0, z1 = FLOOR_TOP - 0.03, FLOOR_TOP + 0.005
    u, v = BM.OMPHALION[0] / 2, BM.OMPHALION[1] / 2
    pieces_ = [("omphalion", CX - u, CX + u, -v, v, 0.0), ("roundel", CX - 1.5, CX + 1.5, 5.4, 8.4, 0.0),
               ("roundel", CX - 1.5, CX + 1.5, -8.4, -5.4, 0.0), ("discs", 22.15, 24.35, -1.1, 1.1, BEMA_Z)]
    pieces_ += [("greenband", X0 + 0.35 + 3.4 * k, X0 + 0.65 + 3.4 * k, s * 1.9, s * (Y_IN - 0.35), 0.0) for k in (0, 1) for s in (-1, 1)]
    for name, xa, xb, ya, yb, z in pieces_:
        c.add(BM.MARBLE.floor(name, xa, xb, min(ya, yb), max(ya, yb), z + z0 - (0.02 if z else 0), z + z1 - (FLOOR_TOP if z else 0),
                              tag="floor-marble"), collide=False)
    _templon_and_sanctuary(c)
    c.artwork = {ICONS: AP.IMAGE, MOSAIC_APSE: byzantine_apse.IMAGE, BM.MARBLE.material: BM.MARBLE.image,
                 BM.MOSAIC.material: BM.MOSAIC.image}

    # Interior boxes (used for exposure & plaster/marble interior split)
    c.interiors = [
        ((X0, -Y_IN, 0.0), (X_NAR_E, Y_IN, NARTHEX_CROWN)),  # narthex
        ((X_NAOS, -Y_IN, 0.0), (X_EAST, Y_IN, CORNER_CROWN)),  # full naos lower volume
        ((X_NAOS, -HALF_C, 0.0), (X_EAST, HALF_C, VAULT_CROWN)),  # west-east cross arm
        ((X_P1, -Y_IN, 0.0), (X_P2, Y_IN, VAULT_CROWN)),  # north-south cross arm
        DRUM_BOX,
        APSE_BOX,
        *PASSAGE_BOXES,
    ]
    return c


def _plastered(boxes, tol=0.05):
    """Inside test for the plaster split (what it gives is then faced with marble or mosaic, `_faced`): the
    rectilinear interior boxes, and round tests for the drum and the three apses (their boxes reach through
    the curved walls and would plaster outer faces). A face across a wall (a window's or door's reveal), its
    centre at mid-thickness, is inside too; the facing on the drum's square base is outside."""
    rect = [tuple(a - tol for a in lo) + tuple(b + tol for b in hi) for lo, hi in boxes]
    drum_r = R_DRUM / math.cos(math.pi / DRUM_FACETS) + 0.1  # just past the inner vertices
    apses = [(0.0, APSE_R, APSE_FACETS, EAST_T, APSE_SPRING + APSE_R)] + [
        (side * SIDE_APSE_Y, SIDE_APSE_R, SIDE_APSE_FACETS, 0.75, SIDE_APSE_SPRING + SIDE_APSE_R) for side in (1, -1)]

    base = HALF_C + PIER_W * 0.75

    def inside(p):
        x, y, z = p
        if z > PIER_TOP and base - 0.06 <= max(abs(x - CX), abs(y)) <= BASE_LEDGE:
            return False  # the brick facing on the drum's square base (the arm boxes reach it)
        if any(b[0] <= x <= b[3] and b[1] <= y <= b[4] and b[2] <= z <= b[5] for b in rect):
            return True
        # reveals: the middle of the outer walls, below their tops
        if z < CORNER_WALL_TOP - 0.3 and X_NAOS < x < X_EAST and abs(abs(y) - (Y_IN + WALL_T / 2)) < 0.06:
            return True
        if CORNER_WALL_TOP + 0.3 < z < ARM_WALL_TOP - 0.2 and (
                abs(abs(y) - (Y_IN + WALL_T / 2)) < 0.06 and abs(x - CX) < HALF_C or abs(x - (X_NAR_E + DIV_T / 2)) < 0.06 and abs(y) < HALF_C):
            return True
        if z < NARTHEX_WALL_TOP - 0.3 and abs(y) < Y_IN and (abs(x) < 0.06 or abs(x - (X_NAR_E + DIV_T / 2)) < 0.06):
            return True
        r = math.hypot(x - CX, y)
        if VAULT_CROWN - 0.5 <= z <= DOME_TOP and r <= drum_r:
            return True
        if DRUM_Z0 + 0.3 < z < DRUM_Z1 - 0.3 and r < R_DRUM + DRUM_T / 2 + 0.08:
            return True
        for ym, r, facets, t, top in apses:
            if z > top + tol:
                continue
            if X_EAST - tol <= x <= XA - 0.1 and abs(y - ym) <= r + tol:  # the arch through the east wall
                return True
            d = math.hypot(x - XA, y - ym)
            if x > XA + tol and (d <= r + 0.1 or 2.0 < z < top - r - 0.3 and d < r + t / 2 + 0.05):
                return True
        return False
    return inside


# --- marble and mosaics (byzantine_mosaics.py) ---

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


def _walls_faced():
    """{surface: wallpaint.Wall}; u is seen from inside: +y on a west wall, x on a north one, -x on a
    south one, -y on an east one."""
    W = {}

    def new(key, ground="gold"):
        W[key] = BM.MOSAIC.wall(ground)
        return W[key]

    def marble_part(w, u0, u1, top, first=None, z0=0.0):
        """marble() only between u0 and u1, a panel centred on their middle"""
        n = len(w.items)
        BM.marble(w, top, shift=(u0 + u1) / 2 - BM.PANEL_W / 2, z0=z0, first=first)
        w.items[n:] = [(u0, u1) + it[2:] for it in w.items[n:]]
        return w
    c_w, c_e = X_NAOS + ARM_D / 2, X_P3 + ARM_D / 2  # middles of the corner bays
    lunettes = {"west": (0.0, (-SIDE_APSE_Y, SIDE_APSE_Y)), "north": (CX, (c_w, c_e)), "south": (-CX, (-c_w, -c_e)), "east": (0.0, (-SIDE_APSE_Y, SIDE_APSE_Y))}
    for i, (key, (mid, corners)) in enumerate(lunettes.items()):
        w = new(key)
        marble_part(w, mid - Y_P1 + 0.3, mid + Y_P1 - 0.3, PIER_TOP, first=CORNER_SPRING)
        for u in corners:
            marble_part(w, u - ARM_D / 2 - 0.5, u + ARM_D / 2 + 0.5, CORNER_SPRING)
            w.picture(BM.BUSTS[i % 4], u, CORNER_SPRING + 0.2, 1.5)
        # the lunette over the cornice: a saint each side of the three lights and one above
        for j, (d, z, h) in enumerate(((-3.05, 8.75, 1.75), (3.05, 8.75, 1.75), (0.0, 11.25, 1.65))):
            if key != "east":
                w.picture(BM.BUSTS[(i + j + 1) % 4], mid + d, z, h)
    # piers, and the walls over the corner-bay arches: two rows of panels to the cornice under the arches
    for key, centres in (("pier_n", (X_P0 + PIER_W / 2, X_P2 + PIER_W / 2)), ("pier_s", (-X_P0 - PIER_W / 2, -X_P2 - PIER_W / 2)),
                         ("pier_e", (-Y_P0 - PIER_W / 2, Y_P0 + PIER_W / 2)), ("pier_w", (-Y_P0 - PIER_W / 2, Y_P0 + PIER_W / 2))):
        w = new(key)
        a, b = sorted(centres)
        cut = (a + b) / 2
        marble_part(w, a - 6, cut, PIER_TOP, first=CORNER_SPRING)
        marble_part(w, cut, b + 6, PIER_TOP, first=CORNER_SPRING)
        w.items = [(it[0], it[1], *it[2:5], (a if it[1] <= cut else b) - BM.PANEL_W / 2) for it in w.items]
    # vault slopes over the arms, v from the springing up (7.54 m to the crown): one scene each (F35, F36, F40)
    scenes = {"vault_n_w": "nativity", "vault_n_e": "baptism", "vault_s_e": "crucifixion", "vault_s_w": "anastasis_chios",
              "vault_w_n": "washing", "vault_w_s": "anastasis", "vault_e_n": None, "vault_e_s": None}
    for i, (key, name) in enumerate(scenes.items()):
        w = new(key).strip("vine", 0.05).strip("line", 7.4)
        arm, side = key.split("_")[1:]
        x_mid = {"w": X_NAOS + ARM_D / 2, "e": X_P3 + ARM_D / 2, "n": Y_P1 + ARM_D / 2, "s": -Y_P1 - ARM_D / 2}[arm]
        sgn = 1 if side in ("n", "w") else -1
        if name:
            w.picture(name, sgn * x_mid, 0.75, width=3.9)
        else:
            w.picture("archangel", sgn * x_mid, 1.2, width=3.6)
        w.picture(BM.BUSTS[i % 4], sgn * x_mid, 5.05, 1.7)
        # the great arch beside the arm: saints in a row (F34)
        x = {"w": X_P0, "e": X_P2, "n": Y_P0, "s": -Y_P1}[arm] + PIER_W / 2
        for k in range(5):
            w.picture(BM.BUSTS[(k + i) % 4], sgn * x, 0.62 + 1.32 * k, 1.1)
    new("corner_vault")
    w = new("pendentive").picture("mark", 0.0, 11.2, 1.9)
    for k, n in enumerate(BM.BUSTS):
        new(f"pendentive{k}").picture(n, 0.0, 11.2, 1.9)
    new("drum_base").strip("vine", VAULT_CROWN - 0.02)
    # twelve apostles between the drum's windows, as at Kyiv (F37); seven figures, five of them twice
    w = new("drum").strip("line", 13.95).strip("line", 17.55).strip("vine", 17.75)
    side = 2 * R_DRUM * math.tan(math.pi / DRUM_FACETS)
    order = ("peter", "andrew", "luke", "john", "philip", "matthew", "paul", "luke", "andrew", "john", "matthew", "philip")
    for k in range(-1, DRUM_FACETS + 1):
        w.picture(order[k % 12], (k - DRUM_FACETS / 2) * side, 14.25, 3.15)
    new("dome").picture("dome", 0.0, -4.62, 9.24)
    # main apse: marble, five bishops and saints beside the lights (F39), a border under the Virgin
    n_side = 2 * APSE_R * math.sin(math.pi / (2 * APSE_FACETS))
    w = new("apse")
    BM.marble(w, 3.3, shift=0.0, z0=BEMA_Z)
    w.strip("line", 3.32).strip("vine", APSE_SPRING - 0.42)
    for k, n in zip((0, 1, 2, 6, 7, 8), ("bishop5", "bishop4", "bishop3", "bishop2", "bishop1", "bishop4")):
        w.picture(n, -(k + 0.5) * n_side, 3.6, 2.85)
    w = new("side_apse")
    BM.marble(w, 4.3)
    w.strip("line", 4.4).strip("vine", SIDE_APSE_SPRING - 0.4)
    w = new("arch_side")
    BM.marble(w, SIDE_APSE_SPRING, first=3.6)
    w = new("arch_main")
    BM.marble(w, APSE_SPRING, first=4.4)
    new("conch_s").picture("archangel", 0.0, 0.12, width=2.9)
    new("conch_n").picture("archangel", 0.0, 0.12, width=2.9)
    # narthex: lower marble, then the Crucifixion and the Anastasis with Christ over the door between (F33)
    for key in ("nar_east", "nar_west", "nar_end"):
        w = new(key)
        BM.marble(w, 3.3 if key == "nar_east" else NARTHEX_SPRING - 0.4)
    w = W["nar_east"].strip("line", 3.32)
    w.picture("christ", 0.0, 4.6, 2.1).picture("crucifixion", 7.5, 3.6, 2.9).picture("anastasis", -7.5, 3.6, 2.9)
    new("nar_vault")
    for y in (0.0, 7.5, -7.5):
        W["nar_vault"].picture("mark" if y == 0 else "james", X0 + NARTHEX_D / 2, y - 0.75, 1.5)
    new("gold")
    new("white", "white")
    return W


def _faced():
    """classify() of wallpaint.paint for the plaster and the gold: which surface an inside face is on. The
    gold's hidden backs give None and keep the plain gold."""
    W = _walls_faced()
    e = 0.05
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

    def plan(p):
        return (p[0], p[1])

    def flat(n):
        """The plane of the axes a face leans least against."""
        if abs(n[2]) > 0.75:
            return plan
        return north if abs(n[1]) > abs(n[0]) else west

    def arc(p):
        return HALF_C * math.asin(max(0.0, min(1.0, (p[2] - PIER_TOP) / HALF_C)))

    def classify(c, n):
        x, y, z = c
        rho = math.hypot(x - CX, y)
        if x > XA + 0.02:  # the apses
            for ym, r, facets, spring, wall, conch in ((0.0, APSE_R, APSE_FACETS, APSE_SPRING, "apse", None),
                                                       (SIDE_APSE_Y, SIDE_APSE_R, SIDE_APSE_FACETS, SIDE_APSE_SPRING, "side_apse", "conch_n"),
                                                       (-SIDE_APSE_Y, SIDE_APSE_R, SIDE_APSE_FACETS, SIDE_APSE_SPRING, "side_apse", "conch_s")):
                d = math.hypot(x - XA, y - ym)
                if d > r + 0.6:
                    continue
                if z > spring and abs(n[2]) > 0.05 or z > spring + 0.3:
                    if conch and n[0] < -0.03 and math.hypot(d, z - spring) < r + 0.1:
                        return (conch, W[conch], lambda p: (-(p[1] - ym), p[2] - spring))
                    return None
                side = math.pi / facets
                k = min(facets - 1, max(0, int((math.atan2(y - ym, x - XA) + math.pi / 2) / side)))
                a = -math.pi / 2 + (k + 0.5) * side
                if n[0] * math.cos(a) + n[1] * math.sin(a) > -0.99:
                    return ("reveal", W["white"], flat(n))
                ln = 2 * r * math.sin(side / 2)
                return (f"{wall}{ym}", W[wall], lambda p: (-(k + 0.5) * ln + (p[0] - XA) * math.sin(a) - (p[1] - ym) * math.cos(a), p[2]))
            return None
        if z > VAULT_CROWN + 0.01 and rho < drum_r + 0.5:
            if z > DRUM_Z1 - 0.01:
                out = (n[0] * (x - CX) + n[1] * y + n[2] * (z - DRUM_Z1)) > 0
                return None if out else ("dome", W["dome"], lambda p: (-p[1], CX - p[0]))  # upright for who enters from the west
            inward = (n[0] * (x - CX) + n[1] * y) / max(rho, 1e-9)
            if z < DRUM_Z0:
                return ("drum_base", W["drum_base"], ring_base(c)) if inward < -0.97 else None
            return ("drum", W["drum"], ring_drum(c)) if inward < -0.93 else ("reveal", W["white"], flat(n))
        if x < X_NAR_E + e:  # the narthex
            if n[0] < -0.99 and abs(x - X_NAR_E) < e:
                return ("nar_east", W["nar_east"], east)
            if n[0] > 0.99 and abs(x - X0) < e:
                return ("nar_west", W["nar_west"], west)
            if abs(abs(y) - Y_IN) < e and abs(n[1]) > 0.99 and x > X0:
                return (f"nar_end{y:.0f}", W["nar_end"], north if y > 0 else south)
            if x < X0 - e:
                return ("reveal", W["white"], flat(n))
            if z > NARTHEX_SPRING - e:
                return ("nar_vault", W["nar_vault"], plan) if n[2] < -0.05 else None
            return ("reveal", W["white"], flat(n))
        if x < X_NAOS - e:
            return ("reveal", W["white"], flat(n))
        if abs(x - X_NAOS) < e and n[0] > 0.99:
            return ("west", W["west"], west)
        if abs(x - X_EAST) < e and n[0] < -0.99:
            return ("east", W["east"], east)
        if abs(y - Y_IN) < e and n[1] < -0.99:
            return ("north", W["north"], north)
        if abs(y + Y_IN) < e and n[1] > 0.99:
            return ("south", W["south"], south)
        if x > X_EAST + e:  # the arches into the apses
            if abs(n[2]) > 0.02:
                return ("soffit", W["gold"], north if abs(n[1]) > abs(n[2]) else plan)
            return (f"arch{y:.1f}", W["arch_main" if abs(y) < Y_P1 else "arch_side"], north if n[1] < 0 else south) if abs(n[1]) > 0.99 else None
        if abs(y) > Y_IN + e:
            return ("reveal", W["white"], flat(n))
        # the walls over the corner-bay arches run up behind the vaults: their middles lie above the piers
        over_arch = ((abs(n[1]) > 0.99 and abs(abs(y) - Y_P0) < e and n[1] * y < 0 and abs(x - CX) > HALF_C)
                     or (abs(n[0]) > 0.99 and abs(abs(x - CX) - HALF_C) < e and n[0] * (x - CX) < 0 and abs(y) > HALF_C))
        if z > PIER_TOP - 0.01 and not over_arch:
            along_x = abs(n[0]) < 1e-6 and abs(y) < HALF_C + 0.02 and abs(x - CX) > HALF_C - 0.02
            along_y = abs(n[1]) < 1e-6 and abs(x - CX) < HALF_C + 0.02 and abs(y) > HALF_C - 0.02
            # the vaults' and arches' inner faces look at the axis, their hidden backs away from it
            if along_x and math.hypot(y, z - PIER_TOP) < HALF_C + 0.05 and n[1] * y + n[2] * (z - PIER_TOP) < 0:
                key = f"vault_{'w' if x < CX else 'e'}_{'n' if y > 0 else 's'}"
                return (key, W[key], (lambda p: (p[0], arc(p))) if y > 0 else (lambda p: (-p[0], arc(p))))
            if along_y and math.hypot(x - CX, z - PIER_TOP) < HALF_C + 0.05 and n[0] * (x - CX) + n[2] * (z - PIER_TOP) < 0:
                key = f"vault_{'n' if y > 0 else 's'}_{'w' if x < CX else 'e'}"
                return (key, W[key], (lambda p: (p[1], arc(p))) if x < CX else (lambda p: (-p[1], arc(p))))
            if abs(x - CX) < HALF_C and abs(y) < HALF_C and n[2] < 0.05 and n[0] * (x - CX) + n[1] * y < 0:
                sx, sy = (1 if x > CX else -1), (1 if y > 0 else -1)
                k = {(1, 1): 0, (-1, 1): 1, (-1, -1): 2, (1, -1): 3}[(sx, sy)]
                return (f"pendentive{k}", W[f"pendentive{k}"], lambda p: (((p[0] - CX) * sy - p[1] * sx) * math.sqrt(0.5), p[2]))
            return None
        if abs(n[2]) > 0.05:
            if abs(y) > Y_P1 - e and abs(x - CX) > HALF_C + PIER_W - e and z > CORNER_SPRING - e:
                return ("corner_vault", W["corner_vault"], plan) if n[2] < 0 else None
            return ("soffit", W["gold"], flat(n)) if n[2] < 0 else None
        if n[1] > 0.99:
            return (f"pier_s{y:.1f}", W["pier_s"], south)
        if n[1] < -0.99:
            return (f"pier_n{y:.1f}", W["pier_n"], north)
        if n[0] > 0.99:
            return (f"pier_w{x:.1f}", W["pier_w"], west)
        if n[0] < -0.99:
            return (f"pier_e{x:.1f}", W["pier_e"], east)
        return ("reveal", W["white"], flat(n))
    return classify


def _dome_uv(m):
    """Per-corner uvs for the main apse's half dome: its image (byzantine_apse.py) is one picture for
    the whole dome, not a tile, projected from the middle of the naos onto the chord plane
    (byzantine_apse.uv). A 2 m box tiling repeated the picture and cut it where the projection axis
    changed."""
    uvs = [[byzantine_apse.uv(m.verts[k][0] - XA, m.verts[k][1], m.verts[k][2] - APSE_SPRING) for k in f]
           for f in m.faces]
    return replace(m, uvs=uvs)


# night: lanterns on the narthex wall beside the door (wall face x, y off the axis, flame height)
NIGHT_LANTERNS = ((-X0, 3.2, 2.8),)


def build():
    c = compose()
    c.night_lanterns(*NIGHT_LANTERNS)
    meshes = [m if m.uvs is not None else _dome_uv(m) if m.material == MOSAIC_APSE else box_uv(m, 2.0)
              for m in c.meshes]  # icons keep their atlas uvs
    rooms = [b for b in c.interiors if b not in (DRUM_BOX, APSE_BOX, *PASSAGE_BOXES)]
    c.meshes = interior_split(meshes, c.interiors, {BRICK: PLASTER}, inside=_plastered(rooms))
    classify = _faced()
    for source in (PLASTER, MOSAIC_GOLD):
        c.meshes = BM.MOSAIC.paint(c.meshes, source, classify)
    return c
