"""Kit of parts for church definitions (pure Python, stdlib only).

Blender axes in metres (x east, y north, z up). Every builder returns closed,
outward-facing meshes (faces counter-clockwise seen from outside, planar and
convex, no degenerate faces). Arch kinds: "round", "pointed", "rect", "circle".
"""
from __future__ import annotations

import bisect
import math
from dataclasses import dataclass

from geom import Mesh, polygon_area

KINDS = ("round", "pointed", "rect", "circle")
SQRT3 = math.sqrt(3.0)


# --- internal builder: welds coincident vertices, drops repeated corners and empty faces ---

class _Builder:
    def __init__(self):
        self.verts = []
        self.faces = []
        self._index = {}

    def v(self, p):
        p = (float(p[0]), float(p[1]), float(p[2]))
        key = tuple(round(c, 7) + 0.0 for c in p)
        i = self._index.get(key)
        if i is None:
            i = len(self.verts)
            self._index[key] = i
            self.verts.append(p)
        return i

    def face(self, pts):
        idx = []
        for p in pts:
            i = self.v(p)
            if not idx or idx[-1] != i:
                idx.append(i)
        while len(idx) > 1 and idx[0] == idx[-1]:
            idx.pop()
        if len(idx) < 3 or polygon_area([self.verts[i] for i in idx]) <= 1e-9:
            return
        self.faces.append(tuple(idx))

    def mesh(self, material, tag=None):
        return Mesh(self.verts, self.faces, material, tag)


Builder = _Builder  # public name for composing closed meshes outside kit (church.py)


def _sweep(b, rings, caps):
    """Skin a sequence of rings (equal length lists of 3D points). Each ring must be
    counter-clockwise seen from ahead (from the next ring). `caps` are index tuples into a
    ring giving convex pieces in ring order; the last ring gets them as is, the first reversed."""
    k = len(rings[0])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(k):
            j = (i + 1) % k
            b.face((r0[i], r0[j], r1[j], r1[i]))
    for cap in caps:
        b.face([rings[-1][i] for i in cap])
        b.face([rings[0][i] for i in reversed(cap)])


def _sub(a, c):
    return (a[0] - c[0], a[1] - c[1], a[2] - c[2])


def _add(a, c, s=1.0):
    return (a[0] + s * c[0], a[1] + s * c[1], a[2] + s * c[2])


def _cross(a, c):
    return (a[1] * c[2] - a[2] * c[1], a[2] * c[0] - a[0] * c[2], a[0] * c[1] - a[1] * c[0])


def _dot(a, c):
    return a[0] * c[0] + a[1] * c[1] + a[2] * c[2]


def _unit(a):
    ln = math.sqrt(_dot(a, a))
    return (a[0] / ln, a[1] / ln, a[2] / ln)


def _beam_rings(pts, side, width, down, up=0.0, floor=None):
    """Rectangular sections along a polyline `pts`, each [top_left, top_right, bottom_right,
    bottom_left]. `side` is a fixed unit vector perpendicular to the plane of the curve. The
    section spans width/2 each side of the curve, from `up` above it to `down` below it
    (measured perpendicular to the curve, in its plane). With `floor(x, y) -> z`, the top of a
    section is raised vertically until both top corners are at least at floor height; the
    corners keep their plan position, so the faces stay planar and the underside is unchanged."""
    n = len(pts)
    tangents = []
    for i in range(n):
        a, c = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
        tangents.append(_unit(_sub(c, a)))
    mid = n // 2
    sign = -1.0 if _cross(tangents[mid], side)[2] > 0 else 1.0
    rings = []
    for p, t in zip(pts, tangents):
        d = _unit(_cross(t, side))
        d = (d[0] * sign, d[1] * sign, d[2] * sign)  # "down" in the curve plane
        top, bot = _add(p, d, -up), _add(p, d, down)
        tl, tr = _add(top, side, -width / 2), _add(top, side, width / 2)
        if floor is not None:
            lift = max(0.0, floor(tl[0], tl[1]) - tl[2], floor(tr[0], tr[1]) - tr[2])
            tl, tr = (tl[0], tl[1], tl[2] + lift), (tr[0], tr[1], tr[2] + lift)
        rings.append([tl, tr, _add(bot, side, width / 2), _add(bot, side, -width / 2)])
    return rings


def _beam(b, rings):
    """Sweep rings from _beam_rings, reversing each so it is counter-clockwise seen from ahead."""
    out = []
    for k, ring in enumerate(rings):
        a, c = rings[max(k - 1, 0)], rings[min(k + 1, len(rings) - 1)]
        ahead = _sub(_centre(c), _centre(a))
        nrm = _cross(_sub(ring[1], ring[0]), _sub(ring[2], ring[1]))
        out.append(list(reversed(ring)) if _dot(nrm, ahead) < 0 else list(ring))
    _sweep(b, out, [(0, 1, 2, 3)])


def _centre(ring):
    return tuple(sum(p[a] for p in ring) / len(ring) for a in range(3))


# --- arches ---

def arch_shape(kind, u):
    """Normalised arch height for u in [-1, 1]: 0 at |u| = 1, 1 at u = 0.
    round/circle: sqrt(1 - u^2). pointed: equilateral arch (each side an arc of radius equal
    to the span, centred on the opposite springing point), scaled to rise 1.
    rect: 1 across the whole span (a flat lintel; the jambs rise to it)."""
    if kind not in KINDS:
        raise ValueError(f"unknown arch kind {kind!r}")
    a = min(abs(u), 1.0)
    if kind in ("round", "circle"):
        return math.sqrt(max(0.0, 1.0 - a * a))
    if kind == "pointed":
        return math.sqrt(max(0.0, 4.0 - (1.0 + a) ** 2)) / SQRT3
    return 1.0


def default_rise(kind, span):
    if kind in ("round", "circle"):
        return span / 2
    if kind == "pointed":
        return span * SQRT3 / 2
    if kind == "rect":
        return 0.0
    raise ValueError(f"unknown arch kind {kind!r}")


def _unit_arch(kind, n):
    """n+1 points (u, h) with u from -1 to 1, h = arch_shape(kind, u), mirror symmetric.
    round/circle sample by angle (even spacing along the arc); pointed samples each side by
    angle and always includes the apex; rect is uniform."""
    if kind not in KINDS:
        raise ValueError(f"unknown arch kind {kind!r}")
    n = int(n)
    if n < 2:
        raise ValueError(f"an arch needs n >= 2 segments, got {n}")
    pts = [None] * (n + 1)
    if kind == "pointed":
        nl = (n + 1) // 2
        nr = n - nl
        for i in range(nl + 1):
            phi = (math.pi / 3) * i / nl
            pts[i] = (1.0 - 2.0 * math.cos(phi), 2.0 * math.sin(phi) / SQRT3)
        pts[nl] = (0.0, 1.0)
        for i in range(1, nr + 1):
            phi = (math.pi / 3) * (nr - i) / nr
            pts[nl + i] = (2.0 * math.cos(phi) - 1.0, 2.0 * math.sin(phi) / SQRT3)
        return pts
    for i in range(n // 2 + 1):
        if kind == "rect":
            pts[i] = (-1.0 + 2.0 * i / n, 1.0)
        else:
            th = math.pi * i / n
            pts[i] = (-math.cos(th), math.sin(th))
        pts[n - i] = (-pts[i][0] + 0.0, pts[i][1])
    if n % 2 == 0:
        pts[n // 2] = (0.0, pts[n // 2][1] if kind == "rect" else 1.0)
    pts[0] = (-1.0, pts[0][1] if kind == "rect" else 0.0)
    pts[n] = (1.0, pts[0][1])
    return pts


def arch_curve(kind, span, rise=None, n=16):
    """n+1 points (u, z) from u = -span/2 to span/2, z = rise * arch_shape(kind, 2u/span).
    Default rise: span/2 (round, circle), span*sqrt(3)/2 (pointed), 0 (rect)."""
    if rise is None:
        rise = default_rise(kind, span)
    h = span / 2
    return [(u * h, z * rise) for u, z in _unit_arch(kind, n)]


# --- simple solids ---

def box(x0, x1, y0, y1, z0, z1, material, tag=None):
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return Mesh(v, f, material, tag)


def lathe(profile, segments, material, center=(0, 0)):
    """Revolve a profile of (r, z) points about the vertical axis through `center`.
    List the profile so the solid lies to the left when walking along it in the (r, z) plane,
    e.g. bottom to top for an outer surface: [(0, 0), (r, 0), (r, h), (0, h)] is a closed
    cylinder. Points with r = 0 become single pole vertices."""
    if segments < 3:
        raise ValueError(f"lathe needs segments >= 3, got {segments}")
    cx, cy = center
    b = _Builder()
    angs = [2 * math.pi * i / segments for i in range(segments)]
    ring = [[(cx + r * math.cos(a), cy + r * math.sin(a), z) for a in angs] for r, z in profile]
    for j in range(len(profile) - 1):
        r0, r1 = ring[j], ring[j + 1]
        for i in range(segments):
            k = (i + 1) % segments
            b.face((r0[i], r0[k], r1[k], r1[i]))
    return b.mesh(material)


def gable_roof(x0, x1, y0, y1, z_eave, z_ridge, overhang, material, thickness=0.3):
    """Pitched roof slab, ridge along x at the middle of y0..y1. The top surface passes through
    the eave lines (y0 and y1 at z_eave) and the ridge (z_ridge); it overhangs by `overhang`
    beyond x0, x1 and (following the slope down) beyond y0, y1. `thickness` is vertical."""
    ym = (y0 + y1) / 2
    slope = (z_ridge - z_eave) / (ym - y0)
    ya, yb = y0 - overhang, y1 + overhang
    zl = z_eave - overhang * slope
    t = thickness
    section = [(ya, zl), (ya, zl - t), (ym, z_ridge - t), (yb, zl - t), (yb, zl), (ym, z_ridge)]
    xa, xb = x0 - overhang, x1 + overhang
    rings = [[(x, y, z) for y, z in section] for x in (xa, xb)]
    b = _Builder()
    _sweep(b, rings, [(0, 1, 2, 5), (2, 3, 4, 5)])
    return b.mesh(material)


def spire(half_width, height, material, sides=8):
    """Pyramid with a regular `sides`-gon base at z=0 centred on the origin, apex at `height`.
    half_width is the apothem (centre to the middle of a side); the first side faces +x, so a
    square (sides=4) spans exactly -half_width..half_width in x and y."""
    rad = half_width / math.cos(math.pi / sides)
    base = [(rad * math.cos(math.pi / sides + 2 * math.pi * k / sides),
             rad * math.sin(math.pi / sides + 2 * math.pi * k / sides), 0.0) for k in range(sides)]
    apex = (0.0, 0.0, float(height))
    b = _Builder()
    for k in range(sides):
        b.face((base[k], base[(k + 1) % sides], apex))
    b.face(list(reversed(base)))
    return b.mesh(material)


def compound_pier(core_r, shaft_r, height, material, shafts=4, segments=16):
    """A cylindrical core with `shafts` attached cylinders centred on its perimeter, the first
    toward +x (then counter-clockwise). Base at z=0, centred on the origin. Returns [core, *shafts]."""
    def cyl(r, c, seg):
        return lathe([(0, 0), (r, 0), (r, height), (0, height)], seg, material, center=c)
    out = [cyl(core_r, (0.0, 0.0), segments)]
    for k in range(shafts):
        a = 2 * math.pi * k / shafts
        out.append(cyl(shaft_r, (core_r * math.cos(a), core_r * math.sin(a)), max(8, segments // 2)))
    return out


# --- walls ---

@dataclass
class Opening:
    u0: float  # left edge along the wall (x)
    width: float
    sill: float  # bottom height (0 = door); ignored for circles
    spring: float  # springing height; for circles the centre height
    kind: str
    rise: float | None = None  # arch rise above spring (default per kind); circles use width/2
    splay: float = 0.0  # inward reveal splay on the front (y=0) face: widens left, right, sill & arch


WELD = 1e-6  # wall: x positions and heights closer than this are treated as equal


class _Hole:
    """Outline of one opening as piecewise linear bottom and top functions of x."""

    def __init__(self, op, n):
        if op.kind not in KINDS:
            raise ValueError(f"unknown opening kind {op.kind!r}")
        if op.width <= 0:
            raise ValueError(f"opening width must be positive: {op}")
        self.op = op
        self.a, self.b = op.u0, op.u0 + op.width
        mid = op.u0 + op.width / 2
        if op.kind == "circle":
            if n < 3:
                raise ValueError(f"a circle opening needs n >= 3, got {n}")
            r = op.width / 2
            c = arch_curve("round", op.width, r, n)
            self.xs = [mid + u for u, _ in c]
            self.top = [op.spring + z for _, z in c]
            self.bot = [op.spring - z for _, z in c]
            self.open_floor = False
        else:
            rise = default_rise(op.kind, op.width) if op.rise is None else op.rise
            if rise < 0:
                raise ValueError(f"opening rise must not be negative: {op}")
            if op.spring <= op.sill or op.sill < 0:
                raise ValueError(f"opening needs 0 <= sill < spring: {op}")
            c = arch_curve(op.kind, op.width, rise, 2 if op.kind == "rect" else n)
            self.xs = [mid + u for u, _ in c]
            self.top = [op.spring + z for _, z in c]
            self.bot = [float(op.sill)] * len(c)
            self.open_floor = op.sill == 0
        self.xs[0], self.xs[-1] = self.a, self.b
        if min(q - p for p, q in zip(self.xs, self.xs[1:])) <= WELD:
            raise ValueError(f"opening too narrow for n={n} samples: {op}")

    def covers(self, x0, x1):
        return self.a - WELD <= x0 and x1 <= self.b + WELD

    def at(self, x):
        """(bottom, top) at x, linear between samples."""
        xs = self.xs
        if x <= xs[0]:
            return self.bot[0], self.top[0]
        if x >= xs[-1]:
            return self.bot[-1], self.top[-1]
        i = bisect.bisect_right(xs, x) - 1
        t = (x - xs[i]) / (xs[i + 1] - xs[i])
        return (self.bot[i] + t * (self.bot[i + 1] - self.bot[i]),
                self.top[i] + t * (self.top[i + 1] - self.top[i]))


def _holes(length, height, openings, n):
    holes = [_Hole(op, n) for op in openings]
    for h in holes:
        if h.a <= WELD or h.b >= length - WELD:
            raise ValueError(f"opening must lie inside the wall length: {h.op}")
        if min(h.bot) < -1e-12 or (h.op.kind == "circle" and min(h.bot) <= WELD):
            raise ValueError(f"opening must lie above the floor: {h.op}")
        if max(h.top) >= height - WELD:
            raise ValueError(f"opening must stay below the wall top: {h.op}")
    for i, p in enumerate(holes):
        for q in holes[i + 1:]:
            lo, hi = max(p.a, q.a), min(p.b, q.b)
            if lo > hi + WELD:
                continue  # side by side with a clear gap
            # overlapping or closer than WELD in x: they must be clearly stacked
            xs = sorted({lo, hi, *[x for x in p.xs + q.xs if lo <= x <= hi]})
            pb, qb = [p.at(x) for x in xs], [q.at(x) for x in xs]
            below = all(a[1] < c[0] - WELD for a, c in zip(pb, qb))
            above = all(c[1] < a[0] - WELD for a, c in zip(pb, qb))
            if not (below or above):
                raise ValueError(f"openings overlap: {p.op} and {q.op}")
    return holes


def _splay_op(op):
    """Return the front-face (y=0) opening widened by op.splay on all sides (left, right, sill, arch)."""
    s = op.splay
    if s <= 0:
        return op
    if op.kind == "circle" or op.sill == 0:
        raise ValueError(f"splay is supported only for raised non-circle windows: {op}")
    rise = (default_rise(op.kind, op.width) if op.rise is None else op.rise) + s
    return Opening(op.u0 - s, op.width + 2 * s, op.sill - s, op.spring, op.kind, rise=rise, splay=0.0)


def _wall_face_polys(length, height, holes):
    """Slice one wall face (x in [0, length], z in [0, height]) around `holes`.
    Returns (polys, bottom_spans, cut)."""
    xs = sorted({0.0, float(length), *[x for h in holes for x in h.xs]})
    cut = [xs[0]]
    for x in xs[1:]:
        if x - cut[-1] > WELD:
            cut.append(x)
    cut[-1] = float(length)

    def events(x):
        ev = set()
        for h in holes:
            if h.a - WELD <= x <= h.b + WELD:
                ev.update(h.at(x))
        return ev

    ev_at = [events(x) for x in cut]
    polys = []
    bottom_spans = []
    for k in range(len(cut) - 1):
        xa, xb = cut[k], cut[k + 1]
        xm = (xa + xb) / 2
        active = sorted((h for h in holes if h.covers(xa, xb)), key=lambda h: h.at(xm)[0])
        if not (active and active[0].open_floor):
            bottom_spans.append((xa, xb))
        lo_a, lo_b = 0.0, 0.0
        bands = []
        for h in active:
            (ba, ta), (bb, tb) = h.at(xa), h.at(xb)
            bands.append((lo_a, lo_b, ba, bb))
            lo_a, lo_b = ta, tb
        bands.append((lo_a, lo_b, float(height), float(height)))
        for la, lb, ha, hb in bands:
            if ha - la <= WELD and hb - lb <= WELD:
                continue
            right = sorted(z for z in ev_at[k + 1] if lb + WELD < z < hb - WELD)
            left = sorted((z for z in ev_at[k] if la + WELD < z < ha - WELD), reverse=True)
            polys.append([(xa, la), (xb, lb)] + [(xb, z) for z in right] + [(xb, hb), (xa, ha)] + [(xa, z) for z in left])
    return polys, bottom_spans, cut


def wall(length, height, thickness, openings, material, n=12):
    """Solid wall in x [0, length], y [0, thickness], z [0, height]; front face at y=0 (normal -y).
    Openings are cut through with reveals (jambs, sill, soffit) facing into the opening.
    Openings with `splay > 0` widen toward the front face (y=0) with planar splayed reveals.
    Openings may share an x range (a rose above a portal) but must not overlap in area, touch
    each other or the wall edges. Doors (sill 0) leave the bottom open."""
    back_holes = _holes(length, height, openings, n)
    has_splay = any(op.splay > 0 for op in openings)
    front_holes = _holes(length, height, [_splay_op(op) for op in openings], n) if has_splay else back_holes

    front_polys, f_bottom, f_cut = _wall_face_polys(length, height, front_holes)
    if has_splay:
        back_polys, b_bottom, b_cut = _wall_face_polys(length, height, back_holes)
    else:
        back_polys, b_bottom, b_cut = front_polys, f_bottom, f_cut

    b = _Builder()
    t = float(thickness)
    for poly in front_polys:
        b.face([(x, 0.0, z) for x, z in poly])
    for poly in back_polys:
        b.face([(x, t, z) for x, z in reversed(poly)])

    # reveals: connect front_hole (y=0) to back_hole (y=t)
    for fh, bh in zip(front_holes, back_holes):
        if fh is bh:
            inner = [x for x in f_cut if fh.a - WELD <= x <= fh.b + WELD]
            bot = [(x, fh.at(x)[0]) for x in inner]
            top = [(x, fh.at(x)[1]) for x in reversed(inner)]
            ring = bot + top
            m = len(ring)
            for i in range(m):
                p, q = ring[i], ring[(i + 1) % m]
                if fh.open_floor and p[1] == 0 and q[1] == 0:
                    continue
                b.face(((p[0], 0.0, p[1]), (q[0], 0.0, q[1]), (q[0], t, q[1]), (p[0], t, p[1])))
        else:
            # Splayed opening: sill, right jamb, arch soffit segments, left jamb (all strictly planar)
            f_in = [x for x in f_cut if fh.a - WELD <= x <= fh.b + WELD]
            b_in = [x for x in b_cut if bh.a - WELD <= x <= bh.b + WELD]
            if not fh.open_floor:
                sill_poly = [(x, 0.0, fh.at(x)[0]) for x in f_in] + [(x, t, bh.at(x)[0]) for x in reversed(b_in)]
                b.face(sill_poly)
            # Right jamb (x = fh.b -> bh.b)
            b.face(((fh.b, 0.0, fh.bot[-1]), (fh.b, 0.0, fh.top[-1]),
                    (bh.b, t, bh.top[-1]), (bh.b, t, bh.bot[-1])))
            # Arch soffit: segment by segment (matching sample angles -> strictly parallel & planar)
            for j in range(len(fh.xs) - 1, 0, -1):
                fx0, fx1 = fh.xs[j - 1], fh.xs[j]
                bx0, bx1 = bh.xs[j - 1], bh.xs[j]
                f_seg = [x for x in f_in if fx0 - WELD <= x <= fx1 + WELD]
                b_seg = [x for x in b_in if bx0 - WELD <= x <= bx1 + WELD]
                poly = [(x, 0.0, fh.at(x)[1]) for x in reversed(f_seg)] + [(x, t, bh.at(x)[1]) for x in b_seg]
                b.face(poly)
            # Left jamb (x = fh.a -> bh.a)
            b.face(((fh.a, 0.0, fh.top[0]), (fh.a, 0.0, fh.bot[0]),
                    (bh.a, t, bh.bot[0]), (bh.a, t, bh.top[0])))

    # top, bottom and ends
    H = float(height)
    L = float(length)
    if not has_splay:
        for xa, xb in zip(f_cut, f_cut[1:]):
            b.face(((xa, 0.0, H), (xb, 0.0, H), (xb, t, H), (xa, t, H)))
        for xa, xb in f_bottom:
            b.face(((xa, 0.0, 0.0), (xa, t, 0.0), (xb, t, 0.0), (xb, 0.0, 0.0)))
    else:
        b.face([(x, 0.0, H) for x in f_cut] + [(x, t, H) for x in reversed(b_cut)])
        # Merge contiguous bottom spans (doors are unsplayed so intervals match on front & back)
        spans = []
        for xa, xb in f_bottom:
            if spans and abs(spans[-1][1] - xa) <= WELD:
                spans[-1] = (spans[-1][0], xb)
            else:
                spans.append((xa, xb))
        for xa, xb in spans:
            f_s = [x for x in f_cut if xa - WELD <= x <= xb + WELD]
            b_s = [x for x in b_cut if xa - WELD <= x <= xb + WELD]
            b.face([(x, 0.0, 0.0) for x in reversed(f_s)] + [(x, t, 0.0) for x in b_s])
    b.face(((0.0, 0.0, 0.0), (0.0, 0.0, H), (0.0, t, H), (0.0, t, 0.0)))
    b.face(((L, 0.0, 0.0), (L, t, 0.0), (L, t, H), (L, 0.0, H)))
    return b.mesh(material)


def wall_footprint(length, thickness, openings):
    """Footprint boxes (x0, x1, y0, y1) of the wall minus openings whose sill == 0 (doors).
    Circles never split the footprint."""
    doors = sorted((op for op in openings if op.kind != "circle" and op.sill == 0), key=lambda o: o.u0)
    out, x = [], 0
    for op in doors:
        if op.u0 > x:
            out.append((x, op.u0, 0, thickness))
        x = op.u0 + op.width
    if length > x:
        out.append((x, length, 0, thickness))
    return out


# --- vaults ---

def _vault_kind(kind):
    if kind not in ("round", "pointed"):
        raise ValueError(f"vaults support round and pointed, not {kind!r}")


def _offset_arch(kind, span, t, n):
    """Points (y, z) of an arch of the given span offset outward by t (exact for the
    default-rise round and pointed arches), from left springing to right."""
    if kind == "round":
        r = span / 2 + t
        return [(u * r, z * r) for u, z in _unit_arch("round", n)]
    nl = (n + 1) // 2
    nr = n - nl
    big = span + t
    phimax = math.acos((span / 2) / big)
    pts = []
    for i in range(nl + 1):
        phi = phimax * i / nl
        pts.append((span / 2 - big * math.cos(phi), big * math.sin(phi)))
    pts[-1] = (0.0, pts[-1][1])
    for i in range(1, nr + 1):
        phi = phimax * (nr - i) / nr
        pts.append((big * math.cos(phi) - span / 2, big * math.sin(phi)))
    return pts


def barrel_vault(span, length, thickness, kind, material, n=24):
    """Barrel vault with its axis along x from 0 to length, centred on y=0, springing at z=0.
    Intrados is arch_curve(kind, span) (default rise); the shell is `thickness` thick, measured
    normal to the intrados, so the outside spans y -span/2-thickness .. span/2+thickness."""
    _vault_kind(kind)
    inner = arch_curve(kind, span, n=n)
    outer = _offset_arch(kind, span, thickness, n)
    section = inner + list(reversed(outer))
    k = n + 1
    caps = [(i, i + 1, 2 * k - 2 - i, 2 * k - 1 - i) for i in range(n)]
    rings = [[(x, y, z) for y, z in section] for x in (0.0, float(length))]
    b = _Builder()
    _sweep(b, rings, caps)
    return b.mesh(material)


def cross_vault_z(x, y, span_y, length_x, rise, kind):
    """Intrados height of cross_vault at (x, y)."""
    return rise * max(arch_shape(kind, 2 * y / span_y), arch_shape(kind, 2 * x / length_x - 1))


SHELL_T = 0.4  # cross vault shell thickness (vertical)
RIB_MARGIN = 0.02  # rib top corners sit at least this far above the vault web


def _cross_vault_grid(span_y, length_x, rise, kind, n):
    """Even n and the intrados grid I[i][j] = (x_i, y_j, z): the same normalised samples on both
    axes, so the groins (plan diagonals) pass through grid points (i, i) and (i, n - i)."""
    _vault_kind(kind)
    n = int(n) + (int(n) % 2)
    us = [u for u, _ in _unit_arch(kind, n)]
    X = [length_x * (u + 1) / 2 for u in us]
    Y = [span_y / 2 * u for u in us]
    X[0], X[-1], Y[0], Y[-1] = 0.0, float(length_x), -span_y / 2, span_y / 2
    A = [arch_shape(kind, u) for u in us]
    return n, [[(X[i], Y[j], rise * max(A[i], A[j])) for j in range(n + 1)] for i in range(n + 1)]


def _cross_vault_rib_rings(span_y, length_x, rise, kind, n, width, depth):
    """Ring lists for the two diagonal ribs and the transverse rib at x=0 (see cross_vault)."""
    n, I = _cross_vault_grid(span_y, length_x, rise, kind, n)

    def web(x, y):
        x = min(max(x, 0.0), float(length_x))
        y = min(max(y, -span_y / 2), span_y / 2)
        return cross_vault_z(x, y, span_y, length_x, rise, kind) + RIB_MARGIN

    diag = _unit((length_x, span_y, 0.0))
    anti = _unit((length_x, -span_y, 0.0))
    up = SHELL_T / 2
    return [
        _beam_rings([I[i][i] for i in range(n + 1)], (-diag[1], diag[0], 0.0), width, depth, up, web),
        _beam_rings([I[i][n - i] for i in range(n + 1)], (-anti[1], anti[0], 0.0), width, depth, up, web),
        _beam_rings([I[0][j] for j in range(n + 1)], (1.0, 0.0, 0.0), width, depth, up, web),
    ]


def cross_vault(span_y, length_x, rise, kind, material, n=16, rib=None):
    """Groin (cross) vault bay over x [0, length_x], y [-span_y/2, span_y/2], springing at z=0.
    Intrados z = rise * max(arch_shape(kind, 2y/span_y), arch_shape(kind, 2x/length_x - 1));
    the shell is 0.4 m thick upward. The grid uses the same normalised samples on both axes so
    the groins (the plan diagonals) are mesh edges; n is rounded up to even.
    With rib = (width, depth, material), returns [shell, ribs]: ribs along both groins and one
    transverse rib at x=0 (centred on x=0, so it straddles the bay boundary). Each rib's
    underside hangs `depth` below its curve (perpendicular to it). Its top reaches 0.2 m up
    into the shell and is raised further where needed so both top corners clear the web
    (the web rises steeply beside the lower groin), so there is no slit between rib and web.
    Near the springing the raised tops can stand above the extrados; keep them under a roof."""
    n, I = _cross_vault_grid(span_y, length_x, rise, kind, n)
    E = [[(x, y, z + SHELL_T) for x, y, z in row] for row in I]
    b = _Builder()
    half = n // 2
    for i in range(n):
        for j in range(n):
            a, c, d, e = (i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)
            if i == j or i + j == n - 1:
                if (i < half) == (j < half):
                    tris = [(a, c, d), (a, d, e)]
                else:
                    tris = [(a, c, e), (c, d, e)]
            else:
                tris = [(a, c, d, e)]
            for tri in tris:
                b.face([I[p][q] for p, q in tri])
                b.face([E[p][q] for p, q in reversed(tri)])
    for i in range(n):
        b.face((I[i][0], I[i + 1][0], E[i + 1][0], E[i][0]))
        b.face((I[i + 1][n], I[i][n], E[i][n], E[i + 1][n]))
    for j in range(n):
        b.face((I[0][j + 1], I[0][j], E[0][j], E[0][j + 1]))
        b.face((I[n][j], I[n][j + 1], E[n][j + 1], E[n][j]))
    shell = b.mesh(material)
    if rib is None:
        return [shell]
    width, depth, rib_material = rib
    rb = _Builder()
    for rings in _cross_vault_rib_rings(span_y, length_x, rise, kind, n, width, depth):
        _beam(rb, rings)
    return [shell, rb.mesh(rib_material)]


def _apse_frame(radius, facets):
    """Per facet k (counter-clockwise from the one starting at angle -90 degrees): outward unit
    normal n, unit tangent t (counter-clockwise), apothem a and half facet width h."""
    if int(facets) != facets or facets < 2:
        raise ValueError(f"an apse vault needs facets >= 2, got {facets}")
    half = math.pi / (2 * facets)
    a, h = radius * math.cos(half), radius * math.sin(half)
    out = []
    for k in range(int(facets)):
        th = -math.pi / 2 + (2 * k + 1) * half
        out.append(((math.cos(th), math.sin(th)), (-math.sin(th), math.cos(th))))
    return out, a, h


def _apse_sector(x, y, facets):
    th = math.atan2(y, x)
    k = int(math.floor((th + math.pi / 2) / (math.pi / facets)))
    return min(max(k, 0), int(facets) - 1)


def apse_polygon_distance(x, y, radius, facets):
    """Distance from the apse centre along the outward normal of the facet whose sector holds (x, y);
    the facet inner faces lie at the apothem radius * cos(90 / facets degrees)."""
    frame, _, _ = _apse_frame(radius, facets)
    n, _ = frame[_apse_sector(x, y, facets)]
    return x * n[0] + y * n[1]


def apse_vault_z(x, y, radius, facets, rise, kind):
    """Intrados height of apse_vault at (x, y). In the sector of facet k, with u = d / a (d the
    distance along the facet normal, a the apothem) and s = lateral offset / (u h) (h the half facet
    width; s = -1 and 1 on the rays through the polygon vertices), the height is
    rise * (A(u) + A(s) - A(u) A(s)), A = arch_shape(kind, .): the wall arch A(s) over each facet,
    the rib profile A(u) along every vertex ray, a level ridge at the crown height along each facet's
    midline. Points outside the polygon are clamped to it."""
    _vault_kind(kind)
    frame, a, h = _apse_frame(radius, facets)
    (n, t) = frame[_apse_sector(x, y, facets)]
    u = min(max((x * n[0] + y * n[1]) / a, 0.0), 1.0)
    s = 0.0 if u <= 0 else min(max((x * t[0] + y * t[1]) / (u * h), -1.0), 1.0)
    au, as_ = arch_shape(kind, u), arch_shape(kind, s)
    return rise * (au + as_ - au * as_)


def _apse_grid(radius, facets, rise, kind, n):
    """Even n; u samples (n/2 + 1, from the centre to the wall) and columns of plan points per u: for
    each facet n + 1 lateral samples (the arch samples of _unit_arch), shared on the vertex rays.
    Returns (us, I) with I[i][c] = (x, y, z) on the intrados."""
    _vault_kind(kind)
    n = int(n) + (int(n) % 2)
    frame, a, h = _apse_frame(radius, facets)
    ss = [u for u, _ in _unit_arch(kind, n)]
    ss[0], ss[-1] = -1.0, 1.0
    us = [abs(v) + 0.0 for v in ss[n // 2:]]
    us[0], us[-1] = 0.0, 1.0
    F = int(facets)
    verts = [(radius * math.cos(-math.pi / 2 + math.pi * k / F), radius * math.sin(-math.pi / 2 + math.pi * k / F))
             for k in range(F + 1)]
    verts[0], verts[-1] = (0.0, -float(radius)), (0.0, float(radius))
    cols = []  # (facet, s) per column
    for k in range(F):
        for j in range(n + (1 if k == F - 1 else 0)):
            cols.append((k, ss[j]))
    I = []
    for u in us:
        au = arch_shape(kind, u)
        row = []
        for c, (k, s) in enumerate(cols):
            if s == -1.0:
                px, py = u * verts[k][0], u * verts[k][1]
            elif s == 1.0:
                px, py = u * verts[k + 1][0], u * verts[k + 1][1]
            else:
                (nx, ny), (tx, ty) = frame[k]
                px, py = u * (a * nx + s * h * tx), u * (a * ny + s * h * ty)
            as_ = arch_shape(kind, s)
            row.append((px + 0.0, py + 0.0, rise * (au + as_ - au * as_)))
        I.append(row)
    return us, I, verts


def _apse_rib_rings(radius, facets, rise, kind, n, width, depth):
    """Ring lists for the ribs along the facets + 1 vertex rays, from the wall to the crown."""
    us, I, verts = _apse_grid(radius, facets, rise, kind, n)
    F = int(facets)

    def web(x, y):
        return apse_vault_z(x, y, radius, facets, rise, kind) + RIB_MARGIN

    out = []
    for k in range(F + 1):
        vx, vy = verts[k]
        pts = [(u * vx + 0.0, u * vy + 0.0, rise * arch_shape(kind, u)) for u in reversed(us)]
        side = _unit((-vy, vx, 0.0))
        out.append(_beam_rings(pts, side, width, depth, SHELL_T / 2, web))
    return out


def apse_vault(radius, facets, rise, kind, material, n=12, rib=None, thickness=SHELL_T):
    """Rib vault over a half polygon apse: `facets` facets over the half turn x >= 0, polygon vertices
    on `radius` at angles -90 + 180 k / facets degrees, open toward -x along x = 0, springing at
    z = 0, crown `rise` at the centre (see apse_vault_z). The shell is `thickness` thick upward;
    its outer edge lies on the facet planes, so facet walls whose inner faces are those planes
    never cut into it. At x = 0 the profile is the transverse arch of a cross_vault of span
    2 * radius and the same rise, so it closes a nave of that width.
    With rib = (width, depth, material), returns [shell, ribs]: ribs along every vertex ray (the
    groins between facets), raised to clear the web as in cross_vault."""
    _vault_kind(kind)
    us, I, _ = _apse_grid(radius, facets, rise, kind, n)
    E = [[(x, y, z + thickness) for x, y, z in row] for row in I]
    b = _Builder()
    m, J = len(us) - 1, len(I[0]) - 1
    for i in range(m):
        for j in range(J):
            a_, c, d, e = (i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)
            for tri in ((a_, c, d), (a_, d, e)):  # intrados: counter-clockwise seen from below
                b.face([I[p][q] for p, q in tri])
                b.face([E[p][q] for p, q in reversed(tri)])
    for j in range(J):  # against the facet walls
        b.face((I[m][j], I[m][j + 1], E[m][j + 1], E[m][j]))
    for i in range(m):  # the open side along x = 0
        b.face((I[i][0], I[i + 1][0], E[i + 1][0], E[i][0]))
        b.face((I[i + 1][J], I[i][J], E[i][J], E[i + 1][J]))
    shell = b.mesh(material)
    if rib is None:
        return [shell]
    width, depth, rib_material = rib
    rb = _Builder()
    for rings in _apse_rib_rings(radius, facets, rise, kind, n, width, depth):
        _beam(rb, rings)
    return [shell, rb.mesh(rib_material)]


def half_dome(radius, material, n=16, thickness=0.4):
    """Quarter sphere (the semi-dome of an apse): centre at the origin, springing at z=0,
    covering x >= 0 and open toward -x. `radius` is the outer radius, so the bounds are
    x [0, r], y [-r, r], z [0, r]; the inner surface has radius - thickness.
    n is the number of segments around (rounded up to even); n/2 from springing to crown."""
    n = int(n) + (int(n) % 2)
    m = max(2, n // 2)
    ri = radius - thickness
    ths = [-math.pi / 2 + math.pi * i / n for i in range(n + 1)]
    phs = [math.pi / 2 * j / m for j in range(m + 1)]

    def p(r, i, j):
        th, ph = ths[i], phs[j]
        if j == m:
            return (0.0, 0.0, float(r))
        x = 0.0 if i in (0, n) else r * math.cos(ph) * math.cos(th)
        y = r * math.cos(ph) * math.sin(th)
        z = 0.0 if j == 0 else r * math.sin(ph)
        if i == n // 2 and j == 0:
            x, y = float(r), 0.0
        return (x, y, z)

    b = _Builder()
    for i in range(n):
        for j in range(m):
            b.face((p(radius, i, j), p(radius, i + 1, j), p(radius, i + 1, j + 1), p(radius, i, j + 1)))
            b.face((p(ri, i, j + 1), p(ri, i + 1, j + 1), p(ri, i + 1, j), p(ri, i, j)))
        b.face((p(radius, i, 0), p(ri, i, 0), p(ri, i + 1, 0), p(radius, i + 1, 0)))
    for j in range(m):
        b.face((p(radius, n, j), p(ri, n, j), p(ri, n, j + 1), p(radius, n, j + 1)))
        b.face((p(radius, 0, j), p(radius, 0, j + 1), p(ri, 0, j + 1), p(ri, 0, j)))
    return b.mesh(material)


def arc_beam(p0, p1, rise, width, depth, material, n=12):
    """Beam along the quadratic Bezier from p0 to p1 whose control point is the midpoint raised
    by `rise` (a flying buttress arch). The curve is the centre of the beam's top face; the beam
    is `width` wide (horizontally, across the curve's vertical plane) and hangs `depth` below
    the curve, perpendicular to it."""
    c = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (p0[2] + p1[2]) / 2 + rise)
    pts = []
    for i in range(n + 1):
        t = i / n
        w0, w1, w2 = (1 - t) ** 2, 2 * (1 - t) * t, t * t
        pts.append(tuple(w0 * p0[a] + w1 * c[a] + w2 * p1[a] for a in range(3)))
    pts[0], pts[-1] = tuple(map(float, p0)), tuple(map(float, p1))
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    side = (1.0, 0.0, 0.0) if abs(dx) + abs(dy) < 1e-12 else _unit((-dy, dx, 0.0))
    b = _Builder()
    _beam(b, _beam_rings(pts, side, width, depth))
    return b.mesh(material)


# --- columns, tapered blocks, sloped slabs, pierced slabs (Early Christian and later) ---

def tapered_block(w0, d0, w1, d1, height, material):
    """Block centred on the origin from a w0 x d0 rectangle at z = 0 to a w1 x d1 rectangle at
    `height` (w along x, d along y): an impost block (pulvino) when the top is the wider one, a
    plain block when both are equal. The side faces are planar trapezoids."""
    if min(w0, d0, w1, d1, height) <= 0:
        raise ValueError(f"tapered_block needs positive sizes, got {(w0, d0, w1, d1, height)}")
    v = [(sx * w / 2, sy * d / 2, z) for z, w, d in ((0.0, w0, d0), (float(height), w1, d1))
         for sy in (-1, 1) for sx in (-1, 1)]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return Mesh(v, f, material)


def column_parts(shaft_r, shaft_h, plinth=None, base_h=None, capital_h=None, abacus=None, taper=0.88):
    """Heights and sizes of a `column`, from the bottom: (plinth side, plinth height, base height,
    shaft height, capital height, abacus side, abacus height). Defaults scale with the shaft radius r:
    plinth 2.8 r square and 0.8 r high, base 0.7 r, capital 1.8 r, abacus 3 r square and 0.35 r."""
    r = float(shaft_r)
    ps, ph = plinth if plinth is not None else (2.8 * r, 0.8 * r)
    bh = 0.7 * r if base_h is None else base_h
    ch = 1.8 * r if capital_h is None else capital_h
    asd, ah = abacus if abacus is not None else (3.0 * r, 0.35 * r)
    if min(r, shaft_h, ps, ph, bh, ch, asd, ah) <= 0 or not 0 < taper <= 1:
        raise ValueError("column: sizes must be positive and 0 < taper <= 1")
    if ps < 2.5 * r or asd < 2 * 1.6 * taper * r:
        raise ValueError("column: plinth or abacus narrower than the base or capital")
    return ps, ph, bh, float(shaft_h), ch, asd, ah


def column_height(shaft_r, shaft_h, **kw):
    """Total height of `column(shaft_r, shaft_h, **kw)` (floor to the abacus top)."""
    ps, ph, bh, sh, ch, asd, ah = column_parts(shaft_r, shaft_h, **kw)
    return ph + bh + sh + ch + ah


def column(shaft_r, shaft_h, material, segments=12, taper=0.88, **kw):
    """Classical column standing on z = 0, centred on the origin, as one mesh of closed pieces (not
    welded): a square plinth; a turned base (a torus-like roll and a fillet up to the shaft); a shaft
    of radius shaft_r tapering to taper * shaft_r at the top; a bell capital (simplified Corinthian or
    Ionic block: a necking ring, then a bell flaring toward the abacus corners); a square abacus.
    Sizes as in column_parts; the top is column_height(...)."""
    ps, ph, bh, sh, ch, asd, ah = column_parts(shaft_r, shaft_h, taper=taper, **kw)
    r = float(shaft_r)
    rt = taper * r
    z0 = ph
    z1 = z0 + bh
    z2 = z1 + sh
    z3 = z2 + ch
    parts = [box(-ps / 2, ps / 2, -ps / 2, ps / 2, 0.0, ph, material)]
    parts.append(lathe([(0, z0), (1.25 * r, z0), (1.25 * r, z0 + 0.3 * bh), (1.12 * r, z0 + 0.7 * bh),
                        (r, z1), (0, z1)], segments, material))
    parts.append(lathe([(0, z1), (r, z1), (rt, z2), (0, z2)], segments, material))
    parts.append(lathe([(0, z2), (1.1 * rt, z2), (1.1 * rt, z2 + 0.1 * ch), (rt, z2 + 0.16 * ch),
                        (1.3 * rt, z2 + 0.65 * ch), (1.6 * rt, z3), (0, z3)], segments, material))
    parts.append(box(-asd / 2, asd / 2, -asd / 2, asd / 2, z3, z3 + ah, material))
    verts, faces = [], []
    for m in parts:
        base = len(verts)
        verts.extend(m.verts)
        faces.extend(tuple(i + base for i in f) for f in m.faces)
    return Mesh(verts, faces, material)


def clip_convex(poly, a, b, c):
    """The part of a convex polygon (list of (x, y)) where a*x + b*y <= c (Sutherland-Hodgman)."""
    out = []
    n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        fp, fq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if fp <= 0:
            out.append(p)
        if (fp < 0 < fq) or (fq < 0 < fp):
            t = fp / (fp - fq)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    clean = []
    for p in out:
        if not clean or math.dist(p, clean[-1]) > 1e-9:
            clean.append(p)
    if len(clean) > 1 and math.dist(clean[0], clean[-1]) <= 1e-9:
        clean.pop()
    return clean


def sloped_slab(poly, plane, thickness, material):
    """Slab over a convex plan polygon (list of (x, y), either winding) whose top lies on the plane
    z = a*x + b*y + c (plane = (a, b, c)) and whose bottom is `thickness` lower (vertical thickness);
    the sides are vertical. Two such slabs over polygons that share an edge along the line where
    their planes meet join without a step: the valley of two lean-to roofs (an atrium corner)."""
    if len(poly) < 3 or thickness <= 0:
        raise ValueError("sloped_slab needs a polygon of 3 or more points and a positive thickness")
    a, b, c = plane
    area2 = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))
    pts = list(poly) if area2 > 0 else list(reversed(poly))
    top = [(x, y, a * x + b * y + c) for x, y in pts]
    bot = [(x, y, z - thickness) for x, y, z in top]
    bl = _Builder()
    bl.face(top)
    bl.face(list(reversed(bot)))
    k = len(pts)
    for i in range(k):
        j = (i + 1) % k
        bl.face((bot[i], bot[j], top[j], top[i]))
    return bl.mesh(material)


def grille_cells(op, pitch, hole, margin):
    """The square holes of a pierced window slab (transenna) for the opening `op`: columns of side
    `hole` on a `pitch` grid, centred across the opening and at least `margin` inside its jambs;
    rows from `margin` above the sill up to `margin` below the top of its head. Returns
    (columns, rows): the left u and the bottom z of each, in the opening's own (u, z) frame. Holes
    in the head are partly hidden by the arch of the opening, as in a slab set behind it."""
    if hole <= 0 or pitch <= hole or margin < 0:
        raise ValueError(f"grille_cells: need 0 < hole < pitch and margin >= 0, got {hole}, {pitch}, {margin}")
    if op.kind == "circle":
        raise ValueError("grille_cells: circle openings are not supported")
    inner = op.width - 2 * margin
    if inner < hole:
        return [], []
    top = op.spring + (default_rise(op.kind, op.width) if op.rise is None else op.rise)
    n = int((inner - hole) // pitch + 1e-9) + 1
    first = op.u0 + op.width / 2 - ((n - 1) * pitch + hole) / 2
    cols = [first + i * pitch for i in range(n)]
    rows = []
    z = op.sill + margin
    while z + hole <= top - margin + 1e-9:
        rows.append(z)
        z += pitch
    return cols, rows


def grille(op, thickness, pitch, hole, material, embed=0.1):
    """Pierced slab (transenna) for the opening `op` of a wall, in the wall's local frame (u along
    the wall, y from 0 to `thickness`, z up), as a lattice of crossing bars: the bars between the
    grille_cells (margin = pitch - hole, the width of a bar) run the full height and width of the
    opening's bounding rectangle plus `embed` on every side, a border meant to be buried in the
    masonry round the opening. A grid of square holes in a slab and a lattice of bars of the bar
    width look the same, and the bars cost far fewer faces. Returns (mesh of closed bars, (cols, rows))."""
    bar = pitch - hole
    cols, rows = grille_cells(op, pitch, hole, bar)
    if not cols or not rows:
        raise ValueError(f"grille: opening too small for one hole: {op}")
    top = op.spring + (default_rise(op.kind, op.width) if op.rise is None else op.rise)
    u0, u1 = op.u0 - embed, op.u0 + op.width + embed
    z0, z1 = op.sill - embed, top + embed
    t = float(thickness)
    us = [u0] + [x for c in cols for x in (c, c + hole)] + [u1]
    zs = [z0] + [z for r in rows for z in (r, r + hole)] + [z1]
    parts = [box(a, b, 0.0, t, z0, z1, material) for a, b in zip(us[::2], us[1::2])]
    parts += [box(u0, u1, 0.0, t, a, b, material) for a, b in zip(zs[::2], zs[1::2])]
    verts, faces = [], []
    for m in parts:
        base = len(verts)
        verts.extend(m.verts)
        faces.extend(tuple(i + base for i in f) for f in m.faces)
    return Mesh(verts, faces, material), (cols, rows)
