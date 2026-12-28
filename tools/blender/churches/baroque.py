"""Idealised Roman Baroque church of the Catholic Reform (c. 1600 to 1750), after the type of Il Gesù.

One wide nave under a barrel vault cut by lunette windows, three side chapels a side between
wall-pillars instead of aisles, coupled pilasters with a continuous entablature, a shallow transept
that does not project beyond the chapels, a dome on a windowed drum over the crossing, a choir and
apse with the high altar and its retable, a communion rail, a pulpit with a sounding board on a nave
pier, confessionals, and a two-storey west front with paired pilasters massed toward the centre,
volutes linking the storeys and a pediment. Real buildings (Il Gesù, Sant'Ignazio, St Catherine's in
Zagreb) appear only as information.

Research: research/periods/baroque.md ("F" ids below are its facts).
Coordinates: +x east, +y north, +z up, floor at z = 0, facade inner face at x = 0.
Materials are existing textures.RECIPES entries (owner, 2026-12-05), so no other church goes stale.
"""
import math
from dataclasses import replace

import altarpiece_layout
import belltower as BT
import baroque_vault as BV
import church as ch
import furnish
import kit
import statuary
from churches import renaissance as REN
from church import Church, extrude, half_lathe, interior_split, opening_window, place, placed_wall
from geom import Mesh, box_uv, merge, mirror_y, rotate_z, translate
from kit import Opening

# --- Materials (existing recipes only) ---
PLASTER = "plaster_early_christian"   # white lime stucco inside
BRICK = "brick_early_christian"       # plain brick of the long sides and the east end (F36)
FACADE = "stone_gothic"               # pale dressed stone (travertine-like) of the west front and drum
FTRIM = "stone_gothic_pier"           # its pilasters, cornices and frames
MARBLE = "marble_column"              # white veined marble: pilaster shafts, columns, steps, rail
REVET = "marble_revetment"            # two-tone marble panels: pedestals, altar frontals, retable bases
FLOOR = "floor_brick"                 # nave and transept floor: brick (baroque-furnishings.md F53)
SHAFT = "plaster_pale_yellow"         # pilaster shafts: painted plaster (baroque-furnishings.md F7)
FLOOR_SANCT = "floor_sectile"         # coloured marble pavement of the chapels and sanctuary
GILT = "metal_brass"                  # gilding: capitals, vault fillets, frames, candlesticks
ROOF = "roof_tile"
DOME_ROOF = "roof_lead"               # the dome's lead covering
WOOD = "wood_furniture"               # pulpit, confessionals
ALTAR_MAT = "altar"
AP = altarpiece_layout.BAROQUE
CANVAS = AP.MATERIAL                  # altarpiece canvases: public-domain paintings from one atlas (altarpiece_layout.py)
DOOR = "wood_door"
SCULPTURE = "sculpture"                  # the scanned figures of the front (Church.artwork)
SCULPTURE_STONE = "assets/sculpture/stone.webp"
RED = "marble_red"                    # frames on the chapels' marble walls

# --- Plan ---
FACADE_T = 1.6                        # west front x -1.6..0
NAVE_HALF = 8.0                       # nave 16 m wide
WALL_T = 1.0                          # nave and choir walls y 8..9
Y_WALL = NAVE_HALF + WALL_T           # 9.0
CHAPEL_Y1 = 13.5                      # inner face of the chapels' and transept's outer wall
OUT_Y = CHAPEL_Y1 + WALL_T            # 14.5
BAY = 8.0
CHAPEL_W = 5.0                        # chapel i: x 8i..8i+5; wall-pillar i: x 8i+5..8i+8
N_CHAPELS = 3
X_NAVE1 = N_CHAPELS * BAY             # 24.0: west edge of the crossing
CROSS = 16.0
X_CROSS1 = X_NAVE1 + CROSS            # 40.0
CX = X_NAVE1 + CROSS / 2              # 32.0
PIER_E1 = X_CROSS1 + 3.0              # 43.0: east face of the east crossing piers
ARCH_T = 1.6                          # crossing arch walls
X_APSE = 49.0                         # choir 41.6..49, apse beyond
APSE_R = 8.0
APSE_T = 1.0
APSE_FACETS = 7

# --- Heights ---
FLOOR_TOP = 0.02
CHAPEL_STEP = 0.17                    # chapel floors one step up
PIL_Z0, PIL_TOP = 0.0, 13.0           # nave order
ENT_Z0, ENT_Z1 = 13.0, 15.0           # continuous entablature
SPRING = 15.6                         # vault springing
VAULT_R = NAVE_HALF                   # semicircular nave vault, crown 23.6
VAULT_T = 0.45
EAVE = 24.6
RIDGE = 28.6
CROWN = SPRING + VAULT_R              # 23.6
LUN_HALF = 2.5                        # lunette half width (the chapel bay)
LUN_RISE = 4.6                        # lunette crown 20.2
LUN_WIN = (2.6, 16.1, 18.4)           # width, sill, spring (crown 19.7)
CHAPEL_ARCH = (4.0, 7.0)              # width, spring (crown 9.0)
CHAPEL_SPRING = 8.0                   # chapel barrel vault, crown 10.5
CHAPEL_TOP = CHAPEL_SPRING + CHAPEL_W / 2
PIER_TOP = 12.4                       # chapel walls under the lean-to roofs
OCULUS_Z = 9.25                       # chapel oculus centre, diameter 1.2

# Crossing: arches inset 0.3 m from the wall faces (clear span 15.4), pendentives, drum, dome
ARCH_INSET = 0.3
PEND_Z1 = SPRING + 0.05 + (CROSS - 2 * ARCH_INSET) / 2 + 0.75   # 24.1: arch walls' top, drum base
DRUM_R = 8.2
DRUM_T = 0.9
DRUM_FACETS = 16
DRUM_Z0 = PEND_Z1
DRUM_Z1 = DRUM_Z0 + 13.0              # 37.1: springing (41.40 m at Il Gesu over a wider nave, baroque-furnishings.md F3)
DRUM_WIN = (2.2, 3.2, 8.6)            # relative to DRUM_Z0, on every other facet (8 windows, crown 9.7)
DOME_Z0 = DRUM_Z1
DOME_IN_H = 12.9                      # raised profile: crown 3.1 times the nave's width above the floor, as at Il Gesu (F1, F3)
DOME_IN_T = 0.30
DOME_OUT_R = DRUM_R + 0.55
DOME_OUT_T = 0.30
DOME_OUT_H = 14.0
DOME_OUT_Z0 = DOME_Z0 + 0.10
DOME_TOP = DOME_Z0 + DOME_IN_H        # 50.0
OCULUS_R = 1.7
DOME_RIBS = 16
_OC_OUT = OCULUS_R + 0.10
EYE_Z1 = DOME_OUT_Z0 + DOME_OUT_H * math.sin(math.acos(_OC_OUT / DOME_OUT_R)) + 0.12
LANTERN_Z0 = EYE_Z1 + 0.2
LANTERN_Z1 = LANTERN_Z0 + 4.4
LANTERN_CAP = LANTERN_Z1 + 2.4

# --- West front ---
LOW_TOP = SPRING                      # lower storey wall top (15.6), cornice to 16.2
UP_HALF = Y_WALL                      # upper storey y -9..9
UP_TOP = 27.0                         # upper storey wall top, cornice to 27.6
PED_TOP = 31.2
FRONT_HALF = 7.6                      # projecting centre, as wide as the nave (F19)
FRONT_D = 0.4
PORTAL_MAIN = (3.4, 0.0, 4.4)         # crown 6.1
PORTAL_SIDE = (2.0, 0.0, 3.4)         # crown 4.4, into the first chapels
SIDE_DOOR_Y = (Y_WALL + CHAPEL_Y1) / 2   # 11.25
WEST_WIN = (2.6, 18.0, 22.4)          # upper storey window (rect), absolute heights

# --- Sanctuary and furnishings ---
SANCT_Z = 0.6                         # four steps
SANCT_X0 = X_CROSS1 + 0.4             # 40.4: top step starts
RAIL_X = (38.2, 38.5)                 # communion rail across the crossing
RAIL_GAP = 0.8                        # half width of its gate
RETABLE_X = 54.0                      # front of the high altar retable
ALTAR_X = RETABLE_X - 1.2             # front of the high altar
PULPIT_PIER = 1                       # on the north side, the second wall-pillar (baroque-furnishings.md F24, F25) (x 13..16)
PULPIT_C = (14.5, NAVE_HALF - 0.3 - 1.2)   # tub centre, in front of the coupled pilasters
PULPIT_R = 1.05
PULPIT_H = 1.7

OVERHANG = 0.45
ROOF_T = 0.32
EMBED = 0.05


def _tag(mesh, name):
    return replace(mesh, tag=name)


def _mirror_tagged(c, m, collide=False):
    c.add(m, collide=collide)
    c.add(mirror_y(m), collide=collide)


def _mirror_fp(fps):
    return list(fps) + [ch.mirror_footprint(f) for f in fps]


# --- Nave vault with lunettes ---

def _tri(b, q):
    b.face([q[0], q[1], q[2]])
    b.face([q[0], q[2], q[3]])


def lunette_z(x):
    """Height above SPRING of the lunettes' intrados at x (0 outside them): each lunette is a
    half-elliptic barrel across the nave wall over a chapel bay, LUN_HALF wide each side, LUN_RISE high."""
    for i in range(N_CHAPELS):
        u = (x - (i * BAY + CHAPEL_W / 2)) / LUN_HALF
        if abs(u) < 1.0:
            return LUN_RISE * math.sqrt(1.0 - u * u)
    return 0.0


def vault_xs():
    """x samples of the nave vault: fine across each lunette, coarse between, from 5 cm inside the
    west front to 5 cm inside the west crossing arch wall."""
    xs = [-EMBED]
    for i in range(N_CHAPELS):
        xc = i * BAY + CHAPEL_W / 2
        for k in range(21):
            xs.append(xc - LUN_HALF + 2 * LUN_HALF * k / 20)
        xs.append(xc + LUN_HALF + 0.7)
        xs.append(xc + LUN_HALF + 1.6)
        xs.append(xc + LUN_HALF + 2.4)
    xs.append(X_NAVE1 - ARCH_T + EMBED)
    out = []
    for x in sorted(xs):
        x = max(-EMBED, min(x, X_NAVE1 - ARCH_T + EMBED))
        if not out or x - out[-1] > 1e-6:
            out.append(round(x, 6))
    return out


def lunette_vault(xs, r, t, zl_of_x, material, n_arc=28, n_strip=4, embed=EMBED):
    """Barrel vault along x over xs, axis at y = 0, springing at z = 0, intrados radius r, shell t
    thick, cut by lunettes: at each x the intrados is the upper boundary of the half disc and the
    band below zl_of_x(x) (a lunette's barrel runs across the nave, so its height is constant along y).
    The sections reach `embed` into the side walls. Triangles only (the surface is curved)."""
    yend = r + embed

    def section(rad, zl):
        h = max(zl, math.sqrt(max(0.0, rad * rad - yend * yend)), 0.0)
        h = min(h, rad * 0.999)
        th0 = math.asin(h / rad)
        y0 = rad * math.cos(th0)
        left = [(-yend + (yend - y0) * k / n_strip, h) for k in range(n_strip)]
        arc = [(-rad * math.cos(th0 + (math.pi - 2 * th0) * k / n_arc),
                rad * math.sin(th0 + (math.pi - 2 * th0) * k / n_arc)) for k in range(n_arc + 1)]
        right = [(-y, z) for y, z in reversed(left)]
        return left + arc + right

    rings = []
    for x in xs:
        zl = zl_of_x(x)
        rings.append((x, section(r, zl), section(r + t, zl + t if zl > 0 else 0.0)))
    b = kit.Builder()
    k_n = len(rings[0][1])
    for (x0, i0, o0), (x1, i1, o1) in zip(rings, rings[1:]):
        for k in range(k_n - 1):
            _tri(b, [(x0, *i0[k + 1]), (x1, *i1[k + 1]), (x1, *i1[k]), (x0, *i0[k])])
            _tri(b, [(x0, *o0[k]), (x1, *o1[k]), (x1, *o1[k + 1]), (x0, *o0[k + 1])])
        _tri(b, [(x0, *i0[0]), (x1, *i1[0]), (x1, *o1[0]), (x0, *o0[0])])
        _tri(b, [(x0, *o0[-1]), (x1, *o1[-1]), (x1, *i1[-1]), (x0, *i0[-1])])
    for x, inn, out, last in ((rings[0][0], rings[0][1], rings[0][2], False),
                              (rings[-1][0], rings[-1][1], rings[-1][2], True)):
        for k in range(k_n - 1):
            q = [(x, *inn[k]), (x, *inn[k + 1]), (x, *out[k + 1]), (x, *out[k])]
            _tri(b, q if last else list(reversed(q)))
    return b.mesh(material)


def _vault_band(x0, x1, r_in, r_out, material, n=28, a0=0.0, a1=math.pi):
    """Closed curved band under a barrel vault: x0..x1 along the axis, between radii r_in and
    r_out about the vault axis (y = 0, z = 0), over angles a0..a1 from the +y springing."""
    b = kit.Builder()
    rings = []
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        ca, sa = math.cos(a), math.sin(a)
        rings.append([(x0, r_in * ca, r_in * sa), (x1, r_in * ca, r_in * sa),
                      (x1, r_out * ca, r_out * sa), (x0, r_out * ca, r_out * sa)])
    kit._sweep(b, rings, [(0, 1, 2, 3)])
    m = b.mesh(material)
    return m if REN.geom_volume(m) > 0 else _flip(m)


def _vault_picture(x0, x1, r_in, r_out, half, n=14):
    """The painted shell under the nave vault: BV's picture on its inner face, the picture's left on the north."""
    m = _vault_band(x0, x1, r_in, r_out, BV.VAULT.material, n=n, a0=math.pi / 2 - half, a1=math.pi / 2 + half)
    uvs = []
    for f in m.faces:
        pts = [m.verts[k] for k in f]
        if all(abs(math.hypot(p[1], p[2]) - r_in) < 1e-6 for p in pts):
            uvs.append([BV.VAULT.region_uv("triumph", (math.atan2(p[2], p[1]) - math.pi / 2 + half) / (2 * half), (x1 - p[0]) / (x1 - x0)) for p in pts])
        else:
            uvs.append([BV.VAULT.region_uv("ground", 0.5, 0.5)] * len(pts))
    m = translate(m, 0.0, 0.0, SPRING)
    return Mesh(m.verts, m.faces, m.material, "vault-painting", uvs)


def _dome_picture(shell):
    """The dome's inner shell (about the origin's axis, foot at z = 0) with BV's Paradise on its inside."""
    z_eye = DOME_IN_H * math.sin(math.acos(OCULUS_R / DRUM_R))
    eye_z = 1.65 - DOME_Z0
    inner = lambda p: abs(math.hypot(math.hypot(p[0], p[1]) / DRUM_R, p[2] / DOME_IN_H) - 1) < 1e-6
    ground = BV.VAULT.region_uv("ground", 0.5, 0.5)
    uvs = []
    for f in shell.faces:
        pts = [shell.verts[k] for k in f]
        uvs.append([BV.dome_uv(*p, eye_z, 0.0, DRUM_R, z_eye, OCULUS_R) for p in pts] if all(inner(p) for p in pts)
                   else [ground] * len(pts))
    return Mesh(shell.verts, shell.faces, BV.VAULT.material, "dome-painting", uvs)


def _pendentive_picture(m, k):
    """Pendentive k (REN._pendentives' order) with BV's painting of it on the face towards the crossing."""
    r2 = 2 * DRUM_R ** 2
    ground = BV.VAULT.region_uv("ground", 0.5, 0.5)

    def st(p):
        dz = p[2] - SPRING
        r = math.hypot(p[0] - CX, p[1])
        if abs(r - math.sqrt(max(DRUM_R ** 2, r2 - dz * dz))) > 1e-6:
            return None
        lo = math.acos(min(1.0, DRUM_R / r))
        u = ((math.atan2(p[1], p[0] - CX) - k * math.pi / 2 - lo + math.pi) % (2 * math.pi) - math.pi) / (math.pi / 2 - 2 * lo)
        return min(1.0, max(0.0, u)), min(1.0, max(0.0, (dz / (PEND_Z1 - SPRING) - BV.PEND_FOOT) / (1 - BV.PEND_FOOT)))

    uvs = []
    for f in m.faces:
        at = [st(m.verts[i]) for i in f]
        uvs.append([BV.VAULT.region_uv(f"pendentive_{k}", *p) for p in at] if all(at) else [ground] * len(at))
    return Mesh(m.verts, m.faces, BV.VAULT.material, "pendentives", uvs)


def _flip(m):
    return replace(m, faces=[tuple(reversed(f)) for f in m.faces])


# --- Orders ---

def _pilaster(x0, x1, y0, y1, face_y, z0=PIL_Z0, z1=PIL_TOP, ped=1.5):
    """Baroque pilaster on a pedestal against a wall face at y = face_y (the pilaster spans y0..y1,
    one of which is 5 cm inside the wall): marble-panelled pedestal, white marble base and shaft, gilded
    capital. Returns [pedestal, shaft, capital] meshes."""
    sgn = 1 if y1 > face_y + 0.01 else -1   # direction away from the wall
    def grow(a, b, d):
        return (a - d, b + d)
    px0, px1 = grow(x0, x1, 0.10)
    if sgn > 0:
        py0, py1 = y0, y1 + 0.10
        cy0, cy1 = y0, y1 + 0.08
    else:
        py0, py1 = y0 - 0.10, y1
        cy0, cy1 = y0 - 0.08, y1
    ped_m = kit.box(px0, px1, py0, py1, z0, z0 + ped, REVET)
    base = kit.box(px0 + 0.04, px1 - 0.04, min(py0, py1) + (0.02 if sgn < 0 else 0.0),
                   max(py0, py1) - (0.02 if sgn > 0 else 0.0), z0 + ped, z0 + ped + 0.3, MARBLE)
    shaft = merge([kit.box(x0, x1, y0, y1, z0 + ped + 0.3, z1 - 0.9, SHAFT)], material=SHAFT)
    cap = kit.box(x0 - 0.08, x1 + 0.08, cy0, cy1, z1 - 0.9, z1, GILT)
    return [ped_m, shaft, cap, base]


def _coupled(c, xc, face_y, inward, tag="pilasters"):
    """A pair of pilasters centred on x = xc against the wall face y = face_y, standing toward
    `inward` (+1 or -1 in y). Adds colliders that stop at the wall face."""
    for dx in (-0.75, 0.75):
        x0, x1 = xc + dx - 0.42, xc + dx + 0.42
        a, b = face_y - inward * EMBED, face_y + inward * 0.30
        y0, y1 = min(a, b), max(a, b)
        ped, shaft, cap, base = _pilaster(x0, x1, y0, y1, face_y)
        c.add(_tag(shaft, tag), collide=False)
        c.add(ped, collide=False)
        c.add(base, collide=False)
        c.add(cap, collide=False)
        fa, fb = sorted((face_y, face_y + inward * 0.42))
        c.colliders.append((x0 - 0.1, x1 + 0.1, fa, fb))


def _entablature_run(c, x0, x1, face_y, inward, tag=None):
    """Continuous entablature along a wall face y = face_y from x0 to x1: architrave and frieze
    (0.30 out) and a cornice (0.60 out), each 5 cm into the wall."""
    parts = []
    for z0, z1, d in ((ENT_Z0, ENT_Z0 + 1.35, 0.30), (ENT_Z0 + 1.35, ENT_Z1, 0.60)):
        a, b = face_y - inward * EMBED, face_y + inward * d
        parts.append(kit.box(x0, x1, min(a, b), max(a, b), z0, z1, PLASTER))
    m = merge(parts, material=PLASTER)
    c.add(_tag(m, tag) if tag else m, collide=False)


def _ressaut(c, xc, face_y, inward):
    """Entablature block breaking forward over a pair of pilasters."""
    a, b = face_y - inward * EMBED, face_y + inward * 0.62
    c.add(kit.box(xc - 1.35, xc + 1.35, min(a, b), max(a, b), ENT_Z0, ENT_Z0 + 1.35, PLASTER), collide=False)
    a, b = face_y - inward * EMBED, face_y + inward * 0.92
    c.add(kit.box(xc - 1.5, xc + 1.5, min(a, b), max(a, b), ENT_Z0 + 1.35, ENT_Z1 + 0.01, PLASTER), collide=False)


def _archivolt(c, xc, zc, r_in, r_out, face_y, inward, material=MARBLE, n=14, tag=None):
    """Moulded arch frame on a wall face (y = face_y) round an opening centred at x = xc,
    springing at zc; 5 cm into the wall, 12 cm proud."""
    for k in range(n):
        a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
        q = [(xc + r_in * math.cos(a0), zc + r_in * math.sin(a0)), (xc + r_out * math.cos(a0), zc + r_out * math.sin(a0)),
             (xc + r_out * math.cos(a1), zc + r_out * math.sin(a1)), (xc + r_in * math.cos(a1), zc + r_in * math.sin(a1))]
        y0, y1 = sorted((face_y - inward * EMBED, face_y + inward * 0.12))
        m = extrude(q, "y", y0, y1, material)
        c.add(_tag(m, tag) if tag else m, collide=False)


# --- Furnishings ---
# Middle heights of the canvases (local z of the retable): where the plain canvases of the first build
# had theirs (chapels 1.75 + 2.4 / 2, transepts 2.6 + 4.2 / 2, high altar 2.2 + 5.0 / 2).
CHAPEL_CANVAS_MID, TRANSEPT_CANVAS_MID, HIGH_CANVAS_MID = 2.95, 4.7, 4.7

def canvas_box(slot, z_mid):
    """(x half width, z0, z1) of a slot's canvas in the retable's local frame, centred at z_mid."""
    cw, chh = AP.canvas(slot)
    return cw / 2, z_mid - chh / 2, z_mid + chh / 2


def _canvas(slot, z_mid):
    """The canvas of a slot in the retable's local frame (front face at y = -0.33, facing -y)."""
    return furnish.altar_canvas(AP, slot, z_mid, y_front=-0.33, y_back=-0.29)


def _retable(w, h, d, cols, slot, z_mid, pediment="segment"):
    """Altar retable in a local frame: standing on z = 0 against a wall at y = 0, facing -y,
    centred on x = 0, `w` wide and `h` high, `d` deep. A marble-panelled base, `cols` pairs of
    white marble columns, a gilded frame round the canvas of `slot` (altarpiece_layout.SLOTS: its
    painting's proportions, centred at z_mid), an entablature and a broken pediment.
    Returns a list of meshes (the canvas last)."""
    out = []
    base_h = 1.1
    out.append(kit.box(-w / 2, w / 2, -d, EMBED, 0.0, base_h, REVET))
    ent_z0 = h - 1.6
    out.append(kit.box(-w / 2, w / 2, -0.18, EMBED, base_h, ent_z0, PLASTER))          # back panel
    hw, zc0, zc1 = canvas_box(slot, z_mid)
    cw, chh = 2 * hw, zc1 - zc0
    out.append(kit.box(-cw / 2 - 0.16, cw / 2 + 0.16, -0.30, -0.17, zc0 - 0.16, zc0 + chh + 0.16, GILT))
    col_parts = dict(plinth=(0.62, 0.3), base_h=0.18, capital_h=0.5, abacus=(0.62, 0.12))
    shaft = ent_z0 - base_h - (0.3 + 0.18 + 0.5 + 0.12)
    xs = []
    for k in range(cols):
        x = w / 2 - 0.45 - 0.75 * k
        xs += [x, -x]
    for x in xs:
        col = kit.column(0.22, shaft, MARBLE, segments=12, **col_parts)
        out.append(translate(col, x, -d + 0.36, base_h))
    out.append(kit.box(-w / 2 - 0.1, w / 2 + 0.1, -d - 0.05, EMBED, ent_z0, ent_z0 + 0.9, PLASTER))
    out.append(kit.box(-w / 2 - 0.25, w / 2 + 0.25, -d - 0.2, EMBED, ent_z0 + 0.9, ent_z0 + 1.2, GILT))
    # Broken pediment: two raking halves leaving the middle open, with a gilded cartouche between
    top = h
    for s in (-1, 1):
        if pediment == "segment":
            pts = [(s * (w / 2 + 0.25), ent_z0 + 1.2), (s * 0.55, ent_z0 + 1.2), (s * 0.55, top - 0.05),
                   (s * (w / 2 * 0.55), top), (s * (w / 2 + 0.25), ent_z0 + 1.55)]
        else:
            pts = [(s * (w / 2 + 0.25), ent_z0 + 1.2), (s * 0.55, ent_z0 + 1.2), (s * 0.55, top),
                   (s * (w / 2 + 0.25), ent_z0 + 1.45)]
        out.append(extrude(pts, "y", -d * 0.6, EMBED, PLASTER))
    out.append(kit.box(-0.45, 0.45, -0.35, EMBED, ent_z0 + 1.2, top + 0.35, GILT))
    out.append(_canvas(slot, z_mid))
    return out


def _altar_block(w, d, top=1.0):
    """Altar against a wall at y = 0 facing -y, centred on x = 0: a stone support with a mensa
    and a marble-panelled frontal on its front. Returns [stone, frontal]."""
    stone = merge([kit.box(-w / 2, w / 2, -d, EMBED, 0.0, top - 0.1, ALTAR_MAT),
                   kit.box(-w / 2 - 0.06, w / 2 + 0.06, -d - 0.06, EMBED, top - 0.1, top, ALTAR_MAT)],
                  material=ALTAR_MAT)
    frontal = kit.box(-w / 2 + 0.08, w / 2 - 0.08, -d - 0.04, -d, 0.06, top - 0.14, REVET)
    return [stone, frontal]


def _place_against(c, meshes, deg, origin, tag=None, collide_first=False):
    for i, m in enumerate(meshes):
        pm = place(m, deg, origin)
        if tag:
            pm = _tag(pm, tag)
        c.add(pm, collide=collide_first and i == 0)


def confessional(w=2.0, d=0.95, h=2.45, wood=WOOD):
    """Confessional in a local frame against a wall at y = 0, facing -y, centred on x = 0 (sizes and form after
    Italian examples, baroque-furnishings.md F29 to F35): three arched openings, the priest's in the middle behind a
    low door, a kneeling place on each side, a small pierced grille in each partition.
    Returns (wood mesh, brass mesh, colliders in the local frame)."""
    t, top = 0.05, h - 0.35
    third = w / 3
    ops = [Opening(third * k + 0.09, third - 0.18, 0.0, top - 0.62, "round") for k in range(3)]
    front = translate(kit.wall(w, top, 0.07, ops, wood, n=10), -w / 2, -d, 0.0)
    parts = [front,
             kit.box(-w / 2 + 0.01, w / 2 - 0.01, -0.05, EMBED, 0.0, top - 0.01, wood),                # back
             kit.box(-w / 2 - 0.07, w / 2 + 0.07, -d - 0.07, EMBED, top - 0.02, top + 0.10, wood),      # cornice
             kit.box(-w / 2 + 0.02, w / 2 - 0.02, -d + 0.03, EMBED, top + 0.08, top + 0.16, wood),
             extrude([(-w / 2 + 0.1, top + 0.14), (w / 2 - 0.1, top + 0.14), (0.45, h - 0.02), (0.0, h), (-0.45, h - 0.02)], "y", -d + 0.06, -d + 0.16, wood),
             kit.box(-third / 2 + 0.07, third / 2 - 0.07, -d + 0.02, -d + 0.06, 0.02, 0.98, wood),      # low door
             kit.box(-third / 2 + t, third / 2 - t, -0.52, -0.03, 0.0, 0.48, wood)]                     # seat
    for x in (-w / 2, w / 2 - t):                                                                       # outer sides
        parts.append(kit.box(x + 0.005, x + t - 0.005, -d + 0.05, -0.03, 0.0, top - 0.01, wood))
    brass = []
    for s in (-1, 1):
        x = s * third / 2
        parts.append(kit.box(x - t / 2, x + t / 2, -d + 0.05, -0.03, 0.0, top - 0.01, wood))            # partition
        xa, xb = sorted((x + s * (t / 2 - 0.01), x + s * (t / 2 + 0.015)))
        brass.append(kit.box(xa, xb, -0.62, -0.32, 1.15, 1.17, GILT))
        brass.append(kit.box(xa, xb, -0.62, -0.32, 1.35, 1.37, GILT))
        for k in range(7):
            y = -0.62 + 0.3 * k / 6
            brass.append(kit.box(xa + 0.002, xb - 0.002, y - 0.006, y + 0.006, 1.16, 1.36, GILT))
        x0, x1 = sorted((s * (third / 2 + t / 2 + 0.03), s * (w / 2 - t - 0.03)))
        parts.append(kit.box(x0, x1, -0.62, -0.03, 0.0, 0.14, wood))                                    # kneeler
        parts.append(kit.box(x0, x1, -0.36, -0.03, 0.95, 1.02, wood))                                   # arm rest
    return merge(parts, material=wood), merge(brass, material=GILT), [(-w / 2, w / 2, -d - 0.07, 0.0)]


def organ_gallery(w=3.9, d=1.25):
    """An organ on a carved and gilded gallery in a local frame against a wall at y = 0, facing -y, its floor at z = 0
    (two of them face the crossing from the transept arms, baroque-furnishings.md F38; form plausible)."""
    white, gilt, wood = [], [], []
    white += [kit.box(-w / 2, w / 2, -d, EMBED, -0.28, 0.0, PLASTER), kit.box(-w / 2 + 0.3, w / 2 - 0.3, -d + 0.35, EMBED, -0.62, -0.26, PLASTER)]
    for x in (-w / 2 + 0.6, w / 2 - 0.6):
        white.append(extrude([(-d + 0.45, -0.6), (EMBED, -0.6), (EMBED, -1.7), (-0.2, -1.6)], "x", x - 0.16, x + 0.16, PLASTER))
    gilt += [kit.box(-w / 2 - 0.05, w / 2 + 0.05, -d - 0.06, EMBED, -0.07, 0.03, GILT), kit.box(-w / 2 - 0.05, w / 2 + 0.05, -d - 0.06, -d + 0.1, 0.92, 1.02, GILT)]
    n = 6
    for k in range(n):
        x0, x1 = -w / 2 + w * k / n + 0.05, -w / 2 + w * (k + 1) / n - 0.05
        wood.append(kit.box(x0, x1, -d + 0.02, -d + 0.07, 0.02, 0.94, WOOD))
        gilt.append(extrude([(x0 + 0.08, 0.48), ((x0 + x1) / 2, 0.14), (x1 - 0.08, 0.48), ((x0 + x1) / 2, 0.82)], "y", -d - 0.02, -d + 0.03, GILT))
    for k in range(n + 1):
        x = min(max(-w / 2 + w * k / n, -w / 2 + 0.05), w / 2 - 0.05)
        gilt.append(kit.box(x - 0.05, x + 0.05, -d - 0.03, -d + 0.08, 0.02, 0.94, GILT))
    for x in (-w / 2, w / 2 - 0.05):
        wood.append(kit.box(x + 0.003, x + 0.047, -d + 0.05, EMBED, 0.02, 0.96, WOOD))
    # the case: a low middle between two towers, tin pipes in front
    cd, base = 0.62, 1.5
    wood.append(kit.box(-w / 2 + 0.35, w / 2 - 0.35, -cd, EMBED, 0.0, base, WOOD))
    fields = ((-1.5, -0.72, 4.5), (-0.66, 0.66, 3.7), (0.72, 1.5, 4.5))
    for x0, x1, zt in fields:
        wood.append(kit.box(x0, x1, -cd + 0.22, EMBED, base - 0.02, zt, WOOD))
        gilt.append(kit.box(x0 - 0.05, x1 + 0.05, -cd - 0.03, EMBED, zt - 0.02, zt + 0.13, GILT))
        gilt.append(kit.box(x0 - 0.02, x1 + 0.02, -cd - 0.01, -cd + 0.24, base - 0.05, base + 0.07, GILT))
        for x in (x0 + 0.03, x1 - 0.03):
            gilt.append(kit.box(x - 0.045, x + 0.045, -cd, -cd + 0.24, base, zt, GILT))
        m = 5 if x1 - x0 < 1 else 9
        for k in range(m):
            r = 0.40 * (x1 - x0 - 0.16) / m
            xc = x0 + 0.08 + (x1 - x0 - 0.16) * (k + 0.5) / m
            tall = zt - 0.25 - 0.5 * abs(k - (m - 1) / 2) / (m / 2) * (1 if x1 - x0 < 1 else -0.6) - (0 if x1 - x0 < 1 else 0.45)
            gilt.append(kit.lathe([(0.0, base + 0.03), (0.35 * r, base + 0.05), (r, base + 0.32), (r, tall), (0.0, tall)], 8, "metal_tin", center=(xc, -cd + 0.12)))
        gilt.append(kit.lathe([(0.0, zt + 0.1), (0.12, zt + 0.12), (0.17, zt + 0.25), (0.06, zt + 0.42), (0.0, zt + 0.5)], 8, GILT, center=((x0 + x1) / 2, -cd / 2)))
    tin = [m for m in gilt if m.material == "metal_tin"]
    return [merge(white, material=PLASTER), merge([m for m in gilt if m.material == GILT], material=GILT), merge(wood, material=WOOD), merge(tin, material="metal_tin")]


def _altar_dressing(c, xc, s, top, depth, dy, back):
    """Cross and two candlesticks on one low step at the back of a side altar (baroque-furnishings.md F41, F43, F44)."""
    y_wall = s * CHAPEL_Y1
    ya, yb = sorted((y_wall - s * back, y_wall - s * (back - 0.26)))
    c.add(kit.box(xc - 1.0, xc + 1.0, ya, yb, top - 0.03, top + 0.1, REVET), collide=False)
    ym = (ya + yb) / 2
    c.add(place(furnish.altar_cross(depth), 0 if s > 0 else 180, (xc, ym, top + 0.1)), collide=False)
    m, p = furnish.candlestick(0.42)
    for dx in (-dy * 0.75, dy * 0.75):
        c.add(translate(m, xc + dx, ym, top + 0.1), collide=False)
        c.side_candles.append((xc + dx, ym, top + 0.1 + p[2]))


def _sanctuary_lamp(c):
    m, p = furnish.hanging_lamp(3.6, CROWN - 0.3)
    c.add(translate(m, X_APSE - 1.5, 0.0, 0.0), collide=False)
    c.lamps.append((X_APSE - 1.5, 0.0, p[2]))


# --- Building parts ---

def _facade(c, seed):
    """Two-storey west front (Il Gesù type): the lower storey across nave and chapels, the upper
    over the nave, linked by volutes; paired pilasters massed toward a projecting central bay; the
    main portal with columns and a segmental pediment inside a triangular one; a pediment on top."""
    yo = OUT_Y
    xf = -FACADE_T
    pm_w, pm_s, pm_sp = PORTAL_MAIN
    ps_w, ps_s, ps_sp = PORTAL_SIDE
    ops = [Opening(yo - pm_w / 2, pm_w, pm_s, pm_sp, "round"),
           Opening(yo - SIDE_DOOR_Y - ps_w / 2, ps_w, ps_s, ps_sp, "round"),
           Opening(yo + SIDE_DOOR_Y - ps_w / 2, ps_w, ps_s, ps_sp, "round")]
    w_lo, fps = placed_wall(2 * yo, LOW_TOP, FACADE_T, ops, FACADE, 90, (0.0, -yo, 0.0), n=16)
    c.add(_tag(w_lo, "facade"), collide=False)
    c.colliders.extend(fps)
    # Upper storey with the west window
    ww, wsill, wtop = WEST_WIN
    wop = Opening(UP_HALF - ww / 2, ww, wsill - LOW_TOP, wtop - LOW_TOP, "rect")
    win, _ = opening_window("west-window", wop, FACADE_T, 90, (0.0, -UP_HALF, LOW_TOP), "front",
                            glass="clear", seed=seed)
    # A plain rectangular pane (opening_window's radial inset bends a rectangle's straight top)
    pi_ = ch.PANE_INSET
    pane = place(kit.box(wop.u0 + pi_, wop.u0 + ww - pi_, FACADE_T / 2 - ch.PANE_T / 2, FACADE_T / 2 + ch.PANE_T / 2,
                         wop.sill + pi_, wop.spring - pi_, "glass_clear"), 90, (0.0, -UP_HALF, LOW_TOP))
    seed += 1
    c.windows.append(win)
    c.add(pane, collide=False)
    w_hi, _ = placed_wall(2 * UP_HALF, UP_TOP - LOW_TOP, FACADE_T, [wop], FACADE, 90, (0.0, -UP_HALF, LOW_TOP))
    c.add(_tag(w_hi, "facade"), collide=False)

    # Projecting central frontispiece (lower and upper storey), with the portal opening through it
    fx0 = xf - FRONT_D
    fh = FRONT_HALF
    front_lo, _ = placed_wall(2 * fh, LOW_TOP - 0.6, FRONT_D + EMBED, [Opening(fh - pm_w / 2 - 0.05, pm_w + 0.1, 0.0, pm_sp, "round")],
                              FACADE, 90, (fx0 + FRONT_D + EMBED, -fh, 0.0), n=16)
    c.add(_tag(_flip_x_wall(front_lo, fx0, xf + EMBED), "facade"), collide=False)
    for y0, y1 in ((-fh, -pm_w / 2 - 0.05), (pm_w / 2 + 0.05, fh)):
        c.colliders.append((fx0, xf, y0, y1))
    # cut by the window: two piers and a sill/head block
    c.add(_tag(kit.box(fx0, xf + EMBED, -fh, -ww / 2 - 0.35, LOW_TOP + 0.6, UP_TOP - 0.6, FACADE), "facade"), collide=False)
    c.add(_tag(kit.box(fx0, xf + EMBED, ww / 2 + 0.35, fh, LOW_TOP + 0.6, UP_TOP - 0.6, FACADE), "facade"), collide=False)
    c.add(_tag(kit.box(fx0, xf + EMBED, -ww / 2 - 0.35, ww / 2 + 0.35, LOW_TOP + 0.6, wsill - 0.35, FACADE), "facade"), collide=False)
    c.add(_tag(kit.box(fx0, xf + EMBED, -ww / 2 - 0.35, ww / 2 + 0.35, wtop + 0.35, UP_TOP - 0.6, FACADE), "facade"), collide=False)

    # Orders, rising in emphasis toward the centre (F19, F20): plain pilasters on the chapel fronts and
    # the upper side fields, pilasters on the frontispiece, and engaged columns either side of the portal.
    def fpil(y, x_face, z0, z1, wdt=0.62):
        m = REN._pilaster(x_face - 0.24, x_face + EMBED, y - wdt / 2, y + wdt / 2, z0, z1, FTRIM)
        c.add(_tag(m, "facade"), collide=False)
        if z0 < 1.0:
            c.colliders.append((x_face - 0.30, x_face, y - wdt / 2 - 0.05, y + wdt / 2 + 0.05))

    def fcol(y, z0, z1, r):
        """Engaged column on a pedestal against the frontispiece face, sunk a third into it."""
        ped_h = 1.6 if z0 < 1.0 else 0.9
        pw = 2.9 * r
        cxx = fx0 - r * 0.62
        c.add(_tag(kit.box(cxx - pw / 2, fx0 + EMBED, y - pw / 2, y + pw / 2, z0, z0 + ped_h, FTRIM), "facade-columns"),
              collide=False)
        kw = dict(plinth=(2.7 * r, 0.6 * r), base_h=0.5 * r, capital_h=2.0 * r, abacus=(3.0 * r, 0.4 * r))
        shaft = (z1 - z0 - ped_h) - (0.6 * r + 0.5 * r + 2.0 * r + 0.4 * r)
        col = kit.column(r, shaft, FTRIM, segments=16, **kw)
        c.add(_tag(translate(col, cxx, y, z0 + ped_h), "facade-columns"), collide=False)
        if z0 < 1.0:
            c.colliders.append((cxx - pw / 2, fx0, y - pw / 2, y + pw / 2))

    for y in (13.9, 13.1, 9.1, 8.3):                     # chapel fronts
        for s in (-1, 1):
            fpil(s * y, xf, 0.0, LOW_TOP - 1.6)
    for y in (7.15, 5.4):                                # frontispiece
        for s in (-1, 1):
            fpil(s * y, fx0, 0.0, LOW_TOP - 1.6)
            fpil(s * y, fx0, LOW_TOP + 0.6, UP_TOP - 1.4, 0.56)
    for y in (4.35,):                                    # columns flanking the portal bay
        for s in (-1, 1):
            fcol(s * y, 0.0, LOW_TOP - 1.6, 0.36)
            fcol(s * y, LOW_TOP + 0.6, UP_TOP - 1.4, 0.32)
    for s in (-1, 1):                                    # upper side fields
        fpil(s * 8.3, xf, LOW_TOP + 0.6, UP_TOP - 1.4, 0.56)

    # Lower entablature and cornice, breaking forward over the frontispiece
    for x_face, y0, y1 in ((xf, -yo, yo), (fx0, -fh - 0.3, fh + 0.3)):
        c.add(_tag(kit.box(x_face - 0.34, x_face + EMBED, y0 - 0.1, y1 + 0.1, LOW_TOP - 1.6, LOW_TOP, FTRIM), "facade"), collide=False)
        c.add(_tag(kit.box(x_face - 0.62, x_face + EMBED, y0 - 0.3, y1 + 0.3, LOW_TOP, LOW_TOP + 0.6, FTRIM), "facade"), collide=False)
    # Upper entablature and cornice
    for x_face, y0, y1 in ((xf, -UP_HALF, UP_HALF), (fx0, -fh - 0.3, fh + 0.3)):
        c.add(_tag(kit.box(x_face - 0.30, x_face + EMBED, y0 - 0.1, y1 + 0.1, UP_TOP - 1.4, UP_TOP, FTRIM), "facade"), collide=False)
        c.add(_tag(kit.box(x_face - 0.55, x_face + EMBED, y0 - 0.25, y1 + 0.25, UP_TOP, UP_TOP + 0.6, FTRIM), "facade"), collide=False)

    # Crowning triangular pediment over the upper storey, with raking cornices
    z0 = UP_TOP + 0.6
    half = UP_HALF + 0.25
    c.add(_tag(extrude([(-half, z0), (half, z0), (0.0, PED_TOP)], "x", fx0 + 0.1, 0.0, FACADE), "pediment"), collide=False)
    for s in (-1, 1):
        rc = [(0.0, PED_TOP), (s * (half + 0.3), z0), (s * (half + 0.3), z0 + 0.42), (0.0, PED_TOP + 0.42)]
        c.add(_tag(extrude(rc, "x", fx0 - 0.25, 0.0, FTRIM), "pediment"), collide=False)
    # A gilded cross on the apex
    c.add(kit.box(-0.5 * 0 - 0.6 + fx0 + 0.45, fx0 + 0.75, -0.09, 0.09, PED_TOP + 0.4, PED_TOP + 2.4, GILT), collide=False)
    c.add(kit.box(fx0 + 0.45 - 0.6, fx0 + 0.75, -0.6, 0.6, PED_TOP + 1.65, PED_TOP + 1.85, GILT), collide=False)

    # Volutes (F19): big consoles from the upper storey down to the lower cornice over the chapel
    # fronts, falling steeply from the upper storey and flattening outward (convex vertical slices),
    # with a raised scroll band along the curve and a curl at each end. They stand within the lower
    # wall's thickness.
    vy0, vy1 = UP_HALF - 0.05, OUT_Y - 0.5
    vz0, vz1 = LOW_TOP + 0.6, UP_TOP - 1.6
    vx0, vx1 = xf - 0.12, -0.15
    nv = 14
    curve = [(vy0 + (vy1 - vy0) * i / nv, vz0 + (vz1 - vz0) * (1.0 - math.sin(0.5 * math.pi * i / nv)))
             for i in range(nv + 1)]
    for i in range(nv):
        (ya, za), (yb, zb) = curve[i], curve[i + 1]
        quad = [(ya, vz0 - EMBED), (yb, vz0 - EMBED), (yb, max(vz0 + 0.35, zb)), (ya, max(vz0 + 0.35, za))]
        _mirror_tagged(c, _tag(extrude(quad, "x", vx0, vx1, FTRIM), "volutes"))
        # scroll band: 0.25 m proud of the console's face, 0.45 m deep along the curve
        za2, zb2 = max(vz0 + 0.35, za), max(vz0 + 0.35, zb)
        band = [(ya, za2 - 0.45), (yb, zb2 - 0.45), (yb, zb2 + 0.12), (ya, za2 + 0.12)]
        _mirror_tagged(c, _tag(extrude(band, "x", vx0 - 0.25, vx0 + EMBED, FTRIM), "volutes"))
    for vy, vz, vr in ((vy0 + 0.75, vz1 - 0.2, 0.75), (vy1 - 0.35, vz0 + 0.75, 0.6)):
        poly = [(vy + vr * math.cos(2 * math.pi * k / 16), vz + vr * math.sin(2 * math.pi * k / 16)) for k in range(16)]
        _mirror_tagged(c, _tag(extrude(poly, "x", vx0 - 0.32, vx0 + 0.3, FTRIM), "volutes"))

    # Main portal (F20): two columns carrying an entablature and a triangular pediment, set inside a
    # larger segmental pediment carried by the frontispiece behind them.
    for sy in (-2.3, 2.3):
        col = kit.column(0.27, 5.1, FTRIM, segments=14, plinth=(0.74, 0.5), base_h=0.25, capital_h=0.55,
                         abacus=(0.78, 0.16))
        c.add(_tag(translate(col, fx0 - 0.36, sy, 0.0), "portal"), collide=False)
        c.colliders.append((fx0 - 0.74, fx0, sy - 0.4, sy + 0.4))
    zt = kit.column_height(0.27, 5.1, plinth=(0.74, 0.5), base_h=0.25, capital_h=0.55, abacus=(0.78, 0.16))
    c.add(_tag(kit.box(fx0 - 0.78, fx0 + EMBED, -2.8, 2.8, zt, zt + 0.75, FTRIM), "portal"), collide=False)
    zp = zt + 0.75
    c.add(_tag(extrude([(-3.0, zp), (3.0, zp), (0.0, zp + 1.3)], "x", fx0 - 0.8, fx0 + EMBED, FTRIM), "portal"),
          collide=False)
    # Segmental pediment: a curved band 0.35 m deep on its own base, wider and higher than the triangle
    r_seg, rise = 3.6, 2.2
    zc = zp + 0.35 + rise - r_seg                         # circle centre (below the springing line)
    a0 = math.acos(3.3 / r_seg)
    c.add(_tag(kit.box(fx0 - 0.42, fx0 + EMBED, -3.8, -2.85, zp - 0.05, zp + 0.5, FTRIM), "portal"), collide=False)
    c.add(_tag(kit.box(fx0 - 0.42, fx0 + EMBED, 2.85, 3.8, zp - 0.05, zp + 0.5, FTRIM), "portal"), collide=False)
    n_seg = 12
    for k in range(n_seg):
        t0 = a0 + (math.pi - 2 * a0) * k / n_seg
        t1 = a0 + (math.pi - 2 * a0) * (k + 1) / n_seg
        q = [(r_seg * math.cos(t0), zc + r_seg * math.sin(t0)), (r_seg * math.cos(t1), zc + r_seg * math.sin(t1)),
             ((r_seg + 0.4) * math.cos(t1), zc + (r_seg + 0.4) * math.sin(t1)),
             ((r_seg + 0.4) * math.cos(t0), zc + (r_seg + 0.4) * math.sin(t0))]
        q = [(-y, z) for y, z in q]
        c.add(_tag(extrude(q, "x", fx0 - 0.42, fx0 + EMBED, FTRIM), "portal"), collide=False)
    # Door frame round the main arch
    _arch_frame_x(c, 0.0, pm_sp, pm_w / 2 + 0.02, pm_w / 2 + 0.34, fx0, "portal")
    for s in (-1, 1):
        y0, y1 = sorted((s * (pm_w / 2 + 0.02), s * (pm_w / 2 + 0.34)))
        c.add(_tag(kit.box(fx0 - 0.12, fx0 + EMBED, y0, y1, 0.0, pm_sp, FTRIM), "portal"), collide=False)
    # Inscription panel over the portal and frames round the side doors
    c.add(_tag(kit.box(fx0 - 0.14, fx0 + EMBED, -1.9, 1.9, 10.2, 12.4, FTRIM), "portal"), collide=False)
    for s in (-1, 1):
        yc = s * SIDE_DOOR_Y
        c.add(_tag(kit.box(xf - 0.26, xf + EMBED, yc - 1.25, yc + 1.25, ps_sp + 1.2, ps_sp + 1.5, FTRIM), "portal"), collide=False)
        c.add(_tag(extrude([(yc - 1.3, ps_sp + 1.5), (yc + 1.3, ps_sp + 1.5), (yc, ps_sp + 2.2)], "x", xf - 0.3, xf + EMBED, FTRIM),
                   "portal"), collide=False)
    # Window frame and its little segmental hood
    c.add(_tag(kit.box(fx0 - 0.16, fx0 + EMBED, -ww / 2 - 0.35, ww / 2 + 0.35, wsill - 0.35, wsill, FTRIM), "facade"), collide=False)
    c.add(_tag(kit.box(fx0 - 0.30, fx0 + EMBED, -ww / 2 - 0.55, ww / 2 + 0.55, wtop + 0.35, wtop + 0.65, FTRIM), "facade"), collide=False)

    _front_figures(c)
    # Open door leaves folded inside the main portal
    for s in (-1, 1):
        y0, y1 = sorted((s * (pm_w / 2 + 0.05), s * (pm_w / 2 + 1.75)))
        c.add(kit.box(0.02, 0.14, y0, y1, 0.02, 4.0, DOOR), collide=False)
    return seed


# (scanned figure, y, wall face x, foot z, height of the figure): saints over the side doors, allegories beside the
# west window, as the niches of Santa Susanna in Rome hold two saints below and two above (added-furnishings.md F8).
# y > 0 is north, on the left of a visitor facing the front.
FRONT_FIGURES = (
    ("regnaudin_catherine", SIDE_DOOR_Y, -FACADE_T, 7.3, 2.3),
    ("quellinus_warrior_saint", -SIDE_DOOR_Y, -FACADE_T, 7.3, 2.3),
    ("quellinus_humility", 2.9, -FACADE_T - FRONT_D, 18.0, 2.0),
    ("church_allegory", -2.9, -FACADE_T - FRONT_D, 18.0, 2.2),
)


def _front_figures(c):
    """Carved figures on the front (added-furnishings.md F8 to F12): four scans of 17th-century church sculpture, each on a
    console in a stone frame with an arched field and a small pediment. The grouping is ours."""
    e = EMBED
    for name, y, xf, z, height in FRONT_FIGURES:
        depth, width, tall = statuary.size(name)
        k = height / tall
        half = max(0.62, k * width / 2 + 0.06)
        d, deep = 0.34, k * depth + 0.12                  # the frame's and the console's depth
        spring = z + height + 0.12
        parts = []
        for s in (-1, 1):                                 # jambs, imposts
            y0, y1 = sorted((y + s * half, y + s * (half + 0.2)))
            parts.append(kit.box(xf - d, xf + e, y0, y1, z - e, spring + e, FTRIM))
            parts.append(kit.box(xf - d - 0.05, xf + e, y0 - 0.03, y1 + 0.03, spring - 0.14, spring, FTRIM))
        n = 10
        for i in range(n):                                # the arch over them, in one ring of blocks
            a, b = math.pi * i / n, math.pi * (i + 1) / n
            q = [(y + r * math.cos(t), spring - 0.02 + r * math.sin(t)) for r, t in ((half, a), (half + 0.2, a), (half + 0.2, b), (half, b))]
            parts.append(extrude(q, "x", xf - d + 0.02, xf + e, FTRIM))
        top = spring + half + 0.18
        parts.append(kit.box(xf - d - 0.06, xf + e, y - half - 0.26, y + half + 0.26, top, top + 0.16, FTRIM))
        parts.append(extrude([(y - half - 0.26, top + 0.14), (y + half + 0.26, top + 0.14), (y, top + 0.55)], "x", xf - d - 0.02, xf + e, FTRIM))
        parts.append(kit.box(xf - deep, xf + e, y - half - 0.22, y + half + 0.22, z - 0.16, z, FTRIM))
        parts.append(kit.box(xf - deep * 0.7, xf + e, y - half * 0.8, y + half * 0.8, z - 0.36, z - 0.16 + e, FTRIM))
        parts.append(kit.box(xf - deep * 0.4, xf + e, y - half * 0.5, y + half * 0.5, z - 0.58, z - 0.36 + e, FTRIM))
        for m in parts:
            c.add(_tag(m, "facade"), collide=False)
        c.add(_tag(statuary.figure(name, SCULPTURE, (xf - 0.02, y, z - 0.01), scale=k), "facade"), collide=False)
        c.sculpture.append(name)


BELFRY = (41.5, Y_WALL + 2.2)            # over the solid north-east crossing pier (x 40..43, y 9..13.5)
BELFRY_HALF = 1.3


def _belfry(c):
    """A small bell tower rising from the pier behind the north transept: a minor addition, as in most
    Baroque churches of Rome (added-furnishings.md F7). One closed stage, a bell chamber, a lead cupola; the form is ours."""
    x, y = BELFRY
    h = BELFRY_HALF
    z1 = 30.4
    for m in BT.shaft(x, y, h, EAVE - 1.0, z1, FACADE, FTRIM, pier=0.4):
        c.add(m, collide=False)
    m, z = BT.cornice(x, y, h, z1, FTRIM, steps=((0.12, 0.15), (0.26, 0.17)))
    c.add(m, collide=False)
    for m in BT.chamber(x, y, h - 0.1, z - EMBED, z + 3.6, FACADE, FTRIM, GILT, 1.0, 0.6, 2.2, t=0.35, pier=0.38, bell_r=0.42):
        c.add(m, collide=False)
    m, z = BT.cornice(x, y, h - 0.1, z + 3.6, FTRIM, steps=((0.12, 0.15), (0.28, 0.17)))
    c.add(m, collide=False)
    c.add(kit.lathe([(0.0, z - EMBED), (1.22, z - EMBED), (1.25, z + 0.25), (1.12, z + 0.7), (0.78, z + 1.1), (0.42, z + 1.35), (0.3, z + 1.65),
                     (0.36, z + 1.8), (0.0, z + 2.25)], 16, DOME_ROOF, center=(x, y)), collide=False)
    for m in BT.cross(x, y, z + 2.15, 1.1, GILT):
        c.add(m, collide=False)


def _flip_x_wall(m, x0, x1):
    """A wall placed with deg 90 runs along +y with its thickness toward -x from its origin; this
    is a no-op kept for readability (the frontispiece wall is placed to span x0..x1 already)."""
    return m


def _arch_frame_x(c, yc, zc, r_in, r_out, x_face, tag, n=12):
    for k in range(n):
        a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
        q = [(yc + r_in * math.cos(a0), zc + r_in * math.sin(a0)), (yc + r_out * math.cos(a0), zc + r_out * math.sin(a0)),
             (yc + r_out * math.cos(a1), zc + r_out * math.sin(a1)), (yc + r_in * math.cos(a1), zc + r_in * math.sin(a1))]
        c.add(_tag(extrude(q, "x", x_face - 0.14, x_face + EMBED, FTRIM), tag), collide=False)


def _roof(x0, x1, half):
    """A tiled gable roof over walls whose outer faces are `half` from the ridge. Its edge stands 6 cm
    before them: flush with the brick it baked as a black strip under the eaves."""
    lip = 0.06
    return kit.gable_roof(x0, x1, -half - lip, half + lip, EAVE - lip * (RIDGE - EAVE) / half, RIDGE, 0.0, ROOF, thickness=ROOF_T)


def _nave(c, seed):
    """Nave walls with the chapel arches below and the lunette windows above, the wall-pillars
    with their coupled pilasters, the continuous entablature, and the barrel vault with lunettes
    and gilded bands over the pilasters."""
    aw, asp = CHAPEL_ARCH
    arch_ops = [Opening(i * BAY + CHAPEL_W / 2 - aw / 2, aw, 0.0, asp, "round") for i in range(N_CHAPELS)]
    low, low_fps = placed_wall(X_NAVE1, SPRING, WALL_T, arch_ops, PLASTER, 0, (0.0, NAVE_HALF, 0.0), n=16)
    _mirror_tagged(c, low)
    c.colliders.extend(_mirror_fp(low_fps))
    ww, wsill, wsp = LUN_WIN
    win_ops = [Opening(i * BAY + CHAPEL_W / 2 - ww / 2, ww, wsill - SPRING, wsp - SPRING, "round") for i in range(N_CHAPELS)]
    up_len = X_NAVE1 - ARCH_T + EMBED
    up, _ = placed_wall(up_len, EAVE - SPRING, WALL_T, win_ops, BRICK, 0, (0.0, NAVE_HALF, SPRING), n=16)
    _mirror_tagged(c, up)
    for i, op in enumerate(win_ops):
        w, pane = opening_window(f"lunette-n-{i}", op, WALL_T, 0, (0.0, NAVE_HALF, SPRING), "front", glass="clear", seed=seed)
        seed += 1
        c.windows.append(w)
        c.add(_tag(pane, "lunette"), collide=False)
        c.windows.append(ch.mirror_window(w, f"lunette-s-{i}"))
        c.add(_tag(mirror_y(pane), "lunette"), collide=False)

    # Wall-pillars between the chapels (the last one is the west crossing pier, full height)
    for i in range(N_CHAPELS):
        x0, x1 = i * BAY + CHAPEL_W, (i + 1) * BAY
        last = i == N_CHAPELS - 1
        lower = kit.box(x0, x1, Y_WALL, CHAPEL_Y1, 0.0, PIER_TOP, PLASTER)
        _mirror_tagged(c, lower)
        c.colliders += [(x0, x1, Y_WALL, CHAPEL_Y1), (x0, x1, -CHAPEL_Y1, -Y_WALL)]
        if last:
            _mirror_tagged(c, kit.box(x0, x1, Y_WALL, CHAPEL_Y1, PIER_TOP, EAVE, BRICK))
        # Coupled pilasters on the nave face; the entablature breaks forward only at the crossing (F14)
        xc = (x0 + x1) / 2
        for s in (-1, 1):
            _coupled(c, xc, s * NAVE_HALF, -s)
            if last:
                _ressaut(c, xc, s * NAVE_HALF, -s)
    # Small box-like galleries over the chapel arches, below the entablature (F15): a gilded
    # latticed balcony front on a corbel, set against the wall
    for i in range(N_CHAPELS):
        xc = i * BAY + CHAPEL_W / 2
        parts = [kit.box(xc - 1.1, xc + 1.1, NAVE_HALF - 0.55, NAVE_HALF + EMBED, 10.05, 10.25, PLASTER),
                 kit.box(xc - 0.7, xc + 0.7, NAVE_HALF - 0.35, NAVE_HALF + EMBED, 9.6, 10.05, PLASTER)]
        grille = [kit.box(xc - 1.1, xc + 1.1, NAVE_HALF - 0.58, NAVE_HALF - 0.5, 10.25, 11.25, GILT),
                  kit.box(xc - 1.1, xc + 1.1, NAVE_HALF - 0.6, NAVE_HALF + EMBED, 11.25, 11.35, GILT),
                  kit.box(xc - 1.0, xc + 1.0, NAVE_HALF - 0.02, NAVE_HALF + EMBED, 10.25, 12.4, WOOD)]
        for k in range(7):
            xg = xc - 0.9 + 0.3 * k
            grille.append(kit.box(xg - 0.025, xg + 0.025, NAVE_HALF - 0.08, NAVE_HALF + EMBED, 11.35, 12.4, GILT))
        grille.append(kit.box(xc - 1.0, xc + 1.0, NAVE_HALF - 0.1, NAVE_HALF + EMBED, 12.4, 12.5, GILT))
        _mirror_tagged(c, merge(parts, material=PLASTER))
        g = merge(grille[:2] + grille[3:], material=GILT)
        _mirror_tagged(c, _tag(g, "gallery"))
        _mirror_tagged(c, grille[2])
    # Entablature along the nave walls and across the west wall
    for s in (-1, 1):
        _entablature_run(c, 0.0, X_NAVE1, s * NAVE_HALF, -s, tag="entablature" if s > 0 else None)
    parts = []
    for z0, z1, d in ((ENT_Z0, ENT_Z0 + 1.35, 0.30), (ENT_Z0 + 1.35, ENT_Z1, 0.60)):
        parts.append(kit.box(-EMBED, d, -NAVE_HALF + 0.62, NAVE_HALF - 0.62, z0, z1, PLASTER))
    c.add(merge(parts, material=PLASTER), collide=False)
    # Archivolts round the chapel arches
    for i in range(N_CHAPELS):
        xc = i * BAY + CHAPEL_W / 2
        for s in (-1, 1):
            _archivolt(c, xc, asp, aw / 2 + 0.01, aw / 2 + 0.38, s * NAVE_HALF, -s, material=ALTAR_MAT, tag="chapel")

    # Barrel vault with lunettes (one mesh), and plain gilded-edged bands over the pilasters
    vault = translate(lunette_vault(vault_xs(), VAULT_R, VAULT_T, lunette_z, PLASTER), 0.0, 0.0, SPRING)
    c.add(_tag(vault, "nave-vault"), collide=False)
    for i in range(N_CHAPELS):
        xc = i * BAY + CHAPEL_W + 1.5
        if xc + 1.0 > X_NAVE1 - ARCH_T:
            continue
        band = _vault_band(xc - 0.95, xc + 0.95, VAULT_R - 0.16, VAULT_R + EMBED, PLASTER)
        c.add(translate(band, 0.0, 0.0, SPRING), collide=False)
        for dx in (-1.0, 0.95):
            fil = _vault_band(xc + dx, xc + dx + 0.05, VAULT_R - 0.20, VAULT_R - 0.10, GILT)
            c.add(translate(fil, 0.0, 0.0, SPRING), collide=False)
    # The painting over the whole nave crown (baroque-furnishings.md F15) in a gilded stucco frame that runs over
    # the bands; its foot lies to the east, so it stands upright for who walks in and looks up
    px0, px1 = BV.X0, BV.X0 + BV.LENGTH
    half = BV.LENGTH * BV.VAULT.aspect("triumph") / 2 / (VAULT_R - 0.24)
    c.add(_vault_picture(px0, px1, VAULT_R - 0.24, VAULT_R - 0.05, half), collide=False)
    fr = 0.32
    for x0, x1 in ((px0 - fr, px0 + 0.05), (px1 - 0.05, px1 + fr)):
        m = _vault_band(x0, x1, VAULT_R - 0.36, VAULT_R + EMBED, GILT, n=10, a0=math.pi / 2 - half - fr / VAULT_R, a1=math.pi / 2 + half + fr / VAULT_R)
        c.add(_tag(translate(m, 0.0, 0.0, SPRING), "vault-painting"), collide=False)
    for a in (math.pi / 2 - half - fr / VAULT_R, math.pi / 2 + half - 0.05 / VAULT_R):
        m = _vault_band(px0 + 0.04, px1 - 0.04, VAULT_R - 0.35, VAULT_R + EMBED, GILT, n=2, a0=a, a1=a + (fr + 0.05) / VAULT_R)
        c.add(translate(m, 0.0, 0.0, SPRING), collide=False)

    # Nave roof (stops at the west crossing arch wall; the drum gables close it)
    c.add(_roof(-0.3, X_NAVE1 - ARCH_T - 0.05, Y_WALL),
          collide=False)
    return seed


def _clad(length, gap=None):
    """Marble facing of a chapel wall in a local frame: x 0..length, the wall face at y = 0, facing -y, from the
    chapel floor to the vault (marble in the chapels: baroque-furnishings.md F10; the pattern is ours). A panelled
    dado, a pale field in a red frame, a string course and a cornice, each 5 cm into the wall. `gap`: (x0, x1, top)
    of a door the facing leaves free."""
    z0, z1 = CHAPEL_STEP - EMBED, CHAPEL_SPRING
    dado, cornice = 1.25, z1 - 0.32
    out = []

    def field(x0, x1, za, zb):
        out.append(kit.box(x0, x1, -0.03, EMBED, za, zb, MARBLE))
        if x1 - x0 > 0.9:
            a0, a1, b0, b1, w = x0 + 0.3, x1 - 0.3, za + 0.4, zb - 0.35, 0.14  # only a red frame: whole red panels
            out.extend([kit.box(a0, a1, -0.05, -0.01, b0, b0 + w, RED), kit.box(a0, a1, -0.05, -0.01, b1 - w, b1, RED),  # left the chapel black
                        kit.box(a0, a0 + w, -0.05, -0.01, b0 + w, b1 - w, RED), kit.box(a1 - w, a1, -0.05, -0.01, b0 + w, b1 - w, RED)])
    spans = [(0.0, length)] if gap is None else [(0.0, gap[0]), (gap[1], length)]
    for x0, x1 in spans:
        out.append(kit.box(x0, x1, -0.06, EMBED, z0, dado, REVET))
        out.append(kit.box(x0, x1, -0.10, EMBED, dado - 0.02, dado + 0.12, ALTAR_MAT))
        field(x0, x1, dado + 0.1, cornice + 0.02 if gap is None else gap[2])
    if gap is not None:
        field(0.0, length, gap[2], cornice + 0.02)
    out.append(kit.box(0.0, length, -0.14, EMBED, cornice, z1 - 0.02, ALTAR_MAT))
    return out


def _chapels(c, seed):
    """Six side chapels between the wall-pillars: one step up, a small barrel vault across, an
    oculus over an altar with a retable, an outer wall and a lean-to roof."""
    for i in range(N_CHAPELS):
        x0, x1 = i * BAY, i * BAY + CHAPEL_W
        xc = (x0 + x1) / 2
        vault = kit.barrel_vault(CHAPEL_W, CHAPEL_Y1 + EMBED - (Y_WALL - EMBED), 0.3, "round", PLASTER, n=16)
        _mirror_tagged(c, translate(rotate_z(vault, 90), xc, Y_WALL - EMBED, CHAPEL_SPRING))
        # Marble walls: the two sides and the strips of the outer wall beside the retable
        depth = CHAPEL_Y1 - Y_WALL
        door = (SIDE_DOOR_Y - Y_WALL - PORTAL_SIDE[0] / 2 - 0.1, SIDE_DOOR_Y - Y_WALL + PORTAL_SIDE[0] / 2 + 0.1, 4.6)
        for m in _clad(depth, door if i == 0 else None):
            _mirror_tagged(c, place(m, 90, (x0, Y_WALL, 0.0)))
        for m in _clad(depth):
            _mirror_tagged(c, place(m, -90, (x1, CHAPEL_Y1, 0.0)))
        strip = (CHAPEL_W - 3.6) / 2
        for x in (x0 + 0.02, x1 - strip - 0.02):
            for m in _clad(strip):
                _mirror_tagged(c, place(m, 0, (x, CHAPEL_Y1, 0.0)))
        # Altar and retable against the outer wall
        alt = _altar_block(2.2, 0.9)
        for s in (-1, 1):
            slot = f"chapel_{'n' if s > 0 else 's'}{i}"
            ret = _retable(3.6, CHAPEL_TOP - 1.2 - 0.3, 0.55, 1, slot, CHAPEL_CANVAS_MID)
            deg = 0 if s > 0 else 180
            org = (xc, s * CHAPEL_Y1, CHAPEL_STEP)
            _place_against(c, alt, deg, org, tag="side-altar", collide_first=False)  # quiz box: the altar
            _place_against(c, ret[:-1], deg, org, tag=None)
            c.colliders.append((xc - 1.2, xc + 1.2, *sorted((s * (CHAPEL_Y1 - 1.05), s * CHAPEL_Y1)), CHAPEL_STEP + 1.0))
            for e in (-1, 1):  # the retable's columns
                c.colliders.append((*sorted((xc + e * 1.2, xc + e * 1.8)), *sorted((s * (CHAPEL_Y1 - 0.6), s * CHAPEL_Y1))))
            _altar_dressing(c, xc, s, CHAPEL_STEP + 1.0, 0.55, 0.8, 0.62)
            m, p = furnish.hanging_lamp(4.6, CHAPEL_TOP + 0.02, radius=0.12)  # clear of the painting as seen from the nave
            lamp = (xc, s * (CHAPEL_Y1 - 1.9), 0.0)
            c.add(translate(m, *lamp), collide=False)
            c.lamps.append((lamp[0], lamp[1], p[2]))
            # the canvas is its painting's own quiz box
            c.add(_tag(place(ret[-1], deg, org), AP.TAGS[slot]), collide=False)
    # Outer wall, without windows: the chapels stay dark, lit from the nave (F23)
    # (in pieces that break at the wall-pillars, so each chapel's and the transept's inner face is
    # its own face and takes plaster; the joints are hidden behind the pillars)
    cuts = sorted({0.0, PIER_E1} | {i * BAY + d for i in range(N_CHAPELS) for d in (CHAPEL_W, BAY)} | {X_CROSS1})
    for xa, xb in zip(cuts, cuts[1:]):
        ow, ofps = placed_wall(xb - xa, PIER_TOP, WALL_T, [], BRICK, 0, (xa, CHAPEL_Y1, 0.0))
        _mirror_tagged(c, ow)
        c.colliders.extend(_mirror_fp(ofps))
    # Lean-to roofs over the chapels, from the nave wall down past the outer wall
    sec = [(Y_WALL + 0.02, SPRING - 0.05), (OUT_Y + OVERHANG, PIER_TOP - 0.05),
           (OUT_Y + OVERHANG, PIER_TOP - 0.05 - ROOF_T), (Y_WALL + 0.02, SPRING - 0.05 - ROOF_T)]
    _mirror_tagged(c, extrude(sec, "x", -0.2, X_NAVE1 - 3.0 - 0.02, ROOF))
    return seed


def _transepts(c, seed):
    """Shallow transept arms (x 24..40) reaching only as far as the chapels: barrel vault along
    the arm, an end wall with a high window over a large altar, a confessional on the west side."""
    arm = CHAPEL_Y1 - (NAVE_HALF + ARCH_T - EMBED)
    for s in (-1, 1):
        # East crossing pier (the west one is the last wall-pillar)
        for z0, z1 in ((0.0, PIER_TOP), (PIER_TOP, EAVE)):
            c.add(kit.box(X_CROSS1, PIER_E1, *sorted((s * Y_WALL, s * CHAPEL_Y1)), z0, z1, BRICK), collide=False)
        c.colliders.append((X_CROSS1, PIER_E1, *sorted((s * Y_WALL, s * CHAPEL_Y1))))
        # Barrel vault along the arm, from 5 cm inside the crossing arch wall to 5 cm into the end wall
        y_start = s * (NAVE_HALF + ARCH_T - EMBED)
        bv = rotate_z(kit.barrel_vault(CROSS, arm + EMBED, VAULT_T, "round", PLASTER, n=28), 90 if s > 0 else -90)
        c.add(_tag(translate(bv, CX, y_start, SPRING), "transept"), collide=False)
        # Entablature round the arm: on both crossing piers' faces and along the end wall
        for xf, inward in ((X_NAVE1, 1), (X_CROSS1, -1)):
            parts = []
            for z0, z1, d in ((ENT_Z0, ENT_Z0 + 1.35, 0.30), (ENT_Z0 + 1.35, ENT_Z1, 0.60)):
                a, b = xf - inward * EMBED, xf + inward * d
                parts.append(kit.box(min(a, b), max(a, b), *sorted((s * Y_WALL, s * (CHAPEL_Y1 - 0.6))), z0, z1, PLASTER))
            c.add(merge(parts, material=PLASTER), collide=False)
        _entablature_run(c, X_NAVE1 + 0.0, X_CROSS1, s * CHAPEL_Y1, -s)
        # Coupled pilasters on the end wall flanking the altar
        for xc in (X_NAVE1 + 2.0, X_CROSS1 - 2.0):
            _coupled(c, xc, s * CHAPEL_Y1, -s)
        # Upper end wall with a high window, and its gable
        tw, tsill, tsp = (3.4, 15.3, 19.8)
        org = (X_NAVE1 - 3.0, s * CHAPEL_Y1 if s > 0 else -OUT_Y, PIER_TOP)
        inner = "front" if s > 0 else "back"
        op_l = Opening(3.0 + CROSS / 2 - tw / 2, tw, tsill - PIER_TOP, tsp - PIER_TOP, "round")
        w, pane = opening_window(f"trans-{'n' if s > 0 else 's'}", op_l, WALL_T, 0, org, inner, glass="clear", seed=seed)
        seed += 1
        c.windows.append(w)
        c.add(pane, collide=False)
        ew, _ = placed_wall(PIER_E1 - (X_NAVE1 - 3.0), EAVE - PIER_TOP, WALL_T, [op_l], BRICK, 0, org, n=16)
        c.add(ew, collide=False)
        g = [(X_NAVE1 - 3.0 - 0.3, EAVE), (PIER_E1 + 0.3, EAVE), ((X_NAVE1 - 3.0 + PIER_E1) / 2, RIDGE)]
        c.add(extrude(g, "y", *sorted((s * CHAPEL_Y1, s * OUT_Y)), BRICK), collide=False)
        # Transept roof, ridge along y from the drum to the end wall
        half_w = (PIER_E1 - (X_NAVE1 - 3.0)) / 2
        rl = OUT_Y + OVERHANG - (NAVE_HALF + ARCH_T + 0.05)
        roof = _roof(0.0, rl, half_w)
        roof = rotate_z(roof, 90)
        if s > 0:
            c.add(translate(roof, (X_NAVE1 - 3.0 + PIER_E1) / 2, NAVE_HALF + ARCH_T + 0.05, 0.0), collide=False)
        else:
            c.add(translate(roof, (X_NAVE1 - 3.0 + PIER_E1) / 2, -(OUT_Y + OVERHANG), 0.0), collide=False)
        # Large transept altar with a four-column retable
        org_a = (CX, s * CHAPEL_Y1, 0.0)
        deg = 0 if s > 0 else 180
        _place_against(c, _altar_block(2.8, 1.0), deg, org_a)
        c.colliders.append((CX - 1.5, CX + 1.5, *sorted((s * (CHAPEL_Y1 - 1.12), s * CHAPEL_Y1)), 1.0))
        for e in (-1, 1):  # the retable's columns on both sides of the altar
            c.colliders.append((*sorted((CX + e * 1.5, CX + e * 3.15)), *sorted((s * (CHAPEL_Y1 - 0.95), s * CHAPEL_Y1))))
        _altar_dressing(c, CX, s, 1.0, 0.62, 1.05, 0.88)
        slot = "transept_n" if s > 0 else "transept_s"
        ret = _retable(6.2, 12.2, 0.8, 2, slot, TRANSEPT_CANVAS_MID)
        _place_against(c, ret[:-1], deg, org_a)
        c.add(_tag(place(ret[-1], deg, org_a), AP.TAGS[slot]), collide=False)  # the painting's quiz box
        # A confessional against the west crossing pier's face in each arm, facing east
        conf, grille, ccols = confessional()
        yc = s * (Y_WALL + 0.8 + 1.5)
        c.add(place(grille, -90, (X_NAVE1, yc, FLOOR_TOP)), collide=False)
        cm = place(conf, -90, (X_NAVE1, yc, FLOOR_TOP))
        c.add(_tag(cm, "confessional"), collide=False)
        for fx0, fx1, fy0, fy1 in ccols:
            c.colliders.append(ch._place_footprint((fx0, fx1, fy0, fy1), -90, (X_NAVE1, yc, 0.0)))
        # an organ on a gilded gallery on the arm's east side
        for m in organ_gallery():
            c.add(_tag(place(m, -90, (X_CROSS1, s * (Y_WALL + CHAPEL_Y1) / 2, 6.6)), "organ" if m.material == "metal_tin" else None), collide=False)
    return seed


def _crossing(c, seed):
    """Four crossing arches, pendentives, a 16-sided drum with eight windows, a double-shell dome
    with ribs, and a lantern."""
    clear = CROSS - 2 * ARCH_INSET
    arch_h = PEND_Z1 - SPRING
    length = CROSS + 2 * ARCH_T
    arch_op = Opening(ARCH_T + ARCH_INSET, clear, 0.0, 0.05, "round")
    # West and east (across the nave and choir), north and south (into the transept arms), each
    # 5 cm shorter at the ends than the other pair's thickness so no two share a face plane.
    for origin, deg in (((X_NAVE1, -NAVE_HALF - ARCH_T, SPRING), 90), ((X_CROSS1 + ARCH_T, -NAVE_HALF - ARCH_T, SPRING), 90)):
        aw, _ = placed_wall(length, arch_h, ARCH_T, [arch_op], PLASTER, deg, origin, n=24)
        c.add(_tag(aw, "pendentives"), collide=False)
    op_ns = Opening(ARCH_T - EMBED + ARCH_INSET, clear, 0.0, 0.05, "round")
    for y in (NAVE_HALF, -NAVE_HALF - ARCH_T + EMBED):
        aw, _ = placed_wall(length - 2 * EMBED, arch_h, ARCH_T - EMBED, [op_ns], PLASTER, 0,
                            (X_NAVE1 - ARCH_T + EMBED, y, SPRING), n=24)
        c.add(_tag(aw, "pendentives"), collide=False)
    # Pendentives and the drum plinth
    half_out = CROSS / 2 + ARCH_T - 0.10
    c.add(REN._drum_plinth(CX, 0.0, DRUM_R, half_out + 0.01, PEND_Z1 - 0.4, DRUM_Z0 + 0.03, PLASTER, segments=32),
          collide=False)
    for k, pm in enumerate(REN._pendentives(CX, 0.0, DRUM_R, half_out, SPRING, PEND_Z1, PLASTER, n_rings=12, n_ang=12)):
        c.add(_pendentive_picture(pm, k), collide=False)
    ring = kit.lathe([(DRUM_R - 0.35, DRUM_Z0 - 0.25), (DRUM_R + 0.05, DRUM_Z0 - 0.25), (DRUM_R + 0.05, DRUM_Z0 + 0.2),
                      (DRUM_R - 0.35, DRUM_Z0 + 0.2), (DRUM_R - 0.35, DRUM_Z0 - 0.25)], 32, GILT, center=(CX, 0.0))
    c.add(ring, collide=False)

    # Drum: 16 facets, a window on every other one
    n = DRUM_FACETS
    r_v = DRUM_R / math.cos(math.pi / n)
    verts = [(CX + r_v * math.cos(2 * math.pi * k / n + math.pi / n), r_v * math.sin(2 * math.pi * k / n + math.pi / n))
             for k in range(n)]
    drum_h = DRUM_Z1 - DRUM_Z0
    for k in range(n):
        ax, ay = verts[(k + 1) % n]
        bx, by = verts[k]
        length = math.hypot(bx - ax, by - ay)
        deg = math.degrees(math.atan2(by - ay, bx - ax))
        ops = []
        if k % 2 == 0:
            w_, sill, spring = DRUM_WIN
            op = Opening(length / 2 - w_ / 2, w_, sill, spring, "round")
            win, pane = opening_window(f"drum-{k // 2}", op, DRUM_T, deg, (ax, ay, DRUM_Z0), "front", glass="clear", seed=seed)
            seed += 1
            c.windows.append(win)
            c.add(_tag(pane, "dome"), collide=False)
            ops.append(op)
        facet, _ = placed_wall(length, drum_h, DRUM_T, ops, FACADE, deg, (ax, ay, DRUM_Z0), n=12)
        c.add(_tag(facet, "dome"), collide=False)
        # Outside each corner a pilaster strip; inside a stucco pilaster
        ang = 2 * math.pi * k / n + math.pi / n
        nx, ny = math.cos(ang), math.sin(ang)
        vx, vy = verts[k]
        out_p = kit.box(-0.25, 0.25, -0.38, 0.38, DRUM_Z0, DRUM_Z1 - 0.5, FTRIM)
        c.add(_tag(translate(rotate_z(out_p, math.degrees(ang)), vx + (DRUM_T + 0.2) * nx, vy + (DRUM_T + 0.2) * ny, 0.0), "dome"),
              collide=False)
        in_p = kit.box(-0.16, 0.16, -0.22, 0.22, DRUM_Z0, DRUM_Z1, PLASTER)
        c.add(translate(rotate_z(in_p, math.degrees(ang)), vx - 0.10 * nx, vy - 0.10 * ny, 0.0), collide=False)
    c_r0, c_r1 = DRUM_R - 0.3, r_v + DRUM_T + 0.55
    c.add(_tag(kit.lathe([(c_r0, DRUM_Z1 - 0.5), (c_r1, DRUM_Z1 - 0.5), (c_r1, DRUM_Z1 + 0.2), (c_r0, DRUM_Z1 + 0.2),
                          (c_r0, DRUM_Z1 - 0.5)], 32, FTRIM, center=(CX, 0.0)), "dome"), collide=False)

    # Double-shell dome: painted inner shell (no ribs, as at Il Gesu), lead-covered outer shell with stone ribs
    segs, rings = 2 * DOME_RIBS, 16
    dome_in = _dome_picture(REN._dome_shell_open(DRUM_R, DOME_IN_T, DOME_IN_H, OCULUS_R, PLASTER, segments=2 * segs, rings=rings))
    c.add(translate(dome_in, CX, 0.0, DOME_Z0), collide=False)
    dome_out = translate(REN._dome_shell_open(DOME_OUT_R, DOME_OUT_T, DOME_OUT_H, _OC_OUT, DOME_ROOF, segments=segs, rings=rings),
                         CX, 0.0, DOME_OUT_Z0)
    c.add(_tag(dome_out, "dome"), collide=False)
    eye_z0 = DOME_Z0 + DOME_IN_H * math.sin(math.acos(OCULUS_R / DRUM_R)) - 0.07
    eye = kit.lathe([(OCULUS_R - 0.05, eye_z0), (OCULUS_R + 0.25, eye_z0), (OCULUS_R + 0.25, EYE_Z1),
                     (OCULUS_R - 0.05, EYE_Z1), (OCULUS_R - 0.05, eye_z0)], segs, FTRIM, center=(CX, 0.0))
    c.add(_tag(eye, "dome"), collide=False)
    phi_out = math.acos(min(0.99, _OC_OUT / DOME_OUT_R))
    r_ext, h_ext = DOME_OUT_R + DOME_OUT_T, DOME_OUT_H + DOME_OUT_T * 0.9
    for k in range(DOME_RIBS):
        ang = 2 * math.pi * k / DOME_RIBS + math.pi / DOME_RIBS
        c.add(_tag(REN._meridian_beam(r_ext, h_ext, ang, 0.20, 0.05, 0.34, FTRIM, phi_out, rings, (CX, 0.0), DOME_OUT_Z0),
                   "dome"), collide=False)

    # Gables closing the roof spaces where the nave, choir and transept roofs stop at the drum
    zg0, zg1 = PEND_Z1 - 0.05, RIDGE - 0.15
    tri = lambda c0, half: [(c0 - half, zg0), (c0 + half, zg0), (c0, zg1)]
    c.add(extrude(tri(0.0, Y_WALL - 0.2), "x", X_NAVE1 - ARCH_T - 0.45, X_NAVE1 - ARCH_T - 0.05, FACADE), collide=False)
    c.add(extrude(tri(0.0, Y_WALL - 0.2), "x", X_CROSS1 + ARCH_T + 0.05, X_CROSS1 + ARCH_T + 0.45, FACADE), collide=False)
    for s in (-1, 1):
        y0, y1 = sorted((s * (NAVE_HALF + ARCH_T + 0.0), s * (NAVE_HALF + ARCH_T + 0.04)))
        c.add(extrude(tri(CX, 10.0), "y", y0, y1, FACADE), collide=False)

    # Lantern: eight columns on a ring, volute buttresses, a cap, a gilded ball and cross
    lan_base = kit.lathe([(OCULUS_R - 0.05, LANTERN_Z0 - 0.3), (OCULUS_R + 0.6, LANTERN_Z0 - 0.3),
                          (OCULUS_R + 0.6, LANTERN_Z0 + 0.35), (OCULUS_R - 0.05, LANTERN_Z0 + 0.35),
                          (OCULUS_R - 0.05, LANTERN_Z0 - 0.3)], 16, FTRIM, center=(CX, 0.0))
    c.add(_tag(lan_base, "dome"), collide=False)
    for k in range(8):
        a = 2 * math.pi * k / 8
        lx, ly = CX + (OCULUS_R + 0.25) * math.cos(a), (OCULUS_R + 0.25) * math.sin(a)
        sh = (LANTERN_Z1 - LANTERN_Z0 - 0.65) - (0.25 + 0.15 + 0.35 + 0.08)
        lcol = kit.column(0.17, sh, FACADE, segments=10, plinth=(0.5, 0.25), base_h=0.15, capital_h=0.35, abacus=(0.52, 0.08))
        c.add(_tag(translate(lcol, lx, ly, LANTERN_Z0 + 0.35), "dome"), collide=False)
        butt = extrude([(OCULUS_R + 0.42, LANTERN_Z0 - 0.35), (OCULUS_R + 1.35, LANTERN_Z0 - 0.5),
                        (OCULUS_R + 0.55, LANTERN_Z0 + 1.9), (OCULUS_R + 0.42, LANTERN_Z0 + 1.9)], "y", -0.14, 0.14, FTRIM)
        c.add(_tag(translate(rotate_z(butt, math.degrees(a)), CX, 0.0, 0.0), "dome"), collide=False)
    c.add(_tag(kit.lathe([(0.0, LANTERN_Z1 - 0.4), (OCULUS_R + 0.6, LANTERN_Z1 - 0.4), (OCULUS_R + 0.6, LANTERN_Z1),
                          (0.9, LANTERN_Z1 + 0.9), (0.0, LANTERN_CAP)], 16, DOME_ROOF, center=(CX, 0.0)), "dome"),
          collide=False)
    orb_r = 0.36
    orb_zc = LANTERN_CAP + 0.3
    prof = [(max(0.0, orb_r * math.sin(math.pi * j / 10)), orb_zc - orb_r * math.cos(math.pi * j / 10)) for j in range(11)]
    c.add(kit.lathe(prof, 14, GILT, center=(CX, 0.0)), collide=False)
    c.add(kit.box(CX - 0.07, CX + 0.07, -0.07, 0.07, orb_zc + orb_r - 0.05, orb_zc + orb_r + 1.5, GILT), collide=False)
    c.add(kit.box(CX - 0.07, CX + 0.07, -0.56, 0.56, orb_zc + orb_r + 0.76, orb_zc + orb_r + 0.94, GILT), collide=False)
    return seed


def _choir_and_apse(c, seed):
    """Choir bay under a barrel vault and a semicircular apse under a half dome, both as high as
    the nave, with high windows, the entablature round them, and a half-cone roof over the apse."""
    choir_x0 = X_CROSS1 + ARCH_T - EMBED
    for s in (-1, 1):
        y0 = NAVE_HALF if s > 0 else -Y_WALL
        wops = [Opening(PIER_E1 - X_CROSS1 + (X_APSE - PIER_E1) / 2 - 1.2, 2.4, 8.4, 11.0, "round")]
        lw, lfps = placed_wall(X_APSE - X_CROSS1, SPRING, WALL_T, wops, BRICK, 0, (X_CROSS1, y0, 0.0), n=16)
        c.add(lw, collide=False)
        c.colliders.extend(lfps)
        w, pane = opening_window(f"choir-{'n' if s > 0 else 's'}", wops[0], WALL_T, 0, (X_CROSS1, y0, 0.0),
                                 "front" if s > 0 else "back", glass="clear", seed=seed)
        seed += 1
        c.windows.append(w)
        c.add(pane, collide=False)
        uw, _ = placed_wall(X_APSE - choir_x0, EAVE - SPRING, WALL_T, [], BRICK, 0, (choir_x0, y0, SPRING))
        c.add(uw, collide=False)
        _entablature_run(c, X_CROSS1 + ARCH_T, X_APSE, s * NAVE_HALF, -s)
        _coupled(c, PIER_E1 + 1.2 - 0.5, s * NAVE_HALF, -s)
    cbv = kit.barrel_vault(CROSS, X_APSE - choir_x0, VAULT_T, "round", PLASTER, n=28)
    c.add(translate(cbv, choir_x0, 0.0, SPRING), collide=False)
    c.add(_roof(X_CROSS1 + ARCH_T + 0.05, X_APSE, Y_WALL),
          collide=False)

    # Apse: polygon of facets as high as the choir walls, two windows, half dome, half-cone roof
    n_ap = APSE_FACETS
    angs = [-math.pi / 2 + math.pi * i / n_ap for i in range(n_ap + 1)]
    r_mid = APSE_R / math.cos(math.pi / (2 * n_ap))
    V = [(X_APSE + r_mid * math.cos(a), r_mid * math.sin(a)) for a in angs]
    V[0], V[-1] = (X_APSE, -APSE_R), (X_APSE, APSE_R)
    normals = []
    for i in range(n_ap):
        (ax, ay), (bx, by) = V[i + 1], V[i]
        length = math.hypot(bx - ax, by - ay)
        normals.append((-(by - ay) / length, (bx - ax) / length))
        deg = math.degrees(math.atan2(by - ay, bx - ax))
        ops = []
        if i in (1, n_ap - 2):
            op = Opening(length / 2 - 1.0, 2.0, 8.4, 11.0, "round")
            win, pane = opening_window(f"apse-{i}", op, APSE_T, deg, (ax, ay, 0.0), "front", glass="clear", seed=seed)
            seed += 1
            c.windows.append(win)
            c.add(pane, collide=False)
            ops.append(op)
        aw, fps = placed_wall(length, EAVE, APSE_T, ops, BRICK, deg, (ax, ay, 0.0), n=12)
        c.add(aw, collide=False)
        c.colliders.extend(fps)
    for i in range(1, n_ap):
        n0, n1 = normals[i - 1], normals[i]
        p = V[i]
        wedge = [p, (p[0] + APSE_T * n0[0], p[1] + APSE_T * n0[1]), (p[0] + APSE_T * n1[0], p[1] + APSE_T * n1[1])]
        c.add(extrude(wedge, "z", 0.0, EAVE, BRICK), collide=False)
    # and where the apse meets the choir walls (choir wall normals (0, -1) south, (0, 1) north)
    for p, n0, n1 in ((V[0], (0.0, -1.0), normals[0]), (V[-1], normals[-1], (0.0, 1.0))):
        wedge = [p, (p[0] + APSE_T * n0[0], p[1] + APSE_T * n0[1]), (p[0] + APSE_T * n1[0], p[1] + APSE_T * n1[1])]
        c.add(extrude(wedge, "z", 0.0, EAVE, BRICK), collide=False)
    c.add(translate(kit.half_dome(APSE_R + VAULT_T, PLASTER, n=24, thickness=VAULT_T), X_APSE, 0.0, SPRING), collide=False)
    # Apse arch: a band like the nave's over the joint of choir vault and half dome (their end faces
    # meet in one plane at X_APSE; the band covers that seam), with gilded fillets
    band = _vault_band(X_APSE - 0.45, X_APSE + 0.45, APSE_R - 0.2, APSE_R + EMBED, PLASTER)
    c.add(translate(band, 0.0, 0.0, SPRING), collide=False)
    for dx in (-0.5, 0.45):
        fil = _vault_band(X_APSE + dx, X_APSE + dx + 0.05, APSE_R - 0.24, APSE_R - 0.14, GILT)
        c.add(translate(fil, 0.0, 0.0, SPRING), collide=False)
    # Entablature round the apse, facet by facet
    for i in range(n_ap):
        (ax, ay), (bx, by) = V[i], V[i + 1]
        nx, ny = normals[i]
        for z0, z1, d in ((ENT_Z0, ENT_Z0 + 1.35, 0.30), (ENT_Z0 + 1.35, ENT_Z1, 0.60)):
            poly = [(ax + nx * EMBED, ay + ny * EMBED), (bx + nx * EMBED, by + ny * EMBED),
                    (bx - nx * d, by - ny * d), (ax - nx * d, ay - ny * d)]
            c.add(extrude(poly, "z", z0, z1, PLASTER), collide=False)
    r_roof = APSE_R + APSE_T + OVERHANG
    slope = (RIDGE - EAVE) / Y_WALL
    z_out = EAVE - OVERHANG * slope
    prof = [(0.0, RIDGE), (r_roof, z_out), (r_roof, z_out - ROOF_T), (0.0, RIDGE - ROOF_T)]
    c.add(half_lathe(prof, 16, ROOF, center=(X_APSE, 0.0)), collide=False)
    # Apse floor (sanctuary level)
    c.add(extrude(V, "z", -0.35, SANCT_Z, FLOOR_SANCT), collide=False)
    c.colliders.append((X_APSE, X_APSE + APSE_R, -APSE_R, APSE_R, SANCT_Z))
    return seed


def _floors_and_furnishings(c):
    """Floors, the raised sanctuary behind the communion rail, the high altar with its retable and
    tabernacle, candlesticks, the sanctuary lamp, and the pulpit with its sounding board."""
    c.add(kit.box(-FACADE_T, X_CROSS1, -NAVE_HALF, NAVE_HALF, -0.35, FLOOR_TOP, FLOOR), collide=False)
    for s in (-1, 1):
        y0, y1 = sorted((s * NAVE_HALF, s * CHAPEL_Y1))
        c.add(kit.box(X_NAVE1, X_CROSS1, y0, y1, -0.35, FLOOR_TOP, FLOOR), collide=False)
        for i in range(N_CHAPELS):
            x0, x1 = i * BAY, i * BAY + CHAPEL_W
            # two slabs: the room's, and the one under the arch, whose front stands 3 cm proud of the nave
            # wall (one slab as wide as the room lay in the wall's plane beside the arch: black specks)
            half = CHAPEL_ARCH[0] / 2 + EMBED
            ya, yb = sorted((s * (NAVE_HALF - 0.03), s * Y_WALL))
            c.add(kit.box((x0 + x1) / 2 - half, (x0 + x1) / 2 + half, ya, yb, -0.35, CHAPEL_STEP, FLOOR_SANCT), collide=False)
            ya, yb = sorted((s * Y_WALL, s * CHAPEL_Y1))
            c.add(kit.box(x0, x1, ya, yb, -0.35, CHAPEL_STEP, FLOOR_SANCT), collide=False)
            c.colliders.append((x0, x1, y0, y1, CHAPEL_STEP))
    # West parvis
    c.add(kit.box(-6.0, -FACADE_T - FRONT_D, -OUT_Y, OUT_Y, -0.2, 0.015, FACADE), collide=False)
    c.add(kit.box(-FACADE_T - FRONT_D, -FACADE_T, -OUT_Y, OUT_Y, -0.2, 0.015, FACADE), collide=False)
    # Sanctuary: four steps from the crossing, platform through the choir to the apse
    for k in range(4):
        top = (k + 1) * 0.15
        sx0 = SANCT_X0 - (3 - k) * 0.38
        c.add(kit.box(sx0, X_APSE, -NAVE_HALF, NAVE_HALF, top - 0.15, top, MARBLE if k < 3 else FLOOR_SANCT), collide=False)
        c.colliders.append((sx0, X_APSE, -NAVE_HALF, NAVE_HALF, top))
    # Communion rail with a gate in the middle (after the Council of Trent, F?)
    rx0, rx1 = RAIL_X
    for y0, y1 in ((-NAVE_HALF + 0.4, -RAIL_GAP), (RAIL_GAP, NAVE_HALF - 0.4)):
        parts = [kit.box(rx0 - 0.05, rx1 + 0.05, y0, y1, FLOOR_TOP - 0.01, 0.18, ALTAR_MAT),
                 kit.box(rx0 - 0.08, rx1 + 0.08, y0, y1, 0.86, 0.98, ALTAR_MAT)]
        n_b = int((y1 - y0) / 0.32)
        for k in range(n_b):
            yb = y0 + (k + 0.5) * (y1 - y0) / n_b
            parts.append(kit.lathe([(0.0, 0.17), (0.09, 0.17), (0.07, 0.3), (0.12, 0.52), (0.06, 0.78), (0.09, 0.87),
                                    (0.0, 0.87)], 8, ALTAR_MAT, center=((rx0 + rx1) / 2, yb)))
        for yp in (y0, y1):
            parts.append(kit.box(rx0 - 0.06, rx1 + 0.06, yp - 0.13 if yp == y1 else yp, yp if yp == y1 else yp + 0.13,
                                 0.17, 0.86, ALTAR_MAT))
        c.add(_tag(merge(parts, material=ALTAR_MAT), "communion-rail"), collide=False)
        c.colliders.append((rx0 - 0.08, rx1 + 0.08, y0, y1))

    # High altar built against the retable's rear structure (F39): mensa, tabernacle in the middle,
    # two stepped candle benches each side, the retable behind
    alt = _altar_block(3.4, 1.2, top=1.05)
    _place_against(c, alt, -90, (RETABLE_X, 0.0, SANCT_Z))
    c.colliders.append((RETABLE_X - 1.26, RETABLE_X, -1.76, 1.76, SANCT_Z + 1.05))
    az = SANCT_Z + 1.05
    benches = []
    for s in (-1, 1):
        y0, y1 = sorted((s * 0.52, s * 1.72))
        benches.append(kit.box(RETABLE_X - 0.62, RETABLE_X + EMBED, y0, y1, az - 0.05, az + 0.24, REVET))
        benches.append(kit.box(RETABLE_X - 0.32, RETABLE_X + EMBED, y0, y1, az + 0.24, az + 0.48, REVET))
    c.add(merge(benches, material=REVET), collide=False)
    tx = RETABLE_X - 0.42
    tab = merge([kit.box(tx - 0.30, RETABLE_X + EMBED, -0.4, 0.4, az - 0.05, az + 0.75, GILT),
                 kit.box(tx - 0.35, RETABLE_X + EMBED, -0.46, 0.46, az + 0.75, az + 0.85, GILT),
                 kit.lathe([(0.0, az + 0.85), (0.32, az + 0.85), (0.24, az + 1.1), (0.1, az + 1.25), (0.0, az + 1.35)],
                           12, GILT, center=(tx, 0.0))], material=GILT)
    c.add(_tag(tab, "high-altar"), collide=False)
    cands = []
    for dy, x, z in ((0.85, RETABLE_X - 0.47, az + 0.24), (1.45, RETABLE_X - 0.47, az + 0.24),
                     (1.15, RETABLE_X - 0.17, az + 0.48)):
        for s in (-1, 1):
            m, p = furnish.candlestick(0.62)
            c.add(translate(m, x, s * dy, z), collide=False)
            cands.append((x, s * dy, z + p[2]))  # the wax stands on the pan
    c.candles = sorted(cands)
    c.lamps += sorted(c.side_candles)  # flames only: sixteen more live lights would cost too much frame time
    ret = _retable(7.4, 13.4, 1.0, 2, "high", HIGH_CANVAS_MID)
    _place_against(c, ret[:-1], -90, (RETABLE_X + 1.0, 0.0, SANCT_Z))
    c.add(_tag(place(ret[-1], -90, (RETABLE_X + 1.0, 0.0, SANCT_Z)), AP.TAGS["high"]),
          collide=False)  # the painting's quiz box
    c.colliders.append((RETABLE_X - 0.1, RETABLE_X + 1.05, -3.95, 3.95))
    _sanctuary_lamp(c)

    # Pulpit on the north side at the second wall-pillar, facing the nave, with its sounding board
    px, py = PULPIT_C
    # inlaid coloured marble (baroque-furnishings.md F23), a wooden sounding board (form plausible)
    stone, wood, cols = furnish.pulpit(px, -py, height=PULPIT_H, radius=PULPIT_R, stone=REVET, wood=WOOD)
    c.add(_tag(mirror_y(stone), "pulpit"), collide=False)
    c.add(_tag(mirror_y(wood), "pulpit"), collide=False)
    c.colliders.extend(ch.mirror_footprint(f) for f in cols)


def compose():
    c = Church(id="baroque", era=7)
    c.door = (-FACADE_T - FRONT_D, 0.0, PORTAL_MAIN[0])
    c.panel = (-8.5, -6.0, 0.0)
    seed = 600
    c.side_candles = []
    seed = _facade(c, seed)
    seed = _nave(c, seed)
    seed = _chapels(c, seed)
    seed = _transepts(c, seed)
    seed = _crossing(c, seed)
    seed = _choir_and_apse(c, seed)
    _belfry(c)
    c.artwork = {CANVAS: AP.IMAGE, SCULPTURE: SCULPTURE_STONE, BV.VAULT.material: BV.VAULT.image}
    _floors_and_furnishings(c)
    c.interiors = [
        ((0.0, -NAVE_HALF, 0.0), (X_NAVE1, NAVE_HALF, CROWN)),                       # nave
        ((X_NAVE1, -NAVE_HALF, 0.0), (X_CROSS1, NAVE_HALF, DRUM_Z0)),                # crossing
        DRUM_BOX,                                                                   # drum and dome
        ((X_NAVE1, NAVE_HALF, 0.0), (X_CROSS1, CHAPEL_Y1, CROWN)),                   # north transept
        ((X_NAVE1, -CHAPEL_Y1, 0.0), (X_CROSS1, -NAVE_HALF, CROWN)),                 # south transept
        ((X_CROSS1, -NAVE_HALF, 0.0), (X_APSE + APSE_R, NAVE_HALF, CROWN)),          # choir and apse
    ]
    for i in range(N_CHAPELS):
        x0, x1 = i * BAY, i * BAY + CHAPEL_W
        c.interiors.append(((x0, Y_WALL, 0.0), (x1, CHAPEL_Y1, CHAPEL_TOP)))
        c.interiors.append(((x0, -CHAPEL_Y1, 0.0), (x1, -Y_WALL, CHAPEL_TOP)))
    c.interiors.extend(ARCH_BOXES)
    return c


# Under the chapel arches, through the nave wall: walkable, and in no room box (the exposure reads the
# interiors: a spot in none of them is lit as out of doors, 2026-12-13). Not rooms for the plaster
# split (build).
ARCH_BOXES = [((i * BAY, s * NAVE_HALF if s > 0 else -Y_WALL, 0.0), (i * BAY + CHAPEL_W, Y_WALL if s > 0 else -NAVE_HALF, CHAPEL_TOP))
              for i in range(N_CHAPELS) for s in (1, -1)]
DRUM_BOX = ((CX - (DRUM_R - 0.15), -(DRUM_R - 0.15), PEND_Z1 - 0.5), (CX + (DRUM_R - 0.15), DRUM_R - 0.15, DOME_TOP))


def _reveal_boxes(windows, depth=0.6):
    """Boxes from each window's inner-face rectangle `depth` metres out into its wall: reveals whose
    middle lies within them (walls up to 1.2 m thick) are plastered like the room."""
    out = []
    for w in windows:
        nx, ny, _ = w.inward
        pts = list(w.corners) + [(x - nx * depth, y - ny * depth, z) for x, y, z in w.corners]
        out.append((tuple(min(p[k] for p in pts) for k in range(3)), tuple(max(p[k] for p in pts) for k in range(3))))
    return out


def _inside(boxes, windows=()):
    """Interior plaster test: the rooms (the apse as its polygon, not its bounding box), the round
    drum, and the inner part of every window reveal."""
    r_drum = DRUM_R / math.cos(math.pi / DRUM_FACETS) + 0.1
    r_apse = APSE_R / math.cos(math.pi / (2 * APSE_FACETS)) + 0.05
    tol = 0.05
    reveals = _reveal_boxes(windows)

    def in_box(x, y, z, lo, hi, t):
        return lo[0] - t <= x <= hi[0] + t and lo[1] - t <= y <= hi[1] + t and lo[2] - t <= z <= hi[2] + t

    def inside(p):
        x, y, z = p
        if math.hypot(x - CX, y) <= r_drum and PEND_Z1 - 0.6 <= z <= DOME_TOP + 0.5:
            return True
        if any(in_box(x, y, z, lo, hi, 0.02) for lo, hi in reveals):
            return True
        if x > X_APSE + tol and math.hypot(x - X_APSE, y) > r_apse:
            return False
        return any(in_box(x, y, z, lo, hi, tol) for lo, hi in boxes)
    return inside


# night: lanterns on the projecting front between the portal's columns and the next pair (wall face
# x, y off the axis, flame height)
NIGHT_LANTERNS = ((-FACADE_T - FRONT_D, 3.25, 3.0),)


def build():
    c = compose()
    c.night_lanterns(*NIGHT_LANTERNS)
    meshes = [m if m.uvs is not None else box_uv(m, 2.0) for m in c.meshes]  # the canvases keep their atlas uvs
    rooms = [b for b in c.interiors if b is not DRUM_BOX and b not in ARCH_BOXES]
    c.meshes = interior_split(meshes, c.interiors, {FACADE: PLASTER, BRICK: PLASTER}, inside=_inside(rooms, [w for w in c.windows if not w.id.startswith("west")]))
    return c
