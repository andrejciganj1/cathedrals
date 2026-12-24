"""Pre-Romanesque palace chapel, c. 800 (idealised Carolingian central plan of the Aachen type):
an octagon on eight piers with round ground arches and tall gallery openings screened by two tiers
of reused marble columns and bronze railings, a clerestory and an eight-sided cloister vault in
gold mosaic under a tent roof; a sixteen-sided outer wall, so the two-storey ambulatory divides
into alternately square and triangular groin-vaulted bays between transverse arches; a west block
with a tall entrance niche, a vestibule below and a room above that opens into the gallery, reached
by two octagonal stair turrets; a small barrel-vaulted chancel off the east side with an interlace
chancel screen; the ruler's stone seat on six steps in the west gallery bay, facing the altar.

Research: research/periods/pre-romanesque.md ("F" ids below are its facts).
Blender axes, metres; origin at the centre of the west door threshold at floor level; the main
axis runs toward +x (east). Simplifications (docs/superpowers/specs/2026-12-05-pre-romanesque-design.md):
groin vaults over the gallery bays (Aachen has sloping barrel vaults there, F10), one door (west),
octagonal stair turrets with stone steps on box colliders.
"""
from __future__ import annotations

import math

import carolingian_paint as CP
import furnish
import geom
import kit
from church import Church, _fix_orientation, extrude, mirror_footprint, mirror_window, opening_window, place, placed_wall
from geom import box_uv, merge, mirror_y, rotate_z, signed_volume, translate
from kit import Opening, clip_convex, sloped_slab

# --- materials (existing textures.py recipes only) ---
STONE = "plaster_brick_red"  # walls outside: red brick-dust plaster over the rubble (pre-romanesque-interior.md F14)
PIER = "stone_romanesque_pier"  # transverse arches, responds, lintels
PLASTER = "plaster_early_christian"  # walls and vaults inside (painted interiors, F45)
MARBLE = "marble_column"  # columns from Rome and Ravenna (F6)
GOLD = "mosaic_gold"  # the dome mosaic (F17)
FLAG = "floor_flag"
SLABS = "floor_sectile"  # white marble with red and green porphyry (pre-romanesque-interior.md F7)
LINEN = "cloth_linen"
SILK = "silk_purple"
LEAD = "roof_lead"
TILE = "roof_tile"
BRONZE = "metal_brass"  # doors, railings, lamps (F16)
CARVED = "transenna"  # chancel screen slabs with interlace (F46, F47)
TIMBER = "timber_early_christian"
ALTAR_STONE = furnish.STONE

# --- plan: the octagon and the sixteen-sided outer wall, centred on (CX, 0) ---
CX = 20.0
A8 = 7.0  # octagon inner apothem: 14 m across the flats (F11)
T8 = 1.4
A8O = A8 + T8  # 8.4
A16 = 13.4  # sixteen-sided wall inner apothem
T16 = 1.2
A16O = A16 + T16  # 14.6: about 29 m across (F11: Aachen about 32 m)
EMBED = 0.05

# --- elevation ---
OCT_TOP = 25.15  # octagon wall top (reaches into the tent roof slab)
RING_TOP = 16.5  # sixteen-sided wall top (reaches into the ring roof slab)
ARCH = (4.0, 4.8)  # ground arches in the octagon: width, spring (crown 6.8)
GAL_OP = (4.0, 8.15, 13.2)  # gallery openings: width, sill, spring (crown 15.2)
CLEAR = (1.3, 18.6, 20.4)  # clerestory windows: width, sill, spring
AMB = (4.6, 2.6)  # ambulatory vaults: spring, rise (crown 7.2)
GAL = (12.2, 3.6)  # gallery vaults: spring, rise (crown 15.8)
VAULT_T = 0.4
GAL_FLOOR = 8.0
GAL_SLAB = 0.35
RAIL_TOP = GAL_FLOOR + 1.22  # bronze railing top (interior F49)
DOME = (22.0, 7.0, 0.5)  # cloister vault: spring, rise, vertical thickness (crown 29.0, F12)
DOME_CROWN = DOME[0] + DOME[1]
TENT_APEX = 33.7  # tent roof top over the axis; 45 degree slopes
ROOF_T = 0.3
WIN_GROUND = (1.0, 3.0, 4.4)  # width, sill, spring
WIN_GALLERY = (1.2, 10.4, 11.6)
# lean-to ring roof: top z = RING_ROOF_Z + RING_SLOPE * (A16O - d) over each outer facet
RING_ROOF_Z = 16.6
RING_SLOPE = 0.25
RING_EAVE = A16O + 0.4

# --- west block (F14): niche front wall, door wall, vestibule below and room above ---
BLOCK_TOP = 19.9
BLOCK_RIDGE = 22.0
FRONT_X = (-2.0, -0.6)
FRONT_HALF = 2.95
NICHE = (3.4, 12.0)  # width, spring (crown 13.7)
DOOR_X = (-0.65, 0.6)
DOOR_W, DOOR_SPRING = 2.0, 3.4  # crown 4.4
SIDE_Y = (2.0, 2.85)
BLOCK_E = CX - A16O + EMBED  # 5.45: side walls reach 5 cm into the sixteen-sided wall
VEST_SPRING = 4.2
ROOM_FLOOR = GAL_FLOOR
ROOM_CEIL = 12.5
PASSAGE_W = 2.4

# --- stair turrets (octagonal, F14 "two staircases or stair turrets") ---
TUR_C = (2.6, 5.15)
TUR_A = 1.65  # inner apothem
TUR_T = 0.7
TUR_TOP = 21.0
TUR_CEIL = 12.0
STEP_RISE = 0.2
STEP_DEG = 18.0
STEPS = 39  # tops 0.2 .. 7.8, then the landing at 8.0
LANDING = (-9.0, 45.0)  # landing span in degrees from the doorway direction
NEWEL_R = 0.3
TUR_DOOR = 1.0
SIDE_DOOR = 1.1

# --- chancel ---
CH_X0 = CX + A16O - EMBED  # 34.55
CH_IN = 40.0  # east wall inner face
CH_T = 0.85
CH_HALF = 2.0
CH_SPRING = 5.0
CH_TOP = 7.8
CH_RIDGE = 9.4
CH_ARCH = (3.2, 4.6)
SCREEN_X = 35.2
FOOTPACE = (38.0, 0.18)
ALTAR = (31.2, 32.2, -0.67, 0.67, 1.29)  # the main altar, in the eastern bay of the ambulatory (interior F39, F60)
ALTAR_STEP = (30.3, 32.35, 1.25, 0.15)  # x0, x1, half width, height
ALTAR_PETER = (38.75, 39.6, -0.67, 0.67, 1.18)  # St Peter's altar in the chancel behind it (interior F60)
CANDLESTICKS = ((30.75, 1.0), (30.75, -1.0))
PANEL = (-12.0, 6.0, 0.0)

# --- throne in the west gallery bay (F15, F55) ---
CORONA = (0.5, 4.3)  # radius and height of the small lamp crowns (sizes proposed)
THRONE_C = (9.4, 0.0)
THRONE_STEPS = 6
THRONE_RISE = 0.15

CELL = 0.2  # collider cell size for oblique solids
Z_IGNORE = 10.0  # collider intervals starting this high matter to nobody (highest floor 8.0)
SEED0 = 600


def _tag(m, tag):
    m.tag = tag
    return m


def _dir(deg):
    a = math.radians(deg)
    return (math.cos(a), math.sin(a))


def _at(r, deg, c=(CX, 0.0)):
    d = _dir(deg)
    return (c[0] + r * d[0], c[1] + r * d[1])


def _d(p, deg, c=(CX, 0.0)):
    """Distance of p from c along direction deg."""
    d = _dir(deg)
    return (p[0] - c[0]) * d[0] + (p[1] - c[1]) * d[1]


def d8(x, y):
    return max(_d((x, y), 45 * k) for k in range(8))


def d16(x, y):
    return max(_d((x, y), 22.5 * j) for j in range(16))


def _O(a8, deg):
    """Octagon vertex (apothem a8) at angle deg (45 k + 22.5)."""
    return _at(a8 / math.cos(math.radians(22.5)), deg)


def _V(a16, deg):
    """Sixteen-gon vertex (apothem a16) at angle deg (22.5 j + 11.25)."""
    return _at(a16 / math.cos(math.radians(11.25)), deg)


def compartments(a8=A8O, a16=A16):
    """The ambulatory ring between the octagon (apothem a8) and the sixteen-sided wall (a16) as 16
    convex bays, counter-clockwise: ("trap", k, [O-, V-, V+, O+]) centred at 45 k and ("tri", k,
    [O, V-, V+]) at 45 k + 22.5 (F9). The bays share their transverse edges exactly."""
    out = []
    for k in range(8):
        th = 45 * k
        out.append(("trap", k, [_O(a8, th - 22.5), _V(a16, th - 11.25), _V(a16, th + 11.25), _O(a8, th + 22.5)]))
        out.append(("tri", k, [_O(a8, th + 22.5), _V(a16, th + 11.25), _V(a16, th + 33.75)]))
    return out


# --- colliders ---

def _minus(ivs, h):
    out = []
    for a, b in ivs:
        if h[1] <= a or h[0] >= b:
            out.append((a, b))
            continue
        if h[0] > a:
            out.append((a, h[0]))
        if h[1] < b:
            out.append((h[1], b))
    return out


def _axis_rect(poly):
    if len(poly) != 4:
        return False
    return all(abs(p[0] - q[0]) < 1e-9 or abs(p[1] - q[1]) < 1e-9 for p, q in zip(poly, poly[1:] + poly[:1]))


def _col(bx, zb, zt):
    x0, x1, y0, y1 = bx  # rounded outward to 0.1 mm (the manifest's precision)
    bx = (math.floor(x0 * 1e4) / 1e4 + 0.0, math.ceil(x1 * 1e4) / 1e4 + 0.0,
          math.floor(y0 * 1e4) / 1e4 + 0.0, math.ceil(y1 * 1e4) / 1e4 + 0.0)
    return bx + (zt,) if zb <= 1e-9 else bx + (zt, zb)


def cells(poly, ivs, step=CELL):
    """Collider boxes for a convex plan polygon solid over the z intervals `ivs`: the polygon cut
    into strips at most `step` wide across its longer extent, each strip's bounding box (a box
    reaches at most step * sin(angle) past an oblique face). Intervals starting at Z_IGNORE or
    higher are dropped."""
    ivs = [(zb, zt) for zb, zt in ivs if zt - zb > 1e-6 and zb < Z_IGNORE]
    if not ivs:
        return []
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    if _axis_rect(poly):
        boxes = [(x0, x1, y0, y1)]
    else:
        boxes = []
        # a tolerance, not >=: a square turned 45 degrees has equal extents up to the last bit, and
        # macOS and Linux (CI) round the trig differently, so a bare >= cut it different ways
        along_x = (x1 - x0) >= (y1 - y0) - 1e-6
        lo, hi = (x0, x1) if along_x else (y0, y1)
        n = max(1, math.ceil((hi - lo) / step - 1e-9))
        for i in range(n):
            a, b = lo + (hi - lo) * i / n, lo + (hi - lo) * (i + 1) / n
            if along_x:
                piece = clip_convex(clip_convex(poly, -1, 0, -a), 1, 0, b)
            else:
                piece = clip_convex(clip_convex(poly, 0, -1, -a), 0, 1, b)
            if len(piece) < 3:
                continue
            px, py = [p[0] for p in piece], [p[1] for p in piece]
            boxes.append((min(px), max(px), min(py), max(py)))
    return [_col(bx, zb, zt) for bx in boxes for zb, zt in ivs]


def _seg(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy)
    return ln, math.degrees(math.atan2(dy, dx)), (-dy / ln, dx / ln), (dx / ln, dy / ln)


def wall_cells(a, b, thickness, holes, z0, z1, step=CELL):
    """Colliders of a wall whose inner face runs from a to b (outward to the left): the wall cut
    at the holes' edges along it; each piece is solid over z0..z1 minus the holes (u0, u1, zb, zt)
    that cover it (door and arch openings, as their bounding rectangles)."""
    ln, _, n, e = _seg(a, b)
    cuts = sorted({0.0, ln} | {min(max(h[0], 0.0), ln) for h in holes} | {min(max(h[1], 0.0), ln) for h in holes})
    out = []
    for u0, u1 in zip(cuts, cuts[1:]):
        if u1 - u0 < 1e-9:
            continue
        um = (u0 + u1) / 2
        ivs = [(z0, z1)]
        for h in holes:
            if h[0] <= um <= h[1]:
                ivs = _minus(ivs, (h[2], h[3]))
        p0 = (a[0] + u0 * e[0], a[1] + u0 * e[1])
        p1 = (a[0] + u1 * e[0], a[1] + u1 * e[1])
        quad = [p0, p1, (p1[0] + thickness * n[0], p1[1] + thickness * n[1]),
                (p0[0] + thickness * n[0], p0[1] + thickness * n[1])]
        out.extend(cells(quad, ivs, step))
    return out


def _wall(c, a, b, z0, z1, thickness, material, ops=(), wins=(), holes=(), seed=0, tag=None, collide=True):
    """A wall whose inner face runs from a to b (outward to the left of a -> b), from z0 to z1:
    `ops` are unglazed openings and `wins` (id, Opening) clear windows (heights from z0); `holes`
    (u0, u1, zb, zt) in absolute heights shape its colliders. Returns the next window seed."""
    ln, deg, _, _ = _seg(a, b)
    origin = (a[0], a[1], z0)
    m, _ = placed_wall(ln, z1 - z0, thickness, list(ops) + [op for _, op in wins], material, deg, origin)
    if tag:
        m.tag = tag
    c.add(m, collide=False)
    for wid, op in wins:
        win, pane = opening_window(wid, op, thickness, deg, origin, "front", "clear", seed)
        seed += 1
        c.windows.append(win)
        c.add(pane, collide=False)
    if collide:
        c.colliders.extend(wall_cells(a, b, thickness, holes, z0, z1))
    return seed


def _centred(ln, w, sill, spring, kind="round"):
    return Opening(ln / 2 - w / 2, w, sill, spring, kind)


def _hole(ln, w, zb, zt):
    return (ln / 2 - w / 2, ln / 2 + w / 2, zb, zt)


def _kite(c, v, n_a, n_b, thickness, z1, material, cen, collide=True):
    """Solid corner between two facets of a polygon wall meeting at the inner vertex v (normals n_a,
    n_b pointing outward): the kite v, v + t n_a, the outer vertex, v + t n_b."""
    half = math.acos(max(-1.0, min(1.0, n_a[0] * n_b[0] + n_a[1] * n_b[1]))) / 2
    r = math.hypot(v[0] - cen[0], v[1] - cen[1])
    o = ((v[0] - cen[0]) / r, (v[1] - cen[1]) / r)
    out = (v[0] + o[0] * thickness / math.cos(half), v[1] + o[1] * thickness / math.cos(half))
    kite = [v, (v[0] + thickness * n_a[0], v[1] + thickness * n_a[1]), out,
            (v[0] + thickness * n_b[0], v[1] + thickness * n_b[1])]
    c.add(extrude(kite, "z", 0.0, z1, material), collide=False)
    if collide:
        c.colliders.extend(cells(kite, [(0.0, z1)]))


def _polygon_walls(c, cen, apothem, thickness, sides, z1, material, facet, seed, first=0.0):
    """Walls of a regular polygon (inner apothem, facets centred at first + 360 k / sides) with
    kites at the vertices. facet(k, a, b, length) -> (ops, wins, holes, tag) or None (no wall)."""
    half = 180.0 / sides
    rv = apothem / math.cos(math.radians(half))
    for k in range(sides):
        th = first + 360.0 * k / sides
        a, b = _at(rv, th + half, cen), _at(rv, th - half, cen)
        spec = facet(k, a, b, math.dist(a, b))
        if spec is None:
            continue
        ops, wins, holes, tag = spec
        seed = _wall(c, a, b, 0.0, z1, thickness, material, ops, wins, holes, seed, tag)
        n_a, n_b = _dir(th), _dir(th + 360.0 / sides)
        _kite(c, a, n_a, n_b, thickness, z1, material, cen)
    return seed


# --- vaults ---

def _centroid(poly):
    return (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))


def _lat(kind, a, b):
    return a if kind == "cloister" else 2 * b - a


def vault_z(poly, spring, rise, kind, x, y):
    """Intrados height of _poly_vault over (x, y), or None outside the polygon. In the sector of edge
    A -> B, a point is C + a (A - C) + b (B - A) (0 <= b <= a <= 1); a groin vault rises with
    lateral position 2 b - a along each edge (a barrel across every edge, crossing on the groins);
    a cloister vault with a, toward the walls."""
    cx, cy = _centroid(poly)
    n = len(poly)
    for k in range(n):
        (ax, ay), (bx, by) = poly[k], poly[(k + 1) % n]
        m00, m01, m10, m11 = ax - cx, bx - ax, ay - cy, by - ay
        det = m00 * m11 - m01 * m10
        if abs(det) < 1e-12:
            continue
        px, py = x - cx, y - cy
        a = (px * m11 - m01 * py) / det
        b = (m00 * py - px * m10) / det
        if a >= -1e-9 and -1e-9 <= b <= a + 1e-9:
            if a > 1 + 1e-9:
                return None
            lat = _lat(kind, a, b)
            return spring + rise * math.sqrt(max(0.0, 1 - lat * lat))
    return None


def poly_vault(poly, spring, rise, thickness, kind, material, ns=8, nt=12):
    """Closed vault shell over a convex plan polygon (counter-clockwise), springing at `spring` along
    every edge: intrados vault_z, extrados `thickness` higher (vertical), vertical faces along the
    edges. Both kinds are ruled surfaces, level along straight generators (vault_z is constant where
    the lateral position is), so each sector is meshed as strips between neighbouring generators:
    planar quads, a few lightmap islands per vault (a triangulated grid split into ~150). A groin
    vault's generators run from the edge to the groins (nt strips, nt even so the crown generator
    ends at the centre); a cloister vault's run parallel to the edge (ns strips). Strips are spaced
    evenly in arch angle, so the steep springing is smooth."""
    if kind == "groin" and nt % 2:
        raise ValueError("poly_vault: nt must be even")
    cx, cy = _centroid(poly)
    n = len(poly)
    b = kit.Builder()

    def pt(k, a, bb, up):
        (ax, ay), (bx, by) = poly[k], poly[(k + 1) % n]
        x = cx + a * (ax - cx) + bb * (bx - ax)
        y = cy + a * (ay - cy) + bb * (by - ay)
        lat = _lat(kind, a, bb)
        z = spring + rise * math.sqrt(max(0.0, 1 - lat * lat))
        return (x, y, z + (thickness if up else 0.0))

    for k in range(n):
        if kind == "groin":
            lats = [-math.cos(math.pi * j / nt) for j in range(nt + 1)]
            lats[0], lats[nt // 2], lats[nt] = -1.0, 0.0, 1.0

            def edge(lat, up):
                return pt(k, 1.0, (lat + 1) / 2, up)

            def groin(lat, up):
                return pt(k, abs(lat), (lat + abs(lat)) / 2, up)
            for l0, l1 in zip(lats, lats[1:]):
                # [edge, edge, groin, groin] runs counter-clockwise seen from above: normal up
                b.face([edge(l0, False), groin(l0, False), groin(l1, False), edge(l1, False)])
                b.face([edge(l0, True), edge(l1, True), groin(l1, True), groin(l0, True)])
                b.face([edge(l0, False), edge(l1, False), edge(l1, True), edge(l0, True)])
        else:
            rs = [math.sin(math.pi / 2 * i / ns) for i in range(ns + 1)]
            rs[0], rs[ns] = 0.0, 1.0
            for a0, a1 in zip(rs, rs[1:]):
                # [inner A side, inner B side, outer B side, outer A side] runs clockwise from above
                b.face([pt(k, a0, 0.0, False), pt(k, a0, a0, False), pt(k, a1, a1, False), pt(k, a1, 0.0, False)])
                b.face([pt(k, a0, 0.0, True), pt(k, a1, 0.0, True), pt(k, a1, a1, True), pt(k, a0, a0, True)])
            b.face([pt(k, 1.0, 0.0, False), pt(k, 1.0, 1.0, False), pt(k, 1.0, 1.0, True), pt(k, 1.0, 0.0, True)])
    return _fix_orientation(b, material)


def _hull(pts):
    pts = sorted(set((round(p[0], 9), round(p[1], 9)) for p in pts))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def _rect(e, u, back, front, half):
    w = (-u[1], u[0])
    return [(e[0] + a * u[0] + s * half * w[0], e[1] + a * u[1] + s * half * w[1])
            for a, s in ((-back, -1), (front, -1), (front, 1), (-back, 1))]


BAND = (0.5, 0.35, 0.12)  # transverse arch: width, depth below the edge curve, height into the vaults
RESPOND = (0.22, 0.30, 0.35)  # pilaster half width, projection, depth into the wall
IMPOST = (0.27, 0.38, 0.35, 0.2)  # impost half width, projection, depth into the wall, height


def _ring_vaults(c, spring, rise, floor_z, tag):
    """Groin vaults over the 16 ambulatory (or gallery) bays, transverse arches (bands) along the
    shared edges from each octagon corner to the sixteen-sided wall, and their responds: one
    pilaster and impost at each wall corner, one merged pier at each octagon corner (F9)."""
    comps = compartments()
    for kind, k, poly in comps:
        c.add(_tag(poly_vault(poly, spring, rise, VAULT_T, "groin", PLASTER), tag), collide=False)
    z_band = spring - 0.15
    oct_dirs = {}
    for kind, k, poly in comps:
        if kind != "trap":
            continue
        tri_prev = comps[(2 * k - 1) % 16][2]
        tri_next = comps[2 * k + 1][2]
        for o, v, other in ((poly[0], poly[1], tri_prev), (poly[3], poly[2], tri_next)):
            # band curve from the octagon corner o to the wall corner v
            ln = math.dist(o, v)
            u = ((v[0] - o[0]) / ln, (v[1] - o[1]) / ln)
            side = (-u[1], u[0], 0.0)
            nt = 16
            pts = [(o[0], o[1], z_band)]
            for j in range(nt + 1):
                t = (1 - math.cos(math.pi * j / nt)) / 2
                lat = 2 * t - 1
                pts.append((o[0] + t * (v[0] - o[0]), o[1] + t * (v[1] - o[1]),
                            spring + rise * math.sqrt(max(0.0, 1 - lat * lat))))
            pts.append((v[0], v[1], z_band))

            def floor(x, y, p1=poly, p2=other):
                zs = [z for z in (vault_z(p1, spring, rise, "groin", x, y), vault_z(p2, spring, rise, "groin", x, y))
                      if z is not None]
                return max(zs) + 0.02 if zs else -1e9
            width, down, up = BAND
            b = kit.Builder()
            kit._beam(b, kit._beam_rings(pts, side, width, down, up, floor=floor))
            c.add(_fix_orientation(b, PLASTER), collide=False)
            oct_dirs.setdefault((round(o[0], 6), round(o[1], 6)), (o, []))[1].append(u)
            # the wall corner's respond
            back_u = (-u[0], -u[1])
            _respond(c, [_rect(v, back_u, RESPOND[2], RESPOND[1], RESPOND[0])],
                     [_rect(v, back_u, IMPOST[2], IMPOST[1], IMPOST[0])], floor_z, z_band)
    for o, us in oct_dirs.values():
        _respond(c, [_rect(o, u, RESPOND[2], RESPOND[1], RESPOND[0]) for u in us],
                 [_rect(o, u, IMPOST[2], IMPOST[1], IMPOST[0]) for u in us], floor_z, z_band)


def _respond(c, rects, imposts, floor_z, z_top):
    z0 = floor_z - EMBED if floor_z > 0 else 0.0
    zi = z_top - IMPOST[3]
    pil = _hull([p for r in rects for p in r])
    imp = _hull([p for r in imposts for p in r])
    c.add(extrude(pil, "z", z0, zi, PLASTER), collide=False)
    c.add(extrude(imp, "z", zi, z_top, PIER), collide=False)
    c.colliders.extend(cells(imp, [(z0, z_top)]))


def ring_slab(polys, z0, z1, material):
    """One closed slab over polygons that share edges (a ring of bays): top and bottom per polygon,
    sides only along the outline."""
    b = kit.Builder()
    edges = {}
    key = lambda p: (round(p[0], 6), round(p[1], 6))  # noqa: E731
    for poly in polys:
        b.face([(x, y, z1) for x, y in poly])
        b.face([(x, y, z0) for x, y in reversed(poly)])
        for p, q in zip(poly, poly[1:] + poly[:1]):
            edges[(key(p), key(q))] = (p, q)
    for (kp, kq), (p, q) in edges.items():
        if (kq, kp) in edges:
            continue
        b.face([(p[0], p[1], z0), (q[0], q[1], z0), (q[0], q[1], z1), (p[0], p[1], z1)])
    return _fix_orientation(b, material)


# --- the octagon ---

def _octagon(c, seed):
    def facet(k, a, b, ln):
        ops = [_centred(ln, ARCH[0], 0.0, ARCH[1]),
               _centred(ln, GAL_OP[0], GAL_OP[1], GAL_OP[2])]
        wins = [(f"clerestory-{k}", _centred(ln, CLEAR[0], CLEAR[1], CLEAR[2]))]
        holes = [_hole(ln, ARCH[0], 0.0, ARCH[1] + ARCH[0] / 2),
                 _hole(ln, GAL_OP[0], RAIL_TOP, GAL_OP[2] + GAL_OP[0] / 2)]
        return ops, wins, holes, None
    seed = _polygon_walls(c, (CX, 0.0), A8, T8, 8, OCT_TOP, STONE, facet, seed)
    rv = A8 / math.cos(math.radians(22.5))
    for k in range(8):
        th = 45 * k
        a, b = _at(rv, th + 22.5), _at(rv, th - 22.5)
        _gallery_screen(c, a, b, tag_railings=k % 2 == 0, pattern=k // 2 + k)
    # the cloister vault in gold mosaic (F12, F17)
    oct_poly = [_O(A8, 45 * k + 22.5) for k in range(8)]
    c.add(_tag(poly_vault(oct_poly, DOME[0], DOME[1], DOME[2], "cloister", GOLD, ns=12, nt=8), "cloister-vault"),
          collide=False)
    # tent roof: eight triangles in lead, 45 degree slopes; top through 25.3 at the outer face
    eave = A8O + 0.4
    re = eave / math.cos(math.radians(22.5))
    for k in range(8):
        th = 45 * k
        d = _dir(th)
        tri = [(CX, 0.0), _at(re, th - 22.5), _at(re, th + 22.5)]
        c.add(sloped_slab(tri, (-d[0], -d[1], TENT_APEX + CX * d[0]), ROOF_T, LEAD), collide=False)
    c.add(kit.lathe([(0.0, TENT_APEX - 0.2), (0.16, TENT_APEX - 0.2), (0.22, TENT_APEX + 0.15), (0.12, TENT_APEX + 0.45),
                     (0.05, TENT_APEX + 0.55), (0.05, TENT_APEX + 1.3), (0.0, TENT_APEX + 1.3)], 12, BRONZE,
                    center=(CX, 0.0)), collide=False)
    # stepped buttresses at the octagon's outer corners above the ring roof (F13)
    ro = A8O / math.cos(math.radians(22.5))
    for k in range(8):
        ang = 45 * k + 22.5
        lower = kit.box(ro - 0.35, ro + 0.5, -0.35, 0.35, 17.6, 21.4, STONE)
        upper = kit.box(ro - 0.35, ro + 0.3, -0.3, 0.3, 21.4, 24.65, STONE)
        for m in (lower, upper):
            c.add(translate(rotate_z(m, ang), CX, 0.0, 0.0), collide=False)
    return seed


def _gallery_screen(c, a, b, tag_railings=True, pattern=0):
    """Two tiers of marble columns in a gallery opening of the octagon facet a -> b, a stone lintel
    between them and bronze railings between the lower columns (F6, F16)."""
    ln, deg, _, _ = _seg(a, b)
    w, sill, spring = GAL_OP
    mid, ym = ln / 2, T8 / 2
    lo = dict(plinth=(0.4, 0.12), base_h=0.1, capital_h=0.3, abacus=(0.46, 0.1))
    lintel_z = (11.0, 11.35)
    up_top = 15.2
    origin = (a[0], a[1], 0.0)
    for s in (-1, 1):
        u = mid + s * 0.67
        col = kit.column(0.15, lintel_z[0] - sill - 0.62, MARBLE, **lo)
        c.add(_tag(place(translate(col, u, ym, sill), deg, origin), "gallery-columns"), collide=False)
        col = kit.column(0.14, up_top - lintel_z[1] - 0.62, MARBLE, **lo)
        c.add(_tag(place(translate(col, u, ym, lintel_z[1]), deg, origin), "gallery-columns"), collide=False)
    lintel = kit.box(mid - w / 2 - EMBED, mid + w / 2 + EMBED, ym - 0.3, ym + 0.3, *lintel_z, PIER)
    c.add(place(lintel, deg, origin), collide=False)
    # railings: frames with a lattice of crossed bars, between the jambs and the columns (shaft radius 0.15)
    bars = []
    spans = [(mid - w / 2 - EMBED, mid - 0.67 - 0.12), (mid - 0.67 + 0.12, mid + 0.67 - 0.12),
             (mid + 0.67 + 0.12, mid + w / 2 + EMBED)]
    t = 0.02
    for u0, u1 in spans:
        # rails and bars are 8-sided rods: each unwraps as one lightmap island (plus its hidden ends);
        # boxes gave four to six slivers apiece and the brass map packed them to dots (black railings)
        bars.append(_rod_u(u0, u1, ym, sill - EMBED, sill + 0.07, t))
        bars.append(_rod_u(u0, u1, ym, RAIL_TOP - 0.07, RAIL_TOP, t))
        # lattice: crossed bars in a panel, each opening's three panels alike, the patterns taking turns (F48)
        lo, hi = sill + 0.035, RAIL_TOP - 0.035
        if pattern % 2:  # an upper row of small crosses over a middle rail
            zm = lo + 0.62 * (hi - lo)
            bars.append(_rod_u(u0, u1, ym, zm - 0.03, zm + 0.03, t - 0.004))
            rows = ((lo, zm, 2), (zm, hi, 4))
        else:
            rows = ((lo, hi, 3),)
        for z0, z1, n in rows:
            n = max(1, round(n * (u1 - u0) / 1.0))
            for i in range(n):
                ua, ub = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
                bars.append(_rod((ua, ym - 0.006, z0), (ub, ym - 0.006, z1), 0.013))
                bars.append(_rod((ua, ym + 0.006, z1), (ub, ym + 0.006, z0), 0.013))
                if i:
                    bars.append(_rod((ua, ym, z0), (ua, ym, z1), 0.015))
    # quiz boxes are axis-aligned: only the railings in the four facets square to the axes are tagged
    c.add(_tag(place(merge(bars, material=BRONZE), deg, origin), "bronze-railings" if tag_railings else None),
          collide=False)


def _rod(p, q, r, material=BRONZE, sides=8):
    """A straight rod from p to q in a plane of constant y, eight-sided with pointed ends (one lightmap island)."""
    dx, dz = q[0] - p[0], q[2] - p[2]
    ln = math.hypot(dx, dz)
    m = kit.lathe([(0.0, -0.02), (r, 0.0), (r, ln), (0.0, ln + 0.02)], sides, material)
    ux, uz = dx / ln, dz / ln
    return geom.Mesh([(p[0] + x * uz + z * ux, p[1] + y, p[2] - x * ux + z * uz) for x, y, z in m.verts], m.faces, material)


def _rod_u(u0, u1, y, z0, z1, ry, sides=8):
    """A horizontal bronze rod along u (x before placing) from u0 to u1: an elliptic prism of
    half-depth `ry` filling z0..z1, with a 3 cm point beyond each end."""
    zc, rz = (z0 + z1) / 2, (z1 - z0) / 2
    b = kit._Builder()
    ring = [(y + ry * math.cos(2 * math.pi * (i + 0.5) / sides), zc + rz * math.sin(2 * math.pi * (i + 0.5) / sides))
            for i in range(sides)]
    for i in range(sides):
        k = (i + 1) % sides
        b.face(((u0, *ring[i]), (u0, *ring[k]), (u1, *ring[k]), (u1, *ring[i])))
    # pointed ends (hidden in the jamb or column): their faces lean less than 66 degrees from the
    # sides, so the whole rod unwraps as one island; flat end caps would each be one more
    tip = 0.03
    for i in range(sides):
        k = (i + 1) % sides
        b.face(((u0 - tip, y, zc), (u0, *ring[k]), (u0, *ring[i])))
        b.face(((u1 + tip, y, zc), (u1, *ring[i]), (u1, *ring[k])))
    return b.mesh(BRONZE)


# --- the sixteen-sided wall, the ambulatory and the gallery ---

def _ring(c, seed):
    def facet(j, a, b, ln):
        ops, wins, holes = [], [], []
        if j == 8:  # west: passages into the west block
            ops.append(_centred(ln, PASSAGE_W, 0.0, 2.8))
            ops.append(_centred(ln, PASSAGE_W, GAL_OP[1], 9.8))
            holes += [_hole(ln, PASSAGE_W, 0.0, 4.0), _hole(ln, PASSAGE_W, GAL_OP[1], 11.0)]
        elif j == 0:  # east: the arch into the chancel
            ops.append(_centred(ln, CH_ARCH[0], 0.0, CH_ARCH[1]))
            holes.append(_hole(ln, CH_ARCH[0], 0.0, CH_ARCH[1] + CH_ARCH[0] / 2))
            wins.append((f"gallery-{j}", _centred(ln, *WIN_GALLERY)))
        else:
            wins.append((f"ambulatory-{j}", _centred(ln, *WIN_GROUND)))
            wins.append((f"gallery-{j}", _centred(ln, *WIN_GALLERY)))
        return ops, wins, holes, None
    seed = _polygon_walls(c, (CX, 0.0), A16, T16, 16, RING_TOP, STONE, facet, seed)

    _ring_vaults(c, AMB[0], AMB[1], 0.0, "ambulatory-vaults")
    _ring_vaults(c, GAL[0], GAL[1], GAL_FLOOR, None)
    # gallery floor over the ambulatory vaults, 5 cm into both walls
    slab_polys = [p for _, _, p in compartments(A8O - EMBED, A16 + EMBED)]
    c.add(ring_slab(slab_polys, GAL_FLOOR - GAL_SLAB, GAL_FLOOR, FLAG), collide=False)
    for poly in slab_polys:
        c.colliders.extend(cells(poly, [(GAL_FLOOR - GAL_SLAB, GAL_FLOOR)]))

    # lean-to ring roof in lead: one plane per outer facet, hips on the bisectors
    for j in range(16):
        th = 22.5 * j
        d = _dir(th)
        plane = (-RING_SLOPE * d[0], -RING_SLOPE * d[1], RING_ROOF_Z + RING_SLOPE * (A16O + CX * d[0]))
        halves = [(th - 11.25, th + 11.25, th)] if j % 2 == 0 else [(th - 11.25, th, th - 22.5), (th, th + 11.25, th + 22.5)]
        for a0, a1, oct_th in halves:
            od = _dir(oct_th)
            wedge = [(0.0, 0.0), (30 * math.cos(math.radians(a0)), 30 * math.sin(math.radians(a0))),
                     (30 * math.cos(math.radians(a1)), 30 * math.sin(math.radians(a1)))]
            p = clip_convex(wedge, d[0], d[1], RING_EAVE)
            p = clip_convex(p, -od[0], -od[1], -(A8O - EMBED))
            if j == 8:
                p = clip_convex(p, -1, 0, -(6.55 - CX))
            elif j == 7:
                p = clip_convex(p, 0, -1, -2.75)
            elif j == 9:
                p = clip_convex(p, 0, 1, -2.75)
            if len(p) >= 3:
                c.add(sloped_slab([(x + CX, y) for x, y in p], plane, ROOF_T, LEAD), collide=False)
    return seed


# --- the west block and the stair turrets ---

def _block(c, seed):
    # front wall with the tall entrance niche
    m, fps = placed_wall(2 * FRONT_HALF, BLOCK_TOP, FRONT_X[1] - FRONT_X[0],
                         [Opening(FRONT_HALF - NICHE[0] / 2, NICHE[0], 0.0, NICHE[1], "round")], STONE, 90,
                         (FRONT_X[1], -FRONT_HALF, 0.0))
    c.add(m, collide=False)
    c.colliders.extend(fps)
    # door wall: the west door and a window into the upper room (inside the niche)
    dh = SIDE_Y[0] + EMBED
    door = Opening(dh - DOOR_W / 2, DOOR_W, 0.0, DOOR_SPRING, "round")
    win = Opening(dh - 0.6, 1.2, 9.0, 10.6, "round")
    m, fps = placed_wall(2 * dh, BLOCK_TOP, DOOR_X[1] - DOOR_X[0], [door, win], STONE, 90, (DOOR_X[1], -dh, 0.0))
    c.add(m, collide=False)
    c.colliders.extend(fps)
    c.colliders.append((DOOR_X[0], DOOR_X[1], -DOOR_W / 2, DOOR_W / 2, BLOCK_TOP, DOOR_SPRING + DOOR_W / 2))
    w, pane = opening_window("west-room", win, DOOR_X[1] - DOOR_X[0], 90, (DOOR_X[1], -dh, 0.0), "front", "clear", seed)
    seed += 1
    c.windows.append(w)
    c.add(pane, collide=False)
    # side walls (north built, south mirrored) with doorways into the turrets
    a, b = (DOOR_X[0], SIDE_Y[0]), (BLOCK_E, SIDE_Y[0])
    ln = b[0] - a[0]
    uc = TUR_C[0] - a[0]
    side_ops = [Opening(uc - SIDE_DOOR / 2, SIDE_DOOR, 0.0, 2.0, "round"),
                Opening(uc - SIDE_DOOR / 2, SIDE_DOOR, GAL_OP[1], 9.9, "round")]
    holes = [(uc - SIDE_DOOR / 2, uc + SIDE_DOOR / 2, 0.0, 2.55),
             (uc - SIDE_DOOR / 2, uc + SIDE_DOOR / 2, GAL_OP[1], 10.45)]
    # wall from a to b with outward (+y) on the left
    m, _ = placed_wall(ln, BLOCK_TOP, SIDE_Y[1] - SIDE_Y[0], side_ops, STONE, 0, (a[0], a[1], 0.0))
    cols = wall_cells(a, b, SIDE_Y[1] - SIDE_Y[0], holes, 0.0, BLOCK_TOP)
    c.add(m, collide=False)
    c.add(mirror_y(m), collide=False)
    c.colliders.extend(cols + [mirror_footprint(f) for f in cols])
    # the block above the ring roof, east of the side walls
    c.add(kit.box(CX - A16O, CX - A16 + EMBED, -2.8, 2.8, RING_TOP - EMBED, BLOCK_TOP, STONE), collide=False)
    # vestibule barrel vault, upper room floor and timber ceiling
    span = 2 * (SIDE_Y[0] + EMBED)
    c.add(translate(kit.barrel_vault(span, BLOCK_E - DOOR_X[1] + EMBED, VAULT_T, "round", PLASTER), DOOR_X[1] - EMBED,
                    0.0, VEST_SPRING), collide=False)
    c.add(kit.box(DOOR_X[1] - EMBED, BLOCK_E, -SIDE_Y[0] - EMBED, SIDE_Y[0] + EMBED, ROOM_FLOOR - 0.4, ROOM_FLOOR, FLAG),
          collide=False)
    c.colliders.append((DOOR_X[1] - EMBED, BLOCK_E, -SIDE_Y[0] - EMBED, SIDE_Y[0] + EMBED, ROOM_FLOOR, ROOM_FLOOR - 0.4))
    c.add(kit.box(DOOR_X[1] - EMBED, BLOCK_E, -SIDE_Y[0] - EMBED, SIDE_Y[0] + EMBED, ROOM_CEIL, ROOM_CEIL + 0.3, TIMBER),
          collide=False)
    # gable roof (tile), ridge along x, and the two gables under it
    c.add(_tag(kit.gable_roof(FRONT_X[0], CX - A16 + EMBED, -FRONT_HALF, FRONT_HALF, BLOCK_TOP + 0.1, BLOCK_RIDGE, 0.3,
                              TILE), "west-block"), collide=False)
    slope = (BLOCK_RIDGE - BLOCK_TOP - 0.1) / FRONT_HALF
    under = BLOCK_RIDGE - ROOF_T + 0.15  # 15 cm into the slab

    def gable(half):
        return [(-half, BLOCK_TOP), (half, BLOCK_TOP), (0.0, under)]
    h_front = (under - BLOCK_TOP) / slope
    c.add(extrude(gable(h_front), "x", FRONT_X[0], FRONT_X[1], STONE), collide=False)
    c.add(extrude(gable(min(h_front, 2.8)), "x", CX - A16O, CX - A16 + EMBED, STONE), collide=False)
    # bronze door leaves folded back against the door wall (F16)
    leaf = kit.box(DOOR_X[1] + 0.02, DOOR_X[1] + 0.09, DOOR_W / 2 + 0.02, SIDE_Y[0] - 0.02, 0.03, DOOR_SPRING - 0.1, BRONZE)
    c.add(leaf)
    c.add(mirror_y(leaf))
    return seed


def _turret(c, seed):
    """North stair turret (the south one is its mirror): octagonal walls with doorways toward the
    block at the ground and at the gallery level, a spiral of stone steps round a newel from the
    ground to a landing at 8.0, slit windows, a stone ceiling and a pointed tile roof."""
    cen = TUR_C
    door_k = 6  # the facet facing -y, toward the block
    a_d = -90.0
    slits = {2: 2.0, 1: 5.5, 3: 9.0}

    def facet(k, a, b, ln):
        ops, wins, holes = [], [], []
        if k == door_k:
            ops += [_centred(ln, TUR_DOOR, 0.0, 1.95), _centred(ln, TUR_DOOR, GAL_OP[1], 9.9)]
            holes += [_hole(ln, TUR_DOOR, 0.0, 2.45), _hole(ln, TUR_DOOR, GAL_OP[1], 10.4)]
        elif k in slits:
            wins.append((f"turret-{k}", _centred(ln, 0.35, slits[k], slits[k] + 0.9)))
        return ops, wins, holes, None
    before = (len(c.meshes), len(c.colliders), len(c.windows))
    seed = _polygon_walls(c, cen, TUR_A, TUR_T, 8, TUR_TOP, STONE, facet, seed)

    stone = []
    # half-planes n . p <= c of the turret's inner octagon, 5 cm into its walls
    oct_in = [(math.cos(math.radians(45 * k)), math.sin(math.radians(45 * k)),
               TUR_A + EMBED + math.cos(math.radians(45 * k)) * cen[0] + math.sin(math.radians(45 * k)) * cen[1])
              for k in range(8)]

    def sector(d0, d1, r0=NEWEL_R - EMBED):
        """Plan of the turret between angles d0 and d1 (degrees) from r0 out into the walls."""
        p = [_at(r0, d0, cen), _at(r0, d1, cen), _at(3.0, d1, cen), _at(3.0, d0, cen)]
        for a, b, cc in oct_in:
            p = clip_convex(p, a, b, cc)
        return p

    for k in range(STEPS):
        top = STEP_RISE * (k + 1)
        mid = a_d + STEP_DEG * (k + 1)
        poly = sector(mid - STEP_DEG / 2, mid + STEP_DEG / 2)
        bot = max(0.0, top - 0.3)
        stone.append(extrude(poly, "z", bot, top, STONE))
        c.colliders.extend(cells(poly, [(bot, top)], step=0.12))
    for i in range(6):  # the landing, in 9 degree pieces
        d0 = a_d + LANDING[0] + 9.0 * i
        poly = sector(d0, d0 + 9.0)
        stone.append(extrude(poly, "z", ROOM_FLOOR - 0.3, ROOM_FLOOR, STONE))
        c.colliders.extend(cells(poly, [(ROOM_FLOOR - 0.3, ROOM_FLOOR)], step=0.12))
    # parapet at the landing's end, over the stairwell
    ar = a_d + LANDING[1]
    d = _dir(ar)
    n = (-d[1], d[0])
    rail = [(cen[0] + r * d[0] + s * 0.07 * n[0], cen[1] + r * d[1] + s * 0.07 * n[1]) for r, s in
            ((NEWEL_R - EMBED, -1), (3.0, -1), (3.0, 1), (NEWEL_R - EMBED, 1))]
    for a, b, cc in oct_in:
        rail = clip_convex(rail, a, b, cc)
    stone.append(extrude(rail, "z", ROOM_FLOOR - EMBED, ROOM_FLOOR + 1.05, STONE))
    c.colliders.extend(cells(rail, [(ROOM_FLOOR - 0.3, ROOM_FLOOR + 1.05)], step=0.12))
    # dressed stone (the pier stone): its own small lightmap holds the ~240 islands of the steps' faces
    c.add(merge(stone, material=PIER), collide=False)
    c.add(kit.lathe([(0.0, 0.0), (NEWEL_R, 0.0), (NEWEL_R, TUR_CEIL + EMBED), (0.0, TUR_CEIL + EMBED)], 12, STONE,
                    center=cen), collide=False)
    c.colliders.append((cen[0] - NEWEL_R, cen[0] + NEWEL_R, cen[1] - NEWEL_R, cen[1] + NEWEL_R))
    ceil = [_at((TUR_A + EMBED) / math.cos(math.radians(22.5)), 45 * k + 22.5, cen) for k in range(8)]
    c.add(extrude(ceil, "z", TUR_CEIL, TUR_CEIL + 0.3, STONE), collide=False)
    floor = [_at((TUR_A + EMBED) / math.cos(math.radians(22.5)), 45 * k + 22.5, cen) for k in range(8)]
    c.add(extrude(floor, "z", -0.3, 0.02, FLAG), collide=False)
    c.add(kit.box(TUR_C[0] - SIDE_DOOR / 2, TUR_C[0] + SIDE_DOOR / 2, SIDE_Y[1], cen[1] - TUR_A - EMBED, -0.3, 0.02, FLAG),
          collide=False)
    roof = translate(kit.spire(TUR_A + TUR_T + 0.3, 5.0, TILE, sides=8), cen[0], cen[1], TUR_TOP - 0.15)
    c.add(_tag(roof, "stair-turrets"), collide=False)
    # the south turret: mirror everything added here
    m0, c0, w0 = before
    for m in list(c.meshes[m0:]):
        c.add(mirror_y(m), collide=False)
    c.colliders.extend([mirror_footprint(f) for f in c.colliders[c0:]])
    for w in list(c.windows[w0:]):
        c.windows.append(mirror_window(w, w.id + "-s"))
    return seed


# --- the chancel ---

def _chancel(c, seed):
    t = CH_T
    y_out = CH_HALF + t
    x_e = CH_IN + t  # 40.85
    for s in (1, -1):
        a, b = (CH_X0, s * CH_HALF), (x_e - EMBED, s * CH_HALF)
        if s < 0:
            a, b = b, a
        seed = _wall(c, a, b, 0.0, CH_TOP, t, STONE,
                     wins=[(f"chancel-{'n' if s > 0 else 's'}", Opening(37.5 - min(a[0], b[0]) - 0.45 if s > 0 else
                                                                         max(a[0], b[0]) - 37.5 - 0.45, 0.9, 2.4, 4.2,
                                                                         "round"))],
                     seed=seed)
    e = CH_HALF + EMBED
    seed = _wall(c, (CH_IN, e), (CH_IN, -e), 0.0, CH_TOP, t, STONE,
                 wins=[("chancel-e", Opening(e - 0.5, 1.0, 2.2, 4.2, "round"))], seed=seed)
    span = 2 * (CH_HALF + EMBED)
    c.add(translate(kit.barrel_vault(span, CH_IN + EMBED - CH_X0, VAULT_T, "round", PLASTER), CH_X0, 0.0, CH_SPRING),
          collide=False)
    c.add(kit.gable_roof(CH_X0, x_e, -y_out, y_out, CH_TOP, CH_RIDGE, 0.3, TILE), collide=False)
    slope = (CH_RIDGE - CH_TOP) / y_out
    under = CH_RIDGE - ROOF_T + 0.15
    h = min(e, (under - CH_TOP) / slope)
    c.add(extrude([(-h, CH_TOP), (h, CH_TOP), (0.0, under)], "x", CH_IN, x_e, STONE), collide=False)

    # St Peter's altar on its footpace in the chancel (interior F60; kept low and plain)
    c.add(kit.box(FOOTPACE[0], CH_IN + EMBED, -CH_HALF - EMBED, CH_HALF + EMBED, -0.1, FOOTPACE[1], ALTAR_STONE))
    _altar(c, ALTAR_PETER, FOOTPACE[1], silk=False)
    # the main altar in the ambulatory's eastern bay, on a step (F39, F60), a candlestick on each side (F42)
    sx0, sx1, half, sz = ALTAR_STEP
    c.add(kit.box(sx0, sx1, -half, half, -0.1, sz, ALTAR_STONE))
    _altar(c, ALTAR, sz)
    c.candles = []
    for x, y in CANDLESTICKS:
        m, p = furnish.placed(furnish.candlestick(1.0), 0, (x, y, sz))
        c.add(m)
        c.candles.append(p)
    cx = (ALTAR[0] + ALTAR[1]) / 2
    lamp, flame = furnish.placed(furnish.hanging_lamp(3.0, AMB[0] + AMB[1] - 0.12), 0, (cx - 0.9, 0.0, 0.0))
    c.add(lamp, collide=False)
    c.lamps.append(flame)
    lamp, flame = furnish.placed(furnish.hanging_lamp(3.2, CH_SPRING + CH_HALF + 0.1), 0, (37.0, 0.0, 0.0))
    c.add(lamp, collide=False)
    c.lamps.append(flame)
    _screen(c)
    return seed


def _altar(c, spec, foot, silk=True):
    """A block of marble slabs (F39) under a white cloth, the main one also under a shorter coloured silk (F41)."""
    ax0, ax1, ay0, ay1, top = spec
    (altar,) = furnish.altar("block", ax0, ax1, ay0, ay1, top - foot)
    c.add(translate(altar, 0.0, 0.0, foot))
    hem = foot + (0.03 if silk else 0.45)
    c.add(kit.box(ax0 - 0.03, ax1 + 0.03, ay0 - 0.03, ay1 + 0.03, hem, top + 0.012, LINEN), collide=False)
    if silk:
        c.add(kit.box(ax0 - 0.045, ax1 + 0.045, ay0 - 0.045, ay1 + 0.045, foot + 0.25, top + 0.024, SILK), collide=False)
        c.add(kit.box(ax0 - 0.052, ax1 + 0.052, ay0 - 0.052, ay1 + 0.052, foot + 0.246, foot + 0.30, BRONZE), collide=False)


def _low_screens(c):
    """Low carved screens in the octagon's three eastern arches, each with an opening in the middle; the
    west stays open (traces reported, interior F45; their course and height are ours)."""
    half = ARCH[0] / 2 + EMBED
    for k in (-1, 0, 1):
        deg = 45 * k
        for s in (1, -1):
            ya, yb = sorted((s * 0.75, s * half))
            slab = kit.box(A8 + 0.35, A8 + 0.47, ya, yb, 0.0, 0.92, CARVED)
            rail = kit.box(A8 + 0.31, A8 + 0.51, ya, yb, 0.90, 1.0, ALTAR_STONE)
            pa, pb = sorted((s * 0.6, s * 0.8))
            post = kit.box(A8 + 0.30, A8 + 0.52, pa, pb, 0.0, 1.08, ALTAR_STONE)
            fa, fb = sorted((s * 0.83, s * (ARCH[0] / 2 - 0.03)))
            for m in (slab, _interlace(A8 + 0.35, fa, fb, 0.1, 0.86, cols=2), rail, post):
                c.add(translate(rotate_z(m, deg), CX, 0.0, 0.0), collide=False)
            lo, hi = sorted((s * 0.6, s * half))
            quad = [(A8 + 0.30, lo), (A8 + 0.52, lo), (A8 + 0.52, hi), (A8 + 0.30, hi)]
            d = _dir(deg)
            poly = [(CX + x * d[0] - y * d[1], x * d[1] + y * d[0]) for x, y in quad]
            c.colliders.extend(cells(poly, [(0.0, 1.08)]))


def _interlace(x_face, y0, y1, z0, z1, rows=1, cols=3):
    """Interlace relief for the west face (x = x_face) of a slab: a raised frame and rows of
    interlocking rings, each passing alternately over and under its neighbours (F47)."""
    parts = []
    proud, into = 0.035, EMBED
    # frame: horizontal bars prouder than the vertical ones (no coplanar faces at the corners)
    fb = 0.06
    parts.append(kit.box(x_face - proud, x_face + into, y0, y1, z0, z0 + fb, CARVED))
    parts.append(kit.box(x_face - proud, x_face + into, y0, y1, z1 - fb, z1, CARVED))
    for ya, yb in ((y0 + 0.01, y0 + fb), (y1 - fb, y1 - 0.01)):
        parts.append(kit.box(x_face - proud + 0.01, x_face + into, ya, yb, z0 + fb - 0.01, z1 - fb + 0.01, CARVED))
    fy0, fy1, fz0, fz1 = y0 + fb + 0.03, y1 - fb - 0.03, z0 + fb + 0.03, z1 - fb - 0.03
    pitch_y = (fy1 - fy0) / cols
    pitch_z = (fz1 - fz0) / rows
    r_out = min(0.62 * pitch_y, 0.48 * pitch_z)
    r_in = r_out - 0.045
    rings = [(fy0 + pitch_y * (i + 0.5), fz0 + pitch_z * (j + 0.5)) for j in range(rows) for i in range(cols)]
    nseg = 24
    for ri, (cy, cz) in enumerate(rings):
        for s in range(nseg):
            a0, a1 = 2 * math.pi * s / nseg, 2 * math.pi * (s + 1) / nseg
            am = (a0 + a1) / 2
            rm = (r_out + r_in) / 2
            my, mz = cy + rm * math.cos(am), cz + rm * math.sin(am)
            depth = proud
            skip = False
            for rj, (oy, oz) in enumerate(rings):
                if rj == ri or abs(oz - cz) > 1e-9:
                    continue
                dist = math.hypot(my - oy, mz - oz)
                if r_in - 0.005 <= dist <= r_out + 0.005:
                    left = cy < oy  # this ring is the left one of the pair
                    upper = mz > cz
                    if (upper and not left) or (not upper and left):
                        skip = True  # the neighbour passes over here
                elif r_in - 0.06 <= dist <= r_out + 0.06:
                    depth = proud - 0.012
            if skip:
                continue
            quad = [(cy + r_in * math.cos(a0), cz + r_in * math.sin(a0)), (cy + r_out * math.cos(a0), cz + r_out * math.sin(a0)),
                    (cy + r_out * math.cos(a1), cz + r_out * math.sin(a1)), (cy + r_in * math.cos(a1), cz + r_in * math.sin(a1))]
            parts.append(extrude(quad, "x", x_face - depth, x_face + into, CARVED))
    return merge(parts, material=CARVED)


def _screen(c):
    """Chancel screen across the chancel: two carved slabs (plutei) between posts, colonnettes on the
    posts carrying an architrave with a gable over the 1.2 m opening (F46 to F48)."""
    x0, x1 = SCREEN_X - 0.07, SCREEN_X + 0.07
    y_open = 0.6
    post = 0.22
    for s in (1, -1):
        ya, yb = sorted((s * (y_open + post - EMBED), s * (CH_HALF + EMBED)))
        slab = kit.box(x0, x1, ya, yb, 0.0, 0.95, CARVED)
        c.add(_tag(slab, "chancel-screen"))
        fa, fb_ = sorted((s * (y_open + post + 0.03), s * (CH_HALF - 0.03)))
        relief = _interlace(x0, fa, fb_, 0.1, 0.88)
        c.add(_tag(relief, "chancel-screen"))
        pa, pb = sorted((s * y_open, s * (y_open + post)))
        c.add(kit.box(x0 - 0.03, x1 + 0.03, pa, pb, 0.0, 1.1, ALTAR_STONE))
        col = kit.column(0.07, 2.4 - 1.1 - 0.29, MARBLE, plinth=(0.2, 0.06), base_h=0.05, capital_h=0.14,
                         abacus=(0.22, 0.04))
        c.add(translate(col, SCREEN_X, (pa + pb) / 2, 1.1))
    beam = kit.box(x0 - 0.04, x1 + 0.04, -CH_HALF - EMBED, CH_HALF + EMBED, 2.4, 2.65, ALTAR_STONE)
    c.add(_tag(beam, "chancel-screen"), collide=False)
    gable = extrude([(-(y_open + post), 2.65 - EMBED), (y_open + post, 2.65 - EMBED), (0.0, 3.25)], "x", x0, x1,
                    ALTAR_STONE)
    c.add(_tag(gable, "chancel-screen"), collide=False)


# --- the throne and the corona ---

def _throne(c):
    """The ruler's seat in the west gallery bay facing the altar: four marble slabs on six steps
    (F15, F55), the steps on every side so no edge is a drop."""
    tx, ty = THRONE_C
    z = GAL_FLOOR - EMBED
    steps = []
    for k in range(1, THRONE_STEPS + 1):
        g = 0.2 * (THRONE_STEPS - k)
        x0, x1 = tx - 0.45 - g, tx + 0.45 + g
        y0, y1 = ty - 0.7 - g, ty + 0.7 + g
        top = GAL_FLOOR + THRONE_RISE * k
        steps.append(kit.box(x0, x1, y0, y1, z, top, ALTAR_STONE))
        c.colliders.append((x0, x1, y0, y1, top, z))
        z = top
    c.add(merge(steps, material=ALTAR_STONE), collide=False)
    seat = GAL_FLOOR + THRONE_RISE * THRONE_STEPS
    slabs = [kit.box(tx - 0.3, tx + 0.3, ty - 0.45, ty + 0.45, seat - EMBED, seat + 0.45, MARBLE),
             kit.box(tx - 0.38, tx - 0.24, ty - 0.55, ty + 0.55, seat - EMBED, seat + 1.25, MARBLE),
             kit.box(tx - 0.24, tx + 0.3, ty - 0.56, ty - 0.45, seat - EMBED + 0.01, seat + 0.72, MARBLE),
             kit.box(tx - 0.24, tx + 0.3, ty + 0.45, ty + 0.56, seat - EMBED + 0.01, seat + 0.72, MARBLE)]
    for m in slabs:
        c.add(_tag(m, "throne"), collide=False)
    c.colliders.append((tx - 0.38, tx + 0.3, ty - 0.56, ty + 0.56, seat + 1.25, seat - EMBED))


def _chain(z0, z1, material, link=0.2, r=(0.02, 0.012), center=(CX, 0.0)):
    """A vertical chain on the dome's axis from z0 up to z1: links as 8-sided rods with pointed ends,
    alternately thick and thin, each point 2 cm into the next link. Each link unwraps as one lightmap
    island (box links gave six apiece and crowded the brass map until it baked black)."""
    nk = max(1, round((z1 - z0) / link))
    parts = []
    for i in range(nk):
        a, b = z0 + (z1 - z0) * i / nk, z0 + (z1 - z0) * (i + 1) / nk
        rr = r[i % 2]
        parts.append(kit.lathe([(0.0, a - 0.02), (rr, a), (rr, b), (0.0, b + 0.02)], 8, material, center=center))
    return parts


def _coronas(c):
    """Small crowns of lamps in the octagon's ground arches (lamps attested, interior F44; crowns of light as at
    Saint-Riquier, F52), each hung from the arch; the lamp over the altar takes the eastern one's place."""
    r, z = CORONA
    parts = []
    for k in range(1, 8):
        x0, y0 = _at(A8 + T8 / 2, 45 * k)
        o = (x0, y0)
        parts.append(kit.lathe([(r - 0.03, z), (r + 0.03, z), (r + 0.03, z + 0.12), (r - 0.03, z + 0.12), (r - 0.03, z)], 24, BRONZE, center=o))
        hub = (x0, y0, z + 1.0)
        for i in range(6):
            a = 2 * math.pi * (i + 0.5) / 6
            x, y = x0 + r * math.cos(a), y0 + r * math.sin(a)
            if i % 2 == 0:
                parts.append(kit.arc_beam((x, y, z + 0.1), hub, 0.0, 0.016, 0.016, BRONZE, n=1))
            parts.append(kit.lathe([(0.0, z + 0.1), (0.03, z + 0.1), (0.055, z + 0.17), (0.055, z + 0.2), (0.0, z + 0.2)], 8, BRONZE, center=(x, y)))
            c.lamps.append((x, y, z + 0.24))
        parts.append(kit.lathe([(0.0, hub[2] - 0.05), (0.06, hub[2] - 0.05), (0.06, hub[2] + 0.05), (0.0, hub[2] + 0.05)], 8, BRONZE, center=o))
        parts.extend(_chain(hub[2] + 0.04, ARCH[1] + ARCH[0] / 2 + EMBED, BRONZE, center=o))
        # a label box per crown: the merged mesh's own box would fill the octagon
        c.marks.setdefault("corona", []).append(((x0 - r - 0.05, y0 - r - 0.05, z - 0.05), (x0 + r + 0.05, y0 + r + 0.05, z + 1.05)))
    c.add(merge(parts, material=BRONZE), collide=False)


def _cornice(c):
    """The moulding over the inscription, between the ground arches and the gallery (interior F15)."""
    for z0, z1, proud in ((7.74, 7.82, 0.08), (7.81, 7.95, 0.15)):
        rin, rout = (A8 - proud) / math.cos(math.radians(22.5)), (A8 + EMBED) / math.cos(math.radians(22.5))
        polys = [[_at(rin, 45 * k - 22.5), _at(rout, 45 * k - 22.5), _at(rout, 45 * k + 22.5), _at(rin, 45 * k + 22.5)] for k in range(8)]
        c.add(ring_slab(polys, z0, z1, PIER), collide=False)


# --- the whole ---

_TUR_FLAT = TUR_A * math.tan(math.radians(22.5))  # half a turret wall's width (0.68)


def _round_boxes(reach=A16, limit=A16 + 0.8, top=GAL[0] + GAL[1]):
    """Boxes that together cover the sixteen-sided plan out to apothem `reach` (the wall's inner face)
    and stay within apothem `limit` (inside the wall's thickness): each is centred on the plan, from
    the widest in y to the widest in x. Four boxes left wedges between them that counted as out of
    doors (the exposure reads the interiors, 2026-12-13)."""
    def half_y(a, r):  # the plan's half extent in y at x = CX + a, for apothem r
        lo, hi = 0.0, r
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if d16(CX + a, mid) <= r else (lo, mid)
        return lo

    boxes, a = [], 0.0
    while a < reach - 1e-6:
        need = half_y(a, reach)  # what the next box must cover just beyond x = a
        lo, hi = a, limit
        for _ in range(40):  # the widest box that is still that tall
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if half_y(mid, limit) >= need else (lo, mid)
        if lo - a < 1e-3:
            raise ValueError("round plan: no box fits")
        a = min(lo, reach)
        boxes.append(((CX - a, -half_y(a, limit), 0.0), (CX + a, half_y(a, limit), top)))
    return boxes


INTERIORS = [
    ((CX - 4.9, -4.9, 0.0), (CX + 4.9, 4.9, DOME_CROWN)),  # octagon
    *_round_boxes(),  # ambulatory and gallery
    # the ways through the sixteen-sided wall: west into the vestibule and the upper room, east into the chancel
    ((CX - A16O, -SIDE_Y[0], 0.0), (CX - A16, SIDE_Y[0], ROOM_CEIL)),
    ((CX + A16, -CH_HALF, 0.0), (CH_X0 + EMBED, CH_HALF, CH_SPRING + CH_HALF)),
    ((DOOR_X[1], -SIDE_Y[0], 0.0), (CX - A16O, SIDE_Y[0], ROOM_CEIL)),  # vestibule and upper room
    # the octagonal stair turrets (a square and a cross to the flats) and their doorways from the
    # vestibule and the upper room, north and south
    *[((TUR_C[0] - a, s * TUR_C[1] - b, 0.0), (TUR_C[0] + a, s * TUR_C[1] + b, TUR_CEIL))
      for s in (1, -1) for a, b in ((1.15, 1.15), (TUR_A, _TUR_FLAT), (_TUR_FLAT, TUR_A))],
    ((TUR_C[0] - _TUR_FLAT, SIDE_Y[0], 0.0), (TUR_C[0] + _TUR_FLAT, TUR_C[1] - TUR_A, TUR_CEIL)),
    ((TUR_C[0] - _TUR_FLAT, -(TUR_C[1] - TUR_A), 0.0), (TUR_C[0] + _TUR_FLAT, -SIDE_Y[0], TUR_CEIL)),
    ((CH_X0 + EMBED, -CH_HALF, 0.0), (CH_IN, CH_HALF, CH_SPRING + CH_HALF)),  # chancel
]


def compose():
    """The palace chapel with closed meshes (before UVs and the interior plaster split)."""
    c = Church(id="pre_romanesque", era=6)
    c.door = (0.0, 0.0, DOOR_W)
    c.panel = PANEL
    seed = SEED0
    seed = _octagon(c, seed)
    seed = _ring(c, seed)
    seed = _block(c, seed)
    seed = _turret(c, seed)
    seed = _chancel(c, seed)
    _throne(c)
    _coronas(c)
    _cornice(c)
    _low_screens(c)
    # inlaid slabs before the throne (attested beside it, interior F7)
    c.add(kit.box(CX - A16 + 0.4, CX - A8O - 0.05, -2.4, 2.4, GAL_FLOOR - 0.1, GAL_FLOOR + 0.01, SLABS), collide=False)
    # floors: flags in the ambulatory, block, turrets and chancel; marble in the octagon
    # The ring's floor stops 5 cm inside the outer wall; the vestibule's and chancel's run through the
    # wall openings and meet it edge to edge. (A floor running on under the wall triangulates into
    # slivers along the facets whose centre and corners all lie under the wall: they bake as hidden
    # and the threshold under the chancel arch went black.)
    floor16 = [_V(A16 + EMBED, 22.5 * j + 11.25) for j in range(16)]
    c.add(extrude(floor16, "z", -0.3, 0.02, FLAG), collide=False)
    c.add(kit.box(FRONT_X[0], CX - A16 - EMBED, -SIDE_Y[1], SIDE_Y[1], -0.3, 0.02, FLAG), collide=False)
    c.add(kit.box(CX + A16 + EMBED, CH_IN + EMBED, -CH_HALF - EMBED, CH_HALF + EMBED, -0.3, 0.02, FLAG), collide=False)
    c.add(extrude([_O(A8 + EMBED, 45 * k + 22.5) for k in range(8)], "z", 0.01, 0.03, SLABS), collide=False)
    c.interiors = list(INTERIORS)
    return c


def _in_reveal(windows, tol=0.03):
    """Test for a point on the reveal of a window (from the wall's inner face out to the outer one, not
    the outer face itself): pale plaster like the room, so the red outside does not tint the light."""
    frames = []
    for w in windows:
        n = w.inward
        us = [-n[1] * x + n[0] * y for x, y, _ in w.corners]
        zs = [z for _, _, z in w.corners]
        x, y, _ = w.corners[0]
        frames.append((n, x * n[0] + y * n[1], min(us), max(us), min(zs), max(zs)))

    def reveal(p):
        for n, d, u0, u1, z0, z1 in frames:
            depth = d - (p[0] * n[0] + p[1] * n[1])
            u = -n[1] * p[0] + n[0] * p[1]
            if 0.05 < depth < 0.95 and u0 - tol <= u <= u1 + tol and z0 - tol <= p[2] <= z1 + tol:
                return True
        return False
    return reveal


def _plastered(windows, tol=0.05):
    """Inside test for the plaster split: the ambulatory and gallery (inside the sixteen-sided wall,
    under the ring roof), the octagon, the vestibule and room, the turrets, the chancel and the
    windows' reveals."""
    reveal = _in_reveal(windows)

    def d_tur(x, y):
        cy = TUR_C[1] if y > 0 else -TUR_C[1]
        return max(_d((x, y), 45 * k, (TUR_C[0], cy)) for k in range(8))

    def inside(p):
        x, y, z = p
        if z <= RING_TOP - 0.2 and d16(x, y) <= A16 + tol:
            return True
        if d8(x, y) <= A8 + tol and z <= DOME_CROWN + DOME[2]:
            return True
        if DOOR_X[1] - tol <= x <= CX - A16O + tol and abs(y) <= SIDE_Y[0] + tol and z <= ROOM_CEIL + tol:
            return True
        if abs(y) > SIDE_Y[1] - 0.1 and d_tur(x, y) <= TUR_A + tol and z <= TUR_CEIL + tol:
            return True
        if CH_X0 <= x <= CH_IN + tol and abs(y) <= CH_HALF + tol and z <= CH_TOP:
            return True
        return reveal(p)
    return inside


# night: lanterns on the front block beside the doorway (wall face x, y off the axis, flame height)
NIGHT_LANTERNS = ((FRONT_X[0], 2.45, 2.8),)


# --- dome mosaic and wall paint (carolingian_paint.py) ---

def _walls_painted():
    """{surface: wallpaint.Wall}: u to the right as seen from inside, v up."""
    W = {}
    # dome gores by direction (45 k degrees); v runs up the curve from the springing (11 m to the crown)
    for k in range(8):
        w = W[f"dome{k}"] = CP.DOME.wall()
        w.strip("vine", 0.02).strip("line", 0.42)
        turn = [""] * 3 if k in (1, 2, 3) else ["l"] * 3 if k in (5, 6, 7) else ["", "", "l"] if k == 0 else ["l", "", ""]
        for i in range(3):
            w.picture(f"elder{(k + i * 3) % 4 + 1}{turn[i]}", (i - 1) * 1.62, 0.52, 2.85)
        stars = [(-1.9, 3.75), (0.1, 3.7), (1.85, 3.8), (-1.0, 4.6), (1.05, 4.75), (0.0, 5.7), (-1.2, 6.2), (1.15, 6.4), (0.1, 7.2), (-0.5, 8.3), (0.45, 9.1)]
        if k == 0:
            w.picture("christ", 0.0, 3.55, 4.1)
            stars = [(-1.95, 3.9), (1.95, 3.9), (-1.8, 5.2), (1.8, 5.2), (0.0, 8.5)]
        elif k % 2:
            w.picture(CP.SYMBOLS[k // 2], 0.0, 4.1, 2.0)
            stars = [(-1.75, 3.9), (1.75, 3.9), (-1.3, 6.5), (1.2, 6.6), (0.0, 7.3), (0.0, 8.9)]
        for u, v in stars:
            w.picture("star", u, v - 0.2, 0.42)
        w = W[f"oct{k}"] = CP.WALL.wall()
        w.picture(f"verse{k and 8 - k}", 0.0, 7.31, CP.VERSE_SIZE[1])
        w.strip("band", 15.75, shift=0.4).strip("band", 21.65, shift=0.4)
    # the sixteen-sided wall's and the piers' faces may run through both storeys, so one Wall holds both
    for key, storeys in (("ring", ((0.0, 4.32), (GAL_FLOOR, 11.9))), ("pier", ((0.0, 4.32), (GAL_FLOOR, 11.9))), ("chancel", ((0.0, 4.7),))):
        w = W[key] = CP.WALL.wall()
        for z, top in storeys:
            w.strip("parapet", z, shift=-0.6).strip("band", top, shift=-0.4)
    return W


def _painted():
    """classify() of wallpaint.paint for the plaster and the gold of the dome."""
    W = _walls_painted()

    def facing(n, count, sign):
        """(k, direction) of the facet of a `count`-sided room a face belongs to, or None when it leans."""
        if abs(n[2]) > 0.02:
            return None
        ang = math.degrees(math.atan2(sign * n[1], sign * n[0]))
        k = round(ang * count / 360) % count
        d = _dir(k * 360 / count)
        return (k, d) if sign * (n[0] * d[0] + n[1] * d[1]) > 0.999 else None

    def right(d, sign=1):
        """u to the right for who looks along d (sign 1: from inside the room; -1: from outside, back at it)"""
        return lambda p: (sign * ((p[0] - CX) * d[1] - p[1] * d[0]), p[2])

    def classify(c, n):
        x, y, z = c
        if z > DOME[0] - 0.01:
            r = d8(x, y)
            if r > A8 or z > DOME[0] + DOME[1] * math.sqrt(max(0.0, 1 - (r / A8) ** 2)) + 0.12 or n[2] > 0:
                return None
            k = max(range(8), key=lambda i: _d((x, y), 45 * i))
            d = _dir(45 * k)
            side = right(d)
            return (f"dome{k}", W[f"dome{k}"], lambda p: (side(p)[0], DOME[1] * math.asin(max(0.0, min(1.0, (p[2] - DOME[0]) / DOME[1])))))
        if x > CX + A16 + 0.1:
            if abs(abs(y) - CH_HALF) < 0.02 and abs(n[1]) > 0.999 and n[1] * y < 0:
                return (f"chancel{y > 0}", W["chancel"], lambda p: (p[0] - 36.5 if y > 0 else 36.5 - p[0], p[2]))
            return None
        f = facing(n, 8, -1)
        if f and abs(_d((x, y), 45 * f[0]) - A8) < 0.02 and d8(x, y) < A8 + 0.02:
            return (f"oct{f[0]}", W[f"oct{f[0]}"], right(f[1]))
        f = facing(n, 8, 1)
        if f and abs(_d((x, y), 45 * f[0]) - A8O) < 0.02 and z < GAL[0] + GAL[1]:
            return (f"pier{f[0]}", W["pier"], right(f[1], -1))
        f = facing(n, 16, -1)
        if f and abs(_d((x, y), 22.5 * f[0]) - A16) < 0.02 and z < GAL[0] + GAL[1]:
            return (f"ring{f[0]}", W["ring"], right(f[1]))
        return None
    return classify


def build():
    c = compose()
    c.night_lanterns(*NIGHT_LANTERNS)
    from church import interior_split
    meshes = [box_uv(m, 2.0) for m in c.meshes]
    c.meshes = interior_split(meshes, c.interiors, {STONE: PLASTER}, inside=_plastered(c.windows))
    classify = _painted()
    for atlas, source in ((CP.DOME, GOLD), (CP.WALL, PLASTER)):
        c.meshes = atlas.paint(c.meshes, source, classify)
        c.artwork[atlas.material] = atlas.image
    return c
