"""The Protestant preaching church, 16th to 18th century: a Dutch Reformed square church with an
inscribed Greek cross, about 1645 to 1671 (pure Python, stdlib only).

Idealised, after the family of Haarlem's Nieuwe Kerk, Oudshoorn and Amsterdam's Oosterkerk
(research/periods/protestant.md, cited below as F#; dimensions and choices: the design note
docs/superpowers/specs/2026-12-23-protestant-design.md). Blender axes: x east, y north, z up; origin at
the threshold of the west door. The pulpit stands east of the crossing's middle (the game keeps the
door in the west), the table for the Lord's Supper behind it in the east arm.

A *side* is a quarter turn about the church's middle (CX, 0): 0 east, 1 north, 2 west, 3 south. On a side,
`lat` runs across the arm and `out` from the middle outward (`_on`).
"""
from __future__ import annotations

import math

import furnish
import kit
import protestant_board
from church import Church, extrude, interior_split, opening_outline, opening_top, opening_window, place, placed_wall
from geom import Mesh, bounds, box_uv, face_normal, merge, rotate_z, translate

BRICK = "brick_dutch"          # dark red-brown brick (F11)
WHITE = "limewash"             # white walls inside: our choice after paintings; F31 is about older churches
STONE = "stone_gothic"         # pale sandstone: portal, cornices, piers, window surrounds
SLATE = "roof_slate"
LEAD = "roof_lead"
VAULT = "timber_vault"         # the boarded barrel vaults (F7, F11, F33)
OAK = "oak_dutch"
PEW = "oak_pews"               # the closed benches: the same oak with a light map of its own (many small pieces)
CHAIR = "wood_chair"           # the chairs: a light map of their own (many small pieces)
DOOR = "wood_door"
BRASS = "metal_brass"
IRON = "metal_iron"
TIN = "metal_tin"
LINEN = "linen_white"
FLOOR = "floor_grave"          # gravestones (F25)
BOARD = protestant_board.ATLAS.material  # the Ten Commandments (F20)
BOARD_IMAGE = protestant_board.ATLAS.image

EMBED = 0.05
SIDE = 28.3                    # 100 Amsterdam feet (F9)
H = SIDE / 2                   # 14.15: middle to outer face
X_M0 = 4.2                     # west outer face of the square; the entrance block stands before it
CX = X_M0 + H                  # 18.35
WALL_T = 1.0
IN = H - WALL_T                # 13.15: middle to inner face
P0, P1 = 5.7, 7.1              # a pier's near and far face from the middle: the arms are 11.4 m clear,
#                                the piers' outer faces make a square of about 50 feet (F9)
FLOOR_TOP = 0.02

VAULT_Z = 10.6                 # springing of the timber barrels
VAULT_CROWN = VAULT_Z + P0     # 16.3
ARM_TOP = 15.6                 # top of the arms' walls
CORNER_TOP = 9.0               # top of the corner bays' walls (lower than the arms, F8)
CEIL = 8.4                     # flat ceilings of the corner bays (F7)
BAY_SPRING = 5.2               # arches from the arms into the corner bays
ENT = (9.55, VAULT_Z)          # entablature over the piers
ROOF_K = 0.95
CORNER_K = 0.5

LOW_WIN = (2.1, 3.0, 6.5)      # width, sill, springing: arms' lower windows (crown 7.55)
HIGH_WIN = (2.1, 9.4, 11.6)    # and upper (crown 12.65)
WIN_LAT = 3.9
BAY_WIN = (2.4, 3.0, 5.6)      # corner bays (crown 6.8)
BAY_MID = (P1 + IN) / 2        # 10.125

PORCH_HALF = 4.5               # entrance block (F10, F11)
PORCH_T = 0.9
PORCH_IN = PORCH_HALF - PORCH_T
PORCH_TOP = 8.2
PORCH_CEIL = 7.8
DOOR_W, DOOR_H = 2.2, 3.4

GAL_Z = 4.32                   # organ gallery's floor (F26)
GAL_X1 = 9.0
STEP, TREAD, STEPS = 0.24, 0.25, 18
STAIR_Y1 = P1 + STEPS * TREAD  # 11.6
STAIR_X = (X_M0 + WALL_T, 6.55)
RAIL_H = 1.05

PX = 22.9                      # the pulpit's middle
PULPIT_Z = 2.0
TUB = 0.85                     # half its side: a square tub (F7, F11)
GARDEN = (18.4, 22.1, 3.4)     # dooptuin: west rail, east end, half width (F1, F15)
SUPPER_X = 27.2                # rail of the table space (F18)
TABLE = (29.1, 30.0, 2.6)      # x0, x1, half length
CHANDELIERS = ((13.6, 0.0, 5.2), (CX, 8.6, 4.3), (CX, -8.6, 4.3), (28.0, 0.0, 7.2))  # the east one hangs clear of the text board
MAG_X = 11.35                  # front of the magistrates' benches
NIGHT_LANTERNS = ((-PORCH_T, 2.55, 2.9),)
PANEL = (20.2, 1.5, 1.2)


def _tag(m, name):
    m.tag = name
    return m


def _turn(m, side):
    return rotate_z(m, 90.0 * side, origin=(CX, 0.0, 0.0)) if side else m


def _on(side, lat0, lat1, out0, out1, z0, z1, mat):
    """A box on a side of the church."""
    return _turn(kit.box(CX + out0, CX + out1, lat0, lat1, z0, z1, mat), side)


def rod(p, q, r, mat, sides=8):
    """A thin rod between two points, eight-sided with pointed ends: one lightmap island."""
    d = [q[k] - p[k] for k in range(3)]
    ln = math.sqrt(sum(v * v for v in d))
    w = [v / ln for v in d]
    a = (0.0, 0.0, 1.0) if abs(w[2]) < 0.9 else (1.0, 0.0, 0.0)
    u = [a[1] * w[2] - a[2] * w[1], a[2] * w[0] - a[0] * w[2], a[0] * w[1] - a[1] * w[0]]
    lu = math.sqrt(sum(v * v for v in u))
    u = [v / lu for v in u]
    v = [w[1] * u[2] - w[2] * u[1], w[2] * u[0] - w[0] * u[2], w[0] * u[1] - w[1] * u[0]]
    tip = min(0.02, 0.8 * r)
    m = kit.lathe([(0.0, -tip), (r, 0.0), (r, ln), (0.0, ln + tip)], sides, mat)
    return Mesh([tuple(p[k] + x * u[k] + y * v[k] + z * w[k] for k in range(3)) for x, y, z in m.verts], m.faces, mat)


def _ring(op, width, y0, y1, mat, n=12):
    """A surround of `width` round an opening's jambs and arch, in the wall's local frame (u, y, z)."""
    pts = opening_outline(op, n)
    pts = pts[1:] + pts[:1]  # from the right jamb's foot over the arch to the left jamb's foot
    mid = op.u0 + op.width / 2
    r = op.width / 2
    inner, outer = [], []
    for u, z in pts:
        if z <= op.spring + 1e-9:
            k = 1.0 if u > mid else -1.0
            inner.append((u, z))
            outer.append((mid + k * (r + width), z))
        else:
            inner.append((u, z))
            outer.append((mid + (u - mid) * (r + width) / r, op.spring + (z - op.spring) * (r + width) / r))
    b = kit.Builder()
    for (ia, ib), (oa, ob) in zip(zip(inner, inner[1:]), zip(outer, outer[1:])):
        for quad in (((ia, y0), (oa, y0), (ob, y0), (ib, y0)), ((ia, y1), (ib, y1), (ob, y1), (oa, y1)),
                     ((ia, y0), (ib, y0), (ib, y1), (ia, y1)), ((oa, y0), (oa, y1), (ob, y1), (ob, y0))):
            b.face([(p[0], y, p[1]) for p, y in quad])
    for i, o, flip in ((inner[0], outer[0], False), (inner[-1], outer[-1], True)):
        q = [(i[0], y0, i[1]), (i[0], y1, i[1]), (o[0], y1, o[1]), (o[0], y0, o[1])]
        b.face(q[::-1] if flip else q)
    m = b.mesh(mat)
    from geom import signed_volume
    if signed_volume(m) < 0:
        m.faces = [tuple(reversed(f)) for f in m.faces]
    return m


# --- the shell ---

def _dressings(c, op, t, deg, org, tag=None):
    """Stone round a window outside, its sill, keystone, and the wooden mullion and transom in it."""
    parts = [_ring(op, 0.24, t - EMBED, t + 0.07, STONE)]
    top = opening_top(op)
    mid = op.u0 + op.width / 2
    parts.append(kit.box(op.u0 - 0.36, op.u0 + op.width + 0.36, t - 0.3, t + 0.16, op.sill - 0.22, op.sill + 0.012, STONE))
    parts.append(extrude([(mid - 0.13, top - 0.02), (mid + 0.13, top - 0.02), (mid + 0.2, top + 0.42), (mid - 0.2, top + 0.42)],
                         "y", t - EMBED, t + 0.12, STONE))
    for u in (op.u0 - 0.27, op.u0 + op.width + 0.01):
        parts.append(kit.box(u, u + 0.26, t - EMBED, t + 0.1, op.spring - 0.16, op.spring + 0.08, STONE))
    c.add(_tag(place(merge(parts), deg, org), tag), collide=False)
    w = op.width / 2
    bars = [kit.box(mid - 0.05, mid + 0.05, t - 0.21, t - 0.08, op.sill - EMBED, top + EMBED, OAK),
            kit.box(op.u0 - EMBED, op.u0 + op.width + EMBED, t - 0.20, t - 0.09, op.spring - 0.05, op.spring + 0.05, OAK)]
    if op.spring - op.sill > 2.3:
        z = (op.spring + op.sill) / 2
        bars.append(kit.box(op.u0 - EMBED, op.u0 + op.width + EMBED, t - 0.20, t - 0.09, z - 0.04, z + 0.04, OAK))
    c.add(place(merge(bars), deg, org), collide=False)
    # the leaded lights: thin upright and cross bars between the wooden ones, buried in the jambs
    lead, y = [], t - 0.145
    zs = lambda u: op.spring + math.sqrt(max(0.0, w * w - (u - mid) ** 2))
    n = 3  # panes across each half
    for k in range(1, 2 * n):
        if k != n:
            u = op.u0 + op.width * k / (2 * n)
            lead.append(rod((u, y, op.sill - 0.03), (u, y, zs(u) + 0.03), 0.011, IRON, sides=6))
    rows = max(3, round((top - op.sill) / 0.44))
    for k in range(1, rows):
        z = op.sill + (top - op.sill) * k / rows
        half = w if z <= op.spring else math.sqrt(max(0.0, w * w - (z - op.spring) ** 2))
        if half > 0.2:
            lead.append(rod((mid - half - 0.03, y + 0.012, z), (mid + half + 0.03, y + 0.012, z), 0.011, IRON, sides=6))
    c.add(place(merge(lead), deg, org), collide=False)


def _side_walls(c, side, seed):
    """The end wall of one arm and the outer walls of the corner bays beside it, with their windows."""
    th = math.radians(90 * side)
    deg = 90 * side - 90
    co, si = round(math.cos(th)), round(math.sin(th))

    def org(lat0):  # the wall runs toward falling `lat`; its front (inner) face is at out = IN
        return (CX + IN * co - lat0 * si, IN * si + lat0 * co, 0.0)

    # the arm's end wall
    ops = []
    lats = (WIN_LAT, 0.0, -WIN_LAT)
    for k, lat in enumerate(lats):
        u0 = P1 - lat - LOW_WIN[0] / 2
        if side == 2:
            if k == 1:
                ops.append(("door", kit.Opening(P1 - DOOR_W / 2, DOOR_W, 0.0, DOOR_H, "rect")))
        elif not (side == 0 and k == 1):  # the east wall carries the text board there
            ops.append((f"low-{k}", kit.Opening(u0, LOW_WIN[0], LOW_WIN[1], LOW_WIN[2], "round", splay=0.12)))
        ops.append((f"high-{k}", kit.Opening(u0, HIGH_WIN[0], HIGH_WIN[1], HIGH_WIN[2], "round", splay=0.12)))
    o = org(P1)
    m, fps = placed_wall(2 * P1, ARM_TOP, WALL_T, [op for _, op in ops], BRICK, deg, o)
    c.add(m, collide=False)
    c.colliders += [(*fp, ARM_TOP) for fp in fps]
    for name, op in ops:
        if name == "door":
            continue
        win, pane = opening_window(f"side{side}-{name}", op, WALL_T, deg, o, "front", "clear", seed)
        seed += 1
        c.windows.append(win)
        c.add(pane, collide=False)
        _dressings(c, op, WALL_T, deg, o, "clear-windows" if side in (1, 3) else None)
    # the corner bays' outer walls: each side carries both of its own, the ones at `lat` > 0 stop short
    for sgn in (1, -1):
        lat0 = H if sgn > 0 else -P1  # start (greater lat)
        length = H - P1
        a = org(lat0)
        op = kit.Opening(abs(lat0 - sgn * BAY_MID) - BAY_WIN[0] / 2, BAY_WIN[0], BAY_WIN[1], BAY_WIN[2], "round", splay=0.12)
        if sgn > 0:  # the corner itself belongs to the next side's wall
            a, length = org(IN), IN - P1
            op = kit.Opening(IN - BAY_MID - BAY_WIN[0] / 2, *BAY_WIN, "round", splay=0.12)
        m, fps = placed_wall(length, CORNER_TOP, WALL_T, [op], BRICK, deg, a)
        c.add(m, collide=False)
        c.colliders += [(*fp, CORNER_TOP) for fp in fps]
        win, pane = opening_window(f"side{side}-bay-{'l' if sgn > 0 else 'r'}", op, WALL_T, deg, a, "front", "clear", seed)
        seed += 1
        c.windows.append(win)
        c.add(pane, collide=False)
        _dressings(c, op, WALL_T, deg, a)
    return seed


def _spans(side, a, b, z0):
    """Lat ranges of a band on a side: on the west the entrance block takes the middle below its top."""
    if side == 2 and z0 < PORCH_TOP + 0.3:
        q = PORCH_HALF - EMBED
        return [(lo, hi) for lo, hi in ((a, min(b, -q)), (max(a, q), b)) if hi - lo > 0.1]
    return [(a, b)]


def _outside(c, side):
    """Plinth, lisenes (F10) and cornices of one side."""
    st = []
    e = 0.01 * (side % 2)
    # plinth
    for lo, hi in _spans(side, -H - 0.12, H + 0.12 - 0.02, 0):
        st.append(_on(side, lo, hi, H - EMBED, H + 0.12 - e, -0.1, 0.85 - e, STONE))
        st.append(_on(side, lo, hi, H - EMBED, H + 0.17 - e, 0.80 - e, 0.93 - e, STONE))
    br = []
    for lat in (-6.55, -1.95, 1.95, 6.55):
        w = 0.5 if abs(lat) > 3 else 0.42
        lo = 0.9 if side != 2 or abs(lat) > 5 else PORCH_TOP + 0.35
        br.append(_on(side, lat - w, lat + w, H - EMBED, H + 0.14, lo, 14.5, BRICK))
        st.append(_on(side, lat - w - 0.05, lat + w + 0.05, H - EMBED, H + 0.21, 13.95, 14.62, STONE))
        st.append(_on(side, lat - w - 0.09, lat + w + 0.09, H - EMBED, H + 0.25, 13.80, 13.98, STONE))
        if lo < 1:
            st.append(_on(side, lat - w - 0.05, lat + w + 0.05, H - EMBED, H + 0.22, 0.90, 1.2, STONE))
    for lat in (-13.55, -8.05, 8.05, 13.55):
        br.append(_on(side, lat - 0.42, lat + 0.42, H - EMBED, H + 0.12, 0.9, 8.05, BRICK))
        st.append(_on(side, lat - 0.47, lat + 0.47, H - EMBED, H + 0.18, 7.7, 8.12, STONE))
    for m in st + br:
        c.add(m, collide=False)
    # the arms' cornice: across the end and along both flanks
    for p, z0, z1 in ((0.20, 14.55, 14.95), (0.12, 14.9, 15.15), (0.34, 15.1, 15.3), (0.48, 15.26, 15.5)):
        m = [_on(side, -P1 - p, P1 + p, H - 0.3, H + p, z0 - e, z1 - e, STONE)]
        for s in (1, -1):
            a, b = sorted((s * (P1 - 0.12), s * (P1 + p - 0.004)))
            m.append(_on(side, a, b, P1 - 0.1, H - 0.25, z0 - 0.004 - e, z1 - 0.004 - e, STONE))
        c.add(merge(m), collide=False)
    # the corner bays' cornice
    for p, z0, z1 in ((0.14, 8.06, 8.4), (0.30, 8.36, 8.62), (0.42, 8.58, 8.86)):
        m = [_on(side, P1 + 0.12, H + p, H - 0.3, H + p - 0.004 * (side % 2), z0 - e, z1 - e, STONE),
             _on(side, -H - p + 0.02, -P1 - 0.12, H - 0.3, H + p - 0.004 * (side % 2), z0 - e, z1 - e, STONE)]
        c.add(merge(m), collide=False)
    # flanks of the lower arm wall above the corner roofs are `_arm_flank`'s own brick


def _arms(c):
    """Piers, the arms' side walls with their arches into the corner bays, entablature and vaults."""
    ln = IN - P1 + 2 * EMBED
    op = kit.Opening(EMBED + 0.40, IN - P1 - 0.80, 0.0, BAY_SPRING, "round")
    for sx in (1, -1):
        for sy in (1, -1):
            x0, x1 = sorted((CX + sx * P0, CX + sx * P1))
            y0, y1 = sorted((sy * P0, sy * P1))
            c.add(kit.box(x0, x1, y0, y1, 0.0, VAULT_Z - 0.1, STONE))
            c.add(kit.box(x0, x1, y0, y1, VAULT_Z - 0.1, ARM_TOP, BRICK), collide=False)
            # pilasters on the two faces toward the arms, with base and Ionic capital
            pc = CX + sx * (P0 + P1) / 2
            for k in range(2):
                m = _pilaster(1.06, 0.12, ENT[0])
                if k == 0:
                    m = place(m, 0 if sy > 0 else 180, (pc, sy * P0, 0.0))
                else:
                    m = place(m, 270 if sx > 0 else 90, (CX + sx * P0, sy * (P0 + P1) / 2, 0.0))
                c.add(_tag(m, "piers"))
            # side walls: along x and along y
            xa = CX + P1 - EMBED if sx > 0 else CX - IN - EMBED
            ya = P1 - EMBED if sy > 0 else -IN - EMBED
            yw = sy * (P0 + P1) / 2 - 0.65
            xw = CX + sx * (P0 + P1) / 2 + 0.65
            for deg, o in ((0, (xa, yw, 0.0)), (90, (xw, ya, 0.0))):
                m, fps = placed_wall(ln, CORNER_TOP + 0.2, 1.3, [op], BRICK, deg, o)
                c.add(m, collide=False)
                c.colliders += [(*fp, ARM_TOP) for fp in fps]
                c.add(place(kit.box(0, ln, 0, 1.3, CORNER_TOP + 0.2, ARM_TOP, BRICK), deg, o), collide=False)
                # impost blocks and an archivolt on both faces
                parts = []
                for u in (op.u0 - 0.02, op.u0 + op.width - 0.1):
                    parts.append(kit.box(u, u + 0.12, -0.09, 1.39, BAY_SPRING - 0.3, BAY_SPRING, STONE))
                for y0_, y1_ in ((-0.05, EMBED), (1.3 - EMBED, 1.35)):
                    parts.append(_ring(kit.Opening(op.u0, op.width, BAY_SPRING - 0.02, BAY_SPRING, "round"), 0.26, y0_, y1_, STONE))
                c.add(place(merge(parts), deg, o), collide=False)
            # entablature: along the arm's wall and round the pier
            for p, z0, z1 in ((0.17, ENT[0], 9.86), (0.13, 9.8, 10.16), (0.27, 10.12, 10.34), (0.42, 10.3, 10.55)):
                a, b = sorted((sy * (P0 - p), sy * (P0 + 0.15)))
                xs = sorted((CX + sx * (P0 - p), CX + sx * (IN + 0.03)))
                c.add(kit.box(*xs, a, b, z0, z1, STONE), collide=False)
                a, b = sorted((CX + sx * (P0 - p + 0.005), CX + sx * (P0 + 0.15)))
                ys = sorted((sy * (P0 + 0.1), sy * (IN + 0.03)))
                c.add(kit.box(a, b, *ys, z0 - 0.01, z1 - 0.01, STONE), collide=False)
    # vaults: a groin over the crossing, a barrel over each arm with ribs
    c.add(_tag(translate(merge(kit.cross_vault(2 * P0, 2 * P0, P0, "round", VAULT, n=20)), CX - P0, 0, VAULT_Z), "timber-vault"), collide=False)
    for side in range(4):
        v = kit.barrel_vault(2 * P0, IN - P0 + 0.08, 0.12, "round", VAULT, n=24)
        c.add(_tag(_turn(translate(v, CX + P0, 0, VAULT_Z), side), "timber-vault"), collide=False)
        for k in range(5):
            r = kit.barrel_vault(2 * P0 - 0.26, 0.2, 0.2, "round", OAK, n=24)
            c.add(_turn(translate(r, CX + P0 + 0.02 + k * (IN - P0 - 0.24) / 4, 0, VAULT_Z), side), collide=False)
        # the plug that closes the end wall under the roof, and the wall above the vault's edge
        c.add(_on(side, -4.6, 4.6, IN - 0.004, IN + 0.24, ARM_TOP - 0.1, VAULT_CROWN + 0.18, WHITE), collide=False)
    # flat boarded ceilings of the corner bays with beams
    for sx in (1, -1):
        for sy in (1, -1):
            xs = sorted((CX + sx * (P1 - 0.1), CX + sx * (IN + 0.1)))
            ys = sorted((sy * (P1 - 0.1), sy * (IN + 0.1)))
            c.add(kit.box(*xs, *ys, CEIL, CEIL + 0.12, VAULT), collide=False)
            for k in range(1, 4):
                x = xs[0] + (xs[1] - xs[0]) * k / 4
                c.add(kit.box(x - 0.13, x + 0.13, *ys, CEIL - 0.3, CEIL + 0.05, OAK), collide=False)


def _pilaster(w, d, top):
    """A flat pilaster on a wall at y = 0 facing -y: base, shaft, Ionic capital with two scrolls."""
    h = w / 2
    p = [kit.box(-h - 0.1, h + 0.1, -d - 0.12, EMBED, 0.0, 0.3, STONE), kit.box(-h - 0.05, h + 0.05, -d - 0.07, EMBED, 0.28, 0.42, STONE),
         kit.box(-h, h, -d, EMBED, 0.4, top - 0.4, STONE),
         kit.box(-h - 0.02, h + 0.02, -d - 0.03, EMBED, top - 0.62, top - 0.55, STONE),
         kit.box(-h - 0.06, h + 0.06, -d - 0.06, EMBED, top - 0.42, top - 0.12, STONE),
         kit.box(-h - 0.12, h + 0.12, -d - 0.12, EMBED, top - 0.14, top + 0.01, STONE)]
    for s in (1, -1):
        prof = [(0.0, 0.0), (0.2, 0.0), (0.2, 0.05), (0.13, 0.055), (0.1, 0.09), (0.0, 0.1)]
        m = kit.lathe(prof, 12, STONE)  # a scroll's disc, turned to face -y
        m = Mesh([(s * (h - 0.04) + x, -d - 0.05 - z, top - 0.34 + y) for x, y, z in m.verts], m.faces, STONE)
        p.append(m)
    return merge(p)


# --- roofs, turret, entrance block ---

def _roofs(c):
    w, ln = P1 + 0.55, H + 0.55
    z = 15.46
    parts, hips = [], []
    for side in range(4):
        def top(d):
            return z + ROOF_K * d
        a = ln - w
        # the hipped end and the arm's two slopes up to the ridge, down to the valleys
        end = kit.sloped_slab([(ln, -w), (ln, w), (a, 0.0)], (-ROOF_K, 0.0, z + ROOF_K * ln), 0.22, SLATE)
        parts.append(_turn(translate(end, CX, 0, 0), side))
        for s in (1, -1):
            quad = [(ln, s * w), (a, 0.0), (0.0, 0.0), (w, s * w)]
            sl = kit.sloped_slab(quad, (0.0, -s * ROOF_K, z + ROOF_K * w), 0.22, SLATE)
            parts.append(_turn(translate(sl, CX, 0, 0), side))
            hips.append(_turn(kit.arc_beam((CX + ln - 0.05, s * (w - 0.05), top(0.05) + 0.05), (CX + a, 0.0, top(w) + 0.05), 0.0, 0.26, 0.12, LEAD, n=1), side))
        hips.append(_turn(kit.arc_beam((CX + a + 0.1, 0.0, top(w) + 0.06), (CX + 0.5, 0.0, top(w) + 0.06), 0.0, 0.3, 0.12, LEAD, n=1), side))
    c.add(merge(parts), collide=False)
    for m in hips:
        c.add(m, collide=False)
    # corner bays: hipped against the arms
    e, i = H + 0.45, P1 - 0.06
    zc = 8.84
    for sx in (1, -1):
        for sy in (1, -1):
            m = []
            for swap in (0, 1):
                poly = [(e, i), (e, e), (i, i)]
                pl = (-CORNER_K, 0.0, zc + CORNER_K * e)
                if swap:
                    poly = [(b, a) for a, b in poly]
                    pl = (0.0, -CORNER_K, zc + CORNER_K * e)
                poly = [(sx * a, sy * b) for a, b in poly]
                m.append(translate(kit.sloped_slab(poly, (sx * pl[0], sy * pl[1], pl[2]), 0.2, SLATE), CX, 0, 0))
            c.add(merge(m), collide=False)
            c.add(kit.arc_beam((CX + sx * (e - 0.05), sy * (e - 0.05), zc + 0.08), (CX + sx * i, sy * i, zc + CORNER_K * (e - i) + 0.05), 0.0, 0.26, 0.12, LEAD, n=1), collide=False)
    # a dormer on each arm's end slope
    for side in range(4):
        out = ln - 2.6
        zb = z + ROOF_K * 2.6
        d = [kit.box(CX + out - 1.6, CX + out, -0.55, 0.55, zb - 0.4, zb + 1.1, LEAD)]
        d.append(extrude([(-0.8, zb + 1.08), (0.8, zb + 1.08), (0.0, zb + 1.75)], "x", CX + out - 1.9, CX + out + 0.12, SLATE))
        d.append(kit.box(CX + out - 0.05, CX + out + 0.03, -0.38, 0.38, zb + 0.12, zb + 0.95, DOOR))
        for m in d:
            c.add(_turn(m, side), collide=False)


def _octa(profile, mat):
    """An eight-sided turning with a flat side to the west."""
    k = 1 / math.cos(math.pi / 8)
    return rotate_z(kit.lathe([(r * k, z) for r, z in profile], 8, mat, center=(CX, 0.0)), 22.5, origin=(CX, 0, 0))


def _turret(c):
    """The bell turret over the crossing (F10, F11): a closed stage with clock faces, an open belfry, a
    lead dome and a small lantern."""
    t = "turret"
    parts = [_octa([(0, 20.2), (2.35, 20.2), (2.35, 22.9), (2.55, 22.95), (2.55, 23.2), (2.2, 23.25), (2.2, 26.0), (2.42, 26.1), (2.42, 26.25), (2.62, 26.35), (2.62, 26.55), (0, 26.6)], STONE)]
    for k in range(8):  # panels between corner strips
        a = math.radians(45 * k + 22.5)
        r = 2.2 / math.cos(math.pi / 8)
        parts.append(rotate_z(kit.box(r - 0.16, r + 0.05, -0.17, 0.17, 23.2, 26.1, STONE), 45 * k + 22.5))
        parts[-1] = translate(parts[-1], CX, 0, 0)
        del a
    c.add(_tag(merge(parts), t), collide=False)
    for k in range(4):  # clock faces
        face = kit.lathe([(0, 0), (0.78, 0), (0.78, 0.05), (0.66, 0.08), (0.62, 0.06), (0, 0.06)], 24, LEAD)
        ring = kit.lathe([(0.62, 0.05), (0.8, 0.05), (0.8, 0.1), (0.62, 0.1), (0.62, 0.05)][:4] + [(0.62, 0.05)], 24, BRASS)
        hands = [kit.box(-0.035, 0.035, -0.05, 0.55, 0.05, 0.1, BRASS), kit.box(-0.05, 0.34, -0.04, 0.04, 0.05, 0.095, BRASS)]
        for m in (face, ring, *hands):
            m = Mesh([(2.17 + z, x, 24.7 + y) for x, y, z in m.verts], m.faces, m.material)
            c.add(translate(rotate_z(m, 90 * k), CX, 0, 0), collide=False)
    # the open belfry
    parts = []
    for k in range(8):
        r = 1.75 / math.cos(math.pi / 8)
        parts.append(translate(rotate_z(kit.box(r - 0.2, r + 0.12, -0.17, 0.17, 26.5, 29.6, STONE), 45 * k + 22.5), CX, 0, 0))
        # an arch head and a low rail between two posts
        half = 1.75 * math.tan(math.pi / 8) - 0.05
        head = place(kit.wall(2 * half, 1.0, 0.14, [kit.Opening(0.06, 2 * half - 0.12, 0.0, 0.2, "round", rise=0.55)], STONE, n=8), 90, (0, 0, 0))
        head = translate(head, 1.82, -half, 28.6)
        parts.append(translate(rotate_z(head, 45 * k), CX, 0, 0))
        parts.append(translate(rotate_z(kit.box(1.72, 1.82, -half, half, 27.25, 27.37, STONE), 45 * k), CX, 0, 0))
        for q in (-0.4, 0.0, 0.4):
            parts.append(translate(rotate_z(kit.box(1.735, 1.805, q - 0.035, q + 0.035, 26.5, 27.3, STONE), 45 * k), CX, 0, 0))
    parts.append(_octa([(0, 29.55), (2.0, 29.55), (2.0, 29.7), (2.2, 29.85), (2.2, 30.0), (0, 30.05)], STONE))
    c.add(_tag(merge(parts), t), collide=False)
    bell = kit.lathe([(0, 27.62), (0.5, 27.6), (0.62, 27.6), (0.64, 27.7), (0.5, 27.95), (0.4, 28.4), (0.3, 28.6), (0, 28.66)], 16, BRASS, center=(CX, 0))
    c.add(bell, collide=False)
    c.add(kit.box(CX - 1.7, CX + 1.7, -0.09, 0.09, 28.62, 28.84, OAK), collide=False)
    dome = _octa([(0, 29.98), (2.05, 29.98), (2.1, 30.3), (1.98, 30.75), (1.62, 31.25), (1.1, 31.6), (0.75, 31.8), (0.66, 32.0), (0, 32.02)], LEAD)
    c.add(_tag(dome, t), collide=False)
    parts = [translate(rotate_z(kit.box(0.44, 0.58, -0.07, 0.07, 31.95, 33.35, STONE), 45 * k), CX, 0, 0) for k in range(8)]
    parts.append(_octa([(0, 33.3), (0.72, 33.3), (0.78, 33.42), (0, 33.5)], STONE))
    c.add(_tag(merge(parts), t), collide=False)
    c.add(_tag(_octa([(0, 33.45), (0.7, 33.45), (0.66, 33.7), (0.4, 34.05), (0.16, 34.4), (0.08, 35.3), (0, 35.35)], LEAD), t), collide=False)
    c.add(_tag(kit.lathe([(0, 35.25), (0.12, 35.3), (0.2, 35.45), (0.12, 35.6), (0.03, 35.66), (0.025, 36.9), (0, 36.95)], 10, BRASS, center=(CX, 0)), t), collide=False)
    # the vane, a cock in outline (convex pieces)
    for poly in ([(-0.35, 36.95), (0.15, 36.9), (0.3, 37.15), (-0.1, 37.2)], [(0.12, 37.0), (0.34, 37.02), (0.42, 37.42), (0.28, 37.45)],
                 [(-0.3, 37.0), (-0.12, 37.1), (-0.5, 37.55), (-0.72, 37.4)]):
        c.add(_tag(extrude([(CX - u, z) for u, z in poly], "y", -0.018, 0.018, BRASS), t), collide=False)


def _porch(c, seed):
    """The entrance block (F10, F11): a hall as wide as a house, with a stone doorway under a pediment, an
    arched window over it and a balustrade."""
    # front wall: inner face x = 0
    o = (0.0, -PORCH_HALF, 0.0)
    door = kit.Opening(PORCH_HALF - DOOR_W / 2, DOOR_W, 0.0, DOOR_H, "rect")
    win = kit.Opening(PORCH_HALF - 0.95, 1.9, 5.3, 6.3, "round", splay=0.12)
    m, fps = placed_wall(2 * PORCH_HALF, PORCH_TOP, PORCH_T, [door, win], BRICK, 90, o)
    c.add(m, collide=False)
    c.colliders += [(*fp, PORCH_TOP) for fp in fps]
    w, pane = opening_window("porch-w", win, PORCH_T, 90, o, "front", "clear", seed)
    # the front wall's front face looks to +x (into the hall), its back to the west
    c.windows.append(w)
    c.add(pane, collide=False)
    _dressings(c, win, PORCH_T, 90, o)
    for s in (1, -1):
        a, b = sorted((s * PORCH_IN, s * PORCH_HALF))
        op = kit.Opening(1.35, 1.5, 3.0, 5.2, "round", splay=0.12)
        if s > 0:
            deg, org = 0, (0.0 - EMBED, PORCH_IN, 0.0)
        else:
            deg, org = 180, (X_M0 + EMBED, -PORCH_IN, 0.0)
        m, fps = placed_wall(X_M0 + 2 * EMBED, PORCH_TOP, PORCH_T, [op], BRICK, deg, org)
        c.add(m, collide=False)
        c.colliders += [(*fp, PORCH_TOP) for fp in fps]
        w, pane = opening_window(f"porch-{'n' if s > 0 else 's'}", op, PORCH_T, deg, org, "front", "clear", seed + 1 + (s > 0))
        c.windows.append(w)
        c.add(pane, collide=False)
        _dressings(c, op, PORCH_T, deg, org)
        del a, b
    seed += 3
    xo = -PORCH_T  # outer face
    # plinth, lisenes, cornice, flat roof and balustrade
    for s in (1, -1):
        a, b = sorted((s * 1.86, s * (PORCH_HALF + 0.12)))
        c.add(kit.box(xo - 0.12, xo + EMBED, a, b, -0.1, 0.84, STONE), collide=False)
        c.add(kit.box(xo - 0.17, xo + EMBED, a, b, 0.79, 0.92, STONE), collide=False)
        a, b = sorted((s * (PORCH_HALF - EMBED), s * (PORCH_HALF + 0.115)))
        c.add(kit.box(xo + EMBED, X_M0 + EMBED, a, b, -0.1, 0.83, STONE), collide=False)
        for y in (3.95,):
            c.add(kit.box(xo - 0.13, xo + EMBED, *sorted((s * (y - 0.42), s * (y + 0.42))), 0.88, 7.0, BRICK), collide=False)
            c.add(kit.box(xo - 0.2, xo + EMBED, *sorted((s * (y - 0.47), s * (y + 0.47))), 6.75, 7.22, STONE), collide=False)
            c.add(kit.box(xo - 0.19, xo + EMBED, *sorted((s * (y - 0.47), s * (y + 0.47))), 0.9, 1.18, STONE), collide=False)
    for p, z0, z1 in ((0.2, 7.18, 7.5), (0.14, 7.46, 7.74), (0.32, 7.7, 7.92), (0.46, 7.88, 8.12)):
        c.add(kit.box(xo - p, X_M0 + EMBED, -PORCH_HALF - p, PORCH_HALF + p, z0, z1, STONE), collide=False)
    # the cornice slabs run through the block: the hall's ceiling hides them
    c.add(kit.box(xo - 0.3, X_M0 + EMBED, -PORCH_HALF - 0.3, PORCH_HALF + 0.3, 8.08, 8.26, LEAD), collide=False)
    c.add(kit.box(-EMBED, X_M0 + EMBED, -PORCH_IN - EMBED, PORCH_IN + EMBED, 7.0, 7.17, VAULT), collide=False)
    bal = [kit.box(xo - 0.12, xo + 0.16, -PORCH_HALF - 0.12, PORCH_HALF + 0.12, 8.2, 8.4, STONE),
           kit.box(xo - 0.14, xo + 0.18, -PORCH_HALF - 0.14, PORCH_HALF + 0.14, 9.05, 9.22, STONE)]
    for s in (1, -1):
        a, b = sorted((s * (PORCH_HALF - 0.16), s * (PORCH_HALF + 0.115)))
        bal += [kit.box(xo + 0.1, X_M0 + EMBED, a, b, 8.2, 8.395, STONE), kit.box(xo + 0.1, X_M0 + EMBED, a, b, 9.05, 9.215, STONE)]
        for k in range(8):
            bal.append(_baluster((xo + 0.7 + 0.53 * k, s * (PORCH_HALF - 0.02), 8.38), 0.7))
    for y in (-PORCH_HALF, -1.5, 1.5, PORCH_HALF):
        bal.append(kit.box(xo - 0.17, xo + 0.21, y - 0.19, y + 0.19, 8.2, 9.3, STONE))
        bal.append(kit.lathe([(0, 9.25), (0.12, 9.27), (0.08, 9.4), (0.2, 9.6), (0.12, 9.78), (0, 9.84)], 10, STONE, center=(xo + 0.02, y)))
    for k in range(17):
        y = -PORCH_HALF + 0.55 + k * (2 * PORCH_HALF - 1.1) / 16
        if min(abs(y - q) for q in (-1.5, 1.5)) > 0.3:
            bal.append(_baluster((xo + 0.02, y, 8.38), 0.7))
    c.add(merge(bal), collide=False)
    # the doorway: pilasters, entablature, pediment
    p = []
    for s in (1, -1):
        y = s * 1.48
        p += [kit.box(xo - 0.34, xo + EMBED, y - 0.38, y + 0.38, -0.05, 0.5, STONE),
              kit.box(xo - 0.24, xo + EMBED, y - 0.29, y + 0.29, 0.48, 3.42, STONE),
              kit.box(xo - 0.28, xo + EMBED, y - 0.33, y + 0.33, 0.5, 0.64, STONE),
              kit.box(xo - 0.30, xo + EMBED, y - 0.35, y + 0.35, 3.36, 3.62, STONE)]
        p.append(kit.box(xo - 0.08, 0.02, *sorted((s * (DOOR_W / 2 - 0.02), s * (DOOR_W / 2 + 0.14))), -0.05, DOOR_H + 0.12, STONE))
    p += [kit.box(xo - 0.09, 0.025, -DOOR_W / 2 - 0.13, DOOR_W / 2 + 0.13, DOOR_H - 0.03, DOOR_H + 0.13, STONE),
          kit.box(xo - 0.27, xo + EMBED, -1.85, 1.85, 3.58, 3.95, STONE), kit.box(xo - 0.44, xo + EMBED, -2.02, 2.02, 3.92, 4.08, STONE),
          extrude([(-1.72, 4.04), (1.72, 4.04), (0, 4.78)], "x", xo - 0.26, xo + EMBED, STONE)]
    for s in (1, -1):
        p.append(extrude([(s * 2.02, 4.06), (0, 4.93), (0, 5.12), (s * 2.02, 4.25)], "x", xo - 0.46, xo + EMBED, STONE))
    c.add(merge(p), collide=False)
    c.marks["west-door"] = [((xo - 0.36, *sorted((s * 1.1, s * 1.88))[:1], 0.0), (0.02, sorted((s * 1.1, s * 1.88))[1], 3.6)) for s in (1, -1)] + [((xo - 0.46, -2.02, DOOR_H), (0.02, 2.02, 5.12))]
    c.colliders += [(xo - 0.34, xo, *sorted((s * 1.1, s * 1.86)), 4.0) for s in (1, -1)]
    # the stone plinth all round, porch and church (0.12 to 0.2 m proud of the walls)
    r = 0.2
    c.colliders += [(CX - H - r, CX + H + r, *sorted((s * H, s * (H + r))), 0.95) for s in (1, -1)]
    c.colliders.append((CX + H, CX + H + r, -H, H, 0.95))
    for s in (1, -1):
        c.colliders += [(X_M0 - r, X_M0, *sorted((s * PORCH_HALF, s * (H + r))), 0.95),
                        (xo - r, X_M0, *sorted((s * PORCH_HALF, s * (PORCH_HALF + r))), 0.95),
                        (xo - r, xo, *sorted((s * 1.86, s * (PORCH_HALF + r))), 0.95)]
    # the hall's east side is the church's own west wall, whose tall faces stay brick: plaster it up to the ceiling
    for s in (1, -1):
        c.add(kit.box(X_M0 - 0.02, X_M0 + EMBED, *sorted((s * (DOOR_W / 2 + 0.02), s * (PORCH_IN + 0.03))), 0.0, 7.1, WHITE), collide=False)
    c.add(kit.box(X_M0 - 0.015, X_M0 + EMBED, -DOOR_W / 2 - 0.03, DOOR_W / 2 + 0.03, DOOR_H + 0.02, 7.09, WHITE), collide=False)
    # door leaves standing open in the hall
    for s in (1, -1):
        leaf = [kit.box(0.04, 1.12, 0.0, 0.07, 0.03, DOOR_H - 0.02, DOOR)]
        for z0, z1 in ((0.25, 1.15), (1.35, 2.2), (2.4, 3.2)):
            leaf.append(kit.box(0.18, 0.98, -0.03, 0.10, z0, z1, DOOR))
        m = translate(merge(leaf), 0.0, 0.0, 0.0)
        y = s * (DOOR_W / 2 + 0.12)
        m = translate(m, 0, y - (0.035), 0)
        c.add(m)
    # inner doorway into the church
    x = X_M0
    q = [kit.box(x - 0.08, x + WALL_T + 0.08, *sorted((s * (DOOR_W / 2 - 0.05), s * (DOOR_W / 2 + 0.18))), -0.05, DOOR_H + 0.16, OAK) for s in (1, -1)]
    q += [kit.box(x - 0.085, x + WALL_T + 0.085, -DOOR_W / 2 - 0.17, DOOR_W / 2 + 0.17, DOOR_H - 0.05, DOOR_H + 0.17, OAK),
          kit.box(x - 0.16, x + 0.02, -DOOR_W / 2 - 0.3, DOOR_W / 2 + 0.3, DOOR_H + 0.15, DOOR_H + 0.3, OAK)]
    for m in q:
        c.add(m, collide=False)
    c.colliders += [(x - 0.08, x + WALL_T + 0.08, *sorted((s * (DOOR_W / 2 - 0.05), s * (DOOR_W / 2 + 0.18))), DOOR_H) for s in (1, -1)]
    for s in (1, -1):  # benches in the hall
        m = furnish.bench(1.9, 0.45, 0.36)
        c.add(translate(m, 1.75, s * PORCH_IN - (0.4 if s > 0 else -0.04), 0.0))
    # steps are left out: the threshold lies at the street's level
    return seed


def _baluster(at, h, mat=STONE, r=0.075, sides=8):
    x, y, z = at
    k = h / 0.7
    return kit.lathe([(0, z), (r, z), (r, z + 0.06 * k), (r * 0.55, z + 0.12 * k), (r, z + 0.26 * k), (r * 0.5, z + 0.5 * k), (r, z + 0.62 * k), (r, z + h), (0, z + h)], sides, mat, center=(x, y))


# --- furnishings ---

def _gallery(c):
    """The organ gallery across the west arm (F26) and the stair to it in the north-west corner bay."""
    x0 = X_M0 + WALL_T
    y_s, y_n = -P0 - 0.02, P1
    tag = "organ-gallery"
    c.add(kit.box(x0 - EMBED, GAL_X1, y_s - EMBED, P0 + 0.1, GAL_Z - 0.28, GAL_Z, OAK), collide=False)
    c.add(kit.box(x0 + 0.4, GAL_X1 - 0.002, P0 + 0.05, y_n, GAL_Z - 0.275, GAL_Z - 0.002, OAK), collide=False)
    c.colliders.append((x0, GAL_X1, y_s, y_n, GAL_Z, GAL_Z - 0.28))
    # front: edge moulding, parapet of panels between small pilasters, cap
    f = [kit.box(GAL_X1 - 0.06, GAL_X1 + 0.12, y_s - EMBED, P0 + EMBED, GAL_Z - 0.4, GAL_Z - 0.1, OAK),
         kit.box(GAL_X1 - 0.05, GAL_X1 + 0.18, y_s - EMBED, P0 + 0.045, GAL_Z - 0.13, GAL_Z + 0.04, OAK),
         kit.box(GAL_X1 - 0.03, GAL_X1 + 0.03, y_s - EMBED, P0 + EMBED, GAL_Z, GAL_Z + RAIL_H - 0.02, OAK),
         kit.box(GAL_X1 - 0.09, GAL_X1 + 0.12, y_s - EMBED, P0 + 0.045, GAL_Z + RAIL_H - 0.05, GAL_Z + RAIL_H + 0.05, OAK)]
    n = 9
    for k in range(n + 1):
        y = y_s + 0.06 + (P0 - y_s - 0.12) * k / n
        f.append(kit.box(GAL_X1 - 0.04, GAL_X1 + 0.09, y - 0.07, y + 0.07, GAL_Z + 0.02, GAL_Z + RAIL_H - 0.03, OAK))
        if k < n:
            a, b = y + 0.17, y + (P0 - y_s - 0.12) / n - 0.17
            f.append(kit.box(GAL_X1 - 0.02, GAL_X1 + 0.06, a, b, GAL_Z + 0.18, GAL_Z + RAIL_H - 0.2, OAK))
    c.add(_tag(merge(f), tag), collide=False)
    c.colliders.append((GAL_X1 - 0.06, GAL_X1 + 0.12, y_s, y_n, GAL_Z + RAIL_H, GAL_Z - 0.4))
    # through the arch: rail at the east end and along the landing's north edge
    r = [kit.box(GAL_X1 - 0.05, GAL_X1 + 0.05, P0 + 0.04, y_n + 0.05, GAL_Z - 0.27, GAL_Z + RAIL_H, OAK)]
    lx0 = STAIR_X[1]
    r += [kit.box(lx0 + 0.02, GAL_X1, y_n - 0.05, y_n + 0.045, GAL_Z - 0.26, GAL_Z + 0.1, OAK),
          kit.box(lx0 + 0.02, GAL_X1 + 0.03, y_n - 0.06, y_n + 0.055, GAL_Z + RAIL_H - 0.09, GAL_Z + RAIL_H + 0.01, OAK)]
    for k in range(9):
        r.append(_baluster((lx0 + 0.3 + k * 0.25, y_n, GAL_Z + 0.08), RAIL_H - 0.16, OAK, r=0.05))
    c.add(merge(r), collide=False)
    c.colliders.append((lx0, GAL_X1, y_n - 0.06, y_n + 0.06, GAL_Z + RAIL_H, GAL_Z - 0.28))
    # south end: the parapet stands against the arm's wall and closes the arch there
    c.add(kit.box(x0 + 0.38, GAL_X1, y_s - 0.09, y_s + 0.03, GAL_Z - 0.27, GAL_Z + RAIL_H, OAK), collide=False)
    c.colliders.append((x0, GAL_X1, y_s - 0.09, y_s + 0.03, GAL_Z + RAIL_H, GAL_Z - 0.28))
    # posts
    for y in (-5.2, -1.9, 1.9, 5.2):
        c.add(translate(kit.column(0.12, GAL_Z - 0.35 - (kit.column_height(0.12, 1.0) - 1.0), OAK, segments=12), GAL_X1 - 0.22, y, 0.0))
    # the stair: each tread a slab, the space under it boarded up
    xs0, xs1 = STAIR_X
    for k in range(STEPS):
        y1 = STAIR_Y1 - k * TREAD
        z = (k + 1) * STEP
        c.add(kit.box(xs0 - 0.02, xs1, y1 - TREAD - 0.004, y1 + 0.03, z - 0.05, z, OAK), collide=False)
        c.add(kit.box(xs0 - 0.02, xs1 - 0.03, y1 - TREAD, y1, max(0.0, z - STEP - 0.03), z - 0.045, OAK), collide=False)
        c.colliders.append((xs0, xs1, y1 - TREAD, y1, z))
        c.colliders.append((xs1 - 0.02, xs1 + 0.1, y1 - TREAD, y1, z + RAIL_H - 0.1))
    slope = STEP / TREAD
    ya, yb = STAIR_Y1, STAIR_Y1 - STEPS * TREAD
    c.add(extrude([(ya, 0.0), (ya, 0.36), (yb, GAL_Z + 0.12), (yb, 0.0)], "x", xs1 - 0.02, xs1 + 0.05, OAK), collide=False)
    rail = [extrude([(ya, STEP + 0.92), (ya, STEP + 1.02), (yb, GAL_Z + 1.02 + 0.0), (yb, GAL_Z + 0.92)], "x", xs1 - 0.03, xs1 + 0.08, OAK)]
    for k in range(STEPS):
        y = STAIR_Y1 - (k + 0.5) * TREAD
        z = STEP + (STAIR_Y1 - y) * slope
        rail.append(rod((xs1 + 0.02, y, z - 0.12), (xs1 + 0.02, y, z + 0.94), 0.026, OAK))
    rail.append(kit.box(xs1 - 0.06, xs1 + 0.1, ya - 0.02, ya + 0.14, 0.0, 1.45, OAK))
    rail.append(kit.lathe([(0, 1.42), (0.08, 1.45), (0.1, 1.55), (0.05, 1.64), (0, 1.66)], 10, OAK, center=(xs1 + 0.02, ya + 0.06)))
    c.add(merge(rail), collide=False)
    c.colliders.append((xs1 - 0.06, xs1 + 0.1, ya - 0.02, ya + 0.14, 1.45))
    _organ(c, x0)


def _organ(c, x0):
    """The organ on the gallery (F26): a dark oak case with three towers and flats, tin pipes, gilt
    carving and painted shutters standing open."""
    z0 = GAL_Z
    d = 1.0
    wood = [kit.box(x0 - 0.02, x0 + d, -1.7, 1.7, z0, z0 + 1.35, OAK), kit.box(x0 - 0.02, x0 + d + 0.12, -2.3, 2.3, z0 + 1.3, z0 + 1.55, OAK)]
    for s in (1, -1):
        wood.append(extrude([(s * 1.68, z0 + 0.5), (s * 2.25, z0 + 1.32), (s * 1.68, z0 + 1.32)], "x", x0, x0 + d, OAK))
        wood.append(kit.box(x0 + d - 0.02, x0 + d + 0.04, *sorted((s * 0.75, s * 1.55)), z0 + 0.15, z0 + 1.15, OAK))
    pipes, gilt = [], []
    base = z0 + 1.5
    fields = ((-2.2, -1.45, 5.0, 1), (-1.4, -0.55, 4.3, 0), (-0.5, 0.5, 5.4, 1), (0.55, 1.4, 4.3, 0), (1.45, 2.2, 5.0, 1))
    for a, b, h, tower in fields:
        zt = z0 + h - 0.25
        f = x0 + d + (0.05 if tower else -0.18)
        wood.append(kit.box(x0 - 0.02, f - 0.25, a - 0.03, b + 0.03, base - 0.03, zt, OAK))
        for y in (a - 0.02, b + 0.02):
            wood.append(kit.box(f - 0.27, f, y - 0.05, y + 0.05, base - 0.02, zt, OAK))
        wood.append(kit.box(x0 - 0.02, f + 0.07, a - 0.09, b + 0.09, zt - 0.02, zt + 0.12, OAK))
        wood.append(kit.box(x0 - 0.02, f + 0.13, a - 0.14, b + 0.14, zt + 0.1, zt + 0.2, OAK))
        gilt.append(kit.box(f - 0.06, f + 0.015, a, b, base + 0.02, base + 0.13, BRASS))
        gilt.append(extrude([(a, zt), (b, zt), (b, zt - 0.3), ((a + b) / 2, zt - 0.14), (a, zt - 0.3)][:2] + [((a + b) / 2, zt - 0.22)], "x", f - 0.05, f + 0.02, BRASS))
        n = 5 if tower else 7
        for k in range(n):
            y = a + 0.05 + (b - a - 0.1) * (k + 0.5) / n
            r = 0.44 * (b - a - 0.1) / n
            bow = 1 - abs(k - (n - 1) / 2) / (n / 2)
            t = zt - 0.18 - (0.5 * (1 - bow) if tower else 0.45 * bow)
            xc = f - 0.13 + (0.07 * bow if tower else 0.0)
            pipes.append(kit.lathe([(0, base + 0.1), (0.3 * r, base + 0.12), (r, base + 0.5), (r, t), (0, t)], 10, TIN, center=(xc, y)))
        if tower:
            yc = (a + b) / 2
            gilt.append(kit.lathe([(0, zt + 0.17), (0.1, zt + 0.2), (0.16, zt + 0.34), (0.06, zt + 0.5), (0.03, zt + 0.62), (0, zt + 0.66)], 10, BRASS, center=(x0 + d - 0.3, yc)))
    for s in (1, -1):  # shutters
        y = s * 2.36
        sh = extrude([(0.0, base), (1.05, base), (1.05, base + 2.5), (0.0, base + 3.1)], "y", -0.025, 0.025, OAK)
        wood.append(place(sh, 40 * s, (x0 + d - 0.05, y, 0.0)))
    c.add(merge(wood), collide=False)
    c.marks["organ"] = [((x0, -2.3, z0 + 0.02), (x0 + d + 0.14, 2.3, z0 + 5.6))]
    c.add(merge(pipes), collide=False)
    c.add(merge(gilt), collide=False)
    c.colliders.append((x0, x0 + d + 0.12, -2.3, 2.3, z0 + 5.0, z0))
    for s in (1, -1):
        c.colliders.append((x0 + d - 0.1, x0 + d + 0.85, *sorted((s * 2.3, s * 3.1)), z0 + 4.0, z0 + 0.002))
    # the player's bench
    c.add(translate(rotate_z(furnish.bench(1.2, 0.55, 0.32), 90), x0 + d + 0.9, -0.6, z0), collide=False)
    c.colliders.append((x0 + d + 0.56, x0 + d + 0.92, -0.6, 0.6, z0 + 0.55, z0 + 0.002))


def _square_ring(half, out, z0, z1, mat=OAK):
    return kit.box(-half - out, half + out, -half - out, half + out, z0, z1, mat)


def _pulpit(c):
    """The oak pulpit (F1, F14): a square tub on a turned foot, stairs from the east, and a sounding
    board like a small temple, hung from the vault by an iron rod (F47)."""
    tag = "pulpit"
    p = [_octa_at([(0, 0), (0.62, 0), (0.62, 0.16), (0.5, 0.2), (0.3, 0.34), (0.26, 0.6), (0.36, 0.95), (0.27, 1.2), (0.34, 1.32), (0, 1.33)], OAK),
         kit.tapered_block(0.72, 0.72, 1.7, 1.7, 0.6, OAK)]
    p[1] = translate(p[1], 0, 0, 1.3)
    p.append(_square_ring(TUB, 0.06, PULPIT_Z - 0.16, PULPIT_Z - 0.02))
    t = 0.07
    z1 = PULPIT_Z + 1.12
    for k in range(4):
        # local: the wall on +x side turned by 90 k; k = 0 is the east side with the way in
        w = []
        if k == 0:
            for s in (1, -1):
                w.append(kit.box(TUB - t, TUB, *sorted((s * 0.36, s * TUB)), PULPIT_Z - 0.05, z1, OAK))
        else:
            w.append(kit.box(TUB - t, TUB, -TUB, TUB, PULPIT_Z - 0.05, z1, OAK))
            # an arched panel between two half columns
            op = kit.Opening(0.0, 0.8, PULPIT_Z + 0.2, PULPIT_Z + 0.62, "round", rise=0.24)
            arch = place(_ring(op, 0.09, 0.0, 0.07, OAK), 90, (0, 0, 0))
            w.append(translate(arch, TUB + 0.045, -0.4, 0.0))
            w.append(kit.box(TUB - 0.02, TUB + 0.05, -0.5, 0.5, PULPIT_Z + 0.12, PULPIT_Z + 0.21, OAK))
            for s in (1, -1):
                w.append(kit.box(TUB - 0.02, TUB + 0.045, *sorted((s * 0.56, s * 0.78)), PULPIT_Z + 0.12, z1 - 0.12, OAK))
        for m in w:
            p.append(rotate_z(m, 90 * k))
        q = math.radians(90 * k + 45)
        p.append(translate(kit.lathe([(0, PULPIT_Z - 0.08), (0.09, PULPIT_Z - 0.08), (0.09, PULPIT_Z + 0.06), (0.06, PULPIT_Z + 0.1), (0.055, z1 - 0.12), (0.09, z1 - 0.06), (0.09, z1 + 0.02), (0, z1 + 0.02)], 10, OAK),
                           TUB * math.sqrt(2) * math.cos(q), TUB * math.sqrt(2) * math.sin(q), 0))
    for a0, a1, b0, b1 in ((-TUB - 0.1, -TUB + 0.1, -TUB - 0.1, TUB + 0.1), (-TUB + 0.09, TUB + 0.1, -TUB - 0.095, -TUB + 0.09), (-TUB + 0.09, TUB + 0.1, TUB - 0.09, TUB + 0.095)):
        p.append(kit.box(a0, a1, b0, b1, z1 - 0.04, z1 + 0.06, OAK))
    c.add(translate(merge(p), PX, 0, 0), collide=False)
    # the label: the tub's four sides and its foot, not the preacher's own place inside it
    b = TUB + 0.12
    c.marks[tag] = [((PX - b, -b, 0.05), (PX + b, b, PULPIT_Z - 0.02)), ((PX - b, -b, PULPIT_Z), (PX - TUB + 0.1, b, z1 + 0.1)),
                    *[((PX - TUB + 0.1, *sorted((s * (TUB - 0.1), s * b))[:1], PULPIT_Z), (PX + b, sorted((s * (TUB - 0.1), s * b))[1], z1 + 0.1)) for s in (1, -1)]]
    c.add(kit.box(PX - TUB + 0.02, PX + TUB + 0.02, -TUB + 0.02, TUB - 0.02, PULPIT_Z - 0.1, PULPIT_Z, OAK), collide=False)
    # desk with the Bible and a brass reading arm
    desk = extrude([(-0.2, 0.0), (0.2, 0.0), (0.2, 0.05), (-0.2, 0.22)], "y", -0.38, 0.38, OAK)
    c.add(translate(desk, PX - TUB + 0.08, 0, z1 + 0.05), collide=False)
    bk = extrude([(-0.16, 0.255), (0.16, 0.12), (0.18, 0.165), (-0.14, 0.3)], "y", -0.26, 0.26, LINEN)
    c.add(translate(bk, PX - TUB + 0.08, 0, z1 + 0.0), collide=False)
    # colliders: the solid tub's sides, its floor
    x0, x1 = PX - TUB - 0.1, PX + TUB
    c.colliders.append((x0, x1, -TUB, TUB, PULPIT_Z))
    c.colliders += [(x0, PX - TUB + 0.1, -TUB - 0.1, TUB + 0.1, z1), *[(x0, x1 + 0.06, *sorted((s * (TUB - t), s * (TUB + 0.1))), z1) for s in (1, -1)],
                    *[(x1 - t, x1 + 0.03, *sorted((s * 0.36, s * TUB)), z1) for s in (1, -1)]]
    # stairs from the east
    n = 10
    rise, run = PULPIT_Z / n, 0.27
    st = []
    for k in range(n - 1):
        z = (k + 1) * rise
        xa = x1 + (n - 1 - k) * run
        st.append(kit.box(xa - run - 0.01, xa + 0.02, -0.5, 0.5, z - 0.05, z, OAK))
        st.append(kit.box(xa - run, xa, -0.47, 0.47, max(0.0, z - rise - 0.02), z - 0.045, OAK))
        c.colliders.append((xa - run, xa, -0.5, 0.5, z))
        c.colliders += [(xa - run, xa, *sorted((s * 0.46, s * 0.57)), z + 0.95) for s in (1, -1)]
    xe = x1 + (n - 1) * run
    for s in (1, -1):
        a, b = sorted((s * 0.49, s * 0.55))
        st.append(extrude([(xe, 0.0), (xe, rise + 0.12), (x1 - 0.02, PULPIT_Z + 0.12), (x1 - 0.02, 0.0)], "y", a, b, OAK))
        a, b = sorted((s * 0.47, s * 0.58))
        st.append(extrude([(xe, rise + 0.9), (xe, rise + 0.99), (x1 - 0.02, PULPIT_Z + 0.99), (x1 - 0.02, PULPIT_Z + 0.9)], "y", a, b, OAK))
        for k in range(n - 1):
            x = xe - (k + 0.5) * run
            z = rise + (xe - x) * rise / run
            st.append(rod((x, s * 0.525, z), (x, s * 0.525, z + 0.93), 0.03, OAK))
        st.append(kit.box(xe - 0.03, xe + 0.12, *sorted((s * 0.45, s * 0.6)), 0.0, 1.3, OAK))
        st.append(kit.lathe([(0, 1.28), (0.07, 1.3), (0.095, 1.39), (0.04, 1.48), (0, 1.5)], 10, OAK, center=(xe + 0.045, s * 0.525)))
        c.colliders.append((xe - 0.03, xe + 0.12, *sorted((s * 0.45, s * 0.6)), 1.3))
    c.add(merge(st), collide=False)
    # sounding board
    b = []
    zb = 5.0
    for half, a, e in ((1.42, 0.0, 0.1), (1.34, 0.08, 0.3), (1.48, 0.28, 0.38), (1.58, 0.36, 0.48), (0.95, 0.46, 0.62), (0.62, 0.6, 1.25), (0.74, 1.23, 1.36), (0.45, 1.34, 1.5)):
        b.append(kit.box(PX - half, PX + half, -half, half, zb + a, zb + e, OAK))
    for sx in (1, -1):
        for sy in (1, -1):
            b.append(kit.lathe([(0, zb + 0.45), (0.1, zb + 0.46), (0.06, zb + 0.6), (0.13, zb + 0.76), (0.05, zb + 0.95), (0, zb + 1.0)], 10, OAK, center=(PX + sx * 1.36, sy * 1.36)))
            b.append(kit.box(PX + sx * 0.6 - 0.07, PX + sx * 0.6 + 0.07, sy * 0.6 - 0.07, sy * 0.6 + 0.07, zb + 0.6, zb + 1.26, OAK))
            q = extrude([(0.6, 0.46), (0.95, 0.46), (0.6, 1.0)], "y", -0.04, 0.04, OAK)
            b.append(translate(rotate_z(q, {(1, 1): 0, (-1, 1): 90, (-1, -1): 180, (1, -1): 270}[(sx, sy)]), PX, 0, zb + 0.14))
    b.append(translate(kit.lathe([(0, 1.48), (0.44, 1.48), (0.42, 1.62), (0.28, 1.8), (0.1, 1.95), (0, 1.97)], 16, OAK, center=(PX, 0)), 0, 0, zb))
    c.add(_tag(merge(b), "sounding-board"), collide=False)
    c.add(kit.lathe([(0, zb - 0.09), (0.12, zb - 0.07), (0.3, zb - 0.03), (0.32, zb + 0.02), (0, zb + 0.03)], 16, BRASS, center=(PX, 0)), collide=False)
    c.add(rod((PX, 0, zb + 1.9), (PX, 0, VAULT_CROWN + 0.02), 0.028, IRON), collide=False)


def _octa_at(profile, mat):
    k = 1 / math.cos(math.pi / 8)
    return rotate_z(kit.lathe([(r * k, z) for r, z in profile], 8, mat), 22.5)


def _railing(length, h=1.0, posts=None):
    """A rail of panels below and balusters above (F15), along x from 0, on y = 0."""
    p = [kit.box(0, length, -0.09, 0.09, 0.0, 0.12, OAK), kit.box(0, length, -0.03, 0.03, 0.1, 0.52, OAK),
         kit.box(0, length, -0.055, 0.055, 0.5, 0.58, OAK), kit.box(-0.02, length + 0.02, -0.085, 0.085, h - 0.09, h, OAK)]
    n = posts or max(1, round(length / 0.85))
    for k in range(n + 1):
        x = min(max(length * k / n, 0.05), length - 0.05)
        p.append(kit.box(x - 0.055, x + 0.055, -0.075, 0.075, 0.1, h - 0.07, OAK))
        if k < n:
            a, b = length * k / n + 0.14, length * (k + 1) / n - 0.14
            p.append(kit.box(a, b, -0.045, 0.045, 0.19, 0.44, OAK))
            m = max(1, round((b - a) / 0.16))
            for j in range(m):
                p.append(_baluster((a + (b - a) * (j + 0.5) / m, 0.0, 0.56), h - 0.63, OAK, r=0.035))
    return merge(p)


def _garden(c):
    """The dooptuin before the pulpit (F1, F15): the rail with its brass arch, the bench of elders and
    deacons, and the stand with the baptismal basin (F16)."""
    x0, x1, hw = GARDEN
    g = 0.75
    rails = []
    for s in (1, -1):
        rails.append(place(_railing(hw - g), 90, (x0, g if s > 0 else -hw, 0.0)))
        c.colliders.append((x0 - 0.09, x0 + 0.09, *sorted((s * g, s * hw)), 1.0))
        rails.append(place(_railing(x1 - x0 - 0.05), 0, (x0 + 0.05, s * hw, 0.0)))
        c.colliders.append((x0 - 0.09, x1 + 0.09, s * hw - 0.09, s * hw + 0.09, 1.0))
        a = TUB + 0.06
        rails.append(place(_railing(hw - a - 0.05), 90, (x1, a if s > 0 else -hw + 0.05, 0.0)))
        c.colliders.append((x1 - 0.09, x1 + 0.09, *sorted((s * a, s * hw)), 1.0))
        # benches of the consistory along the sides
        b = furnish.stall_row(2.6, 4, 0.55, back_h=1.25)
        yb = s * (hw - 0.09)
        m = place(b, 0 if s > 0 else 180, (x0 + 0.6 if s > 0 else x0 + 3.2, yb - s * 0.55, 0.0))
        c.add(m)
    c.add(merge(rails), collide=False)
    c.marks["baptism-garden"] = [bounds(m) for m in rails]
    # brass arch over the gate
    br = []
    for s in (1, -1):
        br.append(kit.lathe([(0, 0.97), (0.06, 0.98), (0.04, 1.06), (0.055, 1.2), (0.026, 1.3), (0.026, 2.1), (0.05, 2.16), (0.02, 2.2), (0, 2.21)], 10, BRASS, center=(x0, s * g)))
    n = 10
    pts = [(x0, g * math.cos(math.pi * k / n), 2.15 + 0.6 * math.sin(math.pi * k / n)) for k in range(n + 1)]
    for a, b in zip(pts, pts[1:]):
        br.append(rod(a, b, 0.024, BRASS))
    for s in (1, -1):  # scrolls inside the arch, and a ball
        pts = [(x0, s * (0.05 + 0.27 * (1 - math.cos(t))), 2.33 + 0.24 * math.sin(t)) for t in [math.pi * k / 7 for k in range(8)]]
        for a, b in zip(pts, pts[1:]):
            br.append(rod(a, b, 0.014, BRASS))
    br.append(kit.lathe([(0, 2.74), (0.05, 2.76), (0.09, 2.85), (0.05, 2.94), (0.015, 3.0), (0.01, 3.2), (0, 3.22)], 10, BRASS, center=(x0, 0.0)))
    c.add(merge(br), collide=False)
    # basin on a turned stand
    y = -1.75
    x = x1 - 0.55
    c.add(kit.lathe([(0, 0), (0.24, 0), (0.24, 0.06), (0.08, 0.14), (0.06, 0.4), (0.1, 0.55), (0.05, 0.75), (0.16, 0.86), (0, 0.87)], 12, OAK, center=(x, y)))
    c.add(_tag(kit.lathe([(0, 0.85), (0.12, 0.85), (0.3, 0.98), (0.36, 1.0), (0.36, 1.02), (0.28, 1.01), (0.13, 0.9), (0, 0.89)], 20, BRASS, center=(x, y)), "baptism-basin"), collide=False)


def _supper(c):
    """The table for the Lord's Supper in the railed east arm (F17, F18)."""
    for s in (1, -1):
        c.add(place(_railing(P0 - 0.85), 90, (SUPPER_X, 0.8 if s > 0 else -P0 + 0.05 - 0.1, 0.0)), collide=False)
        c.colliders.append((SUPPER_X - 0.09, SUPPER_X + 0.09, *sorted((s * 0.8, s * P0)), 1.0))
    x0, x1, hl = TABLE
    t = [kit.box(x0, x1, -hl, hl, 0.74, 0.8, OAK), kit.box(x0 + 0.1, x1 - 0.1, -hl + 0.12, hl - 0.12, 0.62, 0.75, OAK)]
    for y in (-hl + 0.3, 0.0, hl - 0.3):
        for x in (x0 + 0.17, x1 - 0.17):
            t.append(kit.lathe([(0, 0), (0.07, 0), (0.07, 0.1), (0.045, 0.14), (0.1, 0.34), (0.045, 0.54), (0.07, 0.6), (0.07, 0.66), (0, 0.66)], 10, OAK, center=(x, y)))
    t.append(kit.box(x0 + 0.13, x1 - 0.13, -hl + 0.3, hl - 0.3, 0.09, 0.16, OAK))
    c.add(merge(t), collide=False)
    c.colliders.append((x0, x1, -hl, hl, 0.83))
    cl = [kit.box(x0 - 0.02, x1 + 0.02, -hl - 0.02, hl + 0.02, 0.79, 0.815, LINEN)]
    for a, b in ((x0 - 0.035, x0 - 0.012), (x1 + 0.012, x1 + 0.035)):
        cl.append(kit.box(a, b, -hl - 0.03, hl + 0.03, 0.42, 0.812, LINEN))
    for s in (1, -1):
        cl.append(kit.box(x0 - 0.02, x1 + 0.02, *sorted((s * (hl + 0.012), s * (hl + 0.035))), 0.5, 0.808, LINEN))
    c.add(_tag(merge(cl), "supper-table"), collide=False)
    xm = (x0 + x1) / 2
    v = []
    for y, r in ((-0.28, 0.055), (0.28, 0.055)):  # beakers
        v.append(kit.lathe([(0, 0.81), (0.05, 0.812), (0.045, 0.85), (r, 1.0), (r - 0.006, 1.0), (0.035, 0.86), (0, 0.855)], 14, TIN, center=(xm, y)))
    v.append(kit.lathe([(0, 0.812), (0.12, 0.814), (0.19, 0.835), (0.19, 0.842), (0.12, 0.826), (0, 0.824)], 20, TIN, center=(xm, 0.0)))
    v.append(kit.lathe([(0, 0.81), (0.08, 0.812), (0.1, 0.9), (0.06, 1.06), (0.045, 1.12), (0.055, 1.15), (0, 1.17)], 14, TIN, center=(xm, 0.75)))
    c.add(merge(v), collide=False)
    for x in (x0 - 0.62, x1 + 0.28):
        for y in (-2.5, 0.1):
            c.add(translate(rotate_z(furnish.bench(2.4, 0.46, 0.32), 90), x + 0.32, y, 0.0))


def _pew_block(length, rows, depth=0.95, rise=0.2, doors=True, tiered=True):
    """Closed benches (F23, F24) in `rows` one behind the other, in a local frame: x 0..length, the front of
    the first row at y = 0 facing -y. Each row has a panelled front, a seat, and a door at both ends; the
    last back stands against the wall. Returns (mesh, collider boxes in the local frame)."""
    p, boxes = [], []
    for r in range(rows):
        y0 = r * depth
        z = r * rise if tiered else 0.0
        top = z + 1.08
        if z:
            p.append(kit.box(0.0, length, y0 + 0.02, y0 + depth + 0.02, 0.0, z, OAK))
        p.append(kit.box(0.0, length, y0, y0 + 0.05, 0.0 if r == 0 else z - 0.05, top, OAK))
        p.append(kit.box(-0.03, length + 0.03, y0 - 0.05, y0 + 0.1, top - 0.03, top + 0.04, OAK))
        n = max(1, round(length / 0.95))
        for k in range(n):
            a, b = length * k / n + 0.1, length * (k + 1) / n - 0.1
            p.append(kit.box(a, b, y0 - 0.025, y0 + 0.02, z + 0.2, top - 0.16, OAK))
        p.append(kit.box(0.02, length - 0.02, y0 + depth - 0.4, y0 + depth + 0.03, z + 0.42, z + 0.47, OAK))
        for x in (0.0, length - 0.05):
            p.append(kit.box(x, x + 0.05, y0 + 0.04, y0 + depth + 0.02, z, top - 0.04, OAK))
            for s, xx in ((-1, x), (1, x + 0.05)):  # the door's panel and its rail
                if (s < 0) == (x == 0.0) and doors:
                    q = sorted((xx - s * 0.02, xx + s * 0.03))
                    p.append(kit.box(*q, y0 + 0.2, y0 + depth - 0.2, z + 0.16, top - 0.2, OAK))
        boxes.append((0.0, length, y0 - 0.05, y0 + depth, top + 0.04))
    yb = rows * depth
    zt = (rows - 1) * rise * tiered + 1.7
    p.append(kit.box(0.0, length, yb, yb + 0.06, 0.0, zt, OAK))
    p.append(kit.box(-0.04, length + 0.04, yb - 0.09, yb + 0.07, zt - 0.02, zt + 0.1, OAK))
    n = max(1, round(length / 0.95))
    for k in range(n + 1):
        x = min(max(length * k / n, 0.05), length - 0.05)
        p.append(kit.box(x - 0.05, x + 0.05, yb - 0.035, yb + 0.02, (rows - 1) * rise * tiered + 0.45, zt, OAK))
    boxes.append((0.0, length, yb - 0.05, yb + 0.07, zt))
    return merge(p), boxes


def _put(c, mesh, boxes, deg, org, tag=None):
    from church import _place_footprint
    c.add(_tag(place(mesh, deg, org), tag), collide=False)
    for x0, x1, y0, y1, top in boxes:
        c.colliders.append((*_place_footprint((x0, x1, y0, y1), deg, org), top))


def _pews(c):
    # against the end walls of the north and south arms, rising in three rows
    m, b = _pew_block(8.6, 3)
    d = 3 * 0.95 + 0.06
    _put(c, m, b, 0, (CX - 4.3, IN - d, 0.0), "pews")
    m, b = _pew_block(8.6, 3)
    _put(c, m, b, 180, (CX + 4.3, -IN + d, 0.0), "pews")
    # the east corner bays: rows facing the pulpit through the arches
    for s in (1, -1):
        m, b = _pew_block(4.3, 4, tiered=False)
        xm = CX + BAY_MID
        dd = 4 * 0.95 + 0.06
        _put(c, m, b, 0 if s > 0 else 180, (xm - s * 2.15, s * (IN - dd), 0.0))
    # the magistrates' benches (F21) opposite the pulpit, either side of the way in, with canopies
    for s in (1, -1):
        m, b = _pew_block(3.0, 2, tiered=True)
        h = [m]
        yb = 2 * 0.95 + 0.06
        # the back toward the door is panelled as well: two tiers of raised fields, and
        # above them a row of turned balusters lets the light of the room in under the organ gallery
        for k in range(3):
            for z0, z1 in ((0.2, 0.95), (1.1, 1.78)):
                h.append(kit.box(0.14 + k, 0.86 + k, yb + 0.02, yb + 0.085, z0, z1, OAK))
                h.append(kit.box(0.26 + k, 0.74 + k, yb + 0.07, yb + 0.11, z0 + 0.14, z1 - 0.14, OAK))
        # a canopy on turned columns, with a crest
        h.append(kit.box(-0.12, 3.12, -0.15, yb + 0.05, 2.62, 2.74, OAK))
        h.append(kit.box(-0.2, 3.2, -0.23, yb + 0.06, 2.72, 2.9, OAK))
        h.append(kit.box(-0.26, 3.26, -0.29, yb + 0.065, 2.88, 2.97, OAK))
        for k in range(13):
            h.append(_baluster((0.06 + k * 0.24, yb + 0.02, 1.95), 0.7, OAK, r=0.04))
        for x in (0.05, 2.95):
            h.append(kit.lathe([(0, 1.08), (0.09, 1.08), (0.09, 1.2), (0.055, 1.26), (0.07, 1.7), (0.05, 2.45), (0.09, 2.52), (0.09, 2.64), (0, 2.64)], 10, OAK, center=(x, 0.025)))
        h.append(extrude([(0.7, 2.96), (2.3, 2.96), (1.5, 3.4)], "y", -0.2, -0.12, OAK))
        y = 2.45 if s > 0 else -5.45
        _put(c, merge(h), b, 90, (MAG_X, y, 0.0), "magistrates-bench")
        # the town's shield on the crest: a plain gilt cartouche
        sh = extrude([(-0.16, 3.02), (0.16, 3.02), (0.16, 3.2), (0.0, 3.34), (-0.16, 3.2)], "x", 0.0, 0.05, BRASS)
        c.add(translate(sh, MAG_X + 0.18, y + 1.5, 0.0), collide=False)


def _chair():
    """A turned chair with a rush seat, facing -y, centred on the origin: few pieces, each a prism."""
    p = []
    for x in (-0.19, 0.19):
        p.append(kit.box(x - 0.02, x + 0.02, -0.19, -0.15, 0.0, 0.46, CHAIR))
        p.append(kit.box(x - 0.02, x + 0.02, 0.15, 0.19, 0.0, 1.0, CHAIR))
    p.append(kit.box(-0.215, 0.215, -0.21, 0.165, 0.43, 0.475, CHAIR))
    for z in (0.62, 0.78, 0.92):
        p.append(kit.box(-0.18, 0.18, 0.16, 0.18, z - 0.035, z + 0.035, CHAIR))
    for z in (0.16, 0.3):
        p.append(kit.box(-0.18, 0.18, -0.182, -0.158, z - 0.013, z + 0.013, CHAIR))
    return merge(p)


def chairs():
    """(x, y, degrees) of the loose chairs (F23, F24): rows facing the pulpit from west, north and south."""
    out = []
    for r, x in enumerate((15.6, 16.65)):
        for s in (1, -1):
            for k in range(4):
                out.append((x, s * (1.75 + 0.66 * k), 90))
    for s in (1, -1):
        for r, y in enumerate((5.1, 6.2, 7.3)):
            for k in range(9 - r % 2):
                x = 17.2 + 0.7 * k + 0.35 * (r % 2)
                out.append((x, s * y, 0 if s > 0 else 180))
    # each turned a little toward the pulpit, a few askew
    res = []
    for i, (x, y, d) in enumerate(out):
        wob = ((i * 37) % 11 - 5) * 0.9
        res.append((x + ((i * 13) % 7 - 3) * 0.012, y + ((i * 29) % 5 - 2) * 0.015, d + wob))
    return res


def _seating(c):
    ch = _chair()
    allc = [place(ch, d, (x, y, 0.0)) for x, y, d in chairs()]
    c.add(_tag(merge(allc[:8]), None), collide=False)
    c.add(merge(allc[8:]), collide=False)
    c.marks["chairs"] = []
    groups = {}
    for x, y, d in chairs():
        key = ("w", round(x), y > 0) if abs(y) < 4.6 else ("a", round(y, 0))
        groups.setdefault(key, []).append((x, y))
    for pts in groups.values():
        x0, x1 = min(p[0] for p in pts) - 0.25, max(p[0] for p in pts) + 0.25
        y0, y1 = min(p[1] for p in pts) - 0.25, max(p[1] for p in pts) + 0.25
        c.colliders.append((x0, x1, y0, y1, 1.0))
        c.marks["chairs"].append(((x0, y0, 0.02), (x1, y1, 1.02)))


def _chandelier(c, x, y, z):
    """A brass chandelier (F28): a ball and turned stem with two tiers of eight branches, on a long rod."""
    b = [kit.lathe([(0, -0.42), (0.04, -0.4), (0.06, -0.33), (0.03, -0.28), (0.12, -0.24), (0.24, -0.1), (0.26, 0.02), (0.2, 0.16), (0.07, 0.24), (0.05, 0.3), (0.11, 0.36), (0.12, 0.44), (0.05, 0.5),
                    (0.04, 0.72), (0.1, 0.78), (0.1, 0.86), (0.04, 0.92), (0.05, 1.1), (0.02, 1.2), (0, 1.22)], 16, BRASS)]
    wax = []
    for tier, (rad, z0, rise, n) in enumerate(((0.95, 0.38, 0.0, 8), (0.58, 0.8, 0.05, 8))):
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * tier) / n
            pts = []
            for t in range(6):
                u = t / 5
                rr = 0.08 + (rad - 0.08) * u
                zz = z0 - 0.2 * rad * math.sin(math.pi * u * 1.05) + rise * u
                pts.append((rr * math.cos(a), rr * math.sin(a), zz))
            for p, q in zip(pts, pts[1:]):
                b.append(rod(p, q, 0.015, BRASS, sides=6))
            px, py, pz = pts[-1]
            b.append(kit.lathe([(0, pz - 0.02), (0.03, pz - 0.01), (0.075, pz + 0.03), (0.075, pz + 0.045), (0.025, pz + 0.04), (0.025, pz + 0.09), (0, pz + 0.09)], 10, BRASS, center=(px, py)))
            wax.append(kit.lathe([(0, pz + 0.08), (0.013, pz + 0.08), (0.012, pz + 0.24), (0, pz + 0.245)], 6, LINEN, center=(px, py)))
            if (k + tier) % 2 == 0:
                c.lamps.append((x + px, y + py, z + pz + 0.245))
    c.add(translate(merge(b), x, y, z), collide=False)
    c.marks.setdefault("chandelier", []).append(((x - 0.5, y - 0.5, z - 0.4), (x + 0.5, y + 0.5, z + 0.9)))  # its body: the branches are mostly air
    c.add(translate(merge(wax), x, y, z), collide=False)
    top = VAULT_CROWN + 0.02
    c.add(rod((x, y, z + 1.18), (x, y, top), 0.014, IRON), collide=False)


def _boards(c):
    """The Ten Commandments on the east wall (F20) and painted mourning boards (F48)."""
    x = CX + IN
    w, z0, z1 = 1.45, 3.0, 5.9
    fr = [kit.box(x - 0.1, x + EMBED, -w - 0.16, w + 0.16, z0 - 0.18, z0 + 0.02, OAK), kit.box(x - 0.1, x + EMBED, -w - 0.16, w + 0.16, z1 - 0.02, z1 + 0.16, OAK),
          kit.box(x - 0.16, x + EMBED, -w - 0.26, w + 0.26, z1 + 0.14, z1 + 0.26, OAK), kit.box(x - 0.15, x + EMBED, -w - 0.22, w + 0.22, z0 - 0.28, z0 - 0.16, OAK),
          extrude([(-w - 0.1, z1 + 0.24), (w + 0.1, z1 + 0.24), (0, z1 + 0.85)], "x", x - 0.1, x + EMBED, OAK)]
    for s in (1, -1):
        fr.append(kit.box(x - 0.13, x + EMBED, *sorted((s * (w - 0.02), s * (w + 0.18))), z0 - 0.17, z1 + 0.15, OAK))
    c.add(merge(fr), collide=False)
    m = kit.box(x - 0.05, x + 0.03, -w, w, z0, z1, BOARD)
    uvs = []
    for f in m.faces:
        ps = [m.verts[i] for i in f]
        west = all(abs(p[0] - (x - 0.05)) < 1e-6 for p in ps)
        # seen from the west, +y is on the left
        uvs.append([((w - p[1]) / (2 * w), (p[2] - z0) / (z1 - z0)) if west else (0.004 + 0.002 * (k % 2), 0.004 + 0.002 * (k // 2)) for k, p in enumerate(ps)])
    m.uvs = uvs
    c.add(_tag(m, "ten-commandments"), collide=False)
    # mourning boards: black lozenges with a gilt shield, on the arms' side walls
    c.marks["mourning-boards"] = []
    for bx, by, deg in ((CX + 10.1, -P0 - 0.05, 180), (CX + 10.1, P0 + 0.05, 0), (CX - 5.75, 10.1, 90), (CX - 5.75, -10.1, 90), (CX + 5.75, -10.1, 270), (CX + 5.75, 10.1, 270)):
        r = 0.62
        z = 8.72
        b = extrude([(-r, z), (0, z - r), (r, z), (0, z + r)], "y", -0.07, EMBED, "board_black")
        i = r - 0.13
        g = [extrude([(-i, z), (0, z - i), (i, z), (0, z + i)], "y", -0.082, -0.03, BRASS), extrude([(-i + 0.03, z), (0, z - i + 0.03), (i - 0.03, z), (0, z + i - 0.03)], "y", -0.095, -0.03, "board_black"),
             extrude([(-0.17, z + 0.2), (0.17, z + 0.2), (0.17, z - 0.02), (0.0, z - 0.24), (-0.17, z - 0.02)], "y", -0.115, -0.03, BRASS)]
        for q in (b, *g):
            c.add(place(q, deg, (bx, by, 0.0)), collide=False)
        lo = place(b, deg, (bx, by, 0.0))
        c.marks["mourning-boards"].append(bounds(lo))


def _floors(c):
    c.add(_flat(-0.05, X_M0 + WALL_T, -PORCH_IN - EMBED, PORCH_IN + EMBED, FLOOR_TOP - 0.004), collide=False)
    c.add(kit.box(-PORCH_T - 0.1, 0.0, -DOOR_W / 2 - 0.1, DOOR_W / 2 + 0.1, -0.2, FLOOR_TOP - 0.008, STONE), collide=False)
    c.add(_tag(_flat(X_M0 + WALL_T - EMBED, CX + IN + EMBED, -IN - EMBED, IN + EMBED, FLOOR_TOP), None), collide=False)
    c.marks["gravestones"] = [((x0, y0, -0.05), (x1, y1, 0.03)) for x0, x1, y0, y1 in ((9.4, 15.2, -1.2, 1.2), (CX - 4.5, CX + 4.5, 3.6, 10.0), (CX - 4.5, CX + 4.5, -10.0, -3.6))]


GRAVE_TILE = 4.0  # metres one tile of the gravestone texture covers


def _flat(x0, x1, y0, y1, top):
    return box_uv(kit.box(x0, x1, y0, y1, -0.3, top, FLOOR), GRAVE_TILE)


INTERIORS = [
    ((0.0, -PORCH_IN, 0.0), (X_M0, PORCH_IN, 7.0)),
    ((X_M0 - 0.02, -DOOR_W / 2, 0.0), (X_M0 + WALL_T + 0.02, DOOR_W / 2, DOOR_H)),
    ((CX - IN, -IN, 0.0), (CX + IN, IN, CEIL)),
    ((CX - IN, -P0, 0.0), (CX + IN, P0, VAULT_CROWN)),
    ((CX - P0, -IN, 0.0), (CX + P0, IN, VAULT_CROWN)),
]


def _inside(p, tol=0.06):
    """Whether a brick face is whitewashed: faces in the rooms, and the outer walls' reveals."""
    x, y, z = p
    if any(all(lo[k] - tol <= p[k] <= hi[k] + tol for k in range(3)) for lo, hi in INTERIORS):
        return True
    o, lat = max(abs(x - CX), abs(y)), min(abs(x - CX), abs(y))
    if abs(lat - P1) < 0.03:
        return False  # the ends of the arms' end walls, which stand clear above the corner roofs
    if x > X_M0 + 0.1 and IN - tol < o < H - 0.03 and z < 13.2:
        return True
    return -PORCH_T + 0.03 < x < X_M0 and abs(y) < PORCH_HALF - 0.03 and z < 7.0


def compose():
    """The church with closed meshes (before uvs and the whitewash split)."""
    c = Church(id="protestant", era=9)
    c.door = (0.0, 0.0, DOOR_W)
    c.panel = PANEL
    c.artwork = {BOARD: BOARD_IMAGE}
    seed = _porch(c, 900)
    for side in range(4):
        seed = _side_walls(c, side, seed)
        _outside(c, side)
    _arms(c)
    _roofs(c)
    _turret(c)
    _floors(c)
    _gallery(c)
    _pulpit(c)
    _garden(c)
    _supper(c)
    first = len(c.meshes)
    _pews(c)
    for m in c.meshes[first:]:
        m.material = PEW if m.material == OAK else m.material
    _seating(c)
    for at in CHANDELIERS:
        _chandelier(c, *at)
    _boards(c)
    c.sanctuary = [(PX - 2.0, 0.0), (PX + 4.0, 0.0), (TABLE[0] - 1.0, 0.0)]
    c.interiors = list(INTERIORS)
    for m in c.meshes:  # furnish.py's wood and cloth in this church's own oak and bleached linen
        m.material = {furnish.WOOD: OAK, furnish.CLOTH: LINEN}.get(m.material, m.material)
    return c


def _along_grain(m):
    """Turn the plank image on oak pieces that lie longer than they stand, so that a rail or a cornice shows
    long boards instead of a row of short ones. The image's boards run along v."""
    if m.material not in (OAK, PEW):
        return m
    up = list(range(len(m.verts)))

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    for f in m.faces:
        for i in f[1:]:
            up[root(i)] = root(f[0])
    box = {}
    for i, v in enumerate(m.verts):
        b = box.setdefault(root(i), [list(v), list(v)])
        for k in range(3):
            b[0][k], b[1][k] = min(b[0][k], v[k]), max(b[1][k], v[k])
    uvs = []
    for i, f in enumerate(m.faces):
        lo, hi = box[root(f[0])]
        dx, dy, dz = (hi[k] - lo[k] for k in range(3))
        flat = abs(face_normal(m, i)[2]) > 0.7
        turn = dx > dy + 1e-3 if flat else max(dx, dy) > dz + 1e-3
        uvs.append([(v, u) for u, v in m.uvs[i]] if turn else m.uvs[i])
    return Mesh(m.verts, m.faces, m.material, m.tag, uvs)


def build():
    c = compose()
    c.night_lanterns(*NIGHT_LANTERNS)
    meshes = [m if m.uvs is not None else _along_grain(box_uv(m, 2.0)) for m in c.meshes]
    c.meshes = interior_split(meshes, c.interiors, {BRICK: WHITE}, inside=_inside)
    return c
