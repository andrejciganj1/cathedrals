"""Romanesque cathedral, c. 1100 (idealised; trial, not a registered period): Speyer's size, 134 m long.
Groin-vaulted nave and aisles, a raised east part (crossing, transept, choir, apse) over a crypt one
walks through, two pairs of towers and an octagonal crossing tower.
Design: docs/superpowers/specs/2026-12-24-romanesque-cathedral-design.md.

Blender axes, metres; origin at the centre of the west door threshold ON THE OUTSIDE GROUND: the crypt
floor is at z 0, the nave floor at NAVE_Z, the choir floor at CHOIR_Z. The north half is built once and
mirrored to the south. The apse above the crypt is the abbey church's (romanesque._apse), 1.4 times larger.
"""
from __future__ import annotations

import math

import furnish
import kit
import romanesque_paint as rp
import romanesque_relief as rr
from church import (Church, extrude, interior_split, place, placed_wall)
from churches import romanesque as abbey
from geom import Mesh, box_uv, face_normal, merge, mirror_y, rotate_z, translate
from kit import Opening

STONE, PIER, PLASTER, LIMEWASH = abbey.STONE, abbey.PIER, abbey.PLASTER, abbey.LIMEWASH
FLAG, TILE = "floor_flag", "roof_tile"
RED, YELLOW = "limewash_red", "plaster_pale_yellow"  # the crypt's transverse arches

# --- levels ---
RISER = 0.22
NAVE_Z = 9 * RISER  # 1.98
CHOIR_Z = NAVE_Z + 17 * RISER  # 5.72
SLAB = 0.3  # floor slab over the crypt
OVER = CHOIR_Z - SLAB  # things on the choir floor block nobody below this height
WALL_TOP = 36.0
SPRING, CROWN = 28.0, 35.0  # nave, transept and choir vaults

# --- plan ---
HALF = 7.0  # clear half width of nave and choir
Y_W = 9.5  # outer face of the nave wall
Y_AI, Y_AO = 16.5, 18.0  # aisle wall
BAY, BAYS = 6.5, 12
X_NAVE, X_CROSS, X_CHOIR, X_APSE = 16.0, 94.0, 108.0, 121.0
WALL = 2.5
Y_T = 23.0  # transept arm, inner end
X_TW, X_TE = X_CROSS - WALL, X_CHOIR + WALL  # transept outer faces (91.5, 110.5)
X_PIT = X_CROSS - 9 * 0.3  # head of the crypt stairs (91.3)
X_STAIR = X_CROSS - 17 * 0.3  # foot of the choir stair (88.9)
PIT_Y = (11.5, 14.5)
STAIR_HALF = 4.0
PODIUM = 1.0  # thickness of the wall under the choir's west edge
DOOR_W, DOOR_H = 3.4, 6.4

EAVE, PITCH = 36.2, 0.65
RIDGE = EAVE + PITCH * Y_W
ROOF_T = 0.3
AISLE_HIGH, AISLE_SLOPE = 20.6, 0.33
AISLE_CROWN = NAVE_Z + 14.0
AISLE_SPRING = AISLE_CROWN - 3.75

ARCADE_W, ARCADE_SPRING = 3.9, 11.2
GIANT_W, GIANT_SPRING, GIANT_TOP = 4.7, 21.6, 25.0
CLERESTORY = (1.9, 5.2, 26.4)  # width, height, sill
AISLE_WIN = (1.4, 3.6, 7.0)

# --- crypt ---
C_SPRING, C_RISE = 2.7, 2.3
C_SHAFT = 0.34
C_WIN = (1.0, 1.9, 1.9)
ARM_Y = [9.0, 14.9, 18.95, Y_T]  # bays of a crypt arm: the first takes the whole stair opening

SCALE = HALF / abbey.APSE_R  # 1.4: the abbey apse's wall of 1.8 m becomes 2.52 m
WEST_TOWER = (0.0, 8.5, 9.5, 18.0)
EAST_TOWER = (110.5, 119.0, 9.5, 18.0)
TOWER_WEST_TOP, TOWER_EAST_TOP = 66.0, 71.0


def aisle_roof(y):
    return AISLE_HIGH - AISLE_SLOPE * (y - Y_W)


class _Part(abbey._Half):
    """Half-church parts; `up` adds something standing on the floor over the crypt."""

    def up(self, m, collide=True):
        self.add(m, collide=False)
        if collide:
            xs, ys, zs = zip(*m.verts)
            self.colliders.append((min(xs), max(xs), min(ys), max(ys), max(zs), OVER))

    def solid(self, m, top=None):
        """A mesh with its footprint as a ground-based collider."""
        self.add(m, collide=False)
        xs, ys, zs = zip(*m.verts)
        box = (min(xs), max(xs), min(ys), max(ys))
        self.colliders.append(box if top == math.inf else (*box, max(zs) if top is None else top))


def _windows(part, name, size, z0, mids, thickness, deg, origin, splay=0.3):
    """Clear windows (inner face "front") at the positions `mids` along a wall; returns the openings."""
    ops = []
    for u in mids:
        op, win, pane = abbey._window(f"{name}-{len(part.windows)}", size, z0, u, thickness, deg, origin,
                                      "front", 0, splay=splay)
        part.windows.append(win)
        part.add(pane, collide=False)
        ops.append(op)
    return ops


def _wall(part, length, z0, z1, t, ops, deg, xy, bottom=None, material=STONE):
    """A wall from z0 to z1 with its footprint (split at doors) as colliders; `bottom`: free to pass below."""
    m, fps = placed_wall(length, z1 - z0, t, ops, material, deg, (xy[0], xy[1], z0))
    part.add(m, collide=False)
    part.colliders.extend(fp if bottom is None else (*fp, z1, bottom) for fp in fps)
    return m


def arch_band(span, rise, width, depth, n=14):
    """Transverse arch along y (|y| <= span / 2, springing at z 0) under an elliptical vault edge:
    blocks of two colours by turns, x 0..width. Returns [red, yellow]."""
    def pt(k, d):
        a = math.pi * k / n
        return ((span / 2 - d) * math.cos(a), (rise - d) * math.sin(a))
    out = {RED: [], YELLOW: []}
    for k in range(n):
        poly = [pt(k, depth), pt(k, -0.04), pt(k + 1, -0.04), pt(k + 1, depth)]
        out[RED if k % 2 else YELLOW].append(extrude(poly, "x", 0.0, width, RED if k % 2 else YELLOW))
    return [merge(v) for v in out.values()]


def underside(m):
    """The faces of a vault shell that look down. The upper side lies in a sealed attic or under a floor, but
    partly inside an interior box, so it would take a third of the baked light for nobody."""
    keep = [i for i in range(len(m.faces)) if face_normal(m, i)[2] < -1e-6]
    return Mesh(m.verts, [m.faces[i] for i in keep], m.material, m.tag)


def roof_skin(m):
    """A roof slab without the side that looks down into the sealed attic (no baked light for nobody)."""
    keep = [i for i in range(len(m.faces)) if face_normal(m, i)[2] > -0.5]
    return Mesh(m.verts, [m.faces[i] for i in keep], m.material, m.tag)


def gable_roof(x0, x1, y0, y1, z_eave, z_ridge, overhang, material):
    """kit.gable_roof as a skin, with the undersides of its overhangs, which are seen from the ground."""
    roof = roof_skin(kit.gable_roof(x0, x1, y0, y1, z_eave, z_ridge, overhang, material))
    zo = z_eave - overhang * (z_ridge - z_eave) / ((y1 - y0) / 2)
    lo, ym = z_eave - ROOF_T, (y0 + y1) / 2
    parts = [roof]
    for y, s in ((y0, -1), (y1, 1)):
        yo, zl = y + s * overhang, zo - ROOF_T
        parts.append(extrude([(y, lo), (yo, zl), (yo, zl + 0.05), (y, lo + 0.05)], "x", x0, x1, material))
        verge = [(yo, zl), (ym, z_ridge - ROOF_T), (ym, z_ridge - ROOF_T + 0.05), (yo, zl + 0.05)]  # over the gable ends
        parts += [extrude(verge, "x", xa, xb, material) for xa, xb in ((x0 - overhang, x0), (x1, x1 + overhang))]
    return merge(parts)


def groin_vault(*args, **kw):
    return underside(kit.cross_vault(*args, **kw)[0])


def crypt_hall(part, x0, x1, nx, ys):
    """Groin vaults on nx bays by the bays between `ys`, free columns between them, transverse arches along
    both ways, each on a column or on a pilaster against the wall."""
    dx = (x1 - x0) / nx
    xs = [x0 + i * dx for i in range(nx + 1)]
    w, d = 0.42, 0.16
    for ya, yb in zip(ys, ys[1:]):
        for i in range(nx):
            part.add(translate(groin_vault(yb - ya, dx, C_RISE, "round", PLASTER, n=10), xs[i], (ya + yb) / 2, C_SPRING), collide=False)
            if i:
                for m in arch_band(yb - ya, C_RISE, w, d):
                    part.add(translate(m, xs[i] - w / 2, (ya + yb) / 2, C_SPRING), collide=False)
    for y in ys[1:-1]:
        for i in range(nx):
            for m in arch_band(dx, C_RISE, w, d):
                part.add(place(translate(m, -w / 2, 0, 0), 90, (xs[i] + dx / 2, y, C_SPRING)), collide=False)
        for x in xs[1:-1]:
            crypt_column(part, x, y)
        for x, s in ((x0, 1), (x1, -1)):
            crypt_respond(part, x, y, s, 0)
    for x in xs[1:-1]:
        for y, s in ((ys[0], 1), (ys[-1], -1)):
            crypt_respond(part, x, y, 0, s)


def even(a, b, n):
    return [a + (b - a) * k / n for k in range(n + 1)]


def crypt_respond(part, x, y, sx, sy):
    """A pilaster against a crypt wall at (x, y); (sx, sy) points into the room."""
    for half, out, za, zb in ((0.33, 0.3, 0.0, 0.18), (0.25, 0.22, 0.18, C_SPRING - 0.17), (0.33, 0.3, C_SPRING - 0.17, C_SPRING + 0.03)):
        xa, xb = sorted((x - 0.05 * sx, x + out * sx)) if sx else (x - half, x + half)
        ya, yb = sorted((y - 0.05 * sy, y + out * sy)) if sy else (y - half, y + half)
        part.add(kit.box(xa, xb, ya, yb, za, zb, PIER), collide=False)
        if za == 0.0:
            part.colliders.append((xa, xb, ya, yb, OVER))


def crypt_column(part, x, y):
    r = C_SHAFT
    part.add(kit.box(x - 0.48, x + 0.48, y - 0.48, y + 0.48, 0, 0.18, PIER), collide=False)
    part.add(kit.lathe([(0, 0.18), (0.46, 0.18), (0.46, 0.28), (r, 0.42), (r, C_SPRING - 0.6), (0, C_SPRING - 0.6)],
                       16, PIER, center=(x, y)), collide=False)
    part.add(abbey._cushion(x, y, r + 0.02, 0.44, 0.44, C_SPRING - 0.7, C_SPRING - 0.16), collide=False)
    part.add(kit.box(x - 0.5, x + 0.5, y - 0.5, y + 0.5, C_SPRING - 0.17, C_SPRING + 0.03, PIER), collide=False)
    part.add(kit.box(x - 0.22, x + 0.22, y - 0.22, y + 0.22, C_SPRING, C_SPRING + 0.75, PLASTER), collide=False)  # the arches' common foot
    part.colliders.append((x - 0.45, x + 0.45, y - 0.45, y + 0.45, OVER))


def arches(y0, y1, count, z0, spring, z1, x_face, width, proud=0.18, n=6):
    """A row of `count` blind arches as one flat strip on a -x wall face, open at the foot: a Lombard band
    when low, a blind arcade when tall. Far fewer triangles than romanesque_relief's turned pieces, for
    bands seen from afar."""
    pitch = (y1 - y0) / count
    ops = [Opening((k + 0.5) * pitch - width / 2, width, 0, spring - z0, "round") for k in range(count)]
    return placed_wall(y1 - y0, z1 - z0, proud + rr.EMBED, ops, PIER, -90, (x_face - proud, y1, z0), n=n)[0]


def lombard(y0, y1, z, x_face, proud=0.17):
    """Lombard band with its top at z, arches about 0.95 m apart."""
    n = max(2, round((y1 - y0) / 0.95))
    return arches(y0, y1, n, z - 0.85, z - 0.6, z, x_face, (y1 - y0) / n - 0.17, proud)


def _around(relief, box, deg):
    """A relief built for the box's west (-x) face, turned to another face of a square box."""
    x0, x1, y0, y1 = box
    return rr._around_center(relief, (x0 + x1) / 2, (y0 + y1) / 2, deg)


def tower(part, box, levels, open_from, cap_z, tag, inner):
    """Square tower: storeys between `levels`, solid below levels[open_from], hollow with paired openings
    above it; pilasters, Lombard bands and string courses, on the faces `inner` (degrees from
    west: 90 is the south face) only above the solid part."""
    x0, x1, y0, y1 = box
    side, t = x1 - x0, 1.1
    solid = levels[open_from]
    part.solid(kit.box(x0, x1, y0, y1, 0, solid, STONE, tag=tag), top=math.inf)
    for a, b in zip(levels[open_from:], levels[open_from + 1:]):
        h = b - a

        def ops(length):
            return [Opening(length / 2 + s * 1.15 - 0.7, 1.4, 1.2, h - 2.4, "round") for s in (-1, 1)]
        for deg, o, length in ((0, (x0, y0, a), side), (0, (x0, y1 - t, a), side), (90, (x0 + t, y0 + t, a), side - 2 * t),
                               (90, (x1, y0 + t, a), side - 2 * t)):
            m, _ = placed_wall(length, h, t, ops(length), STONE, deg, o)
            m.tag = tag
            part.add(m, collide=False)
        part.add(kit.box(x0 + 0.5, x1 - 0.5, y0 + 0.5, y1 - 0.5, a - 0.2, a + 0.1, STONE), collide=False)
    for deg in (0, 90, 180, 270):
        dz = 0.01 if deg in (90, 270) else 0.0
        parts = []
        for k, (a, b) in enumerate(zip(levels, levels[1:])):
            if deg in inner and k < open_from:
                continue  # built against the church
            for ya, yb in ((y0 + 0.05, y0 + 0.75), (y1 - 0.75, y1 - 0.05)):
                parts.append(rr.pilaster_strip(ya, yb, a + 0.02, b - 0.2, x0, PIER, proud=0.18))
            parts.append(lombard(y0 + 0.7, y1 - 0.7, b - 0.05 + dz, x0))
            parts.append(rr.gr.string_course(y0 - 0.05, y1 + 0.05, b - 0.06 + dz, x0, PIER, proud=0.26, height=0.4))
            if k < open_from and k:
                parts.append(arches(y0 + 0.7, y1 - 0.7, 3, a + 0.4, b - 2.6, b - 0.8, x0, 1.7, 0.14, n=12))
        if deg not in inner:
            parts.append(rr.gr.plinth(y0 - 0.05, y1 + 0.05, x0, PIER, proud=0.3, height=0.9 + dz))
        part.add(_around(merge(parts, PIER), box, deg), collide=False)
    cap = translate(kit.spire(side / 2 + 0.35, cap_z - levels[-1], TILE, sides=4), (x0 + x1) / 2, (y0 + y1) / 2, levels[-1])
    cap.tag = tag
    part.add(cap, collide=False)


def side_relief(x0, x1, y, z0, z1, band_z, pitch, at=None):
    """Pilaster strips and a Lombard band on a wall face looking to +y between x0 and x1, every
    `pitch` or at the positions `at`."""
    n = max(1, round((x1 - x0) / pitch))
    # built for a -x face along y, turned so that local -x faces +y: (x, y) -> (y, -x)
    parts = [lombard(x0, x1, band_z, -y)]
    for c in at or even(x0, x1, n):
        a, b = max(x0, c - 0.4), min(x1, c + 0.4)
        parts.append(rr.pilaster_strip(a, b, z0, z1, -y, PIER, proud=0.2))
    return rotate_z(merge(parts, PIER), -90)


def gallery_relief(x0, x1, y, z):
    """The dwarf gallery under the eaves as a relief arcade, on a face looking to +y."""
    return rotate_z(rr.relief_arcade(x0, x1, max(2, round((x1 - x0) / 1.15)), z, z + 0.3, z + 1.7, z + 2.6, -y, PIER,
                                     opening=0.85, proud=0.2, n=6), -90)


# --- the parts ---

def _west(p):
    """North half of the west block: tower, vestibule wall and what stands behind the tower."""
    tower(p, WEST_TOWER, (0.0, 12.0, 24.0, 36.0, 44.5, 53.0), 3, TOWER_WEST_TOP, "west-towers", (90, 180))
    _wall(p, X_NAVE - WALL, 0, WALL_TOP, WALL, [], 0, (WALL, HALF))  # the west wall owns the corner
    sec = [(Y_W, 0.0), (Y_AO, 0.0), (Y_AO, aisle_roof(Y_AO) - 0.15), (Y_W, aisle_roof(Y_W) - 0.15)]
    p.solid(extrude(sec, "x", WEST_TOWER[1], X_NAVE, STONE), top=math.inf)


def _nave(p):
    length = BAY * BAYS
    mids = [(i + 0.5) * BAY for i in range(BAYS)]
    # arcade wall: the piers are what the openings leave; the last bay, beside the stairs, is closed
    ops = [Opening(u - ARCADE_W / 2, ARCADE_W, 0, ARCADE_SPRING - NAVE_Z, "round") for u in mids[:-1]]
    split = AISLE_CROWN + 0.3  # two pieces: under the aisle vault the outer face is indoors, over it outdoors
    m = _wall(p, length, NAVE_Z, split, Y_W - HALF - 0.4, ops, 0, (X_NAVE, HALF + 0.4))
    m.tag = "round-arch"
    _wall(p, length, split, GIANT_TOP, Y_W - HALF - 0.4, [], 0, (X_NAVE, HALF + 0.4), bottom=split)
    for u in mids[:-1]:
        for s in (-1, 1):
            x = X_NAVE + u + s * ARCADE_W / 2
            p.add(kit.box(x - 0.12, x + 0.12, HALF + 0.3, Y_W + 0.1, ARCADE_SPRING - 0.4, ARCADE_SPRING - 0.02, PIER), collide=False)
    # the giant blind arcade in front of it, one arch a bay
    ops = [Opening(u - GIANT_W / 2, GIANT_W, 0, GIANT_SPRING - NAVE_Z, "round") for u in mids]
    _wall(p, length, NAVE_Z, GIANT_TOP, 0.45, ops, 0, (X_NAVE, HALF))
    ops = _windows(p, "clerestory-n", CLERESTORY, GIANT_TOP, mids, WALL, 0, (X_NAVE, HALF, GIANT_TOP))
    _wall(p, length, GIANT_TOP, WALL_TOP, WALL, ops, 0, (X_NAVE, HALF), bottom=GIANT_TOP)
    p.add(kit.box(X_NAVE, X_CROSS, HALF - 0.14, HALF + 0.05, GIANT_TOP - 0.25, GIANT_TOP + 0.1, PIER), collide=False)
    p.add(gallery_relief(X_NAVE, X_TW, Y_W, WALL_TOP - 3.2), collide=False)
    p.add(side_relief(X_NAVE, X_TW, Y_W, aisle_roof(Y_W) - 0.4, WALL_TOP - 3.2, WALL_TOP - 3.25, BAY), collide=False)
    # painted ornament band over the arcade arches
    for u in mids:
        a = X_NAVE + u - GIANT_W / 2
        p.add(rp.wall_panel("frieze", a, a + GIANT_W, 14.2, 14.9, HALF + 0.4), collide=False)
    # shafts of the strong piers, up to the transverse arches
    for k in range(2, BAYS, 2):
        x = X_NAVE + k * BAY
        p.solid(kit.box(x - 0.7, x + 0.7, HALF - 0.7, HALF + 0.05, NAVE_Z, NAVE_Z + 0.5, PIER))
        p.add(kit.lathe([(0, NAVE_Z + 0.5), (0.5, NAVE_Z + 0.5), (0.5, SPRING - 1.1), (0, SPRING - 1.1)], 16, PIER,
                        center=(x, HALF - 0.1)), collide=False)
        p.colliders.append((x - 0.5, x + 0.5, HALF - 0.6, HALF, SPRING))
        p.add(abbey._cushion(x, HALF - 0.1, 0.5, 0.66, 0.6, SPRING - 1.12, SPRING - 0.3), collide=False)
        p.add(kit.box(x - 0.72, x + 0.72, HALF - 0.75, HALF + 0.05, SPRING - 0.32, SPRING, PIER), collide=False)


def _aisle(p):
    length = X_TW - X_NAVE
    mids = [(i + 0.5) * BAY for i in range(BAYS - 1)]
    ops = _windows(p, "aisle-n", AISLE_WIN, 0.0, mids, Y_AO - Y_AI, 0, (X_NAVE, Y_AI, 0.0), splay=0.35)
    top = aisle_roof(Y_AO) - 0.15
    _wall(p, length, 0, top, Y_AO - Y_AI, ops, 0, (X_NAVE, Y_AI))
    p.add(side_relief(X_NAVE, X_TW, Y_AO, 0.0, top - 0.1, top - 0.1, BAY), collide=False)
    for k in range(1, BAYS):
        x = X_NAVE + k * BAY
        p.solid(kit.box(x - 0.5, x + 0.5, Y_AI - 0.35, Y_AI + 0.05, NAVE_Z, AISLE_SPRING, PIER))
        p.solid(kit.box(x - 0.5, x + 0.5, Y_W - 0.05, Y_W + 0.35, NAVE_Z, AISLE_SPRING, PIER))
    for i in range(BAYS):
        bay = BAY if i < BAYS - 1 else X_TW - X_NAVE - i * BAY
        shell = groin_vault(Y_AI - Y_W, bay, AISLE_CROWN - AISLE_SPRING, "round", STONE, n=16)
        shell = translate(shell, X_NAVE + i * BAY, (Y_W + Y_AI) / 2, AISLE_SPRING)
        shell.tag = "groin-vault"
        p.add(shell, collide=False)
    ya, yb = Y_W - 0.2, Y_AO + 0.4
    slab = [(ya, aisle_roof(ya)), (yb, aisle_roof(yb)), (yb, aisle_roof(yb) - ROOF_T), (ya, aisle_roof(ya) - ROOF_T)]
    p.add(roof_skin(extrude(slab, "x", WEST_TOWER[1], X_TW + 0.1, TILE)), collide=False)
    yc = Y_AO - 0.05
    eave = [(yc, aisle_roof(yc) - ROOF_T), (yb, aisle_roof(yb) - ROOF_T), (yb, aisle_roof(yb) - 0.25), (yc, aisle_roof(yc) - 0.25)]
    p.add(extrude(eave, "x", WEST_TOWER[1], X_TW + 0.1, TILE), collide=False)
    for i in range(BAYS - 1):  # drapery painted at the foot of the aisle wall, a bench below it
        a, b = X_NAVE + i * BAY + (0.5 if i else 0.0), X_NAVE + (i + 1) * BAY - 0.5
        p.add(rp.wall_panel("drapery", a, b, NAVE_Z + 1.0, NAVE_Z + 2.7, Y_AI), collide=False)
        p.solid(translate(furnish.wall_bench(b - a), a, Y_AI - furnish.wall_bench_depth(), NAVE_Z))


def _stairs(p):
    """Floors west of the crossing, the pit of the crypt stair and half of the choir stair."""
    def floor(x0, x1, y0, y1, z=NAVE_Z, bottom=0.0):
        p.solid(kit.box(x0, x1, y0, y1, bottom, z, FLAG))
    floor(X_PIT, X_CROSS, Y_W, PIT_Y[0])
    floor(X_PIT, X_CROSS, PIT_Y[1], Y_AI)
    for k in range(1, 9):  # the ninth step down is the crypt floor
        floor(X_PIT + (k - 1) * 0.3, X_PIT + k * 0.3, *PIT_Y, z=NAVE_Z - k * RISER, bottom=-0.3)
    for y0, y1 in ((PIT_Y[0] - 0.2, PIT_Y[0]), (PIT_Y[1], PIT_Y[1] + 0.2)):
        p.solid(kit.box(X_PIT, X_CROSS, y0, y1, NAVE_Z, NAVE_Z + 1.0, PIER))
    for k in range(1, 18):  # balustrade of the choir stair
        x = X_STAIR + (k - 1) * 0.3
        p.solid(kit.box(x, x + 0.3, STAIR_HALF, STAIR_HALF + 0.25, NAVE_Z, NAVE_Z + k * RISER + 0.9, PIER))
    # wall under the choir's west edge, with the crypt door; parapets on it
    door = Opening(PIT_Y[0], PIT_Y[1] - PIT_Y[0], 0, 2.7, "round")
    m, fps = placed_wall(Y_T, OVER, PODIUM, [door], STONE, 90, (X_CROSS + PODIUM, 0.0, 0.0))
    p.add(m, collide=False)
    p.colliders.extend((*f, OVER) for f in fps)
    for y0, y1 in ((STAIR_HALF, HALF), (Y_W, Y_AI)):
        p.up(kit.box(X_CROSS, X_CROSS + 0.3, y0, y1, CHOIR_Z, CHOIR_Z + 1.0, PIER))
    a = furnish.altar("block", X_CROSS - 0.95, X_CROSS - 0.1, 9.75, 11.05, NAVE_Z + 1.05)
    for m in a:  # the aisle altar, standing on the nave floor
        p.solid(Mesh([(x, y, max(z, NAVE_Z)) for x, y, z in m.verts], m.faces, m.material))


def _transept(p):
    w, h = 2.0, 6.0
    # west wall: the aisle's arch, a window over the aisle roof and one beside it
    o = (X_CROSS, Y_W, NAVE_Z)
    ops = [Opening(0.5, 6.4, 0, 10.8 - NAVE_Z, "round")]
    ops += _windows(p, "transept-n-w", (w, h, 24.4), NAVE_Z, [6.75], WALL, 90, o)
    ops += _windows(p, "transept-n-w", (1.6, 4.2, 10.0), NAVE_Z, [11.3], WALL, 90, o)
    _wall(p, Y_T - Y_W, NAVE_Z, WALL_TOP, WALL, ops, 90, (X_CROSS, Y_W))
    # the wall's west face is indoors under the aisle vault and outdoors over it: plaster on a skin of its own
    m, _ = placed_wall(Y_AI - Y_W, AISLE_CROWN - NAVE_Z, 0.04, [Opening(0.5, 6.4, 0, 10.8 - NAVE_Z, "round")], STONE, 90, (X_TW, *o[1:]))
    p.add(m, collide=False)
    p.solid(kit.box(X_TW, X_CROSS, Y_AI, Y_T, 0, NAVE_Z, STONE))
    # end wall and east wall, down to the crypt
    o = (X_TW, Y_T, 0.0)
    ops = _windows(p, "transept-n-crypt", C_WIN, 0, [X_CROSS + PODIUM + 13 / 6 - X_TW, 15 * 13 / 30 + 3.5, 13 * 5 / 6 + 3.5], WALL, 0, o)
    for sill, hh in ((9.4, 5.0), (24.4, h)):
        ops += _windows(p, "transept-n-n", (w, hh, sill), 0, [5.9, 13.1], WALL, 0, o)
    _wall(p, X_TE - X_TW, 0, WALL_TOP, WALL, ops, 0, (X_TW, Y_T))
    o = (X_CHOIR, Y_T, 0.0)
    ops = _windows(p, "transept-n-crypt", C_WIN, 0, [(Y_T - ARM_Y[-2]) / 2], WALL, -90, o)
    ops += _windows(p, "transept-n-e", (1.6, 4.4, 9.8), 0, [2.4], WALL, -90, o)
    ops += _windows(p, "transept-n-e", (1.6, 4.6, 24.4), 0, [2.4], WALL, -90, o)
    _wall(p, Y_T - Y_W, 0, WALL_TOP, WALL, ops, -90, (X_CHOIR, Y_T))
    vault = translate(groin_vault(Y_T - Y_W, X_CHOIR - X_CROSS, CROWN - SPRING, "round", STONE, n=20),
                      X_CROSS, (Y_T + Y_W) / 2, SPRING)
    p.add(vault, collide=False)
    # crossing: the arch into the arm
    ops = [Opening(0.6, 12.8, 0, SPRING - CHOIR_Z, "round")]
    _wall(p, X_CHOIR - X_CROSS, CHOIR_Z, WALL_TOP, WALL, ops, 0, (X_CROSS, HALF), bottom=OVER)
    for x0 in (X_CROSS, X_CHOIR - 0.6):
        p.add(kit.box(x0 - (0.0 if x0 == X_CROSS else 0.12), x0 + (0.72 if x0 == X_CROSS else 0.6), HALF - 0.1, Y_W + 0.1,
                      SPRING - 0.5, SPRING - 0.02, PIER), collide=False)
    # gable, roof, relief
    gable = [(X_TW, WALL_TOP), (X_TE, WALL_TOP), ((X_TW + X_TE) / 2, RIDGE - 0.15)]
    p.add(extrude(gable, "y", Y_T, Y_T + WALL, STONE), collide=False)
    mid = (X_TW + X_TE) / 2
    roof = gable_roof(8.8, Y_T + WALL, -Y_W, Y_W, EAVE, RIDGE, 0.4, TILE)
    p.add(place(roof, 90, (mid, 0, 0)), collide=False)
    p.add(gallery_relief(X_TW, X_TE, Y_T + WALL, WALL_TOP - 3.2), collide=False)
    p.add(side_relief(X_TW, X_TE, Y_T + WALL, 0.0, WALL_TOP - 3.2, WALL_TOP - 3.25, 6.33, at=(X_TW, 99.3, 102.7, X_TE)), collide=False)
    # side altar against the east wall of the arm
    for m in furnish.altar("block", X_CHOIR - 1.1, X_CHOIR - 0.1, 11.2, 13.2, 1.05, against="x1"):
        p.up(translate(m, 0, 0, CHOIR_Z))


def _choir(p):
    _wall(p, X_APSE - X_CHOIR, 0, WALL_TOP, WALL, [], 0, (X_CHOIR, HALF))
    tower(p, EAST_TOWER, (0.0, 12.0, 24.0, 36.0, 47.0, 57.5), 3, TOWER_EAST_TOP, "east-towers", (0, 90))
    for x0, x1 in ((X_CROSS - 2.0, X_CROSS), (X_CHOIR, X_CHOIR + 2.0), (X_APSE - 2.0, X_APSE)):  # responds
        m = kit.box(x0, x1, HALF - 0.6, HALF + 0.05, NAVE_Z if x1 <= X_CROSS else CHOIR_Z, SPRING - 0.9 if x0 < 115 else 17.6, PIER)
        p.solid(m) if x1 <= X_CROSS else p.up(m)
    # stalls of the canons: two rows a side, the back row a step higher
    x0, x1 = X_CROSS + 2.6, X_CHOIR - 3.0
    for y, z, desk in ((3.5, 0.0, True), (4.75, 0.2, False)):
        row = furnish.stall_row(x1 - x0, 13, 1.1, back_h=1.25 if desk else 2.6, desk=desk)
        p.up(place(row, 0, (x0, y, CHOIR_Z + z)))
    p.up(kit.box(x0, x1, 4.62, 5.9, CHOIR_Z, CHOIR_Z + 0.2, "wood_furniture"))


def _crypt_half(p):
    x0, x1 = X_CROSS + PODIUM, X_CHOIR
    crypt_hall(p, x0, x1, 3, ARM_Y)
    dx = (x1 - x0) / 3
    doors = [Opening((i + 0.5) * dx - 1.3, 2.6, 0, 2.4, "round") for i in range(3)]
    m, fps = placed_wall(x1 - x0, OVER, 1.5, doors, STONE, 0, (x0, 7.5, 0.0))
    p.add(m, collide=False)
    p.colliders.extend((*f, OVER) for f in fps)
    for ya, yb in zip(ARM_Y, ARM_Y[1:]):  # three altars against the arm's east wall
        y = (ya + yb) / 2
        for m in furnish.altar("block", X_CHOIR - 1.0, X_CHOIR - 0.1, y - 0.7, y + 0.7, 1.0, against="x1"):
            p.solid(m)
    p.up(kit.box(X_CROSS, X_CHOIR, 0.0, Y_T, OVER, CHOIR_Z, FLAG))
    p.up(kit.box(X_CHOIR, X_APSE - 2.5, 0.0, HALF, OVER, CHOIR_Z, FLAG))


def _middle(c):
    """What stands on the axis: west front, floors, vaults, crossing tower, crypt middle, furnishing."""
    p = _Part()
    # west steps and platform (the ninth rise is the platform itself)
    for k in range(1, 9):
        x = -3.5 + (k - 1) * 0.3
        p.solid(kit.box(x, x + 0.3, -5.0, 5.0, -0.3, k * RISER, STONE))
    p.solid(kit.box(-1.1, 0.0, -5.0, 5.0, -0.3, NAVE_Z, STONE))
    p.solid(kit.box(0.0, WALL, -Y_W, Y_W, 0, NAVE_Z, STONE))
    for x0, x1, y in ((WALL, X_NAVE, HALF), (X_NAVE, X_STAIR, Y_AI)):
        p.solid(kit.box(x0, x1, -y, y, 0, NAVE_Z, FLAG))
    for s in (-1, 1):
        ya, yb = sorted((s * STAIR_HALF, s * Y_W))
        p.solid(kit.box(X_STAIR, X_CROSS, ya, yb, 0, NAVE_Z, FLAG))
        ya, yb = sorted((s * Y_W, s * Y_AI))
        p.solid(kit.box(X_STAIR, X_PIT, ya, yb, 0, NAVE_Z, FLAG))
    for k in range(1, 18):
        x = X_STAIR + (k - 1) * 0.3
        p.solid(kit.box(x, x + 0.3, -STAIR_HALF, STAIR_HALF, 0, NAVE_Z + k * RISER, "altar"))

    # west wall with door and window; the wall between vestibule and nave, open below and above
    o = (WALL, -Y_W, NAVE_Z)
    door = Opening(Y_W - DOOR_W / 2, DOOR_W, 0, DOOR_H - DOOR_W / 2, "round")
    ops = [door] + _windows(p, "west", (3.0, 7.0, 23.0), NAVE_Z, [Y_W], WALL, 90, o, splay=0.5)
    _wall(p, 2 * Y_W, NAVE_Z, WALL_TOP, WALL, ops, 90, (WALL, -Y_W))
    ops = [Opening(HALF - 3.5, 7.0, 0, 7.2, "round"), Opening(HALF - 3.6, 7.2, 19.0, 25.6, "round")]
    _wall(p, 2 * HALF, NAVE_Z, WALL_TOP, WALL, ops, 90, (X_NAVE, -HALF))
    span = X_NAVE - 2 * WALL
    for z0, rise in ((NAVE_Z + 8.0, 5.0), (SPRING, 7.0)):
        p.add(translate(groin_vault(2 * HALF, span, rise, "round", STONE, n=16), WALL, 0, z0), collide=False)
    p.add(kit.box(WALL, X_NAVE - WALL, -HALF, HALF, 20.2, 20.6, FLAG), collide=False)
    relief, cols = rr.portal(DOOR_W, DOOR_H, 0.0, PIER)
    for m in relief:
        p.add(translate(m, 0, 0, NAVE_Z), collide=False)
    p.colliders.extend((*f[:4], NAVE_Z + f[4]) for f in cols)
    front = [rr.window_frame(3.0, 7.0, 23.0, 0.0, 0.0, PIER, proud=0.2),
             rr.round_blind_arcade(-8.4, 8.4, 9, 13.2, 18.0, 0.0, PIER, r=0.14, t=0.2, proud=0.2),
             rr.relief_arcade(-9.4, 9.4, 16, WALL_TOP - 3.2, WALL_TOP - 2.9, WALL_TOP - 1.5, WALL_TOP - 0.6, 0.0, PIER, opening=0.85, proud=0.2, n=6),
             rr.gable_lombard_band(Y_W, WALL_TOP, PITCH, 7, 0.0, PIER, proud=0.18)]
    front += [rr.gr.string_course(-Y_W, Y_W, z, 0.0, PIER, proud=0.24, height=0.36) for z in (12.2, 20.6, 32.2)]
    p.add(merge(front, PIER), collide=False)

    # main vaults, transverse arches
    for k in range(6):
        v = translate(groin_vault(2 * HALF, 2 * BAY, CROWN - SPRING, "round", STONE, n=20), X_NAVE + 2 * k * BAY, 0, SPRING)
        v.tag = "nave-vault"
        p.add(v, collide=False)
        if k:
            for m in arch_band(2 * HALF + 0.08, CROWN - SPRING + 0.04, 1.2, 0.6, n=26):
                p.add(translate(m, X_NAVE + 2 * k * BAY - 0.6, 0, SPRING), collide=False)
    p.add(translate(groin_vault(2 * HALF, X_APSE - X_CHOIR - 2.0, CROWN - SPRING, "round", STONE, n=20), X_CHOIR + 2.0, 0, SPRING), collide=False)
    # crossing: arches to nave and choir, squinches, drum, dome
    for x in (X_CROSS, X_CHOIR + 2.0):
        m, _ = placed_wall(2 * HALF, WALL_TOP - SPRING + 0.9, 2.0, [Opening(0.6, 12.8, 0, 0.9, "round")], STONE, 90, (x, -HALF, SPRING - 0.9))
        p.add(m, collide=False)
    crossing_tower(p)
    # east wall over the apse arch
    z = 17.6
    m, _ = placed_wall(2 * HALF, WALL_TOP - z, 2.0, [Opening(0.6, 12.8, 0, 0.7, "round")], STONE, 90, (X_APSE, -HALF, z), n=18)
    p.add(m, collide=False)
    # roofs and gables on the axis
    for x0, x1 in ((0.0, WALL), (X_APSE - 2.0, X_APSE)):
        p.add(extrude([(-Y_W, WALL_TOP), (Y_W, WALL_TOP), (0.0, RIDGE - 0.15)], "x", x0, x1, STONE), collide=False)
    mid = (X_CROSS + X_CHOIR) / 2
    p.add(gable_roof(0.0, mid - 8.8, -Y_W, Y_W, EAVE, RIDGE, 0.4, TILE), collide=False)
    p.add(gable_roof(mid + 8.8, X_APSE, -Y_W, Y_W, EAVE, RIDGE, 0.4, TILE), collide=False)

    # crypt: under the crossing, the wall to the choir crypt, the choir crypt, the wall to its apse
    crypt_hall(p, X_CROSS + PODIUM, X_CHOIR, 3, even(-7.5, 7.5, 3))
    crypt_hall(p, X_CHOIR + 1.5, X_APSE - 1.0, 3, even(-HALF, HALF, 3))
    for x, half in ((X_CHOIR + 1.48, 7.5), (X_APSE, HALF)):
        t = 1.5 if half > HALF else 1.0
        pitch = 2 * half / 3
        doors = [Opening((i + 0.5) * pitch - 1.4, 2.8, 0, 2.4, "round") for i in range(3)]
        m, fps = placed_wall(2 * half, OVER, t, doors, STONE, 90, (x, -half, 0.0))
        p.add(m, collide=False)
        p.colliders.extend((*f, OVER) for f in fps)
    v = underside(kit.apse_vault(HALF, abbey.APSE_FACETS, C_RISE, "round", PLASTER, n=8, thickness=0.28)[0])
    p.add(translate(v, X_APSE, 0, C_SPRING), collide=False)
    p.add(kit.box(X_CROSS, X_CHOIR, -Y_T, Y_T, -0.3, 0.02, FLAG), collide=False)
    p.add(kit.box(X_CHOIR, X_APSE + 7.0, -HALF, HALF, -0.3, 0.02, FLAG), collide=False)
    for m in furnish.altar("block", X_APSE + 2.6, X_APSE + 3.7, -1.1, 1.1, 1.05):  # the crypt's main altar
        p.solid(m)
    for y in (1.6, -1.6):
        m, q = furnish.placed(furnish.candlestick(1.3), 0, (X_APSE + 2.4, y, 0.0))
        p.solid(m)
        c.candles.append(q)
    # oil lamps in the corner bays: the towers shut the choir crypt in on both sides, no window reaches it,
    # and the arms would look black beside the lamplit middle
    halls = [(X_CROSS + PODIUM, X_CHOIR, even(-7.5, 7.5, 3)), (X_CHOIR + 1.5, X_APSE - 1.0, even(-HALF, HALF, 3)),
             (X_CROSS + PODIUM, X_CHOIR, ARM_Y), (X_CROSS + PODIUM, X_CHOIR, [-y for y in ARM_Y])]
    for x0, x1, ys in halls:
        for i in (0, 2):
            for j in (0, 2):
                x, y = x0 + (i + 0.5) * (x1 - x0) / 3, (ys[j] + ys[j + 1]) / 2
                lamp, q = furnish.hanging_lamp(2.7, C_SPRING + C_RISE, radius=0.08)
                p.add(translate(lamp, x, y, 0), collide=False)
                c.lamps.append((x, y, q[2]))
                c.day_lamps.append((x, y, q[2] + 0.09, 3.0))  # three wicks, over the bowl's own shadow
    for y in (13.0, -13.0):  # over each crypt stair, from the vault of the last aisle bay
        lamp, q = furnish.hanging_lamp(5.4, AISLE_CROWN, radius=0.12)
        p.add(translate(lamp, 89.75, y, 0), collide=False)
        c.lamps.append((89.75, y, q[2]))
        c.day_lamps.append((89.75, y, q[2] + 0.14, 8.0))
    for x in (111.5, 119.4):  # the towers leave the choir without windows
        crown_of_light(c, p, x, 0.0, CHOIR_Z + 6.6, CROWN)
    furnishing(c, p)
    for m, collide in p.meshes:
        c.add(m, collide)
    c.colliders.extend(p.colliders)
    c.windows.extend(p.windows)


def crossing_tower(p):
    mid = (X_CROSS + X_CHOIR) / 2
    a, t, z0, z1 = 6.6, 1.6, 35.95, 51.0  # drum: inner apothem, wall, foot, top
    for z, zt, reach in ((33.6, 34.9, 12.4), (34.8, 36.1, 10.8), (36.0, 42.7, (a + 0.3) * math.sqrt(2))):  # corbelled squinches; the
            # last also makes the square foot of the tower that the four roofs run against
        for sx in (-1, 1):
            for sy in (-1, 1):
                tri = [(mid + sx * 9.2, sy * 9.2), (mid + sx * (reach - 9.2), sy * 9.2), (mid + sx * 9.2, sy * (reach - 9.2))]
                p.add(extrude(tri, "z", z, zt, STONE), collide=False)
    side = 2 * a * math.tan(math.pi / 8)
    r_in, r_out = a / math.cos(math.pi / 8), (a + t) / math.cos(math.pi / 8)
    for k in range(8):
        # facet facing the direction 45 k: clockwise start, as in romanesque._apse
        ang = math.radians(45 * k + 22.5)
        start = (mid + r_in * math.cos(ang), r_in * math.sin(ang))
        deg = 45 * k - 90
        ops = _windows(p, "crossing", (1.7, 5.0, 43.6), z0, [side / 2], t, deg, (*start, z0))
        m, _ = placed_wall(side, z1 - z0, t, ops, STONE, deg, (*start, z0))
        m.tag = "crossing-tower"
        p.add(m, collide=False)
        n0, n1 = math.radians(45 * k), math.radians(45 * k + 45)
        wedge = [start, (start[0] + t * math.cos(n0), start[1] + t * math.sin(n0)),
                 (mid + r_out * math.cos(ang), r_out * math.sin(ang)), (start[0] + t * math.cos(n1), start[1] + t * math.sin(n1))]
        p.add(extrude(wedge, "z", z0, z1, STONE), collide=False)
        band = lombard(-side / 2 - 0.5, side / 2 + 0.5, z1 - 0.1 + 0.01 * (k % 2), -(a + t))
        p.add(translate(rotate_z(band, 45 * k + 180), mid, 0, 0), collide=False)
    n = 8
    inner = [(r_in * math.cos(math.pi / 2 * i / n), 49.4 + 4.6 * math.sin(math.pi / 2 * i / n)) for i in range(n + 1)]
    outer = [((r_in + 0.4) * math.cos(math.pi / 2 * i / n), 49.4 + 5.0 * math.sin(math.pi / 2 * i / n)) for i in range(n + 1)]
    inner[-1], outer[-1] = (0.0, 54.0), (0.0, 54.4)
    dome = rotate_z(kit.lathe(outer + inner[::-1], 8, STONE), 22.5)
    p.add(translate(dome, mid, 0, 0), collide=False)
    roof = translate(kit.spire(a + t + 0.4, 12.5, TILE, sides=8), mid, 0, z1)
    # no underside: its base plane would cut through the dome, which rises into the roof
    roof = Mesh(roof.verts, [q for i, q in enumerate(roof.faces) if face_normal(roof, i)[2] > -0.5], TILE)
    roof.tag = "crossing-tower"
    p.add(roof, collide=False)
    ra, rb = a + 0.6, a + t + 0.38  # the eaves' soffit, clear of the dome
    ring = [(q / math.cos(math.pi / 8), z) for q, z in ((ra, z1 - 0.04), (rb, z1 - 0.04), (rb, z1 + 0.02), (ra, z1 + 0.02))]
    p.add(translate(rotate_z(kit.lathe(ring + ring[:1], 8, STONE), 22.5), mid, 0, 0), collide=False)


def _apse(c):
    """The abbey church's apse, scaled about its centre and set on the crypt's walls, its roof raised over
    an open dwarf gallery."""
    a = Church(id="apse", era=3)
    abbey._apse(a, 0)

    def f(q):
        return (X_APSE + (q[0] - abbey.XA) * SCALE, q[1] * SCALE, CHOIR_Z - 0.03 + q[2] * SCALE)
    lift = 2.7
    for m in a.meshes:
        verts = [f(v) for v in m.verts]
        if m.material == TILE:
            verts = [(x, y, z + lift) for x, y, z in verts]
        elif m.material == STONE and m.tag is None and max(v[2] for v in verts) < CHOIR_Z + 4:  # painted all over
            pass
        c.add(Mesh(verts, m.faces, m.material, m.tag, m.uvs), collide=False)
    for w in a.windows:
        w.corners = [f(q) for q in w.corners]
        c.windows.append(w)
    c.colliders.extend((X_APSE + (x0 - abbey.XA) * SCALE, X_APSE + (x1 - abbey.XA) * SCALE, y0 * SCALE, y1 * SCALE)
                       for x0, x1, y0, y1, *_ in a.colliders)
    # floor of the apse over the crypt (the mesh is the scaled apse's own)
    V, normals = abbey._apse_plan()
    V = [((x - abbey.XA) * SCALE, y * SCALE) for x, y in V]
    c.colliders.append((X_APSE - 2.5, X_APSE + 7.0, -HALF, HALF, CHOIR_Z, OVER))
    # crypt wall under it and the dwarf gallery over it, facet by facet
    t = abbey.WALL_T * SCALE
    z1 = CHOIR_Z - 0.03 + abbey.APSE_WALL_TOP * SCALE
    p = _Part()
    for i, (nx, ny) in enumerate(normals):
        (ax, ay), (bx, by) = V[i + 1], V[i]
        length, deg = math.hypot(bx - ax, by - ay), math.degrees(math.atan2(by - ay, bx - ax))
        o = (X_APSE + ax, ay)
        ops = _windows(p, "crypt-apse", C_WIN, 0, [length / 2], t, deg, (*o, 0.0)) if i % 2 == 0 else []
        m, _ = placed_wall(length, CHOIR_Z, t, ops, STONE, deg, (*o, 0.0))
        p.add(m, collide=False)
        # gallery: back wall, a floor ring is the wall's own top, colonnettes with small arches in front
        s, e = (o[0] + 1.0 * nx, o[1] + 1.0 * ny), None
        m, _ = placed_wall(length, lift + 0.05, 0.5, [], STONE, deg, (*s, z1 - 0.02))
        p.add(m, collide=False)
        ang = math.pi / (2 * abbey.APSE_FACETS)
        r_out = (HALF * math.cos(ang) + t)
        full = 2 * r_out * math.tan(ang)
        ux, uy = (bx - ax) / length, (by - ay) / length
        cx, cy = X_APSE + r_out * nx, r_out * ny
        s = (cx - full / 2 * ux - 0.5 * nx, cy - full / 2 * uy - 0.5 * ny)
        n = 3
        pitch = full / n
        arcs = [Opening((k + 0.5) * pitch - 0.42, 0.84, 0, 0.25, "round") for k in range(n)]
        m, _ = placed_wall(full, 1.05, 0.5, arcs, PIER, deg, (*s, z1 + 1.6))
        p.add(m, collide=False)
        for k in range(n):
            q = (s[0] + k * pitch * ux + 0.25 * nx, s[1] + k * pitch * uy + 0.25 * ny)
            p.add(translate(rr.gr.colonnette(0.11, z1 - 0.02, z1 + 1.62, PIER, segments=8), *q, 0), collide=False)
    for i in range(1, abbey.APSE_FACETS):
        (n0, n1), v = (normals[i - 1], normals[i]), V[i]
        tri = [(X_APSE + v[0], v[1]), (X_APSE + v[0] + t * n0[0], v[1] + t * n0[1]), (X_APSE + v[0] + t * n1[0], v[1] + t * n1[1])]
        p.add(extrude(tri, "z", 0, CHOIR_Z, STONE), collide=False)
    for m, _ in p.meshes:
        c.add(m, collide=False)
    c.windows.extend(p.windows)


def crown_of_light(c, p, x, y, z, z_top, r=1.4, n=12):
    """A brass hoop with n oil lights on three stays and a rod. (An assumption of the trial: needs a cited fact
    before it goes live.)"""
    ring = [(r - 0.03, z), (r + 0.03, z), (r + 0.03, z + 0.22), (r - 0.03, z + 0.22), (r - 0.03, z)]
    parts = [kit.lathe(ring, 24, furnish.METAL)]
    hub = z + 2.2
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        q = (r * math.cos(a), r * math.sin(a))
        if i % 4 == 0:
            parts.append(kit.arc_beam((*q, z + 0.2), (0.0, 0.0, hub), 0.0, 0.025, 0.025, furnish.METAL, n=1))
        parts.append(kit.lathe([(0.0, z + 0.2), (0.03, z + 0.2), (0.06, z + 0.28), (0.06, z + 0.31), (0.0, z + 0.31)], 8, furnish.METAL, center=q))
        c.lamps.append((x + q[0], y + q[1], z + 0.33))
        if i % 3 == 0:  # the bake takes three lights as one
            c.day_lamps.append((x + q[0], y + q[1], z + 0.45, 9.0))
    parts.append(kit.box(-0.02, 0.02, -0.02, 0.02, hub - 0.03, z_top, furnish.METAL))
    p.add(translate(merge(parts, material=furnish.METAL), x, y, 0), collide=False)


def furnishing(c, p):
    def up(ms, x=0.0, y=0.0):
        for m in ms:
            p.up(translate(m, x, y, CHOIR_Z))
    # high altar on two steps, frontal, relic chest, candlesticks
    for k, g in ((1, 1.6), (2, 1.2)):
        p.up(kit.box(115.0 - g, 116.4 + g, -1.6 - g, 1.6 + g, CHOIR_Z + (k - 1) * 0.16, CHOIR_Z + k * 0.16, "floor_sectile"))
    z = CHOIR_Z + 0.32
    for m in furnish.altar("block", 115.0, 116.4, -1.6, 1.6, 1.1, frontal=abbey.FRONTAL):
        p.up(translate(m, 0, 0, z))
    p.add(place(furnish.relic_chest(0.8, 0.4, 0.45), 90, (115.8, 0.0, z + 1.1)), collide=False)
    for y in (2.2, -2.2):
        m, q = furnish.placed(furnish.candlestick(1.5), 0, (114.7, y, z))
        p.up(m)
        c.candles.append(q)
    # the bishop's throne at the back of the apse, on three steps, facing west
    for k in range(3):
        p.up(kit.box(125.2 + 0.35 * k, 127.6, -1.7 + 0.35 * k, 1.7 - 0.35 * k, CHOIR_Z + 0.18 * k, CHOIR_Z + 0.18 * (k + 1), "altar"))
    throne = place(furnish.cathedra(1.0, 0.8, 0.5, 1.9), -90, (126.9, 0.0, CHOIR_Z + 0.54))
    throne.tag = "throne"
    p.up(throne)
    # the lay altar with a cross over it, the font
    for m in furnish.altar("block", 81.4, 82.6, -1.0, 1.0, 1.05, frontal=abbey.FRONTAL):
        p.solid(translate(m, 0, 0, NAVE_Z))
    beam, rood, cups, flames = furnish.rood_beam(2 * HALF, 14.0, furnish.painted_cross(abbey.ROOD, "rood"), width=0.4, depth=0.45, lights=3)
    for m in (beam, rood, cups):
        p.add(place(m, -90, (84.25, HALF, 0.0)), collide=False)
    c.lamps += [abbey.place_point(q, -90, (84.25, HALF, 0.0)) for q in flames]
    stone, lid = furnish.font("tub", 0.8, 0.95)
    p.solid(translate(stone, 22.0, -4.4, NAVE_Z))
    p.add(translate(lid, 22.0, -4.4, NAVE_Z), collide=False)


def interiors():
    z = NAVE_Z
    out = [((WALL, -HALF, z), (X_NAVE - WALL, HALF, 15.5)), ((WALL, -HALF, 20.6), (X_NAVE - WALL, HALF, CROWN)),
           ((X_NAVE - WALL, -HALF, z), (X_CROSS, HALF, CROWN)),
           ((X_NAVE, -Y_AI, z), (X_TW, Y_AI, AISLE_CROWN)),
           ((X_TW, -Y_AI, 0.0), (X_CROSS, Y_AI, 14.2)),
           ((X_CROSS, -Y_T, 0.0), (X_CHOIR, Y_T, CROWN)),
           ((X_CROSS - 1.9, -9.2, 33.6), (X_CHOIR + 1.9, 9.1, 36.0)), ((X_CROSS + 0.4, -6.6, CROWN), (X_CHOIR - 0.4, 6.6, 54.0)),
           ((X_CHOIR, -HALF, 0.0), (X_APSE - 0.1, HALF, CROWN))]
    top = CHOIR_Z + abbey.APSE_CROWN * SCALE
    return out + [((X_APSE + 0.1, -HALF, 0.0), (X_APSE + 3.5, HALF, top)), ((X_APSE + 0.1, -5.5, 0.0), (X_APSE + HALF, 5.5, top))]


# --- baked light: sharp near the eye, coarser where nobody comes close ---
NEAR = 8.0  # m above the floor
DENSITY = {"outside": 10.0, "high": 12.0, "near": 18.0, "crypt": 18.0}


def seen_from():
    """Open air inside, below the springing of every vault (Church.seen_from)."""
    north = [((X_NAVE, Y_W, NAVE_Z), (X_TW, Y_AI, AISLE_SPRING)), ((X_TW, Y_W, 0.0), (X_CROSS, Y_AI, 10.0)),
             ((X_CROSS, Y_W, CHOIR_Z), (X_CHOIR, Y_T, SPRING)), ((X_CROSS + PODIUM, 9.0, 0.0), (X_CHOIR, Y_T, C_SPRING))]
    mid = (X_CROSS + X_CHOIR) / 2
    top = CHOIR_Z + abbey.APSE_SPRING * SCALE
    return north + [((x0, -y1, z0), (x1, -y0, z1)) for (x0, y0, z0), (x1, y1, z1) in north] + [
        ((WALL, -HALF, NAVE_Z), (X_NAVE - WALL, HALF, NAVE_Z + 8.0)), ((WALL, -HALF, 20.6), (X_NAVE - WALL, HALF, SPRING)),
        ((X_NAVE, -HALF, NAVE_Z), (X_CROSS, HALF, SPRING)), ((X_CROSS, -HALF, CHOIR_Z), (X_APSE, HALF, SPRING)),
        ((mid - 4.5, -4.5, SPRING), (mid + 4.5, 4.5, 49.0)), ((X_APSE, -4.5, CHOIR_Z), (X_APSE + 5.0, 4.5, top)),
        ((X_CROSS + PODIUM, -7.5, 0.0), (X_CHOIR, 7.5, C_SPRING)), ((X_CHOIR + 1.5, -HALF, 0.0), (X_APSE - 1.0, HALF, C_SPRING)),
        ((X_APSE, -4.5, 0.0), (X_APSE + 5.0, 4.5, C_SPRING))]


def light_zone(p, n):
    """The zone of a face with centroid p and normal n (Church.light_zone)."""
    q = [a + 0.06 * b for a, b in zip(p, n)]
    if not any(all(lo[k] - 0.1 <= q[k] <= hi[k] + 0.1 for k in range(3)) for lo, hi in _BOXES):
        return "outside"
    if q[0] > X_CROSS and q[2] < OVER:
        return "crypt"
    return "near" if q[2] < (CHOIR_Z if q[0] > X_CROSS else NAVE_Z) + NEAR else "high"


_BOXES = interiors()


def compose():
    c = Church(id="romanesque_cathedral", era=3)
    c.door = (0.0, 0.0, DOOR_W)
    c.door_z = NAVE_Z
    c.panel = (-16.0, 7.0, 0.0)
    p = _Part()
    for part in (_west, _nave, _aisle, _stairs, _transept, _choir, _crypt_half):
        part(p)
    abbey._mirror_into(c, p)
    _middle(c)
    _apse(c)
    for i, w in enumerate(c.windows):
        w.id = f"w{i:03d}-{w.id}"
    c.artwork = {abbey.APSE_PAINT: abbey.APSE_PAINT_IMAGE, rp.MATERIAL: rp.IMAGE, abbey.ra.MATERIAL: abbey.ra.IMAGE,
                 abbey.ROOD.MATERIAL: abbey.ROOD.IMAGE}
    c.interiors = interiors()
    c.seen_from = seen_from()
    c.light_zone, c.light_density, c.light_quality = light_zone, DENSITY, 80
    x = X_CROSS + 0.1
    c.rooms = [("crypt", [((X_CROSS, -Y_T, 0.0), (X_CHOIR, Y_T, OVER)), ((X_CHOIR, -HALF, 0.0), (X_APSE + HALF, HALF, OVER))],
                [((X_CROSS, min(s * PIT_Y[0], s * PIT_Y[1]), 0.0), (x, max(s * PIT_Y[0], s * PIT_Y[1]), 4.2), (1.0, 0.0)) for s in (1, -1)])]
    return c


def indoors(p):
    """Is the face with centroid p indoors? The interior boxes, less what they reach through a round or thin wall."""
    x, y, z = p
    if abs(x - X_TW) < 0.02 and z > NAVE_Z:  # the transept's west face (its skin under the aisle vault is separate)
        return False
    if z > WALL_TOP and max(abs((x - (X_CROSS + X_CHOIR) / 2) * math.cos(k * math.pi / 4) + y * math.sin(k * math.pi / 4))
                            for k in range(4)) > 8.1:  # the drum's outer faces
        return False
    if x > X_APSE and z > CHOIR_Z + abbey.APSE_WALL_TOP * SCALE - 0.1 and math.hypot(x - X_APSE, y) > 7.8:  # the dwarf gallery
        return False
    return any(all(lo[k] - 0.05 <= p[k] <= hi[k] + 0.05 for k in range(3)) for lo, hi in _BOXES)


def build():
    c = compose()
    meshes = [m if m.uvs is not None else box_uv(m, 2.0) for m in c.meshes]
    c.meshes = interior_split(meshes, c.interiors, {STONE: PLASTER, PIER: LIMEWASH}, inside=indoors)
    return c
