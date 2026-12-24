"""Paint and facing laid on a church's inside walls from one atlas image: `Atlas` holds the image's
regions, `Wall` says what is on one surface, `Atlas.paint` puts it there.

`paint` replaces the wall faces themselves: each is cut along the layout's lines and takes uvs into the
atlas, so no panel stands in front of a wall (nothing coplanar, nothing baked black behind it).
Used by rus_frescoes.py (Rus'), byzantine_mosaics.py and others. Pure Python: tools/murals.py imports the
layouts too.
"""
from __future__ import annotations

import hashlib
import json
import math

import geom
import kit
from geom import Mesh


class Atlas:
    """One image of drawn and photographed wall surfaces.
    regions: name -> (x, y, w, h) px, row 0 at the top, `pad` px included on each side (they repeat the
    region's edge, so filtering never reaches a neighbour); tiles: name -> (width, height) in metres of the
    regions that repeat along u; `ground`: the tile that fills what nothing else covers (it repeats both ways).
    `others`: further atlases whose regions the same walls may show (one mesh per material then)."""

    def __init__(self, material, image, size, pad, regions, tiles, ground="ground", others=()):
        self.material, self.image, self.size, self.pad = material, image, size, pad
        self.regions, self.tiles, self.ground, self.others = regions, tiles, ground, tuple(others)
        for a in self.others:
            assert not set(a.regions) & set(regions), "two atlases share a region name"

    def of(self, name):
        """The atlas that holds a region (this one or one of the others)."""
        return self if name in self.regions else next(a for a in self.others if name in a.regions)

    def layout_hash(self, version, sources, **more):
        """Hash of the layout, the photographs and the painter's version (assets/murals/<church>.json)."""
        blob = json.dumps({"size": self.size, "pad": self.pad, "regions": self.regions, "tiles": self.tiles,
                           "sources": sources, "painter": version, **more}, sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()

    def region_uv(self, name, s, t):
        """Atlas uv (v up) of the point s (0 left .. 1 right), t (0 bottom .. 1 top) of a region."""
        x, y, w, h = self.regions[name]
        px = x + self.pad + s * (w - 2 * self.pad)
        py = y + self.pad + (1 - t) * (h - 2 * self.pad)
        return (px / self.size[0], 1 - py / self.size[1])

    def aspect(self, name):
        _, _, w, h = self.regions[name]
        return (w - 2 * self.pad) / (h - 2 * self.pad)

    def floor(self, name, x0, x1, y0, y1, z0, z1, tag=None):
        """A thin floor piece whose top shows a region once, its left edge on the west; the sides take its edge."""
        b = kit._Builder()
        lo = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
        hi = [(x, y, z1) for x, y, _ in lo]
        edge = self.region_uv(name, 0.0, 0.0)
        b.face(hi)
        uvs = [[self.region_uv(name, *st) for st in ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))]]
        b.face(lo[::-1])
        for k in range(4):
            j = (k + 1) % 4
            b.face((lo[k], lo[j], hi[j], hi[k]))
        uvs += [[edge] * 4] * 5
        m = b.mesh(self.material)
        return Mesh(m.verts, m.faces, self.material, tag, uvs)

    def wall(self, ground=None):
        return Wall(self, ground)

    def paint(self, meshes, source, classify):
        return paint(meshes, source, classify)

    def board(self, name, y_n, y_s, z0, z1, x0, x1, part=(0.0, 1.0), repeat=1, tag=None):
        """A board x0..x1 deep whose west face shows a region (its fractions `part` across), y_n (left, as
        seen from the nave) to y_s, `repeat` times side by side; its other faces take the region's edge."""
        b = kit._Builder()
        ys = [y_n + (y_s - y_n) * k / repeat for k in range(repeat + 1)]
        ring = [(x0, z0), (x0, z1), (x1, z1), (x1, z0)]
        uvs = []
        edge = self.region_uv(name, part[0], 0.0)
        for a, c in zip(ys, ys[1:]):
            for k in range(4):
                (xa, za), (xb, zb) = ring[k], ring[(k + 1) % 4]
                b.face(((xa, a, za), (xa, c, za), (xb, c, zb), (xb, a, zb)))
                uvs.append([self.region_uv(name, part[0], 0.0), self.region_uv(name, part[1], 0.0), self.region_uv(name, part[1], 1.0),
                            self.region_uv(name, part[0], 1.0)] if k == 0 else [edge] * 4)
        for y, turn in ((ys[0], 1), (ys[-1], -1)):
            b.face([(x, y, z) for x, z in ring][::turn])
            uvs.append([edge] * 4)
        m = b.mesh(self.material)
        return Mesh(m.verts, m.faces, self.material, tag, uvs)


class Wall:
    """What is painted on one surface, in its own metres (u to the right as seen, v up): pictures over
    strips over the ground, the last item on top. `lines` are the u and v at which faces are cut."""

    def __init__(self, atlas, ground=None):
        self.atlas, self.ground = atlas, ground or atlas.ground
        self.items = []

    def strip(self, name, v0, u0=-60.0, u1=60.0, shift=0.0, height=None):
        """A repeating strip standing on v0; `height` stretches it from its own height."""
        self.items.append((u0, u1, v0, v0 + (height or self.atlas.of(name).tiles[name][1]), name, shift))
        return self

    def picture(self, name, u, v0, height=None, width=None):
        """A picture centred on u standing on v0, `height` m high (or `width` m wide)."""
        h = height if height is not None else width / self.atlas.of(name).aspect(name)
        w = h * self.atlas.of(name).aspect(name)
        self.items.append((u - w / 2, u + w / 2, v0, v0 + h, name, None))
        return self

    def row(self, names, u0, u1, v0, height):
        """Pictures of one height spread evenly over u0..u1."""
        w = [height * self.atlas.of(n).aspect(n) for n in names]
        gap = (u1 - u0 - sum(w)) / (len(names) + 1)
        u = u0 + gap
        for n, k in zip(names, w):
            self.picture(n, u + k / 2, v0, height)
            u += k + gap
        return self

    def cuts(self, box):
        """Sorted u and v cut lines inside the box (u0, u1, v0, v1): the items' edges and the seams of
        the repeating strips and of the ground tile."""
        u0, u1, v0, v1 = box
        us, vs = set(), set()
        gw, gh = self.atlas.of(self.ground).tiles[self.ground]
        for lo, hi, step, out in ((u0, u1, gw, us), (v0, v1, gh, vs)):
            for k in range(math.ceil(lo / step), math.floor(hi / step) + 1):
                out.add(k * step)
        for a, b, c, d, name, shift in self.items:
            # every line of the surface cuts every face it crosses, so neighbouring faces share their vertices
            # and the surface unwraps as few lightmap islands
            us |= {a, b}
            vs |= {c, d}
            if shift is not None:
                w = self.atlas.of(name).tiles[name][0]
                for k in range(math.ceil((u0 - shift) / w), math.floor((u1 - shift) / w) + 1):
                    us.add(k * w + shift)
        return sorted(x for x in us if u0 < x < u1), sorted(x for x in vs if v0 < x < v1)

    def uvs(self, pts, mid):
        """(material, atlas uvs) of a cut piece's points, all inside one cell with its middle at `mid`."""
        for a, b, c, d, name, shift in reversed(self.items):
            if a <= mid[0] <= b and c <= mid[1] <= d:
                at = self.atlas.of(name)
                if shift is None:
                    return at.material, [at.region_uv(name, (u - a) / (b - a), (v - c) / (d - c)) for u, v in pts]
                w = at.tiles[name][0]
                k = math.floor((mid[0] - shift) / w)
                return at.material, [at.region_uv(name, (u - shift) / w - k, (v - c) / (d - c)) for u, v in pts]
        at = self.atlas.of(self.ground)
        gw, gh = at.tiles[self.ground]
        ku, kv = math.floor(mid[0] / gw), math.floor(mid[1] / gh)
        return at.material, [at.region_uv(self.ground, u / gw - ku, v / gh - kv) for u, v in pts]


def _affine(p3, p2):
    """f(u, v) -> 3D point of the plane that takes p2[i] to p3[i], from the best-spread triangle."""
    n = len(p3)
    best = None
    for i in range(1, n - 1):
        for j in range(i + 1, n):
            s = (p2[i][0] - p2[0][0]) * (p2[j][1] - p2[0][1]) - (p2[j][0] - p2[0][0]) * (p2[i][1] - p2[0][1])
            if best is None or abs(s) > abs(best[0]):
                best = (s, i, j)
    if best is None or abs(best[0]) < 1e-9:
        return None
    s, i, j = best
    o, a, b = p2[0], p2[i], p2[j]
    O, A, B = p3[0], p3[i], p3[j]

    def f(u, v):
        du, dv = u - o[0], v - o[1]
        ca = (du * (b[1] - o[1]) - (b[0] - o[0]) * dv) / s
        cb = ((a[0] - o[0]) * dv - du * (a[1] - o[1])) / s
        return tuple(O[k] + ca * (A[k] - O[k]) + cb * (B[k] - O[k]) for k in range(3))
    return f


def paint(meshes, source, classify):
    """`meshes` with the faces of material `source` that classify(centroid, normal) places on a painted
    surface moved into one mesh per surface and atlas material, cut and mapped by its Wall.
    classify returns None or (key, wall, param), param(p) the (u, v) of a point of that face."""
    out, painted = [], {}
    for m in meshes:
        if m.material != source:
            out.append(m)
            continue
        keep = []
        for i, f in enumerate(m.faces):
            pts = [m.verts[k] for k in f]
            c = tuple(sum(p[k] for p in pts) / len(pts) for k in range(3))
            hit = classify(c, geom.face_normal(m, i))
            if hit is None:
                keep.append(i)
                continue
            key, wall, param = hit
            flat = [param(p) for p in pts]
            back = _affine(pts, flat)
            if back is None:
                keep.append(i)
                continue
            painted.setdefault(key, []).append((wall, flat, back))
        if keep:
            out.append(Mesh(*_compact(m, keep), m.material, m.tag, None if m.uvs is None else [m.uvs[i] for i in keep]))
    for key in sorted(painted):
        out.extend(_cut(painted[key]))
    return [m for m in out if m.faces]


def _compact(m, keep):
    remap, verts, faces = {}, [], []
    for i in keep:
        face = []
        for k in m.faces[i]:
            if k not in remap:
                remap[k] = len(verts)
                verts.append(m.verts[k])
            face.append(remap[k])
        faces.append(tuple(face))
    return verts, faces


def _cut(faces):
    made = {}  # material -> (index, verts, faces, uvs)

    def vert(p, index, verts):
        k = tuple(round(x, 4) for x in p)
        if k not in index:
            index[k] = len(verts)
            verts.append(tuple(p))
        return index[k]
    for wall, flat, back in faces:
        box = (min(p[0] for p in flat), max(p[0] for p in flat), min(p[1] for p in flat), max(p[1] for p in flat))
        us, vs = wall.cuts(box)
        us, vs = [box[0]] + us + [box[1]], [box[2]] + vs + [box[3]]
        for a, b in zip(us, us[1:]):
            if b - a < 1e-6:
                continue
            col = kit.clip_convex(kit.clip_convex(flat, -1, 0, -a), 1, 0, b)
            if len(col) < 3:
                continue
            for c, d in zip(vs, vs[1:]):
                poly = kit.clip_convex(kit.clip_convex(col, 0, -1, -c), 0, 1, d)
                if len(poly) < 3 or abs(_area(poly)) < 2e-6:
                    continue
                mid = ((a + b) / 2, (c + d) / 2)
                index, verts, out, uvs = made.setdefault(wall.uvs([], mid)[0], ({}, [], [], []))
                ids, pts = [], []
                for p in poly:
                    k = vert(back(*p), index, verts)
                    if k not in ids:
                        ids.append(k)
                        pts.append(p)
                if len(ids) < 3 or geom.polygon_area([verts[k] for k in ids]) < 1e-6:
                    continue
                out.append(tuple(ids))
                uvs.append(wall.uvs(pts, mid)[1])
    return [Mesh(verts, out, material, None, uvs) for material, (_, verts, out, uvs) in sorted(made.items())]


def _area(poly):
    return sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1])) / 2
