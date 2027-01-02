"""Modern parish church of about 1965 (research/periods/modern.md; design note
docs/superpowers/specs/2026-12-23-modern-design.md). An idealised church that copies no real building.

Blender axes: x east, y north, z up, metres; origin at the centre of the west door's threshold. A hall
without inner columns: concrete piers carry a folded concrete roof (F14, F29) whose folds run across the
hall; between the piers brick (F32) and abstract slab glass (F35, F36), and glazed gables under the folds,
so that light runs between wall and roof (F10). East of it a higher white sanctuary lit from one side
(F6), a low north aisle for weekdays, a walkable organ gallery over the entrance, and a free-standing
bell tower (F6, F7, F26). Sizes are design choices (no source gives typical ones).
"""
from __future__ import annotations

import math

import belltower as BT
import kit
from church import PANE_INSET, PANE_T, Church, Window, extrude, interior_split, place, placed_wall
from church import opening_window as _church_window
from geom import Mesh, bounds, box_uv, face_normal, merge, signed_volume, translate

CONCRETE, FINE, BRICK, PALE = "concrete_board", "concrete_fine", "brick_modern", "concrete_pale"
WHITE, SLATE, WOOD = "plaster_white_modern", "floor_slate", "wood_modern"
COPPER, STEEL, BRASS = "roof_copper", "metal_dark", "metal_brass"
OPAL, TIN, STONE, LINEN = "opal_glass", "metal_tin", "altar", "cloth_linen"

E = 0.05  # how far a piece reaches into what it stands on or against (lessons.md: never flush)
T = 0.4  # brick walls
Y_IN = 9.0  # the hall's side walls, inner faces
X_IN = T  # the west wall's inner face
FOLD, HALF = 5.0, 2.5
X_R0 = 0.2  # the first ridge, over the west wall
RIDGES = [X_R0 + FOLD * i for i in range(6)]
VALLEYS = [X_R0 + HALF + FOLD * i for i in range(5)]
X_E = RIDGES[-1]  # the hall's east wall stands under the last ridge
Z_V, Z_R, ROOF_T = 8.0, 10.6, 0.22  # the folds' underside at valley and ridge; their vertical thickness
EAVES = 0.9
FLOOR = 0.02  # clear of the ground plane, which would bake it black
DOOR_W, DOOR_H = 2.6, 2.9

# south windows: (bay, sill), rising towards the altar
WIN_W, WIN_TOP = 4.0, 7.4
SILLS = (0.6, 2.2, 3.8, 5.4)
WEST_W, WEST_SILL, WEST_TOP = 10.0, 4.75, 9.6

GAL_X, GAL_Z, GAL_T = 5.4, 3.8, 0.3
PARAPET = 1.0
STEPS, STAIR_Y0, TREAD = 16, -2.2, 0.28
STAIR_X = (X_IN, 1.65)
STAIR_Y1 = STAIR_Y0 - STEPS * TREAD
HOLE_Y0 = -3.45  # the stair's opening in the gallery floor reaches this far north

# sanctuary block
SX0, SX1, SY = X_E + 0.2, 33.0, 7.0
S_T = 0.35
S_WEST, S_EAST = 12.4, 14.6  # its roof's underside at its two ends
LINTEL = 8.6
SLOT = (26.6, 28.8, 2.6, 11.9)  # the tall south window: x0, x1, sill, head
PLAT = (23.6, 33.0, 4.3)  # platform: x0, x1, half width
RISE, GOING, N_STEPS = 0.15, 0.4, 3
PLAT_Z = RISE * N_STEPS
ALTAR = (26.6, 0.0)

# north aisle
AX0, AX1, AY1, AZ = VALLEYS[0], VALLEYS[3], 13.6, 3.5
ARCH_W, ARCH_H = 4.0, 3.0
SIDE_DOOR_Y, SIDE_DOOR_W, SIDE_DOOR_H = 11.6, 1.6, 2.4
TABERNACLE = (AX1 - 1.0, 11.5)

TOWER = (-15.0, 14.0)
TOWER_H, BLADE_W, BLADE_T, BLADE_GAP = 21.0, 3.4, 0.4, 2.6
FONT = (7.4, 0.0)
ROW0, PITCH, ROWS = 9.6, 0.96, 14
BENCH_Y = (1.1, 6.7)
PANEL = (6.6, 3.0, 1.2)
LAMP_CD = 25.0  # candelas of a lamp at night (our choice: about a 25 W bulb's, so the candles still count)
LAMPS = [(x, y) for x in RIDGES[2:5] for y in (-4.6, 4.6)]


def roof_under(x):
    """Height of the folded roof's underside at x."""
    d = abs((x - X_R0 + HALF) % FOLD - HALF)
    return Z_R - (Z_R - Z_V) * d / HALF


def strip(points, t, y0, y1, material):
    """A folded sheet: `points` (x, z) of its underside, `t` thick (vertical), from y0 to y1."""
    b = kit.Builder()
    for (xa, za), (xb, zb) in zip(points, points[1:]):
        b.face([(xa, y0, za), (xa, y1, za), (xb, y1, zb), (xb, y0, zb)])
        b.face([(xa, y0, za + t), (xb, y0, zb + t), (xb, y1, zb + t), (xa, y1, za + t)])
        b.face([(xa, y0, za), (xb, y0, zb), (xb, y0, zb + t), (xa, y0, za + t)])
        b.face([(xa, y1, za), (xa, y1, za + t), (xb, y1, zb + t), (xb, y1, zb)])
    (xa, za), (xb, zb) = points[0], points[-1]
    b.face([(xa, y0, za), (xa, y0, za + t), (xa, y1, za + t), (xa, y1, za)])
    b.face([(xb, y0, zb), (xb, y1, zb), (xb, y1, zb + t), (xb, y0, zb + t)])
    return _outward(b.mesh(material))


def _outward(m):
    if signed_volume(m) < 0:
        m.faces = [tuple(reversed(f)) for f in m.faces]
    return m


def cell_wall(xs, zs, top, holes, y0, y1, material):
    """A wall along x with a sloping top and rectangular holes, one closed mesh on a grid: `xs` and `zs`
    break it into cells, `top(x)` is its height, `holes` are cells (i, j) left open. The last row ends at
    the top."""
    b = kit.Builder()
    n, k = len(xs) - 1, len(zs)

    def z(i, j):
        return zs[j] if j < k else top(xs[i])

    solid = {(i, j) for i in range(n) for j in range(k) if (i, j) not in holes}
    for i, j in solid:
        a, c = xs[i], xs[i + 1]
        p = [(a, z(i, j)), (c, z(i + 1, j)), (c, z(i + 1, j + 1)), (a, z(i, j + 1))]
        b.face([(x, y0, h) for x, h in p])
        b.face([(x, y1, h) for x, h in reversed(p)])
        for (di, dj), (q, r) in {(0, -1): (0, 1), (1, 0): (1, 2), (0, 1): (2, 3), (-1, 0): (3, 0)}.items():
            if (i + di, j + dj) not in solid:
                (xa, za), (xb, zb) = p[q], p[r]
                b.face([(xa, y0, za), (xa, y1, za), (xb, y1, zb), (xb, y0, zb)])
    return _outward(b.mesh(material))


def rod(p, q, r, material, sides=6):
    """A round bar from p to q."""
    d = [b - a for a, b in zip(p, q)]
    n = math.sqrt(sum(v * v for v in d))
    d = [v / n for v in d]
    u = (0.0, 0.0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0)
    e = [d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0]]
    m = math.sqrt(sum(v * v for v in e))
    e = [v / m for v in e]
    f = [d[1] * e[2] - d[2] * e[1], d[2] * e[0] - d[0] * e[2], d[0] * e[1] - d[1] * e[0]]
    ring = [[c + r * (math.cos(2 * math.pi * k / sides) * a + math.sin(2 * math.pi * k / sides) * g)
             for c, a, g in zip(o, e, f)] for o in (p, q) for k in range(sides)]
    faces = [(k, (k + 1) % sides, sides + (k + 1) % sides, sides + k) for k in range(sides)]
    faces += [tuple(reversed(range(sides))), tuple(range(sides, 2 * sides))]
    return _outward(Mesh([tuple(v) for v in ring], faces, material))


def _tag(m, tag):
    m.tag = tag
    return m


def _merge(parts, material, tag=None):
    m = merge(parts, material=material)
    m.tag = tag
    return m


def opening_window(wid, op, thickness, deg, origin, inner, glass="clear", seed=0):
    """church.opening_window for the flat-headed openings here, with a plain four-cornered pane."""
    w, _ = _church_window(wid, op, thickness, deg, origin, inner, glass, seed)
    y, d = thickness / 2, PANE_INSET * 0.7
    pane = kit.box(op.u0 + d, op.u0 + op.width - d, y - PANE_T / 2, y + PANE_T / 2, op.sill + d, op.spring - d, "glass_" + glass)
    return w, place(pane, deg, origin)


# --- the hall ---

def _slab_window(c, wid, op, deg, origin, inner, seed, tag="slab-glass"):
    """Slab glass in a grid of concrete bars (F1's pierced screen, in our own proportions)."""
    w, pane = opening_window(wid, op, T, deg, origin, inner, glass="stained", seed=seed)
    w.style = "slab"
    pane.tag = tag
    c.windows.append(w)
    c.add(pane, collide=False)
    # upright bars run through; the level ones are 1 cm thinner, so no two faces share a plane
    n, m = round(op.width / 0.98), round((op.spring - op.sill) / 0.98)
    lo, hi = op.u0, op.u0 + op.width
    bars = []
    for k in range(n + 1):
        u = lo + (hi - lo) * k / n
        bars.append(kit.box(u - 0.055, u + 0.055, 0.1, 0.3, op.sill - 0.1, op.spring + 0.1, FINE))
    for k in range(m + 1):
        z = op.sill + (op.spring - op.sill) * k / m
        bars.append(kit.box(lo - 0.1, hi + 0.1, 0.11, 0.29, z - 0.055, z + 0.055, FINE))
    c.add(place(_merge(bars, FINE), deg, origin), collide=False)


def _hall(c, seed):
    # the folded roof, with a covering of sheet copper; it stands out in front of the west wall
    xs = [X_R0 - 1.4] + sorted(RIDGES + VALLEYS)
    pts = [(x, roof_under(x)) for x in xs]
    y = Y_IN + T + EAVES
    c.add(_tag(strip(pts, ROOF_T, -y, y, CONCRETE), None), collide=False)
    # label boxes: along each ridge, high enough to leave the glazed gables below them free
    c.marks["folded-roof"] = [((x - 1.1, -7.6, 9.5), (x + 1.1, 7.6, Z_R + ROOF_T)) for x in RIDGES[1:-1]]
    cover = [(x, z + ROOF_T - 0.02) for x, z in pts]
    cover[0] = (cover[0][0] - 0.04, cover[0][1] - 0.04 * (Z_R - Z_V) / HALF)
    c.add(strip(cover, 0.07, -y - 0.04, y + 0.04, COPPER), collide=False)

    # west wall: brick, the door, two slits beside it and the glass wall above
    half, top = Y_IN + T + E, Z_R + 0.06
    door = kit.Opening(half - DOOR_W / 2, DOOR_W, 0.0, DOOR_H, "rect")
    glass = kit.Opening(half - WEST_W / 2, WEST_W, WEST_SILL, WEST_TOP, "rect")
    slits = [kit.Opening(half + s * 3.0 - 0.35, 0.7, 0.4, DOOR_H, "rect") for s in (-1, 1)]
    m, fps = placed_wall(2 * half, top, T, [door, glass, *slits], BRICK, 90, (T, -half, 0.0))
    c.add(_tag(m, None), collide=False)
    c.colliders.extend(fps)
    c.colliders.append((0.0, T, -DOOR_W / 2, DOOR_W / 2, Z_R, DOOR_H))
    c.colliders.append((T, T + 0.06, -WEST_W / 2 - 0.3, WEST_W / 2 + 0.3, WEST_TOP, GAL_Z + 0.6))
    _slab_window(c, "west", glass, 90, (T, -half, 0.0), "front", seed, tag=None)  # no label: from outside it reads as clear glass
    for k, op in enumerate(slits):
        w, pane = opening_window(f"west-slit-{k}", op, T, 90, (T, -half, 0.0), "front", seed=seed + 1 + k)
        c.windows.append(w)
        c.add(pane, collide=False)
    # a concrete frame round the glass wall, proud of the brick on both sides
    for a, b, z0, z1 in ((-WEST_W / 2 - 0.3, WEST_W / 2 + 0.3, WEST_SILL - 0.28, WEST_SILL + 0.02),
                         (-WEST_W / 2 - 0.3, WEST_W / 2 + 0.3, WEST_TOP - 0.02, WEST_TOP + 0.28)):
        c.add(kit.box(-0.12, T + 0.06, a, b, z0, z1, FINE), collide=False)
    for s in (-1, 1):
        a, b = sorted((s * (WEST_W / 2 - 0.02), s * (WEST_W / 2 + 0.28)))
        c.add(kit.box(-0.1, T + 0.04, a, b, WEST_SILL - 0.05, WEST_TOP + 0.05, FINE), collide=False)

    # side walls: brick between concrete piers
    x0, length = X_IN - E, X_E - 0.2 + E - (X_IN - E)
    bays = [VALLEYS[i] + HALF for i in range(4)]
    south = [kit.Opening(x - WIN_W / 2 - x0, WIN_W, s, WIN_TOP, "rect") for x, s in zip(bays, SILLS)]
    origin = (x0, -Y_IN - T, 0.0)
    m, fps = placed_wall(length, Z_V + 0.04, T, south, BRICK, 0, origin)
    c.add(_tag(m, None), collide=False)
    c.colliders.append((x0, x0 + length, -Y_IN - T, -Y_IN, Z_V))
    for i, op in enumerate(south):
        _slab_window(c, f"south-{i + 1}", op, 0, origin, "back", seed + 10 + i)
        # a sill and a head beam of concrete, proud of the brick
        a, b = x0 + op.u0 - 0.2, x0 + op.u0 + WIN_W + 0.2
        c.add(kit.box(a, b, -Y_IN - T - 0.1, -Y_IN + 0.08, op.sill - 0.16, op.sill + 0.02, FINE), collide=False)
        c.add(kit.box(a, b, -Y_IN - T - 0.06, -Y_IN + 0.05, WIN_TOP - 0.02, WIN_TOP + 0.26, FINE), collide=False)
    north = [kit.Opening(x - ARCH_W / 2 - x0, ARCH_W, 0.0, ARCH_H, "rect") for x in bays[:3]]
    m, fps = placed_wall(length, Z_V + 0.04, T, north, BRICK, 0, (x0, Y_IN, 0.0))
    c.add(_tag(m, None), collide=False)
    c.colliders.extend(fps)
    for x in bays[:3]:
        c.colliders.append((x - ARCH_W / 2, x + ARCH_W / 2, Y_IN, Y_IN + T, Z_V, ARCH_H))
        c.add(kit.box(x - ARCH_W / 2 - 0.2, x + ARCH_W / 2 + 0.2, Y_IN - 0.06, Y_IN + T + 0.06, ARCH_H - 0.02,
                      ARCH_H + 0.3, FINE), collide=False)
    c.marks["brick"] = [((x - 1.9, Y_IN - 0.05, ARCH_H + 0.5), (x + 1.9, Y_IN + T + 0.05, Z_V - 0.4)) for x in bays]
    for i, x in enumerate(VALLEYS):
        for s in (-1, 1):
            a, b = sorted((s * (Y_IN - 0.35), s * (Y_IN + T + 0.45)))
            c.add(_tag(kit.box(x - 0.25, x + 0.25, a, b, -0.2, Z_V + 0.06, CONCRETE), "piers"))

    # glazed gables under the folds
    for s, name in ((-1, "s"), (1, "n")):
        yc = s * (Y_IN + T / 2)
        spans = [(X_IN + 0.02, X_R0 + 0.21, VALLEYS[0])] + [(a, (a + b) / 2, b) for a, b in zip(VALLEYS, VALLEYS[1:])] \
            + [(VALLEYS[-1], X_E - 0.21, X_E - 0.21)]
        for k, (a, r, b) in enumerate(spans):
            tri = [(a, Z_V + 0.02), (b, Z_V + 0.02)]
            if r > a and r < b:
                tri.append((r, roof_under(r) + 0.02))
            else:
                e = a if k == 0 else b
                tri.append((e, roof_under(e) + 0.02))
            pane = extrude(tri, "y", yc - 0.02, yc + 0.02, "glass_clear", "light-strip")
            lo, hi = min(x for x, _ in tri), max(x for x, _ in tri)
            z0, z1 = Z_V, max(z for _, z in tri)
            yi = s * Y_IN
            q = [(lo, yi, z0), (hi, yi, z0), (hi, yi, z1), (lo, yi, z1)]
            if s < 0:
                q = [q[1], q[0], q[3], q[2]]
            c.windows.append(Window(f"gable-{name}-{k}", q, (0.0, -float(s), 0.0), "clear", seed + 30 + k, "rect"))
            c.add(pane, collide=False)
            # mullions of thin concrete
            for x in ([r] if 0 < k < 5 else []) + ([r - 1.2, r + 1.2] if 0 < k < 5 else []):
                c.add(kit.box(x - 0.05, x + 0.05, yc - 0.12, yc + 0.12, Z_V - E, roof_under(x + 0.05 if x > r else x - 0.05) + 0.1,
                              FINE), collide=False)

    # east wall of the hall: brick beside the opening into the sanctuary, a deep concrete beam over it
    for s in (-1, 1):
        a, b = sorted((s * (SY - 0.1), s * (Y_IN + T + E)))
        c.add(_tag(kit.box(X_E - 0.2, X_E + 0.2, a, b, -0.2, Z_R + 0.16, BRICK), None))
    c.add(kit.box(X_E - 0.25, X_E + 0.25, -SY - S_T - E, SY + S_T + E, LINTEL, s_top(X_E) + 0.05, CONCRETE), collide=False)
    c.add(kit.box(X_IN - E, X_E, -Y_IN - E, Y_IN + E, -0.3, FLOOR, SLATE), collide=False)
    c.add(kit.box(-0.9, X_IN, -DOOR_W / 2 - 0.4, DOOR_W / 2 + 0.4, -0.25, FLOOR + 0.012, FINE), collide=False)


def s_top(x):
    return S_WEST + (S_EAST - S_WEST) * (x - X_E) / (SX1 - X_E)


def _entrance(c):
    # canopy: a thin concrete slab on two steel posts, boarded underneath
    c.add(_tag(kit.box(-4.4, 0.1, -5.2, 5.2, 3.2, 3.52, CONCRETE), None), collide=False)
    c.add(_tag(kit.box(-4.2, -0.02, -5.0, 5.0, 3.12, 3.22, WOOD), None), collide=False)
    for s in (-1, 1):
        c.add(_tag(kit.lathe([(0, -0.2), (0.07, -0.2), (0.07, 3.15), (0, 3.15)], 10, STEEL, center=(-3.7, s * 4.5)), None))
    # door leaves folded back against the front: upright boards on a frame, a steel kick plate, long handles
    boards, leaf = 6, DOOR_W / 2 - 0.05
    for s in (-1, 1):
        y0 = s * (DOOR_W / 2 + 0.02)
        a, b = sorted((y0, y0 + s * leaf))
        c.add(kit.box(-0.11, -0.05, a, b, 0.05, DOOR_H - 0.03, WOOD), collide=False)
        c.colliders.append((-0.24, 0.0, a, b, DOOR_H - 0.03))
        for k in range(boards):
            p = a + leaf * k / boards
            c.add(kit.box(-0.145, -0.1, p + 0.006, p + leaf / boards - 0.006, 0.3, DOOR_H - 0.05, WOOD), collide=False)
        c.add(kit.box(-0.13, -0.1, a + 0.01, b - 0.01, 0.06, 0.28, STEEL), collide=False)
        for z in (0.35, DOOR_H - 0.35):  # hinges, let into the wall
            c.add(rod((-0.08, y0 + s * 0.03, z), (-0.08, y0 + s * 0.03, z + 0.16), 0.02, STEEL), collide=False)
        yh = y0 + s * (leaf - 0.14)
        c.add(rod((-0.21, yh, 0.75), (-0.21, yh, 1.75), 0.02, BRASS), collide=False)
        for z in (0.85, 1.65):
            c.add(rod((-0.21, yh, z), (-0.12, yh, z), 0.013, BRASS), collide=False)
    # a low concrete plinth under the brick on either side of the entrance
    for s in (-1, 1):
        a, b = sorted((s * 3.75, s * (Y_IN + T + 0.04)))
        c.add(_tag(kit.box(-0.07, 0.1, a, b, -0.2, 0.36, FINE), None), collide=False)
        c.colliders.append((-0.07, 0.1, a, b, 0.36))
    c.add(kit.box(0.02, 0.36, -DOOR_W / 2 - E, DOOR_W / 2 + E, DOOR_H - 0.08, DOOR_H + 0.02, STEEL), collide=False)


def _gallery(c):
    z0 = GAL_Z - GAL_T
    hx, hy0, hy1 = STAIR_X[1], STAIR_Y1, HOLE_Y0
    yw = Y_IN + E
    # floor round the stair's opening, one closed grid turned on its side
    xs, ys = [X_IN - E, hx, GAL_X], [-yw, hy0, hy1, yw]
    b = kit.Builder()
    solid = {(i, j) for i in range(2) for j in range(3)} - {(0, 1)}
    for i, j in solid:
        a0, a1, b0, b1 = xs[i], xs[i + 1], ys[j], ys[j + 1]
        b.face([(a0, b0, GAL_Z), (a1, b0, GAL_Z), (a1, b1, GAL_Z), (a0, b1, GAL_Z)])
        b.face([(a0, b0, z0), (a0, b1, z0), (a1, b1, z0), (a1, b0, z0)])
        for (di, dj), (p, q) in {(0, -1): ((a0, b0), (a1, b0)), (1, 0): ((a1, b0), (a1, b1)),
                                 (0, 1): ((a1, b1), (a0, b1)), (-1, 0): ((a0, b1), (a0, b0))}.items():
            if (i + di, j + dj) not in solid:
                b.face([(*p, z0), (*q, z0), (*q, GAL_Z), (*p, GAL_Z)])
    c.add(_tag(_outward(b.mesh(CONCRETE)), None), collide=False)
    for i, j in sorted(solid):
        c.colliders.append((max(xs[i], X_IN), xs[i + 1], max(ys[j], -Y_IN), min(ys[j + 1], Y_IN), GAL_Z, z0))
    # an edge beam on two round columns, the parapet of upright boards
    c.add(_tag(kit.box(GAL_X - 0.45, GAL_X - 0.05, -yw, yw, z0 - 0.35, z0 + E, CONCRETE), None), collide=False)
    for s in (-1, 1):
        c.add(_tag(kit.lathe([(0, -0.2), (0.17, -0.2), (0.17, z0 - 0.3), (0, z0 - 0.3)], 16, CONCRETE,
                             center=(GAL_X - 0.25, s * 5.2)), None))
    n = 60
    slats = [kit.box(GAL_X - 0.02, GAL_X + 0.03, y - 0.1, y + 0.1, z0 - 0.1, GAL_Z + PARAPET - 0.05, WOOD)
             for y in [-Y_IN + 0.15 + (2 * Y_IN - 0.3) * k / (n - 1) for k in range(n)]]
    c.add(box_uv(_merge(slats, WOOD, None), 2.0), collide=False)  # upright boards: uvs now, so _along leaves them
    c.add(_tag(kit.box(GAL_X - 0.1, GAL_X - 0.03, -yw, yw, GAL_Z - E, GAL_Z + PARAPET - 0.04, FINE), None), collide=False)
    c.add(_tag(kit.box(GAL_X - 0.14, GAL_X + 0.07, -yw, yw, GAL_Z + PARAPET - 0.06, GAL_Z + PARAPET, WOOD), None), collide=False)
    c.colliders.append((GAL_X - 0.14, GAL_X + 0.07, -Y_IN, Y_IN, GAL_Z + PARAPET, z0))

    # the stair along the west wall, southward, and its steel rail
    rise = GAL_Z / STEPS
    treads = []
    for k in range(STEPS):
        y1 = STAIR_Y0 - k * TREAD
        top = (k + 1) * rise
        bot = 0.0 if top < 2.3 else top - 0.3
        last = k == STEPS - 1
        y0 = y1 - TREAD - (0.03 if last else 0.0)
        # treads overlap the next step, so no two faces lie in one plane
        treads.append(kit.box(STAIR_X[0] - E, STAIR_X[1] - 0.05, y0 - (0 if last else 0.03), y1, max(bot, top - 0.3) if bot else -0.1,
                              top - (0.004 if last else 0), FINE))
        fp = (STAIR_X[0], STAIR_X[1] - 0.05, y1 - TREAD, y1, top)
        c.colliders.append(fp if bot == 0.0 else (*fp, bot))
        rail = (STAIR_X[1] - 0.1, STAIR_X[1], y1 - TREAD, y1, top + 1.0)
        c.colliders.append(rail if bot == 0.0 else (*rail, bot))
    for m in treads:
        c.add(_tag(m, None), collide=False)
    xr = STAIR_X[1] - 0.05
    slope = [(STAIR_Y0 - 0.1, rise), (STAIR_Y1 + 0.1, GAL_Z)]
    c.add(rod((xr, slope[0][0], slope[0][1] + 0.95), (xr, slope[1][0], slope[1][1] + 0.95), 0.025, STEEL), collide=False)
    for k in range(0, STEPS, 1):
        y = STAIR_Y0 - (k + 0.5) * TREAD
        z = (k + 1) * rise
        f = (slope[0][0] - y) / (slope[0][0] - slope[1][0])
        c.add(rod((xr, y, z - 0.03), (xr, y, slope[0][1] + 0.95 + f * (slope[1][1] - slope[0][1])), 0.011, STEEL), collide=False)
    # rails round the opening above
    rails = [((hx + 0.05, hy0), (hx + 0.05, hy1 + 0.05)), ((hx + 0.05, hy1 + 0.05), (X_IN, hy1 + 0.05))]
    for (xa, ya), (xb, yb) in rails:
        for z in (0.5, 1.0):
            c.add(rod((xa, ya, GAL_Z + z), (xb, yb, GAL_Z + z), 0.022, STEEL), collide=False)
        m = max(2, round(math.hypot(xb - xa, yb - ya) / 0.7))
        for k in range(m + 1):
            x, yy = xa + (xb - xa) * k / m, ya + (yb - ya) * k / m
            if x > X_IN + 0.02:
                c.add(rod((x, yy, GAL_Z - 0.03), (x, yy, GAL_Z + 1.0), 0.016, STEEL), collide=False)
        c.colliders.append((min(xa, xb) - 0.03, max(xa, xb) + 0.03, min(ya, yb) - 0.03, max(ya, yb) + 0.03, GAL_Z + 1.0, z0))

    # organ: an oak case and stepped tin pipes on the north side, the player's bench, singers' benches
    ox0, ox1, oy0, oy1 = X_IN - E, 1.55, 5.45, Y_IN - 0.4
    c.add(_tag(kit.box(ox0, ox1, oy0, oy1, GAL_Z - 0.02, GAL_Z + 1.5, WOOD), "organ"), collide=False)
    c.colliders.append((X_IN, ox1 + 0.35, oy0 - 0.06, oy1 + 0.06, GAL_Z + 3.0, GAL_Z))
    c.add(_tag(kit.box(ox1 - E, ox1 + 0.35, 6.3, 7.6, GAL_Z + 0.72, GAL_Z + 1.0, WOOD), "organ"), collide=False)
    c.add(_tag(kit.box(ox1 - E, ox1 + 0.3, 6.35, 7.55, GAL_Z + 0.98, GAL_Z + 1.02, LINEN), "organ"), collide=False)
    n = 17
    for row in range(2):
        for k in range(n - row):
            y = oy0 + 0.14 + (k + 0.5 * row) * (oy1 - oy0 - 0.28) / (n - 1)
            t = (y - oy0) / (oy1 - oy0)
            h = (3.4 if row else 2.9) - 1.9 * abs(math.sin(math.pi * (1.35 * t + 0.12)))
            r = 0.075 if row == 0 else 0.085
            x = ox1 - 0.18 - row * 0.32
            z = GAL_Z + 1.46
            c.add(_tag(kit.lathe([(0, z), (0.03, z), (r, z + 0.3), (r, z + 0.3 + h), (0, z + 0.3 + h)], 8, TIN,
                                 center=(x, y)), "organ"), collide=False)
    for a, b, h in ((oy0 - 0.06, oy0 + 0.04, 3.0), (oy1 - 0.04, oy1 + 0.06, 4.4)):
        c.add(_tag(kit.box(ox0, ox1 + 0.06, a, b, GAL_Z - 0.01, GAL_Z + 1.5 + h, WOOD), "organ"), collide=False)
    c.add(kit.box(ox1 + 0.55, ox1 + 0.9, 6.4, 7.5, GAL_Z + 0.0, GAL_Z + 0.55, WOOD), collide=False)
    c.colliders.append((ox1 + 0.55, ox1 + 0.9, 6.4, 7.5, GAL_Z + 0.55, GAL_Z))
    for x in (2.7, 3.7):
        m = translate(bench(4.6), x, -0.6, GAL_Z)
        c.add(m, collide=False)
        c.colliders.append((x, x + 0.55, -0.6, 4.0, GAL_Z + 0.85, GAL_Z))


def bench(length, back=True):
    """A plain bench with a back, facing +x: seat 0.45 m high, x 0 (back) to 0.5, y 0 to `length`."""
    parts = [kit.box(0.06, 0.47, 0, length, 0.41, 0.45, WOOD)]
    if back:
        parts += [kit.box(0.0, 0.035, 0, length, 0.52, 0.66, WOOD), kit.box(0.0, 0.035, 0, length, 0.7, 0.84, WOOD)]
    n = max(2, round(length / 1.9) + 1)
    for k in range(n):
        y = 0.12 + (length - 0.3) * k / (n - 1)
        parts.append(kit.box(0.12, 0.42, y, y + 0.06, 0.0, 0.42, WOOD))
        if back:
            parts.append(kit.box(0.02, 0.13, y + 0.004, y + 0.056, 0.0, 0.82, WOOD))
    return _merge(parts, WOOD)


# --- the sanctuary ---

def _sanctuary(c, seed):
    a, b, z0, z1 = SLOT
    xs, zs = [SX0 - E, a, b, SX1 + E], [-0.2, z0, z1]
    top = lambda x: s_top(x) + 0.05  # noqa: E731
    for s in (-1, 1):
        y0, y1 = sorted((s * SY, s * (SY + S_T)))
        holes = {(1, 1)} if s < 0 else set()
        c.add(_tag(cell_wall(xs, zs, top, holes, y0, y1, WALL_S), None), collide=False)
        c.colliders.append((SX0, SX1, y0, y1))
    c.add(_tag(kit.box(SX1, SX1 + S_T, -SY - S_T - E, SY + S_T + E, -0.2, s_top(SX1 + S_T) + 0.02, WALL_S), None))
    # roof slab, rising to the east, with its copper
    x0, x1, y = X_E - 0.7, SX1 + S_T + 0.6, SY + S_T + 0.5
    pts = [(x0, s_top(x0)), (x1, s_top(x1))]
    c.add(strip(pts, 0.3, -y, y, CONCRETE), collide=False)
    c.add(strip([(x0 - 0.04, s_top(x0) + 0.28), (x1 + 0.04, s_top(x1 + 0.04) + 0.28)], 0.07, -y - 0.04, y + 0.04, COPPER), collide=False)
    # the tall window: clear glass between thin upright fins
    op = kit.Opening(a - (SX0 - E), b - a, z0, z1, "rect")
    w, pane = opening_window("sanctuary", op, S_T, 0, (SX0 - E, -SY - S_T, 0.0), "back", seed=seed)
    pane.tag = "side-light"
    c.windows.append(w)
    c.add(pane, collide=False)
    for k in range(1, 4):
        x = a + (b - a) * k / 4
        c.add(kit.box(x - 0.04, x + 0.04, -SY - S_T - 0.2, -SY - 0.1, z0 - E, z1 + E, FINE), collide=False)
    # floor and the low platform
    c.add(kit.box(X_E - 0.02, SX1 + E, -SY - E, SY + E, -0.3, FLOOR - 0.002, SLATE), collide=False)
    for k in range(N_STEPS):
        d = (N_STEPS - 1 - k) * GOING
        top_z = (k + 1) * RISE
        c.add(_tag(kit.box(PLAT[0] - d, SX1 + E, -PLAT[2] - d, PLAT[2] + d, top_z - RISE - E if k else -0.1, top_z, SLATE), None),
              collide=False)
        c.colliders.append((PLAT[0] - d, SX1, -PLAT[2] - d, PLAT[2] + d, top_z))

    # altar: a stone slab on a recessed block, a linen cloth, a candlestick on either side
    ax, ay = ALTAR
    z = PLAT_Z
    c.add(_tag(kit.box(ax - 0.36, ax + 0.36, ay - 0.95, ay + 0.95, z - E, z + 0.84, STONE), "altar"))
    c.add(_tag(kit.box(ax - 0.62, ax + 0.62, ay - 1.35, ay + 1.35, z + 0.8, z + 0.98, STONE), "altar"))
    c.add(kit.box(ax - 0.4, ax + 0.4, ay - 1.365, ay + 1.365, z + 0.72, z + 0.99, LINEN), collide=False)
    for s in (-1, 1):
        cy = ay + s * 1.85
        c.add(_tag(kit.lathe([(0, z - 0.02), (0.15, z - 0.02), (0.15, z + 0.03), (0.022, z + 0.05), (0.022, z + 0.98),
                              (0.075, z + 1.0), (0.075, z + 1.03), (0, z + 1.03)], 12, BRASS, center=(ax, cy)), "altar"))
        c.candles.append((ax, cy, z + 1.03))
    # cross: thin steel, standing free of the white wall, no figure; its foot off the axis, north of the seats
    xc, yc = SX1 - 0.5, 1.9
    c.add(_tag(kit.box(xc - 0.05, xc + 0.05, yc - 0.06, yc + 0.06, z - E, z + 5.6, STEEL), "cross"))
    c.add(_tag(kit.box(xc - 0.045, xc + 0.045, yc - 1.15, yc + 1.15, z + 4.1, z + 4.22, STEEL), "cross"), collide=False)
    # seats of the priest and servers against the east wall
    for y, w, h in ((-1.6, 0.6, 0.9), (-0.7, 0.72, 1.15), (0.2, 0.6, 0.9)):
        x = SX1 - 0.75
        parts = [kit.box(x, x + 0.5, y - w / 2, y + w / 2, z + 0.4, z + 0.46, WOOD),
                 kit.box(x + 0.44, x + 0.5, y - w / 2 + 0.01, y + w / 2 - 0.01, z + 0.4, z + h, WOOD)]
        parts += [kit.box(x + 0.02, x + 0.48, yy - 0.025, yy + 0.025, z, z + 0.62, WOOD) for yy in (y - w / 2, y + w / 2)]
        m = _merge(parts, WOOD, "seats")
        c.add(m)
    # benches on the two other sides of the altar, facing it
    for s in (-1, 1):
        for d in (5.85,):
            m = place(bench(4.4), 90 if s < 0 else -90, (0.0, 0.0, 0.0))
            (bx0, by0, _), _ = bounds(m)
            y0 = -d - 0.5 if s < 0 else d
            m = translate(m, 27.2 - bx0, y0 - by0, 0.0)
            m.tag = "benches"
            c.add(m)


WALL_S = "concrete_sanctuary"  # placeholder: white inside, board-marked concrete outside (build)


# --- north aisle and furniture ---

def _aisle(c, seed):
    t = 0.3
    x0, x1 = AX0 - t, AX1 + t
    yi = Y_IN + T
    # outer wall with a long low window, brick like the hall
    op = [kit.Opening(1.4 + k * 5.0, 3.6, 2.3, 3.1, "rect") for k in range(3)]
    m, fps = placed_wall(x1 - x0 - 0.02, AZ + 0.04, t, op, WALL_A, 0, (x0 + 0.01, AY1, 0.0))
    c.add(m, collide=False)
    c.colliders.append((x0, x1, AY1, AY1 + t))
    for k, o in enumerate(op):
        w, pane = opening_window(f"aisle-{k}", o, t, 0, (x0 + 0.01, AY1, 0.0), "front", seed=seed + k)
        c.windows.append(w)
        c.add(pane, collide=False)
    # west end with the side door, east end with a narrow coloured window beside the tabernacle
    ly = AY1 + E - (yi - E)
    door = kit.Opening(SIDE_DOOR_Y - SIDE_DOOR_W / 2 - (yi - E), SIDE_DOOR_W, 0.0, SIDE_DOOR_H, "rect")
    m, fps = placed_wall(ly, AZ + 0.03, t, [door], WALL_A, 90, (AX0, yi - E, 0.0))
    c.add(m, collide=False)
    c.colliders.extend(fps)
    c.side_doors = [(AX0 - t, SIDE_DOOR_Y, SIDE_DOOR_W, (1, 0))]
    leaf = kit.box(AX0 - t - 1.4, AX0 - t + 0.1, SIDE_DOOR_Y + SIDE_DOOR_W / 2 - 0.09, SIDE_DOOR_Y + SIDE_DOOR_W / 2 - 0.03,
                   0.03, SIDE_DOOR_H - 0.03, WOOD)
    c.add(leaf)
    c.add(kit.box(AX0 - t - 0.6, AX0, SIDE_DOOR_Y - 1.0, SIDE_DOOR_Y + 1.0, -0.25, FLOOR + 0.012, FINE), collide=False)
    slot = kit.Opening(13.0 - (yi - E) - 0.35, 0.7, 0.3, 3.1, "rect")
    m, fps = placed_wall(ly, AZ + 0.03, t, [slot], WALL_A, 90, (AX1 + t, yi - E, 0.0))
    c.add(m, collide=False)
    c.colliders.append((AX1, AX1 + t, yi, AY1))
    w, pane = opening_window("tabernacle", slot, t, 90, (AX1 + t, yi - E, 0.0), "back", glass="stained", seed=seed + 7)
    w.style = "slab"
    pane.tag = "slab-glass"
    c.windows.append(w)
    c.add(pane, collide=False)
    # flat roof with a deep concrete edge
    c.add(kit.box(x0 - 0.5, x1 + 0.5, yi - 0.1, AY1 + t + 0.6, AZ, AZ + 0.42, CONCRETE), collide=False)
    c.add(kit.box(x0 - 0.4, x1 + 0.4, yi - 0.09, AY1 + t + 0.5, AZ + 0.4, AZ + 0.46, COPPER), collide=False)
    c.add(kit.box(AX0 - 0.02, AX1 + 0.02, yi - T - 0.02, AY1 + 0.02, -0.3, FLOOR - 0.004, SLATE), collide=False)
    # tabernacle: a bronze box on a small side altar (F22), a lamp beside it
    tx, ty = TABERNACLE
    c.add(_tag(kit.box(tx - 0.3, tx + 0.24, ty - 0.55, ty + 0.55, -0.1, 0.94, FINE), "tabernacle"), collide=False)
    c.add(_tag(kit.box(tx - 0.52, tx + 0.3, ty - 0.8, ty + 0.8, 0.9, 1.02, STONE), "tabernacle"), collide=False)
    c.colliders.append((tx - 0.52, tx + 0.3, ty - 0.8, ty + 0.8, 1.6))
    c.add(_tag(kit.box(tx - 0.24, tx + 0.24, ty - 0.3, ty + 0.3, 1.0, 1.55, BRASS), "tabernacle"), collide=False)
    for i in range(3):
        for j in range(3):
            d = 0.02 + 0.015 * ((i * 2 + j * 5) % 4)
            c.add(_tag(kit.box(tx - 0.24 - d, tx - 0.22, ty - 0.27 + 0.185 * i, ty - 0.27 + 0.17 + 0.185 * i, 1.03 + 0.17 * j,
                               1.185 + 0.17 * j, BRASS), "tabernacle"), collide=False)
    c.add(rod((AX1 + 0.05, ty - 0.75, 2.0), (tx + 0.35, ty - 0.75, 2.0), 0.015, STEEL), collide=False)
    c.add(kit.lathe([(0, 1.99), (0.05, 1.99), (0.055, 2.08), (0, 2.08)], 10, BRASS, center=(tx + 0.38, ty - 0.75)), collide=False)
    c.lamps.append((tx + 0.38, ty - 0.75, 2.09))
    for k in range(5):
        x = 8.2 + 1.35 * k
        c.add(_tag(translate(bench(2.6), x, 10.35, 0.0), None))
    _confessionals(c)


CONF_X, CONF_W, CONF_D, CONF_H = 5.2, 3.0, 1.05, 2.2  # under the aisle's first window, beside the side door


def _confessionals(c):
    """Two confessionals in one timber front against the aisle's outer wall, as such churches had panelled
    confessional doors at the head of an aisle (added-furnishings.md F13, F14): the priest's door in the middle,
    a penitent's on each side of it, closed. The form is ours."""
    x0, x1, y0 = CONF_X - CONF_W / 2, CONF_X + CONF_W / 2, AY1 - CONF_D
    c.add(_tag(kit.box(x0, x1, y0, AY1 + E, -0.05, CONF_H - 0.12, WOOD), None), collide=False)
    c.colliders.append((x0 - 0.04, x1 + 0.04, y0 - 0.05, AY1))
    c.add(_tag(kit.box(x0 - 0.04, x1 + 0.04, y0 - 0.05, AY1 + E - 0.01, CONF_H - 0.14, CONF_H, FINE), None), collide=False)
    third = CONF_W / 3
    for k in range(3):
        a = x0 + third * k
        for i in range(5):                                        # each door of five upright boards
            b0 = a + 0.08 + (third - 0.16) * i / 5
            c.add(kit.box(b0 + 0.006, b0 + (third - 0.16) / 5 - 0.006, y0 - 0.03, y0 + E, 0.06, CONF_H - 0.2, WOOD), collide=False)
        xh = a + third - 0.17 if k != 2 else a + 0.17
        c.add(kit.box(xh - 0.012, xh + 0.012, y0 - 0.05, y0, 0.95, 1.2, STEEL), collide=False)


# Stations of the Cross (added-furnishings.md F1 to F3): the first eight along the north aisle's outer wall from the
# tabernacle westwards, the others back along the south wall, three under each of the last two windows
STATIONS_N = tuple(15.6 - 1.15 * k for k in range(8))
STATIONS_S = tuple(x + d for x in (15.2, 20.2) for d in (-1.3, 0.0, 1.3))


def _stations(c):
    n = 0
    for xs, y, deg in ((STATIONS_N, AY1, 0), (STATIONS_S, -Y_IN, 180)):
        for x in xs:
            n += 1
            plate = kit.box(-0.17, 0.17, -0.025, E, 1.76, 2.27, FINE)  # pale, or the wood is lost on the brick
            for m in (plate, *(translate(m, 0.0, -0.025, 0.0) for m in BT.station(n, 0.32, WOOD, STEEL, 1.92, 1.80, 0.08, proud=0.035))):
                c.add(_tag(place(m, deg, (x, y, 0.0)), None), collide=False)


WALL_A = "brick_aisle"  # placeholder: white inside, brick outside (build)


def _furnish(c):
    for s in (-1, 1):
        rows = []
        for k in range(ROWS - 1):
            x = ROW0 + PITCH * k
            y0 = BENCH_Y[0] if s > 0 else -BENCH_Y[1]
            rows.append(translate(bench(BENCH_Y[1] - BENCH_Y[0]), x, y0, 0.0))
            c.colliders.append((x, x + 0.47, y0, y0 + BENCH_Y[1] - BENCH_Y[0], 0.84))
        for r in rows:
            c.add(_tag(r, "benches"), collide=False)
    # font: a round stone bowl on a drum, on the axis just inside
    fx, fy = FONT
    c.add(_tag(kit.lathe([(0, -0.1), (1.25, -0.1), (1.25, 0.12), (0, 0.12)], 32, FINE, center=(fx, fy)), "font"))
    c.add(_tag(kit.lathe([(0, 0.1), (0.3, 0.1), (0.3, 0.45), (0.62, 0.72), (0.62, 0.98), (0.52, 0.98), (0.4, 0.8), (0, 0.76)], 28, STONE,
                         center=(fx, fy)), "font"))
    c.add(_tag(kit.lathe([(0, 0.7), (0.475, 0.9), (0, 0.901)], 24, TIN, center=(fx, fy)), "font"), collide=False)
    # long white glass lamps on thin rods under the ridges
    for x, y in LAMPS:
        z = 4.6
        c.add(_tag(kit.lathe([(0, z), (0.07, z + 0.02), (0.13, z + 0.2), (0.13, z + 1.05), (0.06, z + 1.2), (0, z + 1.2)], 14, OPAL,
                             center=(x, y)), None), collide=False)
        c.add(rod((x, y, z + 1.17), (x, y, roof_under(x) + 0.05), 0.012, STEEL), collide=False)
        c.electric.append((x, y, z + 0.6, LAMP_CD))
    c.electric_glass = OPAL


def _tower(c):
    """Two blades of board-marked concrete, tied by slabs, with the bells hanging between them."""
    x, y = TOWER
    for s in (-1, 1):
        a, b = sorted((y + s * BLADE_GAP / 2, y + s * (BLADE_GAP / 2 + BLADE_T)))
        c.add(_tag(kit.box(x - BLADE_W / 2, x + BLADE_W / 2, a, b, -0.3, TOWER_H - (1.6 if s < 0 else 0.0), CONCRETE), "bell-tower"))
    y0, y1 = y - BLADE_GAP / 2 - E, y + BLADE_GAP / 2 + E
    for z in (3.0, 7.0, 11.0, 14.4, 17.8):
        c.add(_tag(kit.box(x - BLADE_W / 2 + 0.25, x + BLADE_W / 2 - 0.25, y0, y1, z, z + 0.28, CONCRETE), "bell-tower"), collide=False)
    for z, r in ((14.4, 0.62), (17.8, 0.5)):  # each hangs from the slab above it
        h = 1.5 * r
        zb = z - 0.55 - h
        prof = [(0, zb + 0.05), (r * 0.86, zb), (r, zb), (r * 0.8, zb + 0.35 * h), (r * 0.62, zb + 0.8 * h), (r * 0.4, zb + h), (0, zb + h)]
        c.add(_tag(kit.lathe(prof, 20, BRASS, center=(x, y)), "bell-tower"), collide=False)
        c.add(rod((x, y0, z - 0.4), (x, y1, z - 0.4), 0.07, STEEL), collide=False)
        c.add(rod((x, y, z - 0.4), (x, y, zb + h - 0.03), 0.05, STEEL), collide=False)
    yb = y + BLADE_GAP / 2 + BLADE_T / 2
    c.add(_tag(kit.box(x - 0.05, x + 0.05, yb - 0.05, yb + 0.05, TOWER_H - 0.3, TOWER_H + 2.4, STEEL), "bell-tower"), collide=False)
    c.add(_tag(kit.box(x - 0.045, x + 0.045, yb - 0.6, yb + 0.6, TOWER_H + 1.6, TOWER_H + 1.69, STEEL), "bell-tower"), collide=False)
    c.add(kit.box(x - BLADE_W / 2 - 0.4, x + BLADE_W / 2 + 0.4, y0 - BLADE_T - 0.4, y1 + BLADE_T + 0.4, -0.3, 0.1, FINE))


# night: a pair of round glass lamps by the door, electric like the hanging ones (Church.electric). Its
# "night": true in src/world/periods.json comes with the first full bake (tests/period.test.mjs)
NIGHT_LANTERNS = ((0.0, 3.5, 2.35),)  # on the wall beyond the glass, clear of the open door leaves
ALTAR_BOX = ((SX0 - 0.25, -SY, 0.0), (SX1, SY, S_EAST))


def _sacristy(c):
    """A low brick annexe in the corner of aisle and sanctuary: solid, its door shut."""
    x0, x1, y0, y1 = SX0 - 0.1, SX1 - 1.6, SY + S_T - E, 12.4
    c.add(kit.box(x0, x1, y0, y1, -0.2, 3.02, BRICK))
    c.add(kit.box(x0 - 0.35, x1 + 0.45, y0, y1 + 0.5, 3.0, 3.32, CONCRETE), collide=False)
    c.add(kit.box(x0 - 0.27, x1 + 0.37, y0, y1 + 0.42, 3.3, 3.36, COPPER), collide=False)
    c.add(kit.box(x0 + 1.0, x0 + 2.1, y1 - E, y1 + 0.05, 0.02, 2.2, WOOD), collide=False)
    c.add(kit.box(x0 + 0.92, x0 + 2.18, y1 - E, y1 + 0.03, 0.0, 2.28, STEEL), collide=False)
    c.add(kit.box(x0 + 2.8, x1 - 0.5, y1 - E, y1 + 0.03, 2.1, 2.75, STEEL), collide=False)
    c.add(kit.box(x1 - E, x1 + 0.03, y0 + 1.2, y1 - 0.8, 2.1, 2.75, STEEL), collide=False)


def _along(m):
    """box_uv with the wood's grain (v) turned along the mesh's longer level side."""
    out = box_uv(m, 2.0)
    (x0, y0, z0), (x1, y1, z1) = bounds(m)
    size = (x1 - x0, y1 - y0, z1 - z0)
    a = 0 if size[0] > size[1] else 1
    if size[a] < size[2]:
        return out
    for i, f in enumerate(out.faces):
        n = face_normal(out, i)
        k = max(range(3), key=lambda j: abs(n[j]))
        if k == 1 - a or (k == 2 and a == 0):  # its u runs along the piece
            out.uvs[i] = [(v, u) for u, v in out.uvs[i]]
    return out


def compose():
    """The church with closed meshes (before uvs and the white inner faces)."""
    c = Church(id="modern", era=11)
    c.door = (0.0, 0.0, DOOR_W)
    c.panel = PANEL
    c.sanctuary = [(ALTAR[0], -1.6), (ALTAR[0], 1.6), (31.5, -0.7)]
    _hall(c, 1100)
    _entrance(c)
    _gallery(c)
    _sanctuary(c, 1150)
    _aisle(c, 1160)
    _furnish(c)
    _stations(c)
    _tower(c)
    _sacristy(c)
    c.interiors = [
        ((X_IN, -Y_IN, 0.0), (X_E, Y_IN, Z_R)),
        ALTAR_BOX,
        ((AX0, Y_IN - 0.02, 0.0), (AX1, AY1, AZ)),
        ((0.15, -DOOR_W / 2, 0.0), (X_IN, DOOR_W / 2, DOOR_H)),
        ((AX0 - 0.2, SIDE_DOOR_Y - SIDE_DOOR_W / 2, 0.0), (AX0, SIDE_DOOR_Y + SIDE_DOOR_W / 2, SIDE_DOOR_H)),
    ]
    return c


def build():
    c = compose()
    c.night_lanterns(*NIGHT_LANTERNS)
    meshes = [m if m.uvs is not None else _along(m) if m.material == WOOD else box_uv(m, 2.0) for m in c.meshes]
    meshes = interior_split(meshes, [ALTAR_BOX], {WALL_S: PALE})
    meshes = [box_uv(m, 4.0) if m.material == PALE else m for m in meshes]
    meshes = interior_split(meshes, [c.interiors[2]], {WALL_A: WHITE})
    for m in meshes:
        m.material = {WALL_S: CONCRETE, WALL_A: BRICK}.get(m.material, m.material)
    c.meshes = meshes
    return c
