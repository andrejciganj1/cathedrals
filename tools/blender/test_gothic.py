"""Tests for churches/gothic.py. Run: python3 -I tools/blender/test_gothic.py"""
import json
import math
import os
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import furnish  # noqa: E402
import geom  # noqa: E402
import kit  # noqa: E402
import statuary  # noqa: E402
from church import manifest, place_point  # noqa: E402
from churches import gothic as G  # noqa: E402
from churches import romanesque as R  # noqa: E402
from reach import flood, reachable  # noqa: E402

FURNISHING_TAGS = {"choir-screen", "choir-stalls", "sedilia", "side-altar", "loose-seating"}
RETABLE_TAGS = {"crucifixion-retable", "mercy-seat", "margarito-panel"}  # low panels standing on altar tables
RETABLE_SLOTS = ("high", "side_n", "side_s")
STATUE_TAGS = {"bamberg-angel", "kunigunde"}
TEXTILE_TAGS = {"riddels", "charlemagne-tapestry"}
TAGS = ({"flying-buttress", "rib-vault", "rose-window", "triforium", "clerestory", "compound-pier", "pointed-arch", "gargoyle",
         "jamb-statue", "tympanum"} | FURNISHING_TAGS | RETABLE_TAGS | STATUE_TAGS | TEXTILE_TAGS)
ONE_SIDED = ({"rose-window", "sedilia", "tympanum", "charlemagne-tapestry"} | RETABLE_TAGS
             | STATUE_TAGS)  # every other tag is on both sides of the axis
LOW_TAGS = {"compound-pier", "riddels"} | FURNISHING_TAGS | RETABLE_TAGS  # tags that may start below 2 m: solid, footprint collides (R9)
CLOSED_BAYS = (6,)  # arcade bays closed from the nave by the screen and the stalls, by design
PLAYER_Z = (0.05, 1.0, 1.65)  # feet, waist, eye
MATERIALS = {"stone_gothic", "stone_gothic_pier", "stone_gothic_carved", "roof_lead", "glass_stained", "floor_flag", "altar", "wood_door",
             "wood_furniture", "frontal_gothic", "frontal_romanesque", "metal_brass", "sculpture", "altarpieces", "rood_panel", "coat_gothic", "coat_gothic_web", "limewash"}
FURNITURE_TRIANGLES = 15000  # plan section 2


def inside(p, box, tol=0.0):
    (x0, y0, z0), (x1, y1, z1) = box
    return x0 - tol <= p[0] <= x1 + tol and y0 - tol <= p[1] <= y1 + tol and z0 - tol <= p[2] <= z1 + tol


def boxes_overlap(a, b):
    return all(a[0][k] < b[1][k] and b[0][k] < a[1][k] for k in range(3))


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln2 = dx * dx + dy * dy
    t = 0.0 if ln2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ln2))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def slice_segments(m, z):
    """Plan segments where the faces of mesh m cross the horizontal plane z."""
    out = []
    for f in m.faces:
        pts = [m.verts[k] for k in f]
        cross = []
        for p, q in zip(pts, pts[1:] + pts[:1]):
            if (p[2] - z) * (q[2] - z) < 0:
                t = (z - p[2]) / (q[2] - p[2])
                cross.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        if len(cross) >= 2:
            out.append((cross[0], cross[1]))
    return out


def window_area(w):
    """Area of a window's opening from its corner rectangle and arch shape."""
    c0, c1, _, c3 = w.corners
    wd, ht = math.dist(c0, c1), math.dist(c0, c3)
    if w.shape == "circle":
        return math.pi * wd * wd / 4
    rise = kit.default_rise(w.shape, wd)
    k = 400
    mean = sum(kit.arch_shape(w.shape, -1 + (i + 0.5) * 2 / k) for i in range(k)) / k
    return wd * (ht - rise) + wd * rise * mean


def south_glass(church):
    return sum(window_area(w) for w in church.windows if w.inward[1] > 0.5)


def segment_hits_mesh(p, q, m):
    """Whether the segment p-q crosses a face of mesh m (faces fan-triangulated, Moller-Trumbore)."""
    d = [q[a] - p[a] for a in range(3)]

    def sub(a, b):
        return [a[k] - b[k] for k in range(3)]

    def cross(a, b):
        return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]

    def dot(a, b):
        return sum(a[k] * b[k] for k in range(3))

    for f in m.faces:
        v0 = m.verts[f[0]]
        for k in range(1, len(f) - 1):
            e1, e2 = sub(m.verts[f[k]], v0), sub(m.verts[f[k + 1]], v0)
            h = cross(d, e2)
            det = dot(e1, h)
            if abs(det) < 1e-12:
                continue
            s = sub(p, v0)
            u = dot(s, h) / det
            if u < 0 or u > 1:
                continue
            qq = cross(s, e1)
            v = dot(d, qq) / det
            if v < 0 or u + v > 1:
                continue
            if 0 <= dot(e2, qq) / det <= 1:
                return True
    return False


def pointed_top(width, spring, t):
    """Height of a default-rise pointed arch of `width` springing at `spring`, t metres off its axis."""
    return spring + kit.default_rise("pointed", width) * kit.arch_shape("pointed", 2 * t / width)


def closed_bad_edges(m):
    c = Counter()
    for f in m.faces:
        for k in range(len(f)):
            c[(f[k], f[(k + 1) % len(f)])] += 1
    return [e for e, n in c.items() if n != 1 or c.get((e[1], e[0]), 0) != 1]


def face_samples(m, f, k=5):
    p0 = m.verts[f[0]]
    for t in range(1, len(f) - 1):
        p1, p2 = m.verts[f[t]], m.verts[f[t + 1]]
        for i in range(k + 1):
            for j in range(k + 1 - i):
                a, b = i / k, j / k
                yield tuple(p0[c] + a * (p1[c] - p0[c]) + b * (p2[c] - p0[c]) for c in range(3))


class GothicTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = G.build()
        cls.raw = G.compose()
        cls.walk = flood(cls.c.colliders, (-15, 0), 0.3)  # everywhere a player centre can reach

    def bounds(self, meshes=None):
        bs = [geom.bounds(m) for m in (meshes if meshes is not None else self.c.meshes)]
        return (tuple(min(b[0][a] for b in bs) for a in range(3)), tuple(max(b[1][a] for b in bs) for a in range(3)))

    # --- brief ---

    def test_identity(self):
        self.assertEqual(self.c.id, "gothic")
        self.assertEqual(self.c.era, 4)

    def test_quiz_tags(self):
        q = self.c.quiz
        self.assertEqual(set(q), TAGS)
        for tag, boxes in q.items():
            self.assertGreater(len(boxes), 0, tag)
        for tag in TAGS - ONE_SIDED:  # both sides tagged
            ys = [(lo[1] + hi[1]) / 2 for lo, hi in q[tag]]
            off = 1 if tag in ("jamb-statue", "riddels") else 3  # the portal's jambs and the riddels are close to the axis
            self.assertTrue(any(y > off for y in ys) and any(y < -off for y in ys), tag)
        self.assertEqual(len(q["rose-window"]), 3)  # the west front and both transept fronts
        (sed,) = q["sedilia"]  # south of the high altar
        self.assertLess(sed[1][1], G.ALTAR[2])

    def test_height(self):
        lo, hi = self.bounds()
        self.assertGreaterEqual(hi[2] - lo[2], 70)
        self.assertLessEqual(hi[2] - lo[2], 80)

    def test_stained_glass(self):
        stained = [w for w in self.c.windows if w.glass == "stained"]
        self.assertGreaterEqual(len(stained), 40)
        self.assertEqual(len(stained), len(self.c.windows))
        panes = [m for m in self.c.meshes if m.material.startswith("glass_")]
        self.assertEqual({m.material for m in panes}, {"glass_stained"})
        self.assertEqual(len(panes), len(self.c.windows))

    def test_crown_vs_romanesque(self):
        rom = max(hi[2] for lo, hi in R.build().quiz["barrel-vault"])
        got = max(hi[2] for lo, hi in self.c.quiz["rib-vault"])
        self.assertGreaterEqual(got, 1.6 * rom)

    def test_road_to_altar(self):
        self.assertTrue(reachable(self.c.colliders, (-15, 0), (62, 0), 0.3))
        stand = (G.ALTAR[0] - 0.5, 0.0)
        self.assertTrue(self.walk.reached(*stand))

    def test_arcade_gaps(self):
        """Each bay: nave centre line to aisle centre line between two adjacent compound piers,
        fenced off from the other bays. Bay 6 is closed by the screen and the stalls by design; bay 7
        stays open past the east end of the stalls (the aisles' way into the sanctuary)."""
        for side in (1, -1):
            for i in range(G.BAYS):
                xa, xb = G.XB + i * G.BAY, G.XB + (i + 1) * G.BAY
                fences = [(xa - 0.05, xa + 0.05, -30, 30), (xb - 0.05, xb + 0.05, -30, 30)]
                xm = (xa + xb) / 2
                with self.subTest(side=side, bay=i):
                    ok = reachable(self.c.colliders + fences, (xm, 0), (xm, side * G.AISLE_MID), 0.6)
                    self.assertEqual(ok, i not in CLOSED_BAYS)

    def test_south_wall_three_times_the_glass(self):
        rom, got = south_glass(R.build()), south_glass(self.c)
        self.assertGreater(rom, 0)
        self.assertGreaterEqual(got, 3 * rom, (got, rom))

    # --- colliders and walking (Review Focus 4) ---

    def test_colliders_full_depth(self):
        """Walking in from the road, the player centre never comes within 0.3 m of any solid face at
        feet, waist or eye height above any floor it stands on (outer faces from outside, inner faces
        from inside, upper floors included): every mesh is covered by colliders over its full depth,
        apse facets, buttresses, stairs and galleries included."""
        solids = [m for m in self.c.meshes if not m.material.startswith("glass_")]
        heights = sorted({round(f + dz, 4) for f in self.walk.levels() for dz in PLAYER_Z})
        checked = 0
        for m in solids:
            (x0, y0, z0), (x1, y1, z1) = geom.bounds(m)
            for z in heights:
                if not (z0 < z < z1):
                    continue
                for a, b in slice_segments(m, z + 1e-4):
                    checked += 1
                    lo_x, hi_x = min(a[0], b[0]) - 0.3, max(a[0], b[0]) + 0.3
                    lo_y, hi_y = min(a[1], b[1]) - 0.3, max(a[1], b[1]) + 0.3
                    for p in self.walk.points_in(lo_x, hi_x, lo_y, hi_y):
                        if any(f + 0.02 <= z <= f + 1.75 for f in self.walk.floors(*p)):
                            self.assertGreaterEqual(seg_dist(p, a, b), 0.3 - 1e-6, (m.material, m.tag, z, p, a, b))
        self.assertGreater(checked, 1000)

    def test_inside_reached(self):
        for p in [(4, 0), (30, 0), (30, G.AISLE_MID), (30, -G.AISLE_MID), (G.X1 + 4.5, 0), (G.X1 - 2, 10),
                  (G.XM, 0), (G.XM, G.ARM_END - 0.5), (G.XM, -G.ARM_END + 0.5), (G.X1 + 11, 0), (G.X1 + 6, 9), (G.X1 + 6, -9)]:
            self.assertTrue(self.walk.reached(*p), p)
        for p in [(30, G.Y_AI + 0.5), (G.XM, G.ARM_END + 0.5), (G.X1 + G.HEMI_R * math.cos(math.pi / 10), G.HEMI_R * math.sin(math.pi / 10))]:  # inside walls
            self.assertFalse(self.walk.reached(*p), p)
        hx0, hx1, hy0, hy1 = G.HALL
        for s in (1, -1):  # the tower halls are walked; their walls are not
            self.assertTrue(self.walk.reached(5, s * G.TOWER_MID))
            for p in [(5, s * (hy0 - 0.75)), (5, s * (hy1 + 0.75)), ((hx1 + G.XB) / 2, s * (hy0 + 0.3)),
                      ((hx1 + G.XB) / 2, s * (hy1 - 0.3))]:
                # Ground floor is solid wall (note: (5, ±7.75) has an upper triforium wall passage at z = 16.6)
                self.assertFalse(any(f < 1.0 for f in self.walk.floors(*p)), p)

    def test_walkway_and_chapels(self):
        """The walkway leads round the apse from one choir aisle to the other on a way 2 m wide, with the choir
        and the nave closed; every chapel is entered from it, up to its altar."""
        choir = [(G.XC, G.X1 + 6.5, -G.SUPPORT_Y, G.SUPPORT_Y)]
        cols = self.c.colliders + choir + [(G.XC - 1, G.XC, -40, 40)]
        self.assertTrue(reachable(cols, (G.XC + 5, G.AISLE_MID), (G.XC + 5, -G.AISLE_MID), 1.0))
        for i in range(G.APSE_FACETS):
            deep, deg, org = G.chapel_frame(i)
            p = place_point((deep + G.CHAPEL_ALTAR[0] - 0.9, 0.0, 0.0), deg, org)[:2]
            self.assertTrue(reachable(cols, (G.XC + 5, G.AISLE_MID), p, 0.4), i)

    def test_transept_walk(self):
        """Each arm is entered from the crossing, the nave aisle and the choir aisle; its portal is shut."""
        for s in (1, -1):
            arm = (G.XM, s * G.ARM_MID)
            for start, fence in (((G.XM, 0), []), ((30, s * G.AISLE_MID), [(G.XB, G.XC, -G.SUPPORT_Y, G.SUPPORT_Y)]),
                                 ((G.XC + 5, s * G.AISLE_MID), [(G.XT, G.X1, -G.SUPPORT_Y, G.SUPPORT_Y)])):
                self.assertTrue(reachable(self.c.colliders + fence, start, arm, 0.6), (s, start))
            shut = [(G.XT - 1, G.XT, -40, 40), (G.XC, G.XC + 1, -40, 40), (G.XT, G.XC, *sorted((s * 14.5, s * 15.5)))]
            self.assertFalse(reachable(self.c.colliders + shut, arm, (G.XM, s * 30), 0.3), s)

    def test_no_falls_from_upper_floors(self):
        """Nowhere can the player walk off a ledge more than 1 m high: galleries, the loft stair, the
        bridge and the turret landings are closed by walls, parapets or rails."""
        self.assertEqual(list(self.walk.drops(1.0))[:5], [])

    def test_no_nave_pulpit(self):
        """No pulpit c. 1250 north of the Alps: none survive from the 12th or 13th century, early ones
        were probably movable wooden structures (furnishings F166, F167, F186)."""
        self.assertNotIn("pulpit", self.c.quiz)
        self.assertFalse(hasattr(G, "PULPIT"))

    def test_side_portals_open(self):
        """Each side portal is a doorway from the road into its aisle through the tower hall: no
        collider in the strip along its axis from outside the portal surround to the aisle."""
        half = G.SIDE_W / 2 - 0.3
        for s in (1, -1):
            strip = (-G.X0 - 1.0, G.XB + 0.5, s * G.TOWER_MID - half, s * G.TOWER_MID + half)
            overl = [c for c in self.c.colliders
                     if (len(c) < 6 or c[5] < 2.0)
                     and c[0] < strip[1] and strip[0] < c[1] and c[2] < max(strip[2:]) and min(strip[2:]) < c[3]]
            self.assertEqual(overl, [], s)
            for k in range(int((G.XB + 1.5 + G.X0) / 0.1)):
                x = -G.X0 - 1.0 + 0.1 * k
                self.assertTrue(self.walk.reached(x, s * G.TOWER_MID), (x, s))

    def test_road_through_side_portals(self):
        """With the main door and the other side portal fenced off, the road reaches the aisle behind
        each side portal on a way at least 1.2 m wide (radius 0.6), and on to the high altar."""
        main = (-G.X0 - 2.0, G.X0 + 0.5, -G.NAVE_HALF, G.NAVE_HALF)
        stand = (G.ALTAR[0] - 0.5, 0.0)

        def strip(y):
            return (-G.X0 - 2.0, G.X0 + 0.5, min(y - 2, y + 2), max(y - 2, y + 2))

        for s in (1, -1):
            fences = [main, strip(-s * G.TOWER_MID)]
            start = (-15, s * G.TOWER_MID)
            self.assertTrue(reachable(self.c.colliders + fences, start, (12, s * G.AISLE_MID), 0.6), s)
            self.assertTrue(reachable(self.c.colliders + fences, start, (30, s * G.AISLE_MID), 0.3), s)
            self.assertTrue(reachable(self.c.colliders + fences, start, stand, 0.3), s)
            # and the portal is the way: fence it too and the church is cut off from the road
            own = strip(s * G.TOWER_MID)
            self.assertFalse(reachable(self.c.colliders + fences + [own], start, (12, s * G.AISLE_MID), 0.3), s)

    def test_side_portal_leaves(self):
        """Two leaves per side portal, swung open flat against the hall side of the west wall, beside
        the doorway and inside the hall, below its vault's springing."""
        leaves = [m for m in self.raw.meshes if m.material == "wood_door"]
        self.assertEqual(len(leaves), 2 + 4 + 2)  # the west door's two, two per side portal, the transept's shut portals
        hx0, hx1, hy0, hy1 = G.HALL
        side = [geom.bounds(m) for m in leaves if abs(geom.bounds(m)[0][1]) > G.NAVE_HALF and geom.bounds(m)[0][0] < G.XB]
        self.assertEqual(len(side), 4)
        for lo, hi in side:
            self.assertGreater(lo[0], G.X0)
            self.assertLess(hi[0], G.X0 + 0.15)
            ay0, ay1 = sorted((abs(lo[1]), abs(hi[1])))
            self.assertGreaterEqual(ay0, hy0 + 0.3)  # clear of the corner shafts
            self.assertLessEqual(ay1, hy1 - 0.3)
            self.assertTrue(ay1 <= G.TOWER_MID - G.SIDE_W / 2 + 1e-9 or ay0 >= G.TOWER_MID + G.SIDE_W / 2 - 1e-9)
            self.assertAlmostEqual(ay1 - ay0, G.SIDE_W / 2 - 0.02)
            self.assertAlmostEqual(hi[2], G.SIDE_H - 0.02)
            self.assertLess(hi[2], G.HALL_SPRING)

    def test_tower_halls(self):
        """The hall behind each side portal: a rib vault under the slab, the arch into the aisle within
        both the hall and the aisle, its head under the aisle vault's wall arch, interior boxes
        covering the hall and the arch."""
        hx0, hx1, hy0, hy1 = G.HALL
        w, spring = G.HALL_ARCH
        a0, a1 = G.HALL_ARCH_MID - w / 2, G.HALL_ARCH_MID + w / 2
        self.assertGreaterEqual(a0, max(hy0, G.Y_NW) + 0.5)
        self.assertLessEqual(a1, min(hy1, G.Y_AI) - 0.5)
        self.assertGreater(G.TOWER_MID - G.SIDE_W / 2, a0)
        self.assertLess(G.TOWER_MID + G.SIDE_W / 2, a1)
        apex = spring + kit.default_rise("pointed", w)
        self.assertLess(apex, G.vault_intrados(G.XB + 0.01, G.HALL_ARCH_MID) - 1.0)
        vaults = [geom.bounds(m) for m in self.raw.meshes if m.tag == "rib-vault" and geom.bounds(m)[1][0] < G.XB
                  and abs(geom.bounds(m)[0][1] + geom.bounds(m)[1][1]) / 2 > G.NAVE_HALF]
        self.assertEqual(len(vaults), 4)  # shell and ribs, north and south
        for lo, hi in vaults:
            self.assertLess(hi[2], G.HALL_SLAB)
            self.assertGreaterEqual(lo[2], G.HALL_SPRING - 0.1)
        for s in (1, -1):
            for p in [(4, s * G.TOWER_MID, 1.65), ((hx1 + G.XB) / 2, s * G.HALL_ARCH_MID, 1.65)]:
                self.assertTrue(any(inside(p, b) for b in self.c.interiors), p)

    # --- tower roses ---

    def roses(self):
        return [w for w in self.c.windows if w.id.startswith("tower")]

    def gable_apex(self, s):
        """Top of the side portal surround's gable (in front of the west face) on side s."""
        front = [geom.bounds(m) for m in self.raw.meshes if m.material == G.STONE]
        tops = [hi[2] for lo, hi in front if hi[0] <= -G.X0 + 1e-9 and lo[1] * s > G.NAVE_HALF and hi[1] * s > 0]
        return max(tops)

    def test_tower_roses(self):
        """One stained rose per tower in the west wall's outer layer, on the side portal axis, mirror
        images of each other (one seed), 2 to 3 m across, above the portal gable outside."""
        roses = self.roses()
        self.assertEqual([w.id for w in roses], ["tower-n-rose", "tower-s-rose"])
        self.assertTrue(2.0 <= G.TOWER_ROSE_D <= 3.0)
        r = G.TOWER_ROSE_D / 2
        for w, s in zip(roses, (1, -1)):
            self.assertEqual((w.shape, w.glass, w.inward), ("circle", "stained", (1.0, 0.0, 0.0)))
            c0, c1, c2, c3 = w.corners
            self.assertAlmostEqual(math.dist(c0, c1), G.TOWER_ROSE_D)
            self.assertAlmostEqual(math.dist(c0, c3), G.TOWER_ROSE_D)
            centre = [sum(p[a] for p in w.corners) / 4 for a in range(3)]
            self.assertAlmostEqual(centre[0], G.X0 - G.TOWER_RECESS[3])  # back of the embrasure
            self.assertAlmostEqual(centre[1], s * G.TOWER_MID)
            self.assertAlmostEqual(centre[2], G.TOWER_ROSE_Z)
            self.assertGreater(G.TOWER_ROSE_Z - r, self.gable_apex(s) + 0.3)
        self.assertEqual(roses[0].seed, roses[1].seed)
        self.assertNotIn(roses[0].seed, [w.seed for w in self.c.windows if not w.id.startswith("tower")])

    def test_tower_rose_cuts_the_wall(self):
        """Along the rose's axis the west wall is open (only its pane is crossed); beside the rose the
        wall is solid through its whole depth."""
        solids = [m for m in self.c.meshes if not m.material.startswith("glass_")]
        for s in (1, -1):
            y = s * G.TOWER_MID
            for z, open_ in ((G.TOWER_ROSE_Z, True), (G.TOWER_ROSE_Z + G.TOWER_ROSE_D / 2 + 1.2, False),
                             (G.TOWER_ROSE_Z, None)):
                yy = y if open_ is not None else y + s * (G.TOWER_RECESS[0] / 2 + 0.3)  # beside the embrasure
                p, q = (-G.X0 - 0.3, yy, z), (G.X0 + 0.3, yy, z)
                hits = [m for m in solids if segment_hits_mesh(p, q, m)]
                if open_:
                    self.assertEqual(hits, [], (s, z))
                    panes = [m for m in self.c.meshes if m.material == "glass_stained" and segment_hits_mesh(p, q, m)]
                    self.assertEqual(len(panes), 1, s)
                else:
                    self.assertTrue(hits, (s, z, yy))

    def test_tower_rose_clear_of_vault(self):
        """The rose sits in the embrasure, and the embrasure under the hall vault's wall rib over the
        west wall (0.3 m to spare, from the rib's own vertices) and above the doorway; the strip box
        under the rose stays under the vault and its ribs."""
        w, sill, spring, depth = G.TOWER_RECESS
        r = G.TOWER_ROSE_D / 2
        hx0, hx1, hy0, hy1 = G.HALL
        self.assertGreater(sill, G.SIDE_H + 2.0)
        for i in range(73):  # the rose's outline inside the embrasure's
            a = 2 * math.pi * i / 72
            t, z = r * math.cos(a), G.TOWER_ROSE_Z + r * math.sin(a)
            self.assertLess(abs(t), w / 2 - 0.3)
            if z > spring:
                self.assertLess(z, pointed_top(w, spring, t) - 0.15, (t, z))
        ribs = [m for m in self.raw.meshes if m.tag == "rib-vault" and m.material == G.PIER and geom.bounds(m)[1][0] < G.XB
                and geom.bounds(m)[0][1] > G.NAVE_HALF]
        self.assertEqual(len(ribs), 1)
        near = [(x, y, z) for x, y, z in ribs[0].verts
                if abs(x - hx0) <= G.RIB[0] / 2 + 1e-6 and abs(y - G.TOWER_MID) <= w / 2]
        self.assertGreater(len(near), 4)
        for x, y, z in near:
            self.assertGreater(z, pointed_top(w, spring, y - G.TOWER_MID) + 0.3, (x, y, z))
        (strip,) = [b for b in self.c.interiors if G.HALL_SPRING < b[1][2] < G.TOWER_SOLID
                    and G.NAVE_HALF < b[0][1] < G.TOWER[3] and b[1][0] < G.XB]
        (lo, hi) = strip
        for x, y, z in ribs[0].verts:
            if lo[0] - 0.3 <= x <= hi[0] + 0.3 and lo[1] - 0.3 <= y <= hi[1] + 0.3:
                self.assertGreater(z, hi[2] + 0.3, (x, y, z))  # with the hidden-face test's tolerance
        span, length = hy1 - hy0, hx1 - hx0
        for x in (lo[0], (lo[0] + hi[0]) / 2, hi[0]):
            for y in (lo[1], hi[1]):
                vz = G.HALL_SPRING + kit.cross_vault_z(x - hx0, y - (hy0 + hy1) / 2, span, length, G.AISLE_RISE, "pointed")
                self.assertGreater(vz - G.RIB[1], hi[2] + 0.3)

    def test_tower_rose_seen(self):
        """Most of each rose's glass is in plain view from the hall floor (at its centre and its east
        end: through the reveal and the embrasure, over its sloping sill) and from the path at the
        start (through the reveal, over the portal gable)."""
        w, sill, spring, depth = G.TOWER_RECESS
        r = G.TOWER_ROSE_D / 2
        xp = G.X0 - depth - (G.FACADE_T - depth) / 2  # the pane plane
        gl = G.SIDE_W + 1.0 + 2 * 0.6 + 0.4  # the side portal surround's length and top (_portal_surround)
        gtop = G.SIDE_H + 3.5 + 0.5

        def at(e, p, x):
            t = (x - e[0]) / (p[0] - e[0])
            return [e[k] + t * (p[k] - e[k]) for k in range(3)]

        for s in (1, -1):
            yc = s * G.TOWER_MID
            glass = [(xp, yc + r * a, G.TOWER_ROSE_Z + r * b) for a in [i / 10 - 1 for i in range(21)]
                     for b in [i / 10 - 1 for i in range(21)] if a * a + b * b <= 0.95]
            for hall, share in (((G.HALL[1] - 0.5, yc, 1.65), 0.75), (((G.HALL[0] + G.HALL[1]) / 2, yc, 1.65), 0.6)):
                seen = 0
                for p in glass:
                    q = at(hall, p, G.X0 - depth)  # the back of the embrasure: through the reveal, over the sill
                    ok = math.hypot(q[1] - yc, q[2] - G.TOWER_ROSE_Z) < r and q[2] > G.TOWER_RECESS_BACK
                    q = at(hall, p, G.X0)  # its mouth
                    t = q[1] - yc
                    ok = ok and abs(t) < w / 2 and sill < q[2] < pointed_top(w, spring, t)
                    seen += ok
                self.assertGreater(seen / len(glass), share, ("hall", s, hall, seen / len(glass)))
            path = (-60.0, 0.0, 1.65)
            seen = 0
            for p in glass:
                q = at(path, p, -G.X0)
                ok = math.hypot(q[1] - yc, q[2] - G.TOWER_ROSE_Z) < r
                for x in (-G.X0 - 0.6, -G.X0):  # over the gable's front and back faces
                    g = at(path, p, x)
                    u = abs(g[1] - yc) / (gl / 2)
                    ok = ok and (u >= 1 or g[2] > gtop + 0.45 * gl * (1 - u))
                seen += ok
            self.assertGreater(seen / len(glass), 0.8, ("path", s, seen / len(glass)))

    def test_tower_west_wall_colliders(self):
        """The two-layer west wall collides as one wall, full depth beside the doorway (the rose,
        its tracery and pane add none), so the walk is as before."""
        door = G.side_portal()
        for s in (1, -1):
            ty0, ty1 = G.TOWER[2], G.TOWER[3]
            a, b = ty0 + door.u0, ty0 + door.u0 + door.width
            want = {(-G.X0, G.X0, ty0, a), (-G.X0, G.X0, b, ty1)}
            if s < 0:
                want = {(x0, x1, -y1, -y0) for x0, x1, y0, y1 in want}
            region = (-G.X0 + 0.01, G.HALL[0] - 0.3, ty0 + 0.01, ty1 - 0.01)  # short of the hall's corner shafts
            if s < 0:
                region = (region[0], region[1], -region[3], -region[2])
            got = {c for c in self.c.colliders
                   if (len(c) < 6 or c[5] < 2.0)
                   and c[0] < region[1] and region[0] < c[1] and c[2] < region[3] and region[2] < c[3]}
            self.assertEqual(got, want, s)

    def test_side_doors(self):
        self.assertEqual(self.c.side_doors, [(0.0, G.TOWER_MID, G.SIDE_W, (1.0, 0.0)),
                                             (0.0, -G.TOWER_MID, G.SIDE_W, (1.0, 0.0))])
        m = manifest(self.c)
        self.assertEqual(m["sideDoors"], [{"x": 0, "z": -G.TOWER_MID, "width": G.SIDE_W, "inward": [1, 0, 0]},
                                          {"x": 0, "z": G.TOWER_MID, "width": G.SIDE_W, "inward": [1, 0, 0]}])

    def test_door(self):
        self.assertEqual(self.c.door, (0.0, 0.0, G.PORTAL_W))
        self.assertEqual(G.PORTAL_W, 4.0)
        door = (-G.X0 - 0.5, G.X0 + 0.5, -G.PORTAL_W / 2 + 0.3, G.PORTAL_W / 2 - 0.3)
        overl = [c for c in self.c.colliders if (len(c) < 6 or c[5] < 2.0) and
                 c[0] < door[1] and door[0] < c[1] and c[2] < door[3] and door[2] < c[3]]
        self.assertEqual(overl, [])

    # --- quiz targets (ruling R9) ---

    def test_quiz_boxes_hold_no_player(self):
        """No quiz box contains a walkable player position (feet, waist, eye above any floor the
        player stands on, upper floors included), the area in front of the portals, or the altar
        standing point."""
        for tag, boxes in self.c.quiz.items():
            for lo, hi in boxes:
                hits = [(p, f) for p in self.walk.points_in(lo[0], hi[0], lo[1], hi[1])
                        for f in self.walk.floors(*p) if any(lo[2] <= f + dz <= hi[2] for dz in PLAYER_Z)]
                self.assertEqual(hits[:3], [], (tag, lo, hi))
        front = ((-10.0, -20.0, 0.0), (-G.X0 - 0.01, 20.0, 2.0))  # before the three portals
        stand = (G.ALTAR[0] - 0.5, 0.0, 1.65)
        for tag, boxes in self.c.quiz.items():
            for b in boxes:
                self.assertFalse(boxes_overlap(b, front), (tag, b))
                for p in [stand, (0, 0, 1.65), (-G.X0 - 1, 0, 1.0), (-G.X0 - 1, G.TOWER_MID, 1.0),
                          (-G.X0 - 1, -G.TOWER_MID, 1.0), (30, 0, 1.65), (30, G.AISLE_MID, 1.65)]:
                    self.assertFalse(inside(p, b), (p, tag, b))

    def test_flying_buttress_tags_high(self):
        """Flyers and the upper outer piers only: 2 flyers (FLYER_PARTS boxes each) and 1 pier box per
        buttress, all above head height."""
        boxes = self.c.quiz["flying-buttress"]
        self.assertEqual(len(boxes), (2 * len(G.FLYER_XS) + 4) * (2 * G.FLYER_PARTS + 1))
        for lo, hi in boxes:
            self.assertGreater(lo[2], 2.5, (lo, hi))
            self.assertGreater(math.hypot(max(0.0, (lo[0] + hi[0]) / 2 - G.X1), (lo[1] + hi[1]) / 2), G.Y_NW, (lo, hi))

    def test_tagged_elements_above_head_or_solid(self):
        for tag, boxes in self.c.quiz.items():
            for lo, hi in boxes:
                if lo[2] < 2.0:
                    self.assertIn(tag, LOW_TAGS, (tag, lo, hi))
                    fp = (lo[0], hi[0], lo[1], hi[1], hi[2])
                    self.assertIn(fp, self.c.colliders, (tag, lo, hi))  # the player cannot enter it

    # --- furnishings (plan 2026-11-29, ruling R9 for the tags) ---

    def screen_box(self):
        return (G.SCREEN_X, G.SCREEN_X + G.SCREEN_DEPTH)

    def test_road_to_sanctuary_through_the_screen_door(self):
        """With both aisles fenced off at the screen line, the road reaches the altar standing point:
        the only way is the screen door and the choir between the stalls."""
        sx0, sx1 = self.screen_box()
        fences = [(sx0, sx1, G.SCREEN_HALF - 0.5, 30), (sx0, sx1, -30, -(G.SCREEN_HALF - 0.5))]
        stand = (G.ALTAR[0] - 0.5, 0.0)
        self.assertTrue(reachable(self.c.colliders + fences, (-15, 0), stand, 0.3))
        # and the door is the whole of it: fence the door as well and the sanctuary is cut off
        door = [(sx0, sx1, -G.SCREEN_DOOR_W / 2, G.SCREEN_DOOR_W / 2)]
        self.assertFalse(reachable(self.c.colliders + fences + door, (-15, 0), stand, 0.3))

    def test_screen_door_width(self):
        """The door through the screen is SCREEN_DOOR_W wide and open the full screen depth."""
        sx0, sx1 = self.screen_box()
        half = G.SCREEN_DOOR_W / 2
        for x in (sx0 - 0.3, sx0 + 0.05, (sx0 + sx1) / 2, sx1 - 0.05, sx1 + 0.3):
            self.assertTrue(self.walk.reached(x, 0.0), x)
        blocks = [b for b in self.c.quiz["choir-screen"] if b[0][2] < 2.0]
        self.assertEqual(sorted(round(b[0][1], 6) for b in blocks), [-G.SCREEN_HALF, half])
        self.assertEqual(sorted(round(b[1][1], 6) for b in blocks), [-half, G.SCREEN_HALF])

    def test_aisle_to_sanctuary(self):
        """With the screen door and the choir axis fenced off, each aisle reaches the high altar past
        the east end of the stalls, on a way at least 1.2 m wide (radius 0.6)."""
        sx0, sx1 = self.screen_box()
        fences = [(sx0, sx1, -G.SCREEN_HALF, G.SCREEN_HALF),
                  (G.STALLS_X[0], G.STALLS_X[1] + 0.3, -G.STALLS_Y, G.STALLS_Y)]
        stand = (G.ALTAR[0] - 0.5, 0.0)
        for side in (1, -1):
            start = (30, side * G.AISLE_MID)
            self.assertTrue(reachable(self.c.colliders + fences, start, stand, 0.3), side)
            self.assertTrue(reachable(self.c.colliders + fences, start, (G.X1 - 1.5, side * 3.0), 0.6), side)
            # the way is the gap at the stall ends: close it on both sides (the aisles meet in the
            # nave) and the aisle is cut off
            # and round the apse, through the opening behind the altar
            gaps = [(G.STALLS_X[1], G.X1, s * 5 - 1.2, s * 5 + 1.2) for s in (1, -1)] + [(G.X1 + 6, G.X1 + 8, -2.5, 2.5)]
            self.assertFalse(reachable(self.c.colliders + fences + gaps, start, stand, 0.3), side)

    def test_altar_standing_point(self):
        """The priest's place before the high altar is reachable, under the sanctuary lamp."""
        for y in (0.0, 0.8, -0.8):
            self.assertTrue(self.walk.reached(G.ALTAR[0] - 0.5, y), y)
        (lx, ly), _ = G.SANCTUARY_LAMP
        self.assertTrue(self.walk.reached(lx, ly))

    def test_font_clear_of_the_door(self):
        """The doorway strip from the threshold 8 m into the nave stays walkable, and the font can be
        walked round."""
        half = G.PORTAL_W / 2 - 0.35
        for x in [G.X0 + 0.1 * k for k in range(81)]:
            for y in (-half, 0.0, half):
                self.assertTrue(self.walk.reached(x, y), (x, y))
        (fx, fy), r, _ = G.FONT
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p = (fx + dx * (r + 0.45), fy + dy * (r + 0.45))
            self.assertTrue(self.walk.reached(*p), p)

    def test_upper_levels_reachable(self):
        """The choir screen loft is reached via its north stair (while ground walkers still pass only
        through the central door), the stair's upper underpass stays walkable at ground level, and the
        triforia, the west gallery and the north belfry are reached by the turret stair."""
        sx0, sx1 = self.screen_box()
        pts = list(self.walk.points_in(sx0, sx1, -G.SCREEN_HALF - 0.1, G.SCREEN_HALF + 0.1))
        self.assertGreater(len(pts), 0)
        for x, y in pts:
            if any(f < 1.0 for f in self.walk.floors(x, y)):
                self.assertLess(abs(y), G.SCREEN_DOOR_W / 2, (x, y))
        # Both north and south ends of the choir screen loft are reached at SCREEN_LOFT_Z
        for pt in [(G.SCREEN_X + 1.5, 4.5), (G.SCREEN_X + 1.5, -4.5)]:
            self.assertIn(G.SCREEN_LOFT_Z, self.walk.floors(*pt), pt)
        # Underpass beneath the upper stair flight stays walkable at ground level
        self.assertTrue(any(f < 0.1 for f in self.walk.floors(G.SCREEN_X - 2, 5.5)))
        # Walkable north & south triforia (z = 16.6) and west rose gallery connecting them
        for tx in (12.0, 38.0, G.XT - 1.5):
            self.assertIn(G.TRIFORIUM[0], self.walk.floors(tx, 8.2), tx)
            self.assertIn(G.TRIFORIUM[0], self.walk.floors(tx, -8.2), tx)
        self.assertIn(G.TRIFORIUM[0], self.walk.floors(1.6, 0.0))
        # Walkable north tower belfry (z = 36.0) reached at the top of the stair turret
        self.assertIn(G.TOWER_SOLID, self.walk.floors(4.0, G.TOWER_MID))
        loft = [m for m in self.raw.meshes if m.material == "altar" and m.tag is None and
                geom.bounds(m)[0][2] > 4]
        self.assertEqual(len(loft), 1)
        self.assertAlmostEqual(geom.bounds(loft[0])[1][2], G.SCREEN_LOFT_Z)

    def test_screen_frames_the_altar(self):
        """From the west door at eye height the axis runs through the screen door to the altar: the
        door's head is above the line of sight and the stalls and furniture leave the axis walkable (floor reach, not line of sight)."""
        self.assertGreater(G.SCREEN_DOOR_SPRING + kit.default_rise("pointed", G.SCREEN_DOOR_W), 4.5)
        self.assertLess(G.SCREEN_DOOR_SPRING + kit.default_rise("pointed", G.SCREEN_DOOR_W),
                        G.SCREEN_LOFT_Z - furnish.LOFT_T)
        for x in range(2, int(G.ALTAR[0]) - 1):
            self.assertTrue(self.walk.reached(x, 0.0), x)

    def retables(self):
        return {m.tag: m for m in self.c.meshes if m.material == G.AP.MATERIAL and m.tag in RETABLE_TAGS}

    def test_retables_stand_on_their_altars(self):
        """Each retable is buried 5 cm in its mensa (never flush), within the mensa's footprint, and its
        painted front faces west; the high altar's has no standing cross in front of it."""
        r = self.retables()
        self.assertEqual(set(r), RETABLE_TAGS)
        ax0, ax1, ay0, ay1, atop = G.ALTAR
        sx0, sx1, sy0, sy1, stop = G.SIDE_ALTAR
        south = (sx0, sx1, -sy1, -sy0, stop)
        for tag, (x0, x1, y0, y1, top) in (("crucifixion-retable", G.ALTAR), ("mercy-seat", G.SIDE_ALTAR),
                                           ("margarito-panel", south)):
            lo, hi = geom.bounds(r[tag])
            self.assertAlmostEqual(lo[2], top - 0.05, 6, tag)
            self.assertLess(x0, lo[0], tag)
            self.assertLess(hi[0], x1, tag)
            self.assertLess(y0, lo[1], tag)
            self.assertLess(hi[1], y1, tag)
        self.assertAlmostEqual(geom.bounds(r["crucifixion-retable"])[1][2] - atop, G.AP.canvas("high")[1] * (1 - 0.022), 3)
        self.assertGreater(geom.bounds(r["mercy-seat"])[0][1], 0)  # north
        self.assertLess(geom.bounds(r["margarito-panel"])[1][1], 0)  # south
        # the south side altar's candlesticks stand on the mensa in front of the wider panel
        for x, y in G.SIDE_CANDLES:
            self.assertLess(x + 0.1, G.RETABLE_X["side_s"])

    def test_retable_paintings_map_the_atlas(self):
        """The front above the mensa maps its painting's atlas rectangle left to right as seen from the
        west (north at the left); every other face maps one texel inside that rectangle."""
        for slot in RETABLE_SLOTS:
            tag = G.AP.TAGS[slot]
            m = self.retables()[tag]
            u0, v0, u1, v1 = G.AP.uv_rect(slot)
            x_front = G.RETABLE_X[slot]
            cw, _ = G.AP.canvas(slot)
            yc = (geom.bounds(m)[0][1] + geom.bounds(m)[1][1]) / 2
            area = 0.0
            for f, uv in zip(m.faces, m.uvs):
                pts = [m.verts[k] for k in f]
                for (u, v) in uv:
                    self.assertTrue(u0 - 1e-9 <= u <= u1 + 1e-9 and v0 - 1e-9 <= v <= v1 + 1e-9, (tag, u, v))
                front = all(abs(p[0] - x_front) < 1e-9 for p in pts)
                painted = len(set(uv)) > 1
                if painted:
                    self.assertTrue(front, tag)
                    for p, (u, v) in zip(pts, uv):  # the north edge (y max) is the painting's left
                        self.assertAlmostEqual(u, u0 + (u1 - u0) * (yc - p[1] + cw / 2) / cw, 6)
                    area += geom.polygon_area(pts)
            self.assertGreater(area, 0.8 * cw * G.AP.canvas(slot)[1], tag)

    def test_retable_atlas_is_built(self):
        """The atlas next to the layout was built from this layout (tools/altarpieces.py atlas gothic)."""
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        with open(os.path.join(root, G.AP.JSON)) as fh:
            self.assertEqual(json.load(fh)["layout"], G.AP.layout_hash())

    # --- pier statues, textiles, the footpace (research/topics/gothic-statues-textiles.md) ---

    def tagged(self, tag):
        return [m for m in self.c.meshes if m.tag == tag]

    def test_pier_statues_stand_on_their_consoles(self):
        """Each scanned figure stands on its console's top (1 cm into it) within its footprint, under its
        canopy, and no vertex of it lies more than 5 cm inside its pier (core and four shafts)."""
        px = G.XB + 5 * G.BAY
        for name, (x, y), deg, (x0, x1, y0, y1) in G.PIER_STATUES:
            (m,) = self.tagged(G.STATUE_TAGS[name])
            self.assertIn(name, self.c.sculpture)
            lo, hi = geom.bounds(m)
            self.assertAlmostEqual(lo[2], G.STATUE_Z - 0.01, 4)
            feet = [v for v in m.verts if v[2] < lo[2] + 0.1]
            for v in feet:
                self.assertTrue(x0 < v[0] < x1 and y0 < v[1] < y1, (name, v))
            py = G.SUPPORT_Y if y > 0 else -G.SUPPORT_Y
            shafts = [(px + G.PIER_CORE * math.cos(a), py + G.PIER_CORE * math.sin(a))
                      for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2)]
            for v in m.verts:
                self.assertGreater(math.hypot(v[0] - px, v[1] - py), G.PIER_CORE - 0.05, (name, v))
                for sx, sy in shafts:
                    self.assertGreater(math.hypot(v[0] - sx, v[1] - sy), G.PIER_SHAFT - 0.05, (name, v))
            canopy = [geom.bounds(c) for c in self.c.meshes if c.material == G.CARVED
                      and abs(geom.bounds(c)[0][2] - (G.STATUE_Z + statuary.size(name)[2] + 0.1)) < 1e-6]
            self.assertTrue(any(b[0][0] <= lo[0] + 0.3 and hi[0] - 0.3 <= b[1][0] for b in canopy), name)
            self.assertLess(hi[2], G.STATUE_Z + statuary.size(name)[2] + 0.1)

    def test_pier_statues_face_the_nave(self):
        """The angel faces south from the north pier with its wing along the pier's west face; St
        Kunigunde faces north from the south pier: their fronts (farthest from the back) point at the axis."""
        for name, (x, y), deg, _ in G.PIER_STATUES:
            (m,) = self.tagged(G.STATUE_TAGS[name])
            lo, hi = geom.bounds(m)
            if y > 0:
                self.assertLess(lo[1], y - 1.0)  # reaches toward the axis
                self.assertAlmostEqual(hi[1], y, 3)
            else:
                self.assertAlmostEqual(lo[1], y, 3)
                self.assertGreater(hi[1], y + 0.4)

    def test_footpace_and_steps(self):
        """The high altar stands on a footpace of two steps, each STEP_H high (under the player's stepUp
        of 0.25), and the altar standing point is reached on it."""
        steps = [geom.bounds(m) for m in self.c.meshes if m.material == furnish.STONE and m.tag is None
                 and geom.bounds(m)[0][0] in (G.LOWER_STEP[0], G.FOOTPACE[0])]
        self.assertEqual(sorted(round(b[1][2], 6) for b in steps),
                         [round(G.FLOOR_TOP + G.STEP_H, 6), round(G.FOOTPACE_TOP, 6)])
        self.assertLessEqual(G.STEP_H + G.FLOOR_TOP, 0.25)
        lo, _ = geom.bounds(self.tagged("crucifixion-retable")[0])
        self.assertAlmostEqual(lo[2], G.ALTAR[4] - 0.05, 6)
        self.assertTrue(self.walk.reached(G.ALTAR[0] - 0.5, 0.0))
        self.assertIn(round(G.FOOTPACE_TOP, 6), [round(f, 6) for f in self.walk.floors(G.ALTAR[0] - 0.5, 0.0)])
        for x0, x1, hw in (G.LOWER_STEP, G.FOOTPACE):  # clear of the sedilia and the apse wall
            for sx, sy in ((x1, hw), (x1, -hw)):
                self.assertLess(G.apse_distance(sx, sy), G.APSE_APOTHEM - 1.0)
        (sed,) = [geom.bounds(m) for m in self.raw.meshes if m.tag == "sedilia"]
        self.assertFalse(boxes_overlap(sed, ((G.LOWER_STEP[0], -G.LOWER_STEP[2], 0), (G.LOWER_STEP[1], G.LOWER_STEP[2], 1))))

    def test_carpet_lies_on_the_steps(self):
        """The carpet runs from the floor up both steps to the altar, its top CARPET_T[0] above the stone
        everywhere and sunk below it, ending before the frontal."""
        (m,) = [m for m in self.c.meshes if m.material == G.CARPET_CLOTH and geom.bounds(m)[0][2] < 0.5]
        lo, hi = geom.bounds(m)
        self.assertAlmostEqual(lo[0], G.CARPET[0], 6)
        self.assertLess(hi[0], G.ALTAR[0] - furnish.MENSA_OVER)
        self.assertAlmostEqual(hi[1], G.CARPET[2], 6)
        self.assertLess(G.CARPET[2], G.FOOTPACE[2])

        def stone(x):
            return G.FOOTPACE_TOP if x > G.FOOTPACE[0] else G.FLOOR_TOP + G.STEP_H if x > G.LOWER_STEP[0] else G.FLOOR_TOP

        for x in (G.X1 - 0.2, G.X1 + 0.5, G.X1 + 1.2):
            tops = [v[2] for v in m.verts if abs(v[0] - x) < 0.3 and v[2] > stone(x)]
            self.assertTrue(tops, x)
            self.assertAlmostEqual(max(v[2] for v in m.verts if abs(v[0] - x) < 0.3 and abs(v[2] - stone(x)) < 0.05),
                                   stone(x) + G.CARPET_T[0], 6)
        self.assertAlmostEqual(lo[2], G.FLOOR_TOP - G.CARPET_T[1], 6)
        self.assertEqual(closed_bad_edges(m), [])

    def test_riddels_hang_beside_the_altar(self):
        """Two pleated curtains hang between the riddel posts on either side of the high altar, clear of
        the mensa, the retable and the candlesticks, under their rods; the posts stand on the footpace."""
        cur = self.tagged("riddels")
        self.assertEqual(len(cur), 2)
        (xw, xe), yr = G.RIDDEL_POSTS
        _, _, ay0, ay1, _ = G.ALTAR
        retable = geom.bounds(self.tagged("crucifixion-retable")[0])
        for m in cur:
            lo, hi = geom.bounds(m)
            self.assertEqual(closed_bad_edges(m), [])
            self.assertLess(xw, lo[0])
            self.assertLess(hi[0], xe)
            self.assertGreater(min(abs(lo[1]), abs(hi[1])), ay1 + furnish.MENSA_OVER + 0.3)
            self.assertGreater(min(abs(lo[1]), abs(hi[1])), retable[1][1] + 0.5)
            self.assertAlmostEqual(lo[2], G.RIDDEL_HANG[0], 6)
            self.assertLess(hi[2], G.RIDDEL_ROD[0] - G.RIDDEL_ROD[1])
            self.assertGreater(lo[2], G.FOOTPACE_TOP + 0.05)
            self.assertIn((lo[0], hi[0], lo[1], hi[1], hi[2]), self.c.colliders)
        for x, y in G.ALTAR_CANDLES:
            self.assertLess(abs(y), yr - 0.5)
        posts = [geom.bounds(m) for m in self.c.meshes if m.material == furnish.METAL
                 and abs(geom.bounds(m)[1][2] - G.RIDDEL_POST[1]) < 1e-6]
        self.assertEqual(len(posts), 4)
        for lo, hi in posts:
            self.assertAlmostEqual(lo[2], G.FOOTPACE_TOP - 0.05, 6)
            self.assertTrue(G.FOOTPACE[0] < lo[0] and hi[0] < G.FOOTPACE[1] and abs(lo[1]) < G.FOOTPACE[2])

    def test_dorsals_above_the_stalls(self):
        """The Charlemagne tapestry hangs above the north back row's canopy (facing the choir, south),
        maps its atlas rectangle on its front, and a patterned cloth hangs opposite; both between their
        posts, which stand on the canopy."""
        (m,) = self.tagged("charlemagne-tapestry")
        lo, hi = geom.bounds(m)
        cx, yf, top = G.DORSAL
        self.assertGreater(lo[2], G.CANOPY[1] + 0.1)
        self.assertAlmostEqual(hi[2], top, 6)
        self.assertAlmostEqual(lo[1], yf, 6)
        self.assertLess(hi[1], G.STALLS_Y + 2 * G.STALLS_ROW)
        self.assertGreater(lo[1], G.STALLS_Y + G.STALLS_ROW)
        (ax0, ax1), (bx0, bx1), _, _ = G.DORSAL_POSTS
        self.assertLess(ax1, lo[0])
        self.assertLess(hi[0], bx0)
        self.assertTrue(G.STALLS_X[0] < ax0 and bx1 < G.STALLS_X[1])
        u0, v0, u1, v1 = G.AP.uv_rect("dorsal")
        front = [uv for f, uv in zip(m.faces, m.uvs) if all(abs(m.verts[k][1] - yf) < 1e-9 for k in f)]
        self.assertEqual(len(front), 1)
        self.assertEqual(sorted({round(u, 9) for u, _ in front[0]}), [round(u0, 9), round(u1, 9)])
        south = [geom.bounds(c) for c in self.c.meshes if c.material == G.DORSAL_CLOTH and geom.bounds(c)[0][2] > 3]
        self.assertEqual(len(south), 1)
        self.assertAlmostEqual(south[0][1][1], -yf, 6)

    def test_lamps_and_candles(self):
        side = [(x, s * y) for x, y in G.SIDE_CANDLES for s in (1, -1)]
        self.assertEqual(sorted((round(x, 6), round(y, 6)) for x, y, _ in self.c.candles),
                         sorted((round(x, 6), round(y, 6)) for x, y in list(G.ALTAR_CANDLES) + side))
        for x, y, z in self.c.candles:
            top = G.ALTAR[4] if x > G.ALTAR[0] else G.SIDE_ALTAR[4]
            self.assertAlmostEqual(z, top + G.ALTAR_CANDLESTICK_H)
        rood = [p for p in self.c.lamps if p[0] < G.X1]
        self.assertEqual(len(rood), 3)
        for x, y, z in rood:  # on the front parapet of the loft, in front of the rood
            self.assertLess(G.SCREEN_X - furnish.LOFT_OVER, x)
            self.assertLess(x, G.SCREEN_X - furnish.LOFT_OVER + furnish.PARAPET_T)
            self.assertAlmostEqual(z, G.SCREEN_LOFT_Z + G.SCREEN_PARAPET_H + 0.07)
        (lamp,) = [p for p in self.c.lamps if p[0] >= G.X1]
        self.assertEqual(lamp[:2], G.SANCTUARY_LAMP[0])
        self.assertLess(lamp[0], G.ALTAR[0])

    def test_lamp_hangs_from_the_vault(self):
        (rod,) = [m for m in self.raw.meshes if m.material == "metal_brass" and geom.bounds(m)[1][2] > 20 and geom.bounds(m)[0][2] < 10]
        lo, hi = geom.bounds(rod)
        self.assertGreater(hi[2], G.vault_intrados(*G.SANCTUARY_LAMP[0]))
        self.assertLess(hi[2], G.vault_intrados(*G.SANCTUARY_LAMP[0]) + 0.3)

    def test_sedilia_and_piscina_on_the_apse_wall(self):
        """Their backs lie on the inner faces of apse facets 0 and 1 (south-east of the altar)."""
        sed = [m for m in self.raw.meshes if m.tag == "sedilia"]
        pis = [m for m in self.raw.meshes if m.material == "altar" and m.tag is None and
               geom.bounds(m)[0][0] > G.ALTAR[1] + 0.5]
        pis = [m for m in pis if max(G.apse_distance(x, y) for x, y, _ in m.verts) < G.APSE_R]  # not the chapels' altars
        self.assertEqual(len(sed), 1)
        self.assertEqual(len(pis), 1)
        for m in sed + pis:
            d = max(G.apse_distance(x, y) for x, y, _ in m.verts)
            self.assertAlmostEqual(d, G.APSE_APOTHEM, places=6)
            for x, y, _ in m.verts:
                self.assertLess(y, 0)

    def test_stalls_leave_the_choir_open(self):
        """The choir between the front rows is open (|y| < STALLS_Y), the stall backs stay in front of
        the pier plinths, and the stall ends clear pier 8's plinth by at least 1.2 m."""
        for lo, hi in self.c.quiz["choir-stalls"]:
            self.assertGreaterEqual(min(abs(lo[1]), abs(hi[1])), G.STALLS_Y - 1e-9)
            self.assertLessEqual(max(abs(lo[1]), abs(hi[1])), G.SUPPORT_Y - G.PLINTH)
            self.assertGreaterEqual(G.X1 - G.PLINTH - hi[0], 1.2)

    def test_furniture_triangles(self):
        n = sum(furnish.triangles(m) for m in self.raw.meshes if not furnish.measures_ambient(m.material))
        self.assertGreater(n, 2000)
        self.assertLessEqual(n, FURNITURE_TRIANGLES)

    def test_furniture_material(self):
        """Ruling R24: furnishings use furnishing materials only (the stone ones the `altar` stone), so
        none of them counts toward interiorAmbient."""
        for m in self.raw.meshes:
            if m.tag in FURNISHING_TAGS:
                self.assertFalse(furnish.measures_ambient(m.material), (m.tag, m.material))

    def wall_bench_meshes(self):
        """The stone wall benches: altar-stone meshes with their back on an aisle wall's inner face."""
        out = []
        for m in self.raw.meshes:
            lo, hi = geom.bounds(m)
            if m.material == "altar" and m.tag is None and abs(max(abs(lo[1]), abs(hi[1])) - G.Y_AI) < 1e-9:
                out.append(m)
        return out

    def test_wall_benches(self):
        """Stone benches on a step (F156) along both aisle walls, one per bay between the responds:
        backs on the wall's inner face, on the floor, under the window sills, solid for the player."""
        d = furnish.wall_bench_depth()
        top = furnish.WALL_BENCH_STEP_H + furnish.WALL_BENCH_SEAT_H
        got = sorted((round(lo[0], 6), round(hi[0], 6), round(lo[1], 6), round(hi[1], 6))
                     for lo, hi in map(geom.bounds, self.wall_bench_meshes()))
        want = sorted((round(x0, 6), round(x1, 6), round(y0, 6), round(y1, 6)) for x0, x1 in G.wall_benches()
                      for y0, y1 in ((G.Y_AI - d, G.Y_AI), (-G.Y_AI, -G.Y_AI + d)))
        self.assertEqual(len(G.wall_benches()), G.BAYS)
        self.assertEqual(got, want)
        for m in self.wall_bench_meshes():
            lo, hi = geom.bounds(m)
            self.assertEqual(lo[2], 0.0)
            self.assertAlmostEqual(hi[2], top)
            self.assertLess(hi[2], G.AISLE_WIN[2])
            self.assertIn((lo[0], hi[0], lo[1], hi[1], hi[2]), self.c.colliders)
            self.assertFalse(furnish.measures_ambient(m.material))

    def test_wall_benches_leave_gaps(self):
        """Each bench stops at the responds (no overlap with their colliders); the player can stand in front of each."""
        benches = [geom.bounds(m) for m in self.wall_bench_meshes()]
        responds = [c for c in self.c.colliders if c[:4] not in [(lo[0], hi[0], lo[1], hi[1]) for lo, hi in benches]
                    and abs(abs((c[2] + c[3]) / 2) - G.Y_AI) < 0.5 and c[1] - c[0] < 1.0]
        self.assertGreaterEqual(len(responds), 2 * (G.BAYS - 1))
        d = furnish.wall_bench_depth()
        for lo, hi in benches:
            for c in responds:
                self.assertFalse(lo[0] < c[1] - 1e-9 and c[0] + 1e-9 < hi[0] and lo[1] < c[3] and c[2] < hi[1],
                                 (lo, hi, c))
            xm, s = (lo[0] + hi[0]) / 2, 1 if lo[1] > 0 else -1
            self.assertTrue(self.walk.reached(xm, s * (G.Y_AI - d - 0.35)), (xm, s))

    def test_aisles_walkable_beside_the_benches(self):
        """With the nave fenced off, each aisle is walked from its west end to the side altar beside
        the benches on a way at least 1.2 m wide (radius 0.6)."""
        fence = [(G.X0, G.X1, -G.SUPPORT_Y, G.SUPPORT_Y)]
        x0 = G.SIDE_ALTAR[0] - furnish.MENSA_OVER
        for s in (1, -1):
            start = (G.XB + 0.8, s * G.AISLE_MID)
            self.assertTrue(reachable(self.c.colliders + fence, start, (x0 - 0.7, s * G.AISLE_MID), 0.6), s)

    def test_wall_benches_clear_of_the_hall_arches(self):
        """The west benches start BENCH_ARCH_CLEAR east of the aisle's west wall, so the arch from each
        tower hall opens onto free floor."""
        first = min(x0 for x0, _ in G.wall_benches())
        self.assertGreaterEqual(first - G.XB, G.BENCH_ARCH_CLEAR - 1e-9)
        w, _ = G.HALL_ARCH
        for s in (1, -1):
            for y in (G.HALL_ARCH_MID - w / 2 + 0.35, G.HALL_ARCH_MID, G.HALL_ARCH_MID + w / 2 - 0.35):
                self.assertTrue(self.walk.reached(G.XB + 0.5, s * y), (s, y))

    def test_furniture_on_the_floor(self):
        """Floor-standing tagged furniture starts at the floor (z 0); the screen's upper parts start
        higher."""
        for m in self.raw.meshes:
            if m.tag in FURNISHING_TAGS - {"choir-screen"}:
                self.assertEqual(geom.bounds(m)[0][2], 0.0, m.tag)

    # --- windows ---

    def test_window_counts(self):
        ids = [w.id for w in self.c.windows]
        self.assertEqual(len(ids), len(set(ids)))
        n = Counter(i.split("-")[0] for i in ids)
        self.assertEqual(n["clerestory"], 2 * G.BAYS)
        self.assertEqual(n["aisle"], 2 * G.BAYS)
        self.assertEqual(n["choir"], 4 * G.CHOIR_N)  # aisle and clerestory
        self.assertEqual(n["arm"], 2 * (3 + 3 + 6))  # west and east walls, end wall with five lancets and a rose
        self.assertEqual(n["chapel"], 3 * G.APSE_FACETS)
        self.assertEqual(n["apse"], 5)
        self.assertEqual(n["rose"], 1)
        self.assertEqual(n["tower"], 2)
        self.assertEqual(len(ids), 4 * (G.BAYS + G.CHOIR_N) + 24 + 5 + 15 + 3 + 2)
        self.assertEqual(ids[-2:], ["tower-n-rose", "tower-s-rose"])  # numbered last: the others keep their glass

    def test_rose(self):
        (rose,) = [w for w in self.c.windows if w.id == "rose"]
        self.assertEqual(rose.shape, "circle")
        self.assertEqual(rose.inward, (1.0, 0.0, 0.0))
        c0, c1, c2, c3 = rose.corners
        self.assertAlmostEqual(math.dist(c0, c1), G.ROSE_D)
        self.assertAlmostEqual(math.dist(c0, c3), G.ROSE_D)
        self.assertAlmostEqual((c0[2] + c3[2]) / 2, G.ROSE_Z)
        self.assertEqual(G.ROSE_D, 10.0)
        self.assertEqual(G.ROSE_Z, 24.0)

    def test_window_corner_order(self):
        """Every window (the rose by its bounding square): corner 0 bottom left seen from inside,
        c0->c1 left to right and level, c3 straight above c0, c2 above c1."""
        for w in self.c.windows:
            c0, c1, c2, c3 = w.corners
            view = (-w.inward[0], -w.inward[1], -w.inward[2])
            right = (view[1], -view[0], 0.0)
            e01 = [c1[a] - c0[a] for a in range(3)]
            self.assertGreater(sum(e01[a] * right[a] for a in range(3)), 0.1, (w.id, "c0->c1 not left to right"))
            self.assertAlmostEqual(e01[2], 0.0, msg=w.id)
            self.assertGreater(c3[2] - c0[2], 0.5, (w.id, "c3 not above c0"))
            self.assertAlmostEqual(math.hypot(c3[0] - c0[0], c3[1] - c0[1]), 0.0, msg=w.id)
            self.assertGreater(c2[2] - c1[2], 0.5, w.id)
            off = 0.5 + (G.TOWER_RECESS[3] if w.id.startswith("tower") else 0.0)  # tower roses: past the embrasure
            mid = [sum(p[a] for p in w.corners) / 4 + off * w.inward[a] for a in range(3)]
            self.assertTrue(any(inside(mid, b) for b in self.c.interiors) or G.east_end_inside(mid), w.id)

    def test_windows_under_their_vaults(self):
        """The arched head of every clerestory, aisle and apse window stays under the vault's wall
        arch (lunette) on the inner wall face, with 0.1 m to spare."""
        checked = Counter()
        for w in self.c.windows:
            kind = w.id.split("-")[0]
            if kind not in ("clerestory", "aisle", "apse"):
                continue
            c0, c1, _, c3 = w.corners
            wd, ht = math.dist(c0, c1), math.dist(c0, c3)
            rise = kit.default_rise(w.shape, wd)
            for i in range(41):
                t = i / 40
                u = 2 * t - 1
                z = c0[2] + ht - rise + rise * kit.arch_shape(w.shape, u)
                x, y = (c0[0] + t * (c1[0] - c0[0]), c0[1] + t * (c1[1] - c0[1]))
                self.assertLess(z, G.vault_intrados(x, y) - 0.1, (w.id, x, y, z))
                checked[kind] += 1
        self.assertEqual(set(checked), {"clerestory", "aisle", "apse"})

    def test_window_heights(self):
        for w in self.c.windows:
            bot = min(p[2] for p in w.corners)
            if w.id.startswith("clerestory"):
                self.assertGreater(bot, G.aisle_roof_top(G.Y_NW) + 0.2)  # above the aisle roof outside
                self.assertGreaterEqual(bot, G.TRIFORIUM[1])

    # --- vaults, roofs and walls ---

    def test_upper_walk_is_indoors(self):
        # eye points along the west gallery, the tower-bay passages and the triforia (the exposure
        # reads the interiors: a spot outside them is lit as out of doors, 2026-12-13)
        eye = G.TRIFORIUM[0] + 1.65
        pts = [(2.3, s * 7.4, eye) for s in (1, -1)] + [(5.0, s * 7.6, eye) for s in (1, -1)]
        pts += [(G.X0 + 0.7, 0.0, eye), (G.XB + 5, G.NAVE_HALF + 1.2, eye), (G.XB + 5, -(G.NAVE_HALF + 1.2), eye)]
        pts.append((sum(G.TURRET_DOOR_X) / 2, 16.5, 1.65))  # the doorway from the tower hall into the stair turret
        for p in pts:
            self.assertTrue(any(inside(p, b) for b in self.c.interiors), p)

    def test_turret_threshold_is_the_wall_sill(self):
        # no slab inside the turret's east wall with its top on the doorway sill (coplanar faces)
        rx1 = G.TURRET[1]
        ix1 = rx1 - G.TURRET_WALL
        for m in self.raw.meshes:
            lo, hi = geom.bounds(m)
            self.assertFalse(lo[0] >= ix1 - 1e-6 and hi[0] <= rx1 + 1e-6 and abs(hi[2] - 16.0) < 1e-6
                             and lo[1] >= 17.5 and hi[1] <= 18.9, (lo, hi))

    def test_interiors_reach_crowns(self):
        tops = [hi[2] for lo, hi in self.c.interiors if lo[1] < G.TOWER[3] and lo[2] < G.TOWER_SOLID]
        self.assertAlmostEqual(max(tops), G.VAULT_CROWN)
        nave = [b for b in self.c.interiors if b[0][1] <= -G.NAVE_HALF + 1e-9 and b[1][1] >= G.NAVE_HALF - 1e-9]
        self.assertTrue(any(b[1][2] >= G.VAULT_CROWN for b in nave))
        aisles = [b for b in self.c.interiors if b[1][1] >= G.Y_AI - 1e-9 and G.XB - 1e-9 <= b[0][0] < G.X1 - 1e-9]
        self.assertTrue(aisles and all(b[1][2] >= G.AISLE_CROWN for b in aisles))
        # the tower halls' boxes (hall and arch, north and south) stop at the springing (R21: the vault
        # is seen through them, the space above it stays hidden)
        # the strips under the roses reach higher, but stay under the vault (test_tower_rose_clear_of_vault)
        halls = [b for b in self.c.interiors if b[1][0] <= G.XB + 1e-9 and b[0][2] < G.TRIFORIUM[0]  # from the floor: not the passages
                 and b[1][1] <= G.HALL[3] + 1e-9  # nor the turret doorway
                 and G.NAVE_HALF < abs(b[0][1] + b[1][1]) / 2 < G.TOWER[3]]
        self.assertEqual(len(halls), 6)
        low = [b for b in halls if b[1][2] <= G.HALL_SPRING]
        self.assertEqual(len(low), 4)
        self.assertTrue(all(G.HALL_ARCH[1] <= b[1][2] for b in low))
        apse = [b for b in self.c.interiors if b[0][0] >= G.X1 - 1e-9]
        self.assertTrue(apse and all(b[1][2] >= min(G.VAULT_CROWN, G.CHAPEL_SPRING + G.CHAPEL_RISE) for b in apse))
        self.assertLessEqual(len(self.c.interiors), 48)  # MAX_BOXES of the page's glass light and preview light

    def test_interiors_inside_walls(self):
        """Interior boxes stay inside the building plan (exposure and the hidden-face test rely on it)."""
        rx0, rx1, ry0, ry1 = G.TURRET
        tw = G.TURRET_WALL
        for (x0, y0, z0), (x1, y1, z1) in self.c.interiors:
            is_tri = z0 >= G.TRIFORIUM[0] - 1e-9 and (y0 >= G.NAVE_HALF or y1 <= -G.NAVE_HALF) and z1 <= G.TRIFORIUM[1]
            is_belfry = z0 >= G.TOWER_SOLID and x0 >= G.TOWER[0] and x1 <= G.TOWER[1] and y0 >= G.TOWER[2] and y1 <= G.TOWER[3]
            is_turret = rx0 + tw - 1e-9 <= x0 and x1 <= rx1 - tw + 1e-9 and ry0 + tw - 1e-9 <= y0 and y1 <= ry1 - tw + 1e-9
            if is_turret:
                self.assertEqual(z0, 0.0)
                continue
            is_turret_door = (x0, x1) == G.TURRET_DOOR_X and y0 >= G.HALL[3] - 1e-9 and y1 <= ry0 + tw + 1e-9
            if is_tri or is_belfry or is_turret_door:
                continue
            self.assertEqual(z0, 0.0)
            for x in (x0, x1):
                for y in (y0, y1):
                    if x > G.X1 + 1e-9:
                        ok = (G.apse_distance(x, y) <= G.APSE_APOTHEM + 1e-9 if z1 > G.AISLE_CROWN
                              else G.east_end_inside((x, y, 1.0)) or G.east_end_inside((x - 1e-6, y, 1.0)))
                        self.assertTrue(ok, (x, y))
                    elif G.XT - 1e-9 <= x <= G.XC + 1e-9 and abs(y) > G.Y_AI:
                        self.assertLessEqual(abs(y), G.ARM_END + 1e-9)
                    else:
                        self.assertGreaterEqual(x, G.X0 - 1e-9)
                        hall = x <= G.XB + 1e-9 and G.HALL[2] - 1e-9 <= abs(y) <= G.HALL[3] + 1e-9
                        ok = abs(y) <= G.NAVE_HALF + 1e-9 or (x >= G.XB - 1e-9 and abs(y) <= G.Y_AI + 1e-9) or hall
                        self.assertTrue(ok, (x, y))

    def test_apse_walls_seen_through_interior_boxes(self):
        """Every point of the apse facets' inner faces up to the crown counts as seen by the build's
        hidden-face test (R21): the segment from just in front of it to the apse axis crosses an
        interior box. (The first build blackened the facets above the lancets, before R21.)"""
        V, normals = G._apse_plan()
        n = 0
        for (ax, ay), (bx, by), nrm in zip(V, V[1:], normals):
            for i in range(41):
                t = i / 40
                for z in (0.5, 10.0, 25.0, G.VAULT_CROWN - 0.5):
                    p = (ax + t * (bx - ax) - 0.02 * nrm[0], ay + t * (by - ay) - 0.02 * nrm[1], z)
                    n += 1
                    self.assertTrue(any(geom.segment_hits_box(p, (G.X1 + 0.5, 0.0, z), b) for b in self.c.interiors), p)
        self.assertEqual(n, 41 * 4 * G.APSE_FACETS)

    def test_apse_wall_clear_of_vault(self):
        """No apse wall vertex or face point above the springing lies inside the apse vault plan (its
        shell or the space under it): the facets' inner faces bound the vault."""
        walls = [m for m in self.raw.meshes
                 if m.material == G.STONE and m.tag is None and geom.bounds(m)[0][0] >= G.X1 - 1e-6]
        self.assertGreaterEqual(len(walls), G.APSE_FACETS)
        for m in walls:
            for f in m.faces:
                for p in face_samples(m, f):
                    if p[0] > G.X1 + 1e-6 and p[2] > G.VAULT_SPRING + 1e-6:
                        self.assertGreaterEqual(G.apse_distance(p[0], p[1]), G.APSE_APOTHEM - 1e-6, p)

    def test_apse_vault_meets_nave_vault(self):
        for y in (-6.5, -4, -1, 0, 2, 5.5):
            apse = G.VAULT_SPRING + kit.apse_vault_z(0.0, y, G.APSE_R, G.APSE_FACETS, G.VAULT_RISE, "pointed")
            self.assertAlmostEqual(G.vault_intrados(G.X1, y), apse, places=9)  # the nave's last bay

    def test_roofs_clear_vaults(self):
        """Every vault and rib vertex lies below the underside of the roof that covers it."""
        checked = Counter()
        for m in self.raw.meshes:
            if m.tag != "rib-vault":
                continue
            lo, hi = geom.bounds(m)
            for x, y, z in m.verts:
                checked["v"] += 1
                if hi[0] < G.XB and lo[1] * hi[1] > 0 and min(abs(lo[1]), abs(hi[1])) > G.NAVE_HALF:
                    lim = G.HALL_SLAB  # a tower hall's vault, under the tower's solid slab
                elif hi[2] <= G.CHAPEL_TOP and G.east_end_inside((x, y, 1.0)) and G.chapel_roof_underside(x, y) is not None:
                    lim = G.chapel_roof_underside(x, y)
                elif hi[2] <= G.AISLE_CROWN + 2:
                    lim = G.aisle_roof_underside(abs(y) if x <= G.X1 else G.apse_distance(x, y) / math.cos(G.APSE_HALF))
                elif x > G.X1:
                    lim = G.apse_roof_underside(x, y)
                else:
                    lim = G.nave_roof_underside(abs(y))
                    if G.XT - 0.5 <= lo[0] and hi[0] <= G.XC + 0.5:  # the arms' roofs run north and south
                        lim = max(lim, G.nave_roof_underside(abs(x - G.XM) - 0.5 * G.CROSS_W + G.NAVE_HALF))
                self.assertLess(z, lim, (x, y, z))
        self.assertGreater(checked["v"], 1000)

    def test_flyers_clear_aisle_roof(self):
        flyers = [m for m in self.raw.meshes if m.tag == "flying-buttress" and m.material == G.STONE and
                  geom.bounds(m)[0][2] > G.AISLE_WALL_TOP]
        flyers = [m for m in flyers if not m.faces or geom.bounds(m)[1][2] - geom.bounds(m)[0][2] < 6]  # not the piers
        flyers = [m for m in flyers if geom.bounds(m)[1][1] - geom.bounds(m)[0][1] > 4 / G.FLYER_PARTS]
        flyers = [m for m in flyers if geom.bounds(m)[1][0] <= G.X1 + G.FLYER_W]  # round the apse: test_walkway_flyers
        self.assertEqual(len(flyers), 2 * 2 * G.FLYER_PARTS * len(G.FLYER_XS))
        for m in flyers:
            for x, y, z in m.verts:
                if G.Y_NW + 0.05 < abs(y) < G.Y_AO + G.OVERHANG:
                    self.assertGreater(z, G.aisle_roof_top(abs(y)) + 0.1, (x, y, z))

    def test_materials(self):
        self.assertEqual({m.material for m in self.c.meshes}, MATERIALS)

    # --- integrity ---

    def test_raw_meshes_closed(self):
        for m in self.raw.meshes:
            self.assertEqual(closed_bad_edges(m)[:3], [], (m.material, m.tag, geom.bounds(m)))
            self.assertGreater(geom.signed_volume(m), 0, (m.material, m.tag))

    def test_nothing_ends_in_the_plane_of_the_arms_side_walls(self):
        # an aisle's wall or vault ending flush with the arm's wall face baked black strips (2026-12-29)
        for plane, facing in ((G.XT, 1), (G.XC, -1)):
            for side in (1, -1):
                found = set()
                for i, m in enumerate(self.raw.meshes):
                    for f in m.faces:
                        pts = [m.verts[j] for j in f]
                        if all(abs(p[0] - plane) < 1e-3 and side * p[1] >= G.Y_NW - 1e-6 for p in pts):
                            _, y0, z0 = pts[0]
                            area = sum((b[1] - y0) * (c[2] - z0) - (c[1] - y0) * (b[2] - z0) for b, c in zip(pts[1:], pts[2:])) / 2
                            if area * facing > 0.01:
                                found.add(i)
                self.assertEqual(len(found), 1, (plane, side, [geom.bounds(self.raw.meshes[i]) for i in found]))

    def test_aisle_ribs_end_just_inside_the_arm_walls(self):
        # their lowest pieces, mostly inside the wall, baked black where they came out (2026-12-30)
        faces = (G.XT - G.WALL_T, G.XC + G.WALL_T)
        met = set()
        for m in self.raw.meshes:
            lo, hi = geom.bounds(m)
            if m.tag == "rib-vault" and m.material == G.PIER and hi[2] < G.AISLE_CROWN + 1 and min(abs(lo[1]), abs(hi[1])) > G.NAVE_HALF:
                if lo[0] < faces[0] < hi[0]:
                    self.assertAlmostEqual(hi[0], faces[0] + G.RIB_IN_WALL)
                    met.add((0, lo[1] > 0))
                if lo[0] < faces[1] < hi[0]:
                    self.assertAlmostEqual(lo[0], faces[1] - G.RIB_IN_WALL)
                    met.add((1, lo[1] > 0))
        self.assertEqual(len(met), 4)

    def test_walls_between_aisles_and_arms_are_painted(self):
        # faces running from the aisle up past its vault stayed bare stone (2026-12-30)
        seen = {}
        for m in self.c.meshes:
            for i, f in enumerate(m.faces):
                pts = [m.verts[j] for j in f]
                x, y, z = (sum(p[k] for p in pts) / len(pts) for k in range(3))
                for plane in (G.XT - G.WALL_T, G.XC + G.WALL_T):
                    if m.material in (G.STONE, G.COAT) and all(abs(p[0] - plane) < 1e-3 for p in pts) and G.Y_NW < abs(y) < G.Y_AI and min(p[2] for p in pts) < G.AISLE_CROWN - 0.1:
                        self.assertLess(max(p[2] for p in pts), G.AISLE_CROWN + 0.01)
                        seen.setdefault((plane, y > 0), set()).add(m.material)
        self.assertEqual(len(seen), 4)
        for materials in seen.values():
            self.assertEqual(materials, {G.COAT})

    def test_no_mesh_problems_and_uvs(self):
        for m in self.c.meshes:
            self.assertEqual(geom.mesh_problems(m), [], (m.material, m.tag))
            self.assertIsNotNone(m.uvs)

    def test_manifest_serialises(self):
        m = manifest(self.c)
        s = json.dumps(m)
        self.assertNotIn("NaN", s)
        self.assertEqual(m["id"], "gothic")
        self.assertEqual(m["door"], {"x": 0, "z": 0, "width": 4})
        self.assertEqual(m["panel"], [-14, 0, -9])
        self.assertEqual(len(m["candles"]), len(G.ALTAR_CANDLES) + 2 * len(G.SIDE_CANDLES))
        self.assertEqual(len(m["lamps"]), 4)
        self.assertEqual({q["id"] for q in m["quiz"]}, TAGS)
        self.assertEqual(len(m["quiz"]), sum(len(b) for b in self.c.quiz.values()))
        self.assertEqual(sum(1 for w in m["windows"] if w["glass"] == "stained"), len(self.c.windows))

    def test_deterministic(self):
        self.assertEqual(json.dumps(manifest(G.build())), json.dumps(manifest(self.c)))


if __name__ == "__main__":
    unittest.main()
