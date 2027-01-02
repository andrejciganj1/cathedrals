"""Romanesque abbey church, c. 1100 (idealised): barrel-vaulted nave with transverse arches,
groin-vaulted aisles, alternating columns and piers, a transept with a chapel on each arm and a tower
over the crossing, a choir bay and a semicircular apse with a half dome, both raised over a
groin-vaulted crypt, two west towers with pyramid caps, clear glass, plastered and painted interior.

Blender axes, metres; origin at the centre of the west door threshold at floor level; the nave
runs toward +x (east). The north half is built once and mirrored to the south.
"""
from __future__ import annotations

import math
from dataclasses import replace

import altarpiece_layout
import furnish
import kit
import romanesque_apse as ra
import romanesque_paint as rp
import romanesque_relief as rr
from church import (Church, _fix_orientation, extrude, half_lathe, interior_split, repaint, mirror_footprint, mirror_window,
                    opening_window, place, place_point, placed_wall)
from geom import Mesh, box_uv, cut, mirror_y, rotate_z, translate
from kit import Opening

# --- plan ---
BAY = 5.0
BAYS = 8
WALL_T = 1.8  # nave walls, west facade, east wall, apse
X0 = WALL_T / 2  # facade inner face (the facade is centred on the door threshold)
X1 = X0 + BAYS * BAY  # east end of the nave: west face of the crossing's west wall (40.9)
CROSS = 10.0  # the crossing is a square of the nave's width
XC0 = X1 + WALL_T  # crossing and arms, clear: west and east faces (42.7, 52.7)
XC1 = XC0 + CROSS
XE = XC1 + WALL_T  # east face of the crossing's east wall (54.5): the choir bay begins
X2 = XE + 6.6  # east wall west face (61.1)
XA = X2 + WALL_T  # east wall east face = apse centre (62.9)
ARM_END = 18.0  # inner face of the transept arms' end walls
ARM_END_T = 1.2
NAVE_HALF = 5.0  # clear half-width of the nave
Y_NW = NAVE_HALF + WALL_T  # nave wall outer face (6.8)
AISLE_W = 5.0
Y_AI = Y_NW + AISLE_W  # aisle wall inner face (11.8)
AISLE_WALL_T = 1.2
Y_AO = Y_AI + AISLE_WALL_T  # aisle wall outer face (13.0)
AISLE_MID = (Y_NW + Y_AI) / 2
SUPPORT_Y = (NAVE_HALF + Y_NW) / 2  # arcade supports stand under the nave wall (5.9)
FLOOR_TOP = 0.02  # just above the page's ground plane (same lift as the road)

# --- elevation ---
ARCADE_SPRING = 4.6
COLUMN_R = 0.7
PIER_W = 1.8
ARCADE_BAND_Z = 4.4  # arcade wall starts inside the capitals and imposts
VAULT_SPRING = 13.0
VAULT_CROWN = VAULT_SPRING + NAVE_HALF  # 18.0
VAULT_T = 0.6
AISLE_CROWN = 8.4  # brief 9 m, lowered 6.7% so the clerestory fits under the vault springing
AISLE_SPRING = AISLE_CROWN - AISLE_W / 2
ARCADE_BAND_TOP = AISLE_CROWN + kit.SHELL_T  # aisle vault extrados crown
ROOF_T = 0.3  # roof slabs (vertical thickness)
TUCK = 0.15  # walls and gables reach this far up into the roof slabs
OVERHANG = 0.4
NAVE_EAVE = 15.8  # roof top surface at the nave wall outer face
NAVE_PITCH = 0.65  # rise per metre (33 degrees)
NAVE_RIDGE = NAVE_EAVE + NAVE_PITCH * Y_NW
AISLE_ROOF_HIGH = 10.4  # lean-to top surface at the nave wall outer face
AISLE_SLOPE = 0.24  # 13.5 degrees
AISLE_WALL_TOP = AISLE_ROOF_HIGH - AISLE_SLOPE * (Y_AO - Y_NW) - ROOF_T + TUCK
NAVE_WALL_TOP = NAVE_EAVE - ROOF_T + TUCK

# --- blind triforium: a blind arcade on the nave wall where the aisle roof leans against it, between
# the arcade and the clerestory (research/topics/romanesque-upper-levels.md F13, F72: churches without
# galleries, e.g. La Trinite at Caen, Autun, Paray-le-Monial); one relief panel per double bay ---
TRIFORIUM_Z = (7.55, 7.8, 8.95, 9.6)  # sill bottom, sill top (niche floor), springing, top of the band
TRIFORIUM_ARCHES = 9  # per double bay, between the pilasters of the transverse arches

# --- windows: (width, height, sill) and inward reveal splays ---
CLERESTORY = (1.0, 2.2, 10.5)
AISLE_WIN = (0.9, 1.8, 3.6)
APSE_WIN = (1.1, 2.6, 4.6)
WEST_WIN = (1.3, 2.6, 10.0)
SPLAY_CLERESTORY = 0.28
SPLAY_AISLE = 0.35
SPLAY_APSE = 0.26
SPLAY_WEST = 0.40
DOOR_W, DOOR_H = 3.0, 5.0

# --- apse ---
APSE_R = 5.0  # clear radius (inner polygon vertices lie on it)
APSE_FACETS = 9
# every third facet: the side windows stand beyond Mary and Bartholomew, John (romanesque_apse.py),
# so the apostle band shows them as painted (until 2026-12-09 on facets 2 and 6)
APSE_WINDOW_FACETS = (1, 4, 7)
APSE_QUIZ_Z = 2.5  # the apse wall is split here; only the part above head height is a quiz target
APSE_SPRING = 9.0
APSE_CROWN = APSE_SPRING + APSE_R
DOME_T = 0.4
APSE_R_OUT = 6.8  # outer surface radius of the apse wall (max 6.78)
APSE_EAVE = 12.1  # roof top surface at APSE_R_OUT
APSE_PITCH = 0.5
APSE_WALL_TOP = APSE_EAVE - ROOF_T + TUCK
# Above the dome springing the facet walls are set back so their inner faces clear the dome's
# outer surface (radius APSE_R + DOME_T) by 2 cm; the step at the springing is a small impost ledge.
APSE_SETBACK = APSE_R + DOME_T + 0.02 - APSE_R * math.cos(math.pi / (2 * APSE_FACETS))

# --- transept, crypt and raised choir (docs/superpowers/specs/2026-12-28-transepts-design.md) ---
XM = (XC0 + XC1) / 2  # the arms' axis, the crossing tower's centre
CHOIR_STEPS, CHOIR_RISE, CHOIR_TREAD = 15, 0.22, 0.3
CHOIR_Z = CHOIR_STEPS * CHOIR_RISE  # floor of the choir bay and the apse over the crypt (3.3)
STAIR_HALF = 2.8  # the stair up to the choir is this wide each side of the axis
STAIR_X0 = XC1 - CHOIR_STEPS * CHOIR_TREAD  # its foot (48.2)
PARAPET_T, PARAPET_H = 0.25, 0.9
PARAPET_STOP = 1.1  # the player is stopped this high: over the 0.9 m seen, a running jump cleared it and fell 3.3 m
CRYPT_CEIL = 2.75  # underside of the slab over the two ways into the crypt
CRYPT_SPRING, CRYPT_RISE = 1.45, 1.35  # its groin vaults
CRYPT_BAYS = 3  # each way; the eastern row reaches 0.6 m into the apse
CRYPT_X1 = XA + 0.6
CRYPT_WIN = (0.9, 1.15, 1.35)
CRYPT_ALTAR = (XA + 2.2, XA + 3.1, -0.8, 0.8, 1.0)
CRYPT_LIGHTS = ((XA + 2.0, 1.3), (XA + 2.0, -1.3))
CHOIR_WIN = (1.1, 2.6, 9.8)
AISLE_ARCH = (3.8, 4.6)  # from each aisle into the transept: width, springing
ARM_WIN_LOW, ARM_WIN_HIGH = (1.1, 2.6, 4.6), (1.1, 2.6, 10.2)  # end walls, three of each
ARM_WIN_W, ARM_WIN_E = (1.0, 2.2, 11.2), (1.0, 2.4, 10.6)
CHAPEL_Y, CHAPEL_R, CHAPEL_T, CHAPEL_FACETS = 12.4, 2.0, 0.9, 5
CHAPEL_SPRING, CHAPEL_TOP = 3.7, 5.6
CHAPEL_WIN = (0.5, 1.2, 1.9)
CTOWER_SOLID, CTOWER_TOP, CTOWER_CAP = 22.0, 27.5, 34.0  # crossing tower: walls, belfry, cap
CTOWER_T = 1.2

# --- towers ---
TOWER = (-7.9, -X0, 6.0, 13.0)  # north tower footprint: 7 m square against the facade
TOWER_SOLID = 18.5
TOWER_TOP = 23.5
TOWER_CAP = 28.0
BELFRY_T = 0.9

# --- furnishing (docs/superpowers/plans/2026-11-29-interior-furnishings.md, section 1) ---
ALTAR = (XA + 2.2, XA + 3.4, -1.1, 1.1, 1.05)  # (from the choir floor, like the next three) high altar support: x0, x1, y0, y1, mensa top
PANEL = (-12.0, 6.0, 0.0)
LANTERN_Y, LANTERN_Z, LANTERN_OFF = 3.9, 2.5, 0.45  # portal lanterns: off the axis, flame height, off the facade
FRONTAL = "frontal_romanesque"
# The painting of the apse half dome: a photograph of a real one (Church.artwork), the Christ in
# Majesty of Sant Climent de Taull, about 1123 (assets/cc0 `apse_taull_majesty`; research/periods/
# 03-romanesque.md). The photograph is thrown onto the dome from where it was taken: a point APSE_PAINT_BACK
# dome radii west of the apse chord and APSE_PAINT_BELOW radii under the springing, so that from the
# nave it looks as the photograph does. APSE_PAINT_PX: in the image (1024 x 696 px), the x of the
# axis, the y of the horizon of that point and the focal length in px per (radius / radius).
APSE_PAINT = "apse_painting"
APSE_PAINT_IMAGE = "assets/cc0/apse_taull_majesty/color.webp"
APSE_PAINT_SIZE = (1024, 696)
APSE_PAINT_BACK = 5.0
APSE_PAINT_BELOW = 1.53
APSE_PAINT_PX = (515.0, 1250.0, 2350.0)
APSE_PAINT_T = 0.03  # the plaster stands this far in front of the dome's stone
RELIC_CHEST = ((XA + 2.8, 0.0), (0.5, 0.3, 0.3))  # centre on the mensa; w (along y, facing west), d, h
CANDLESTICK_H = 1.2  # two floor candlesticks beside the altar carry the two candle lights
CANDLESTICKS = ((XA + 2.0, 1.5), (XA + 2.0, -1.5))
STALLS_X = (41.2, 46.8)  # the monks' choir, in the crossing: a 1.4 m passage from the arms to the stair's foot
STALLS_Y = 3.2  # desk front; seats behind it, back panel at STALLS_Y + STALLS_DEPTH
STALLS_DEPTH = 1.0
STALLS_SEATS = 10
STALLS_BACK_H = 2.0
SIDE_ALTAR = (XE + 0.4, XE + 1.3, CHAPEL_Y - 0.85, CHAPEL_Y + 0.85, 1.0)  # in the north arm's chapel; mirrored
FONT = ((3.8, -3.2), 0.6, 0.85)  # tub font south of the axis near the door: centre, radius, rim
BEAM_X = X1 + 0.9  # choir (rood) beam in the crossing's west arch, at the choir entrance (41.8)
BEAM_Z = 7.0  # beam top
BEAM_W, BEAM_D = 0.3, 0.35  # across (x) and deep (z)
ROOD = altarpiece_layout.ROMANESQUE_ROOD  # the painted cross on it
HOLY_CROSS = (X1 - 2.6, X1 - 1.6, -0.8, 0.8, 1.0)  # lay altar on the axis in front of the choir
RESPOND_HALF = 0.4  # aisle wall responds: half width along the wall (they project 0.3)

# painted decoration (romanesque_paint: one drawn image, thin panels on the walls)
FRIEZE_Z = (6.75, 7.45)  # ornament band between the arcade and the blind triforium
MASONRY_Z0 = ARCADE_SPRING - rp.EMBED  # drawn masonry on the arcade wall, from inside the imposts up to the frieze
MASONRY_GAP = 0.03  # the painted field stops this far from the arches' edge (bare stone shows)
DADO_Z = (0.95, 2.65)  # painted drapery on the aisle walls, above the benches and below the window sills
APSE_DADO_Z = (0.4, 3.0)  # and round the apse, up to the apostle band (romanesque_apse.Z), drawn larger
HANGING_Z = (1.75, 4.15)  # hangings in the arches from the aisles into the transept; people pass under them
HANGING_T = 0.03
HANGING_GAP = 0.06  # between a hanging's edge and the arcade support
ROD = 0.06  # the pole a hanging hangs from (square, buried in the supports)

STONE = "stone_romanesque"
PIER = "stone_romanesque_pier"
PLASTER = "plaster_romanesque"
# limewash on piers, columns, responds and arches; the transverse arches' blocks white and red by turns
# (research/topics/medieval-wall-colour.md F25 to F28)
LIMEWASH, LIME_RED = "limewash", "limewash_red"


def nave_roof_underside(ay):
    return NAVE_EAVE - ROOF_T + NAVE_PITCH * (Y_NW - ay)


def aisle_roof_underside(ay):
    return AISLE_ROOF_HIGH - ROOF_T - AISLE_SLOPE * (ay - Y_NW)


def apse_roof_underside(r):
    return APSE_EAVE - ROOF_T + APSE_PITCH * (APSE_R_OUT - r)


def _aisle_roof_top(ay):
    return AISLE_ROOF_HIGH - AISLE_SLOPE * (ay - Y_NW)


class _Half:
    """North-half parts, mirrored to the south by `_mirror_into`."""

    def __init__(self):
        self.meshes = []  # (mesh, collide)
        self.colliders = []
        self.windows = []

    def add(self, m, collide=True):
        self.meshes.append((m, collide))


def _mirror_into(c, half):
    for m, collide in half.meshes:
        c.add(m, collide)
    for m, collide in half.meshes:
        c.add(mirror_y(m), collide)
    c.colliders.extend(half.colliders)
    c.colliders.extend(mirror_footprint(f) for f in half.colliders)
    c.windows.extend(half.windows)
    c.windows.extend(mirror_window(w, w.id.replace("-n-", "-s-")) for w in half.windows)


def _window(wid, size, z0, u_mid, thickness, deg, origin, inner, seed, splay=0.0):
    w, h, sill = size
    op = Opening(u_mid - w / 2, w, sill - z0, sill - z0 + h - w / 2, "round", splay=splay)
    win, pane = opening_window(wid, op, thickness, deg, origin, inner, glass="clear", seed=seed)
    return op, win, pane


def _cushion(x, y, r, hx, hy, z0, z1, n=32, rows=6):
    """A cushion capital (medieval-wall-colour.md F44, F45): a block hx by hy (half sizes) whose lower corners are
    rounded down to the round shaft of radius r, so each side keeps a half-round shield."""
    b = kit.Builder()
    far = math.hypot(hx, hy)
    rings = []
    for j in range(rows + 1):
        t = j / rows
        cap = r + (far - r) * math.sin(math.pi / 2 * t)
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            ca, sa = abs(math.cos(a)), abs(math.sin(a))
            d = min(cap, hx / ca if ca > 1e-9 else 1e9, hy / sa if sa > 1e-9 else 1e9)
            ring.append((x + d * math.cos(a), y + d * math.sin(a), z0 + (z1 - z0) * t))
        rings.append(ring)
    for p, q in zip(rings, rings[1:]):
        for i in range(n):
            k = (i + 1) % n
            b.face((p[i], p[k], q[k]))
            b.face((p[i], q[k], q[i]))
    for i in range(n):
        k = (i + 1) % n
        b.face(((x, y, z0), rings[0][k], rings[0][i]))
        b.face(((x, y, z1), rings[-1][i], rings[-1][k]))
    return _fix_orientation(b, PIER)


def _supports(half):
    """Arcade supports under the north nave wall: columns at odd bay lines, piers (with a
    pilaster carrying a transverse arch) at even ones, half-pier responds at both ends."""
    y0, y1 = NAVE_HALF, Y_NW
    half_w = {0: PIER_W / 2, BAYS: PIER_W / 2}
    for k in range(1, BAYS):
        x = X0 + k * BAY
        if k % 2:
            half_w[k] = COLUMN_R
            half.add(kit.box(x - 0.8, x + 0.8, SUPPORT_Y - 0.8, SUPPORT_Y + 0.8, 0, 0.3, PIER))
            half.add(kit.lathe([(0, 0.3), (COLUMN_R, 0.3), (COLUMN_R, 4.1), (0, 4.1)], 16, PIER,
                               center=(x, SUPPORT_Y)))
            half.add(_cushion(x, SUPPORT_Y, COLUMN_R, 0.72, (y1 - y0) / 2 + 0.0, 4.05, 4.38))
            half.add(kit.box(x - 0.8, x + 0.8, y0 - 0.05, y1 + 0.05, 4.36, ARCADE_SPRING, PIER))
        else:
            half_w[k] = PIER_W / 2
            half.add(kit.box(x - PIER_W / 2, x + PIER_W / 2, y0, y1, 0, 4.3, PIER))
            half.add(kit.box(x - 1.0, x + 1.0, y0 - 0.1, y1 + 0.1, 4.3, ARCADE_SPRING, PIER))
            half.add(kit.box(x - 0.4, x + 0.4, y0 - 0.4, y0, 0, VAULT_SPRING, PIER))
    for xa, xb, ia, ib in ((X0, X0 + PIER_W / 2, X0, X0 + 1.0), (X1 - PIER_W / 2, X1, X1 - 1.0, X1)):
        half.add(kit.box(xa, xb, y0, y1, 0, 4.3, PIER))
        half.add(kit.box(ia, ib, y0 - 0.1, y1 + 0.1, 4.3, ARCADE_SPRING, PIER))
    return half_w


def blind_triforium():
    """Blind arcade of the north nave wall (inner face, y = NAVE_HALF): one relief panel per double
    bay, from pilaster to pilaster (the pilasters carry the transverse arches); its splayed ends run
    into them, and into the west and east walls."""
    parts = []
    z0, zs, spring, zt = TRIFORIUM_Z
    for k in range(0, BAYS, 2):
        xa = X0 + k * BAY + (0.4 if k else 0.0)
        xb = X0 + (k + 2) * BAY - (0.4 if k + 2 < BAYS else 0.0)
        # built for a -x wall face along y, then turned a quarter so it lies on the -y face along x
        panel = rr.relief_arcade(-xb, -xa, TRIFORIUM_ARCHES, z0, zs, spring, zt, NAVE_HALF, PLASTER)
        parts.append(rotate_z(panel, 90))
    return parts


def _support_half(k):
    """Half width of the arcade support on bay line k (pier, column or end respond)."""
    return COLUMN_R if k % 2 and 0 < k < BAYS else PIER_W / 2


def nave_paint():
    """Painted north nave wall (inner face, y = NAVE_HALF), one field per double bay between the
    pilasters: drawn masonry round the arcade arches (F137) and a frieze of ornament above it (F135)."""
    parts = []
    for k in range(0, BAYS, 2):
        xa = X0 + k * BAY + (0.4 if k else 0.0) - rp.EMBED
        xb = X0 + (k + 2) * BAY - (0.4 if k + 2 < BAYS else 0.0) + rp.EMBED
        ops = []
        for i in (k, k + 1):
            left = X0 + i * BAY + _support_half(i) - MASONRY_GAP
            right = X0 + (i + 1) * BAY - _support_half(i + 1) + MASONRY_GAP
            ops.append(Opening(left - xa, right - left, 0, ARCADE_SPRING - MASONRY_Z0, "round"))
        parts.append(rp.arcade_panel("masonry", xa, xb, MASONRY_Z0, FRIEZE_Z[0], NAVE_HALF, ops))
        # the frieze stands a little prouder, on the masonry field's top
        parts.append(rp.wall_panel("frieze", xa, xb, FRIEZE_Z[0], FRIEZE_Z[1], NAVE_HALF, proud=rp.PROUD + 0.015))
    return parts


def aisle_dado():
    """Painted drapery on the north aisle wall (inner face, y = Y_AI), bay by bay between the responds."""
    lines = [X0 + k * BAY for k in range(1, BAYS)]
    starts = [X0 - rp.EMBED] + [x + RESPOND_HALF - rp.EMBED for x in lines]
    ends = [x - RESPOND_HALF + rp.EMBED for x in lines] + [X1 + rp.EMBED]
    return [rp.wall_panel("drapery", a, b, DADO_Z[0], DADO_Z[1], Y_AI) for a, b in zip(starts, ends)]


def choir_hangings():
    """The hanging (F145) in the arch from the north aisle into the transept, on a pole between the jambs."""
    w, x = AISLE_ARCH[0] / 2, (X1 + XC0) / 2
    z0, z1 = HANGING_Z
    cloth = kit.box(-w + HANGING_GAP, w - HANGING_GAP, -HANGING_T / 2, HANGING_T / 2, z0, z1, rp.MATERIAL)
    parts = [rp.project(cloth, "hanging", lambda p: p[0], lambda p: p[2] - z0),
             kit.box(-w - rp.EMBED, w + rp.EMBED, -ROD / 2, ROD / 2, z1 - ROD / 3, z1 + 2 * ROD / 3, furnish.WOOD)]
    return [translate(rotate_z(m, 90), x, AISLE_MID, 0) for m in parts]


def _north_half():
    h = _Half()
    seed = 0
    half_w = _supports(h)

    # arcade wall: round arches springing from the capitals
    ops = []
    for i in range(BAYS):
        left = X0 + i * BAY + half_w[i]
        right = X0 + (i + 1) * BAY - half_w[i + 1]
        ops.append(Opening(left - X0, right - left, 0, ARCADE_SPRING - ARCADE_BAND_Z, "round"))
    band, _ = placed_wall(BAYS * BAY, ARCADE_BAND_TOP - ARCADE_BAND_Z, WALL_T, ops, STONE, 0,
                          (X0, NAVE_HALF, ARCADE_BAND_Z))
    band.tag = "round-arch"
    h.add(band)

    # clerestory wall
    ops = []
    z0 = ARCADE_BAND_TOP
    for i in range(BAYS):
        op, win, pane = _window(f"clerestory-n-{i}", CLERESTORY, z0, (i + 0.5) * BAY, WALL_T, 0,
                                (X0, NAVE_HALF, z0), "front", seed, splay=SPLAY_CLERESTORY)
        seed += 1
        ops.append(op)
        h.windows.append(win)
        h.add(pane, collide=False)
    upper, _ = placed_wall(BAYS * BAY, NAVE_WALL_TOP - z0, WALL_T, ops, STONE, 0, (X0, NAVE_HALF, z0))
    h.add(upper)
    for m in blind_triforium() + nave_paint() + aisle_dado() + choir_hangings():
        h.add(m, collide=False)

    # aisle: outer wall with windows, responds, groin vaults, lean-to roof, end walls
    ops = []
    for i in range(BAYS):
        op, win, pane = _window(f"aisle-n-{i}", AISLE_WIN, 0.0, (i + 0.5) * BAY, AISLE_WALL_T, 0,
                                (X0, Y_AI, 0.0), "front", seed, splay=SPLAY_AISLE)
        seed += 1
        ops.append(op)
        h.windows.append(win)
        h.add(pane, collide=False)
    outer, _ = placed_wall(BAYS * BAY, AISLE_WALL_TOP, AISLE_WALL_T, ops, STONE, 0, (X0, Y_AI, 0.0))
    h.add(outer)
    for k in range(1, BAYS):
        x = X0 + k * BAY
        h.add(kit.box(x - 0.4, x + 0.4, Y_AI - 0.3, Y_AI, 0, AISLE_SPRING, PIER))
    for i in range(BAYS):
        shell = kit.cross_vault(AISLE_W, BAY, AISLE_W / 2, "round", STONE, n=16)[0]
        shell = translate(shell, X0 + i * BAY, AISLE_MID, AISLE_SPRING)
        shell.tag = "groin-vault"
        h.add(shell)
    ya, yb = Y_NW - 0.2, Y_AO + OVERHANG
    sec = [(ya, _aisle_roof_top(ya)), (yb, _aisle_roof_top(yb)), (yb, _aisle_roof_top(yb) - ROOF_T),
           (ya, _aisle_roof_top(ya) - ROOF_T)]
    h.add(extrude(sec, "x", TOWER[1], X1 + 0.3, "roof_tile"))
    end = [(Y_NW, 0.0), (Y_AO, 0.0), (Y_AO, AISLE_WALL_TOP), (Y_NW, AISLE_ROOF_HIGH - TUCK)]
    h.add(extrude(end, "x", -X0, X0, STONE))

    # west tower: solid base, relief trim (plinth, pilasters, blind arcades, Lombard bands,
    # moulded string courses, belfry biforae), hollow belfry with paired openings, pyramid cap
    tx0, tx1, ty0, ty1 = TOWER
    h.add(kit.box(tx0, tx1, ty0, ty1, 0, TOWER_SOLID, STONE, tag="west-towers"))
    for m in rr.tower_relief(tx0, tx1, ty0, ty1, TOWER_SOLID, TOWER_TOP, PIER):
        h.add(m, collide=False)
    bh = TOWER_TOP - TOWER_SOLID
    side = tx1 - tx0
    inner_len = (ty1 - ty0) - 2 * BELFRY_T

    def paired(length):
        return [Opening(length / 2 + d - 0.45, 0.9, 1.2, 3.0, "round") for d in (-0.8, 0.8)]

    for deg, origin, length in ((0, (tx0, ty0, TOWER_SOLID), side),
                                (0, (tx0, ty1 - BELFRY_T, TOWER_SOLID), side),
                                (90, (tx0 + BELFRY_T, ty0 + BELFRY_T, TOWER_SOLID), inner_len),
                                (90, (tx1, ty0 + BELFRY_T, TOWER_SOLID), inner_len)):
        w, _ = placed_wall(length, bh, BELFRY_T, paired(length), STONE, deg, origin)
        w.tag = "west-towers"
        h.add(w, collide=False)
    cap = kit.spire(side / 2 + 0.25, TOWER_CAP - TOWER_TOP, "roof_tile", sides=4)
    cap = translate(cap, (tx0 + tx1) / 2, (ty0 + ty1) / 2, TOWER_TOP)
    cap.tag = "west-towers"
    h.add(cap, collide=False)

    # west door leaf (north one), swung open flat against the inside of the facade: the half of
    # the arched doorway it closes, hinged at the jamb (y = DOOR_W / 2)
    r = DOOR_W / 2 - 0.02
    spring = DOOR_H - DOOR_W / 2
    yh, yf = DOOR_W / 2 + 0.02, DOOR_W  # hinge edge, free edge
    leaf = [(yh, FLOOR_TOP), (yf, FLOOR_TOP)]
    leaf += [(yf + r * math.cos(a), spring + r * math.sin(a))
             for a in (math.pi / 2 * (1 + k / 6) for k in range(7))]
    leaf[-1] = (yh, spring)
    h.add(extrude(leaf, "x", X0 + 0.02, X0 + 0.1, "wood_door"), collide=False)
    return h, seed


def _round_plan(cx, cy, r, n):
    """Inner polygon vertices V[0..n] of a round east wall (counter-clockwise from (cx, cy - r) to
    (cx, cy + r)) and the outward normal of each facet (facet i runs from V[i+1] to V[i])."""
    angs = [math.radians(-90 + 180 * i / n) for i in range(n + 1)]
    V = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in angs]
    V[0], V[-1] = (cx, cy - r), (cx, cy + r)
    normals = []
    for i in range(n):
        (ax, ay), (bx, by) = V[i + 1], V[i]
        length = math.hypot(bx - ax, by - ay)
        normals.append((-(by - ay) / length, (bx - ax) / length))  # left of the direction: outward
    return V, normals


def _apse_plan():
    return _round_plan(XA, 0.0, APSE_R, APSE_FACETS)


def _out(p, n, t=WALL_T):
    return (p[0] + t * n[0], p[1] + t * n[1])


def apse_outlines():
    """(inner, outer) plan outlines of the apse wall, counter-clockwise, each closed along x = XA."""
    V, normals = _apse_plan()
    outer = [(XA, _out(V[0], normals[0])[1])]
    for i, n in enumerate(normals):
        outer += [_out(V[i], n), _out(V[i + 1], n)]
    outer.append((XA, _out(V[-1], normals[-1])[1]))
    return list(V), outer


def _bbox(pts):
    return (min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts))


def apse_paint_uv(p):
    """Image uv (v up) of a point of the half dome (centre of the sphere at the origin)."""
    cx, horizon, focal = APSE_PAINT_PX
    w, h = APSE_PAINT_SIZE
    d = max(p[0], 0.0) / APSE_R + APSE_PAINT_BACK
    px = cx - focal * (p[1] / APSE_R) / d
    py = horizon - focal * (p[2] / APSE_R + APSE_PAINT_BELOW) / d
    return (px / w, 1.0 - py / h)


def apse_painting():
    """The painted plaster of the apse half dome (centre of the sphere at the origin): a thin shell of
    its own, APSE_PAINT_T proud of the dome's inner surface and EMBED deep in it,
    with uvs into the photograph."""
    shell = kit.half_dome(APSE_R + rr.EMBED, APSE_PAINT, n=2 * APSE_FACETS, thickness=rr.EMBED + APSE_PAINT_T)
    uvs = [[apse_paint_uv(shell.verts[k]) for k in f] for f in shell.faces]
    return Mesh(shell.verts, shell.faces, APSE_PAINT, None, uvs)


def apse_band_opening(op):
    """The apostle band's opening for a window whose wall opening (apse-wall z from APSE_QUIZ_Z) is
    `op`: the wall's splayed front opening widened by WINDOW_GAP all round, from the band's bottom."""
    g = SPLAY_APSE + ra.WINDOW_GAP
    rise = op.width / 2 + g
    return Opening(op.u0 - g, op.width + 2 * g, op.sill - g + APSE_QUIZ_Z - ra.Z[0], op.spring + APSE_QUIZ_Z - ra.Z[0],
                   "round", rise=rise)


def _apse(c, seed):
    """Polygonal apse wall (9 facets, inner vertices on the clear radius), wedge fillers at the
    joints, half dome, half-cone roof, with the choir floor at z 0 (compose lifts it). Returns the next window seed."""
    V, normals = _apse_plan()
    n_apse = 0
    for i, nrm in enumerate(normals):
        (ax, ay), (bx, by) = V[i + 1], V[i]  # clockwise, so local +y points outward
        length = math.hypot(bx - ax, by - ay)
        deg = math.degrees(math.atan2(by - ay, bx - ax))
        ops = []
        band_ops = []
        if i in APSE_WINDOW_FACETS:
            op, win, pane = _window(f"apse-{n_apse}", APSE_WIN, APSE_QUIZ_Z, length / 2, WALL_T, deg,
                                    (ax, ay, APSE_QUIZ_Z), "front", seed, splay=SPLAY_APSE)
            n_apse += 1
            seed += 1
            ops.append(op)
            c.windows.append(win)
            c.add(pane, collide=False)
            band_ops.append(apse_band_opening(op))
        # the apostle band (romanesque_apse.py): its ends mitred to the next facet, or to the arch jamb
        mitre = (5.0 if i == APSE_FACETS - 1 else 10.0, 5.0 if i == 0 else 10.0)
        band = ra.panel(i, deg, (ax, ay, 0.0), band_ops, mitre)
        c.add(_tag(band, "apse"), collide=False)
        low, _ = placed_wall(length, APSE_QUIZ_Z, WALL_T, [], STONE, deg, (ax, ay, 0.0))
        c.add(low, collide=False)
        mid, _ = placed_wall(length, APSE_SPRING - APSE_QUIZ_Z, WALL_T, ops, STONE, deg, (ax, ay, APSE_QUIZ_Z))
        c.add(_tag(mid, "apse"), collide=False)
        # above the springing: the same facet moved outward by APSE_SETBACK, thinner by as much
        top, _ = placed_wall(length, APSE_WALL_TOP - APSE_SPRING, WALL_T - APSE_SETBACK, [], STONE, deg,
                             (ax + APSE_SETBACK * nrm[0], ay + APSE_SETBACK * nrm[1], APSE_SPRING))
        c.add(_tag(top, "apse"), collide=False)
        for t0, t1 in ((0, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 1)):  # full-depth strips along the facet
            pts = []
            for t in (t0, t1):
                p = (ax + t * (bx - ax), ay + t * (by - ay))
                pts += [p, _out(p, nrm)]
            c.colliders.append(_bbox(pts))
    # wedges: at each inner joint between the outer corners of the two facets, and at both ends
    # against the east wall; each also gets its bounding box as a collider
    wedges = [[V[i], _out(V[i], normals[i - 1]), _out(V[i], normals[i])] for i in range(1, APSE_FACETS)]
    for v, n in ((V[0], normals[0]), (V[-1], normals[-1])):
        q = _out(v, n)
        wedges.append([v, q, (XA, q[1])])
    for tri in wedges:
        c.add(extrude(tri, "z", 0, APSE_SPRING, STONE), collide=False)
        c.colliders.append(_bbox(tri))
    # above the springing the joints are filled between the set-back inner ends and the outer corners
    for i in range(1, APSE_FACETS):
        v, n0, n1 = V[i], normals[i - 1], normals[i]
        quad = [(v[0] + APSE_SETBACK * n1[0], v[1] + APSE_SETBACK * n1[1]), _out(v, n1), _out(v, n0),
                (v[0] + APSE_SETBACK * n0[0], v[1] + APSE_SETBACK * n0[1])]
        c.add(extrude(quad, "z", APSE_SPRING, APSE_WALL_TOP, STONE), collide=False)
    for v, n in ((V[0], normals[0]), (V[-1], normals[-1])):
        q, s0 = _out(v, n), (v[0] + APSE_SETBACK * n[0], v[1] + APSE_SETBACK * n[1])
        c.add(extrude([(XA, s0[1]), s0, q, (XA, q[1])], "z", APSE_SPRING, APSE_WALL_TOP, STONE), collide=False)
    dome = translate(kit.half_dome(APSE_R + DOME_T, STONE, n=2 * APSE_FACETS, thickness=DOME_T), XA, 0, APSE_SPRING)
    c.add(_tag(dome, "apse"))
    c.add(_tag(translate(apse_painting(), XA, 0, APSE_SPRING), "apse"), collide=False)
    # painted drapery round the foot of the apse wall (F133)
    dado = APSE_DADO_Z[1] - APSE_DADO_Z[0]
    c.add(rp.ring_panel("drapery", V, APSE_DADO_Z[0], APSE_DADO_Z[1], (XA + 1.0, 0.0),
                        scale=dado / rp.STRIPS["drapery"][3]), collide=False)
    top_out = APSE_R_OUT + OVERHANG
    z_out = APSE_EAVE - APSE_PITCH * OVERHANG
    apex = APSE_EAVE + APSE_PITCH * APSE_R_OUT
    roof = half_lathe([(0, apex - ROOF_T), (top_out, z_out - ROOF_T), (top_out, z_out), (0, apex)],
                      2 * APSE_FACETS, "roof_tile", center=(XA, 0))
    c.add(_tag(roof, "apse"), collide=False)
    floor = [(X2, -NAVE_HALF)] + V + [(X2, NAVE_HALF)]
    c.add(extrude(floor, "z", -0.3, FLOOR_TOP, "floor_flag"), collide=False)
    return seed


def _tag(m, tag):
    m.tag = tag
    return m


def _lift(c, part, dz):
    """Add everything of `part`, built from its own floor, dz higher; what stands on that floor leaves the
    room under it free, its walls stay walls on both levels."""
    for m in part.meshes:
        c.add(translate(m, 0, 0, dz), collide=False)
    c.windows.extend(replace(w, corners=[(x, y, z + dz) for x, y, z in w.corners]) for w in part.windows)
    c.candles.extend((x, y, z + dz) for x, y, z in part.candles)
    c.colliders.extend((*f[:4], f[4] + dz, dz - 0.3) if len(f) > 4 else f for f in part.colliders)


def _window_wall(add, windows, seed, length, height, t, deg, origin, wins, doors=(), n=12):
    """A wall with its arched windows [(id, size, u of the middle)] and door openings: adds the wall and the
    panes, appends the windows; returns (footprints, next seed)."""
    ops = list(doors)
    for wid, size, u in wins:
        op, win, pane = _window(wid, size, 0.0, u, t, deg, origin, "front", seed, splay=SPLAY_CLERESTORY)
        seed += 1
        ops.append(op)
        windows.append(win)
        add(pane, collide=False)
    m, fps = placed_wall(length, height, t, ops, STONE, deg, origin, n=n)
    add(m, collide=False)
    return fps, seed


def _round_wall(out, seed, plan, t, height, wins):
    """A round wall from the floor up, facet by facet; wins: facet -> (id, size). Returns the next seed."""
    V, normals = plan
    for i, nrm in enumerate(normals):
        (ax, ay), (bx, by) = V[i + 1], V[i]
        length = math.hypot(bx - ax, by - ay)
        at = [(*wins[i], length / 2)] if i in wins else []
        _, seed = _window_wall(out.add, out.windows, seed, length, height, t, math.degrees(math.atan2(by - ay, bx - ax)),
                               (ax, ay, 0.0), at)
        for t0, t1 in ((0, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 1)):
            pts = []
            for u in (t0, t1):
                p = (ax + u * (bx - ax), ay + u * (by - ay))
                pts += [p, _out(p, nrm, t)]
            out.colliders.append(_bbox(pts))
    for i in range(1, len(V) - 1):
        tri = [V[i], _out(V[i], normals[i - 1], t), _out(V[i], normals[i], t)]
        out.add(extrude(tri, "z", 0, height, STONE), collide=False)
        out.colliders.append(_bbox(tri))
    return seed


def _arm(h, seed):
    """The north transept arm: side walls with the aisle's arch and the chapel, end wall, vault, roof."""
    length, end = ARM_END + ARM_END_T - Y_NW, ARM_END + ARM_END_T
    # west wall: the aisle's arch, a window over the aisle roof and two beyond the aisle
    w, spring = AISLE_ARCH
    arch = Opening(AISLE_MID - Y_NW - w / 2, w, 0, spring, "round")
    # (both side walls are divided where the aisle and the chapel end: what is seen from those is painted, the outside is not)
    west = lambda m, **k: h.add(cut(cut(m, 2, AISLE_CROWN), 1, Y_AI), **k)  # noqa: E731
    east = lambda m, **k: h.add(cut(cut(cut(m, 2, CHAPEL_SPRING + CHAPEL_R), 1, CHAPEL_Y - CHAPEL_R), 1, CHAPEL_Y + CHAPEL_R), **k)  # noqa: E731
    fps, seed = _window_wall(west, h.windows, seed, length, NAVE_WALL_TOP, WALL_T, 90, (XC0, Y_NW, 0.0),
                             [("arm-w-n-0", ARM_WIN_W, AISLE_MID - Y_NW + 0.3), ("arm-w-n-1", ARM_WIN_W, 15.7 - Y_NW),
                              ("arm-w-n-2", (1.0, 2.2, 4.4), 15.7 - Y_NW)], [arch])
    h.colliders.extend(fps)
    # east wall (it runs south from its north end): the chapel's arch, two windows above
    u = lambda y: end - y  # noqa: E731
    arch = Opening(u(CHAPEL_Y) - 1.8, 3.6, 0, CHAPEL_SPRING, "round")
    fps, seed = _window_wall(east, h.windows, seed, length, NAVE_WALL_TOP, WALL_T, -90, (XC1, end, 0.0),
                             [("arm-e-n-0", ARM_WIN_E, u(CHAPEL_Y - 2.6)), ("arm-e-n-1", ARM_WIN_E, u(CHAPEL_Y + 2.6))], [arch])
    h.colliders.extend(fps)
    # end wall: three windows below and three above, a gable
    mid = CROSS / 2  # (the side walls run to its outer face)
    wins = [(f"arm-end-n-{3 * k + i}", size, mid + d) for k, size in enumerate((ARM_WIN_LOW, ARM_WIN_HIGH))
            for i, d in enumerate((-3.0, 0.0, 3.0))]
    fps, seed = _window_wall(h.add, h.windows, seed, CROSS, NAVE_WALL_TOP, ARM_END_T, 0, (XC0, ARM_END, 0.0), wins)
    h.colliders.extend(fps)
    h.add(extrude([(X1, NAVE_WALL_TOP), (XE, NAVE_WALL_TOP), (XM, NAVE_RIDGE - ROOF_T + TUCK)], "y", ARM_END, end, STONE), collide=False)
    # painted drapery round its foot and a band of ornament between the windows, as in the nave
    for strip, (z0, z1) in (("drapery", DADO_Z), ("frieze", (8.3, 8.3 + FRIEZE_Z[1] - FRIEZE_Z[0]))):
        h.add(rp.wall_panel(strip, XC0 - rp.EMBED, XC1 + rp.EMBED, z0, z1, ARM_END), collide=False)
    # relief outside: built for a -x face, turned to the north
    o = Y_NW
    for m in (rr.lombard_band(-o + 0.6, o - 0.6, 15, NAVE_WALL_TOP - 0.5, -end, PIER),
              rr.gable_lombard_band(o, NAVE_WALL_TOP - 0.1, NAVE_PITCH, 7, -end, PIER),
              *(rr.pilaster_strip(a, b, 0, top, -end, PIER) for a, b, top in
                ((-o + 0.01, -o + 0.8, NAVE_WALL_TOP - 0.4), (o - 0.8, o - 0.01, NAVE_WALL_TOP - 0.4),
                 (-1.9, -1.2, NAVE_WALL_TOP - 1), (1.2, 1.9, NAVE_WALL_TOP - 1)))):
        h.add(translate(rotate_z(m, -90), XM, 0, 0), collide=False)
    # chapel: round wall, half dome, half-cone roof, floor
    cx = XE - 0.05
    # (above the springing the wall steps back behind the dome, as in the apse: facets cutting into it bake dark notches)
    seed = _round_wall(h, seed, _round_plan(cx, CHAPEL_Y, CHAPEL_R, CHAPEL_FACETS), CHAPEL_T, CHAPEL_SPRING + 0.02,
                       {CHAPEL_FACETS // 2: ("chapel-n-0", CHAPEL_WIN)})
    apothem = math.cos(math.pi / (2 * CHAPEL_FACETS))
    back = CHAPEL_R + 0.32 - CHAPEL_R * apothem
    upper = _Half()
    _round_wall(upper, 0, _round_plan(cx, CHAPEL_Y, (CHAPEL_R + 0.32) / apothem, CHAPEL_FACETS), CHAPEL_T - back, CHAPEL_TOP - CHAPEL_SPRING - 0.02, {})
    for m, _ in upper.meshes:
        h.add(translate(m, 0, 0, CHAPEL_SPRING + 0.02), collide=False)
    h.add(translate(kit.half_dome(CHAPEL_R + 0.3, STONE, n=18, thickness=0.3), cx, CHAPEL_Y, CHAPEL_SPRING), collide=False)
    h.add(half_lathe([(0, 7.0), (3.2, 5.4), (3.2, 5.7), (0, 7.3)], 18, "roof_tile", center=(cx, CHAPEL_Y)), collide=False)
    h.add(extrude([(cx + 2.05 * math.cos(a), CHAPEL_Y + 2.05 * math.sin(a))
                   for a in (math.pi * (i / 18 - 0.5) for i in range(19))], "z", -0.3, FLOOR_TOP, "floor_flag"), collide=False)
    h.add(kit.box(XC1 - 0.05, XE, CHAPEL_Y - 1.8, CHAPEL_Y + 1.8, -0.3, FLOOR_TOP, "floor_flag"), collide=False)
    # barrel vault along the arm with one transverse arch on its pilasters, roof into the tower's wall
    vault = kit.barrel_vault(2 * NAVE_HALF, ARM_END - 5.9, VAULT_T, "round", STONE, n=24)
    h.add(_tag(translate(rotate_z(vault, 90), XM, 5.9, VAULT_SPRING), "barrel-vault"))
    rib = kit.barrel_vault(2 * NAVE_HALF - 0.8, 0.8, 0.45, "round", PIER, n=24)
    h.add(_tag(translate(rotate_z(rib, 90), XM, 12.0, VAULT_SPRING), "barrel-vault"))
    h.add(kit.box(XC0, XC0 + 0.4, 12.0, 12.8, 0, VAULT_SPRING, PIER))
    h.add(kit.box(XC1 - 0.4, XC1, 12.0, 12.8, 7.6, VAULT_SPRING, PIER))
    roof = kit.gable_roof(o - 0.9, end, -o, o, NAVE_EAVE, NAVE_RIDGE, OVERHANG, "roof_tile")
    h.add(translate(rotate_z(roof, 90), XM, 0, 0), collide=False)
    return seed


def _crossing(c):
    """Four round arches as wide and high as the nave vault, a groin vault, the tower on them."""
    o, span = Y_NW, 2 * NAVE_HALF
    for x, deg in ((XC0, 90), (XC1, -90)):
        m, fps = placed_wall(2 * o, CTOWER_SOLID, WALL_T, [Opening(o - NAVE_HALF, span, 0, VAULT_SPRING, "round")], STONE,
                             deg, (x, -o if deg == 90 else o, 0.0), n=24)
        c.add(m, collide=False)
        c.colliders.extend(fps)
    # (its jambs and faces stand 2 cm proud of the walls it runs into: two faces in one plane bake black)
    side, _ = placed_wall(CROSS + 0.2, CTOWER_SOLID - 0.02, WALL_T + 0.04, [Opening(0.12, CROSS - 0.04, 0, VAULT_SPRING, "round")], STONE,
                          0, (XC0 - 0.1, NAVE_HALF - 0.02, 0.0), n=24)
    c.add(side, collide=False)
    c.add(mirror_y(side), collide=False)
    c.add(_tag(translate(kit.cross_vault(span, CROSS, NAVE_HALF, "round", STONE, n=24)[0], XC0, 0, VAULT_SPRING), "groin-vault"))
    for x0, x1 in ((X1 - 0.06, XC0 + 0.06), (XC1 - 0.06, XE + 0.06)):  # impost bands
        band = kit.box(x0, x1, NAVE_HALF - 0.1, o + 0.06, VAULT_SPRING - 0.35, VAULT_SPRING, PIER)
        c.add(band, collide=False)
        c.add(mirror_y(band), collide=False)
    c.add(kit.box(X1, XC1 + 0.02, -ARM_END, ARM_END, -0.3, FLOOR_TOP, "floor_flag"), collide=False)
    # belfry: six arches a side, pilaster strips, bands of small arches, a pyramid cap
    h = CTOWER_TOP - CTOWER_SOLID
    arches = lambda n: [Opening(n / 2 + d - 0.5, 1.0, 1.0, 3.0, "round") for d in (-3.6, -2.4, -0.6, 0.6, 2.4, 3.6)]  # noqa: E731
    t = CTOWER_T
    for deg, x, y, n in ((0, XM - o, -o, 2 * o), (0, XM - o, o - t, 2 * o), (90, XM - o + t, -o + t, 2 * (o - t)), (90, XM + o, -o + t, 2 * (o - t))):
        c.add(placed_wall(n, h, t, arches(n), STONE, deg, (x, y, CTOWER_SOLID))[0], collide=False)
    for m in (rr.lombard_band(-o + 0.5, o - 0.5, 15, CTOWER_SOLID - 0.1, -o, PIER), rr.lombard_band(-o + 0.5, o - 0.5, 15, CTOWER_TOP - 0.1, -o, PIER),
              rr.pilaster_strip(-o + 0.01, -o + 0.7, NAVE_RIDGE + 0.1, CTOWER_TOP, -o, PIER), rr.pilaster_strip(o - 0.7, o - 0.01, NAVE_RIDGE + 0.1, CTOWER_TOP, -o, PIER)):
        for deg in (0, 90, 180, 270):
            c.add(translate(rotate_z(m, deg), XM, 0, 0), collide=False)
    cap = kit.spire(o + 0.3, CTOWER_CAP - CTOWER_TOP, "roof_tile", sides=4)
    c.add(translate(cap, XM, 0, CTOWER_TOP), collide=False)


def _choir_half(h, seed):
    """North wall of the choir bay, with two windows of the crypt; the parapets of the stair and of the choir's edge."""
    n = X2 - XE
    bay = (CRYPT_X1 - XE) / CRYPT_BAYS
    fps, seed = _window_wall(h.add, h.windows, seed, n, NAVE_WALL_TOP, WALL_T, 0, (XE, NAVE_HALF, 0.0),
                             [("choir-n-0", CHOIR_WIN, n / 2), ("crypt-n-0", CRYPT_WIN, bay / 2), ("crypt-n-1", CRYPT_WIN, 1.5 * bay)])
    h.colliders.extend(fps)
    band = rr.lombard_band(-n / 2, n / 2, 7, NAVE_WALL_TOP - 0.5, -Y_NW, PIER)
    h.add(translate(rotate_z(band, -90), XE + n / 2, 0, 0), collide=False)
    # parapets: beside the stair (solid from the floor), and along the choir's edge over the way into the crypt
    y0, y1 = STAIR_HALF, STAIR_HALF + PARAPET_T
    slope = CHOIR_RISE / CHOIR_TREAD
    prof = [(STAIR_X0, 0.0), (XC1 + 0.01, 0.0), (XC1 + 0.01, CHOIR_Z + PARAPET_H), (STAIR_X0, CHOIR_RISE + PARAPET_H - CHOIR_TREAD * slope)]
    h.add(extrude(prof, "y", y0, y1, PIER), collide=False)
    for i in range(CHOIR_STEPS):
        x = STAIR_X0 + i * CHOIR_TREAD
        h.colliders.append((x, x + CHOIR_TREAD, y0, y1, (i + 1) * CHOIR_RISE + PARAPET_STOP))
    h.add(kit.box(XC1 - 0.02, XC1 + PARAPET_T, y1 - 0.01, NAVE_HALF, CRYPT_CEIL - 0.02, CHOIR_Z + PARAPET_H, PIER), collide=False)
    h.colliders.append((XC1, XC1 + PARAPET_T, y0, NAVE_HALF, CHOIR_Z + PARAPET_STOP, CRYPT_CEIL))
    return seed


def _choir(c, seed):
    """The stair up from the crossing, the choir bay's floor, vault and roof, the wall with the apse's arch."""
    for i in range(CHOIR_STEPS):
        c.add(kit.box(STAIR_X0 + i * CHOIR_TREAD, XC1 + 0.02, -STAIR_HALF, STAIR_HALF, i * CHOIR_RISE - 0.02 if i else 0.0,
                      (i + 1) * CHOIR_RISE, PIER), collide=False)
        c.colliders.append((STAIR_X0 + i * CHOIR_TREAD, STAIR_X0 + (i + 1) * CHOIR_TREAD, -STAIR_HALF, STAIR_HALF, (i + 1) * CHOIR_RISE))
    # behind the stair the ground is solid, with a way into the crypt on each side of it
    y = STAIR_HALF + PARAPET_T
    c.add(kit.box(XC1 + 0.01, XE, -y, y, 0, CHOIR_Z - 0.08, STONE), collide=False)
    c.colliders.append((XC1, XE, -y, y, CHOIR_Z))
    for s in (1, -1):
        c.add(kit.box(XC1, XE, min(s * y, s * NAVE_HALF), max(s * y, s * NAVE_HALF), CRYPT_CEIL, CHOIR_Z - 0.09, STONE), collide=False)
    c.add(kit.box(XC1 + 0.02, X2 + 0.05, -NAVE_HALF, NAVE_HALF, CHOIR_Z - 0.1, CHOIR_Z + FLOOR_TOP - 0.003, "floor_flag"), collide=False)
    c.colliders.append((XC1, XA + APSE_R, -NAVE_HALF, NAVE_HALF, CHOIR_Z, CRYPT_CEIL))
    vault = kit.barrel_vault(2 * NAVE_HALF, X2 - XE + 0.05, VAULT_T, "round", STONE, n=24)
    c.add(_tag(translate(vault, XE - 0.02, 0, VAULT_SPRING), "barrel-vault"))
    c.add(kit.gable_roof(XE - 0.1, XA, -Y_NW, Y_NW, NAVE_EAVE, NAVE_RIDGE, OVERHANG, "roof_tile"), collide=False)
    # the apse's arch crowns above the side walls' top: this wall runs up under the roof slabs
    m, fps = placed_wall(2 * Y_NW, 18.4, WALL_T, [Opening(Y_NW - NAVE_HALF, 2 * NAVE_HALF, 0, APSE_SPRING + CHOIR_Z, "round")],
                         STONE, 90, (XA, -Y_NW, 0.0), n=2 * APSE_FACETS)
    m.verts = [(x, y, min(z, nave_roof_underside(abs(y)) + TUCK)) for x, y, z in m.verts]
    c.add(m, collide=False)
    c.colliders.extend(fps)
    top = NAVE_RIDGE - ROOF_T + TUCK  # only over the wall: lower down it would hang into the apse's arch
    c.add(extrude([(-(top - 18.35) / NAVE_PITCH, 18.35), ((top - 18.35) / NAVE_PITCH, 18.35), (0.0, top)], "x", X2 + 0.02, XA - 0.02, STONE), collide=False)
    return seed


def crypt_columns():
    """(x, y) of the crypt's free columns."""
    bay, aisle = (CRYPT_X1 - XE) / CRYPT_BAYS, 2 * NAVE_HALF / CRYPT_BAYS
    return [(XE + i * bay, s * aisle / 2) for i in range(1, CRYPT_BAYS + 1) for s in (1, -1)]


def _crypt(c, seed):
    """A hall of three by three groin vaults on columns under the choir bay, and the apse's lower storey round its altar."""
    out = _Half()  # used whole, not mirrored
    seed = _round_wall(out, seed, _apse_plan(), WALL_T, CHOIR_Z, {i: (f"crypt-e-{i}", CRYPT_WIN) for i in APSE_WINDOW_FACETS})
    for m, _ in out.meshes:
        c.add(m, collide=False)
    c.windows.extend(out.windows)  # (the walls' colliders are the apse's own)
    bay, aisle = (CRYPT_X1 - XE) / CRYPT_BAYS, 2 * NAVE_HALF / CRYPT_BAYS
    for i in range(CRYPT_BAYS):
        for j in range(CRYPT_BAYS):
            shell = kit.cross_vault(aisle, bay, CRYPT_RISE, "round", STONE, n=10)[0]
            c.add(translate(shell, XE + i * bay, -NAVE_HALF + (j + 0.5) * aisle, CRYPT_SPRING), collide=False)
    # each way in opens under an arch: between the vault's edge and the passage's flat ceiling one saw into the dark
    # (one wall with one opening: loose strips over the arch bake in stripes)
    m, _ = placed_wall(aisle + 0.12, CRYPT_CEIL + 0.015, 0.24, [Opening(0.1, aisle - 0.02, 0, CRYPT_SPRING - 0.03, "round", rise=CRYPT_RISE - 0.05)],
                       STONE, 90, (XE + 0.12, NAVE_HALF - aisle - 0.1, 0.0), n=20)
    c.add(m, collide=False)
    c.add(mirror_y(m), collide=False)
    for x, y in crypt_columns():
        c.add(kit.lathe([(0, 0), (0.36, 0), (0.36, 0.2), (0.2, 0.3), (0.2, 0.95), (0, 0.95)], 14, PIER, center=(x, y)), collide=False)
        c.add(_cushion(x, y, 0.2, 0.3, 0.3, 0.93, 1.3), collide=False)
        c.add(kit.box(x - 0.36, x + 0.36, y - 0.36, y + 0.36, 1.28, CRYPT_SPRING + 0.02, PIER), collide=False)
        c.colliders.append((x - 0.36, x + 0.36, y - 0.36, y + 0.36, CRYPT_CEIL))
    # transverse arches from column to column, on flat responds where they meet the walls
    def arch(span, at, deg):
        m = kit.barrel_vault(span, 0.44, 0.25, "round", PIER, n=20)
        m.verts = [(p, q, z * (CRYPT_RISE - 0.07) / (span / 2)) for p, q, z in m.verts]
        m = translate(m, -0.22, 0, 0)
        c.add(translate(rotate_z(m, deg), *at, CRYPT_SPRING), collide=False)
    for i in range(1, CRYPT_BAYS + 1):
        x = XE + i * bay
        for j in range(CRYPT_BAYS):
            arch(aisle - 0.4, (x, -NAVE_HALF + (j + 0.5) * aisle), 0)
        for s in (1, -1):
            arch(bay - 0.4, (x - bay / 2, s * aisle / 2), 90)
            c.add(kit.box(x - 0.3, x + 0.3, *sorted((s * (NAVE_HALF - 0.2), s * (NAVE_HALF + 0.05))), 0, CRYPT_SPRING + 0.02, PIER), collide=False)
            c.add(kit.box(x - 0.24, x + 0.24, s * aisle / 2 - 0.24, s * aisle / 2 + 0.24, CRYPT_SPRING, CRYPT_SPRING + 0.35, PIER), collide=False)  # where the arches meet
    V, _ = _apse_plan()
    x = CRYPT_X1 - 0.05
    half = math.sqrt(APSE_R ** 2 - (x - XA) ** 2) - 0.02
    c.add(extrude([(x, -half)] + [v for v in V[1:-1] if v[0] > x] + [(x, half)], "z", CRYPT_SPRING + CRYPT_RISE + 0.02, CHOIR_Z - 0.1, STONE), collide=False)
    c.add(kit.box(XC1, XA + 0.01, -NAVE_HALF, NAVE_HALF, -0.3, FLOOR_TOP - 0.004, "floor_flag"), collide=False)
    c.add(extrude(V, "z", -0.3, FLOOR_TOP - 0.004, "floor_flag"), collide=False)
    return seed


def light_zone(p, n):
    """Two lightmaps a material instead of one, so the long church keeps its sharpness (Church.light_zone)."""
    return "east" if p[0] > X1 + 0.5 else ""


def wall_benches():
    """(x0, x1) of the stone benches along the north aisle wall (mirrored to the south), one per bay
    between the responds, from the aisle's west wall to the transept's."""
    lines = [X0 + k * BAY for k in range(1, BAYS)]
    starts = [X0] + [x + RESPOND_HALF for x in lines]
    ends = [x - RESPOND_HALF for x in lines] + [X1]
    return list(zip(starts, ends))


def _furnish_altar(c):
    """The high altar and its two candlesticks, with the choir floor at z 0 (compose lifts them)."""
    # high altar, block form, with a painted frontal and a relic chest (nothing else on the mensa)
    ax0, ax1, ay0, ay1, atop = ALTAR
    # inlaid slabs round the high altar (materials attested, medieval-wall-colour.md F49, F50; the pattern is ours)
    c.add(kit.box(ax0 - 1.5, ax1 + 1.3, -2.5, 2.5, FLOOR_TOP - 0.08, FLOOR_TOP + 0.01, "floor_sectile"), collide=False)
    stone, frontal = furnish.altar("block", ax0, ax1, ay0, ay1, atop, frontal=FRONTAL)
    c.add(stone)
    c.add(frontal, collide=False)
    (cx, cy), (w, d, h) = RELIC_CHEST
    c.add(place(furnish.relic_chest(w, d, h), 90, (cx, cy, atop)), collide=False)
    c.candles = []
    for x, y in CANDLESTICKS:
        m, p = furnish.placed(furnish.candlestick(CANDLESTICK_H), 0, (x, y, 0.0))
        c.add(m)
        c.candles.append(p)


def _furnish(c):
    """The rest of the Romanesque inventory of the furnishing plan; flame-only lights go to c.lamps."""
    # choir stalls: one row a side, desk in front, facing the axis
    sx0, sx1 = STALLS_X
    row = furnish.stall_row(sx1 - sx0, STALLS_SEATS, STALLS_DEPTH, back_h=STALLS_BACK_H, desk=True)
    c.add(_tag(place(row, 0, (sx0, STALLS_Y, 0.0)), "choir-stalls"))
    c.add(_tag(place(row, 180, (sx1, -STALLS_Y, 0.0)), "choir-stalls"))

    # an altar in each arm's chapel
    for m in furnish.altar("block", *SIDE_ALTAR, frontal=FRONTAL):
        solid = m.material != FRONTAL
        for k in (m, mirror_y(m)):
            c.add(_tag(k, "side-altar") if solid else k, collide=solid)

    # the crypt's altar and its two lights
    c.add(furnish.altar("block", *CRYPT_ALTAR)[0])
    lights = []
    for x, y in CRYPT_LIGHTS:
        m, p = furnish.placed(furnish.candlestick(1.0), 0, (x, y, 0.0))
        c.add(m)
        lights.append(p)

    # fixed stone benches on a step along the aisle walls (F156), between the responds
    yb = Y_AI - furnish.wall_bench_depth()
    for x0, x1 in wall_benches():
        m = place(furnish.wall_bench(x1 - x0), 0, (x0, yb, 0.0))
        c.add(m)
        c.add(mirror_y(m))

    # tub font with a wooden lid near the door, south of the axis
    (fx, fy), fr, fh = FONT
    stone, lid = furnish.font("tub", fr, fh)
    c.add(_tag(place(stone, 0, (fx, fy, 0.0)), "font"))
    c.add(place(lid, 0, (fx, fy, 0.0)), collide=False)

    # choir beam across the crossing's west arch, a painted cross and three lights (lamps, no
    # PointLight); local +x runs toward -y and the front (local -y, the cup) faces west
    span = 2 * NAVE_HALF  # from jamb to jamb of the arch
    origin = (BEAM_X, span / 2, 0.0)
    beam, rood, cups, flames = furnish.rood_beam(span, BEAM_Z, furnish.painted_cross(ROOD, "rood"),
                                                 width=BEAM_W, depth=BEAM_D, lights=3)
    for m in (beam, rood, cups):
        c.add(place(m, -90, origin), collide=False)
    c.lamps = [place_point(f, -90, origin) for f in flames] + lights

    # Holy Cross altar (the lay altar) on the axis in front of the choir
    x0, x1, y0, y1, top = HOLY_CROSS
    stone, frontal = furnish.altar("block", x0, x1, y0, y1, top, frontal=FRONTAL)
    c.add(stone)
    c.add(frontal, collide=False)


def compose():
    """The church with closed meshes (before uvs and the painted-interior split)."""
    c = Church(id="romanesque", era=3)
    c.door = (0.0, 0.0, DOOR_W)
    c.panel = PANEL
    half, seed = _north_half()
    _mirror_into(c, half)

    # nave vault with transverse arches over the piers
    vault = translate(kit.barrel_vault(2 * NAVE_HALF, BAYS * BAY, VAULT_T, "round", STONE, n=24), X0, 0, VAULT_SPRING)
    c.add(_tag(vault, "barrel-vault"))
    for k in range(2, BAYS, 2):
        arch = kit.barrel_vault(2 * NAVE_HALF - 0.8, 0.8, 0.45, "round", PIER, n=24)
        c.add(_tag(translate(arch, X0 + k * BAY - 0.4, 0, VAULT_SPRING), "barrel-vault"))

    # west facade (door and window), east wall (apse arch), gables
    door = Opening(Y_NW - DOOR_W / 2, DOOR_W, 0, DOOR_H - DOOR_W / 2, "round")
    wop, win, pane = _window("west-0", WEST_WIN, 0.0, Y_NW, WALL_T, 90, (X0, -Y_NW, 0.0), "front", seed,
                             splay=SPLAY_WEST)
    seed += 1
    c.windows.append(win)
    c.add(pane, collide=False)
    m, fps = placed_wall(2 * Y_NW, NAVE_WALL_TOP, WALL_T, [door, wop], STONE, 90, (X0, -Y_NW, 0.0))
    c.add(m, collide=False)
    c.colliders.extend(fps)
    gable = [(-Y_NW, NAVE_WALL_TOP), (Y_NW, NAVE_WALL_TOP), (0.0, NAVE_RIDGE - ROOF_T + TUCK)]
    c.add(extrude(gable, "x", -X0, X0, STONE), collide=False)
    c.add(kit.gable_roof(-X0, X1 + 0.5 - OVERHANG, -Y_NW, Y_NW, NAVE_EAVE, NAVE_RIDGE, OVERHANG, "roof_tile"), collide=False)

    # west front relief: stepped semicircular portal, blind arcade, window frame, Lombard bands
    rf_meshes, rf_colliders = rr.west_front_relief(-X0, TOWER[2], DOOR_W, DOOR_H, WEST_WIN,
                                                   NAVE_WALL_TOP, NAVE_PITCH, PIER)
    for m in rf_meshes:
        c.add(m, collide=False)
    c.colliders.extend(rf_colliders)

    # floor, apse, furnishings
    c.add(kit.box(X0, X1, -Y_AI, Y_AI, -0.3, FLOOR_TOP, "floor_flag"), collide=False)
    c.add(kit.box(-X0, X0, -DOOR_W / 2, DOOR_W / 2, -0.3, FLOOR_TOP, "floor_flag"), collide=False)  # threshold
    for part in (_arm, _choir_half):
        half = _Half()
        seed = part(half, seed)
        _mirror_into(c, half)
    _crossing(c)
    seed = _choir(c, seed)
    seed = _crypt(c, seed)
    high = Church(id=c.id, era=c.era)
    seed = _apse(high, seed)
    _furnish_altar(high)
    _lift(c, high, CHOIR_Z)
    _furnish(c)
    # two lanterns on the facade between the portal and the towers, lit at night (the page draws them)
    c.lanterns = [(-X0 - LANTERN_OFF, s * LANTERN_Y, LANTERN_Z, (1.0, 0.0)) for s in (1, -1)]
    c.night = True
    c.artwork = {APSE_PAINT: APSE_PAINT_IMAGE, rp.MATERIAL: rp.IMAGE, ra.MATERIAL: ra.IMAGE, ROOD.MATERIAL: ROOD.IMAGE}

    c.interiors = [
        ((X0, -Y_AI, 0.0), (X1, Y_AI, AISLE_CROWN)),  # nave and aisles up to the aisle crowns
        ((X0, -NAVE_HALF, 0.0), (X1, NAVE_HALF, VAULT_CROWN)),  # nave up to its crown
        ((X1, -NAVE_HALF, 0.0), (XC0, NAVE_HALF, VAULT_CROWN)),  # the crossing's west arch
        ((X1, Y_NW, 0.0), (XC0, Y_AI, AISLE_CROWN)), ((X1, -Y_AI, 0.0), (XC0, -Y_NW, AISLE_CROWN)),  # aisle arches
        ((XC0, -ARM_END, 0.0), (XC1, ARM_END, VAULT_CROWN)),  # crossing and arms
        *(((XC1, s * CHAPEL_Y - CHAPEL_R, 0.0), (XE + CHAPEL_R, s * CHAPEL_Y + CHAPEL_R, CHAPEL_SPRING + CHAPEL_R)) for s in (1, -1)),  # (as wide and high as the dome, or parts of it stay bare stone)
        ((XC1, -NAVE_HALF, 0.0), (X2, NAVE_HALF, VAULT_CROWN)),  # choir bay and the crypt under it
        # apse arch and apse; kept 0.1 m off the plane x = XA so the east wall's exterior face
        # above the aisle roofs stays stone; the two apse boxes cover the half disc but stay
        # clear of the apse wall's outer faces (radius >= 6.7)
        ((X2, -NAVE_HALF, 0.0), (XA - 0.1, NAVE_HALF, APSE_CROWN + CHOIR_Z)),
        ((XA + 0.1, -4.1, 0.0), (XA + APSE_R, 4.1, APSE_CROWN + CHOIR_Z)),
        ((XA + 0.1, -NAVE_HALF, 0.0), (XA + 3.0, NAVE_HALF, APSE_CROWN + CHOIR_Z)),
    ]
    # the crypt has a brightness of its own: the page's exposure follows the visitor down
    c.rooms = [("crypt", [((XC1, -NAVE_HALF, 0.0), (XA + APSE_R, NAVE_HALF, CHOIR_Z - 0.2))],
                [((XC1, lo, 0.0), (XC1 + 0.1, hi, CRYPT_CEIL), (1.0, 0.0))
                 for lo, hi in ((STAIR_HALF + PARAPET_T, NAVE_HALF), (-NAVE_HALF, -STAIR_HALF - PARAPET_T))])]
    c.light_zone, c.light_density = light_zone, {"": 30.0, "east": 30.0}
    return c


def build():
    c = compose()
    meshes = [m if m.uvs is not None else box_uv(m, 2.0) for m in c.meshes]  # the painting keeps its own uvs
    meshes = interior_split(meshes, c.interiors, {STONE: PLASTER, PIER: LIMEWASH})

    def blocks(m, p, n):
        """The transverse arches' blocks, red and white by turns."""
        if m.tag == "barrel-vault" and m.material == LIMEWASH:
            return LIME_RED if int(math.degrees(math.atan2(p[2] - VAULT_SPRING, p[1])) / 7.5) % 2 else None
        return None
    c.meshes = repaint(meshes, blocks)
    return c
