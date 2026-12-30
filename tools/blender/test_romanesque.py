"""Tests for churches/romanesque.py. Run: python3 -I tools/blender/test_romanesque.py"""
import json
import math
import os
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import furnish  # noqa: E402
import geom  # noqa: E402
from church import manifest  # noqa: E402
from churches import romanesque as R  # noqa: E402
from reach import flood, reachable  # noqa: E402
from kit import Opening  # noqa: E402

FURNISHING_TAGS = {"choir-stalls", "font", "side-altar"}
TAGS = {"barrel-vault", "groin-vault", "round-arch", "apse", "west-towers"} | FURNISHING_TAGS
LOW_TAGS = {"west-towers"} | FURNISHING_TAGS  # tags that may start below 2 m: solid, footprint collides (R9)
MATERIALS = {"rood_panel", "limewash", "limewash_red", "floor_sectile", "apse_painting", "apse_band", "paint_romanesque", "stone_romanesque", "plaster_romanesque", "stone_romanesque_pier", "floor_flag", "roof_tile", "altar",
             "wood_door", "glass_clear", "wood_furniture", "frontal_romanesque", "metal_brass"}
FURNITURE_TRIANGLES = 6000  # plan section 2


def overlaps(a, b):
    return a[0] < b[1] and b[0] < a[1] and a[2] < b[3] and b[2] < a[3]


def inside(p, box, tol=0.0):
    (x0, y0, z0), (x1, y1, z1) = box
    return x0 - tol <= p[0] <= x1 + tol and y0 - tol <= p[1] <= y1 + tol and z0 - tol <= p[2] <= z1 + tol


def point_in_convex(p, poly):
    """poly: counter-clockwise convex polygon."""
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax) < 0:
            return False
    return True


def dist_to_polyline(p, poly):
    best = math.inf
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy))
    return best


def centroid(m, i):
    pts = [m.verts[k] for k in m.faces[i]]
    return tuple(sum(p[a] for p in pts) / len(pts) for a in range(3))


class RomanesqueTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = R.build()
        cls.raw = R.compose()
        cls.walk = flood(cls.c.colliders, (-10, 0), 0.3)  # everywhere a player centre can reach

    def on_floor(self, p, h):
        """Is the floor at height h reached at plan point p?"""
        g = self.walk._g
        k = int((p[0] - g.gx0) / g.cell) * g.ny + int((p[1] - g.gy0) / g.cell)
        return any(abs(f - h) < 1e-6 for f in g.seen.get(k, ()))

    # --- brief ---

    def test_arm_walls_are_painted_where_the_aisle_and_the_chapel_end(self):
        # faces running from the aisle up past its vault stayed bare stone (2026-12-30)
        seen = {}
        for m in self.c.meshes:
            if m.tag or m.material not in (R.STONE, R.PLASTER):  # (tagged: the vaults, whose shell edges are hidden)
                continue
            for f in m.faces:
                pts = [m.verts[j] for j in f]
                x, y, z = (sum(p[k] for p in pts) / len(pts) for k in range(3))
                for plane, y0, y1, top in ((R.X1, R.Y_NW, R.Y_AI, R.AISLE_CROWN),
                                           (R.XE, R.CHAPEL_Y - R.CHAPEL_R, R.CHAPEL_Y + R.CHAPEL_R, R.CHAPEL_SPRING + R.CHAPEL_R)):
                    if all(abs(p[0] - plane) < 1e-3 for p in pts) and y0 < abs(y) < y1 and min(p[2] for p in pts) < top - 0.1:
                        self.assertLess(max(p[2] for p in pts), top + 0.01)
                        seen.setdefault((plane, y > 0), set()).add(m.material)
        self.assertEqual(len(seen), 4)
        for materials in seen.values():
            self.assertEqual(materials, {R.PLASTER})

    def test_identity(self):
        self.assertEqual(self.c.id, "romanesque")
        self.assertEqual(self.c.era, 3)

    def test_quiz_tags(self):
        q = self.c.quiz
        self.assertEqual(set(q), TAGS)
        for tag, boxes in q.items():
            self.assertGreater(len(boxes), 0, tag)
        for tag, ymin in (("groin-vault", 5), ("round-arch", 5), ("west-towers", 5), ("choir-stalls", 3),
                          ("side-altar", 5)):
            ys = [(lo[1] + hi[1]) / 2 for lo, hi in q[tag]]
            self.assertTrue(any(y > ymin for y in ys) and any(y < -ymin for y in ys), tag)
        self.assertGreaterEqual(len(q["groin-vault"]), 2 * R.BAYS)

    def test_quiz_boxes_hold_no_player(self):
        """No quiz box contains a walkable player position (feet to eye height 1.65)."""
        for tag, boxes in self.c.quiz.items():
            for lo, hi in boxes:
                for z in (0.05, 1.0, 1.65):
                    if lo[2] <= z <= hi[2]:
                        hits = list(self.walk.points_in(lo[0], hi[0], lo[1], hi[1]))
                        self.assertEqual(hits[:3], [], (tag, lo, hi, z))
                    if lo[2] <= R.CHOIR_Z + z <= hi[2]:
                        hits = [p for p in self.walk.points_in(lo[0], hi[0], lo[1], hi[1]) if self.on_floor(p, R.CHOIR_Z)]
                        self.assertEqual(hits[:3], [], (tag, lo, hi, z))
        stand = (R.ALTAR[0] - 0.5, 0.0, R.CHOIR_Z + 1.65)  # in front of the altar
        self.assertTrue(self.walk.reached(stand[0], stand[1]))
        for p in [(-3, 0, 1.6), (-0.95, 0, 2.5), stand, (-10, 0, 1.65), (0, 0, 1.65), (44, 7, 1.65)]:
            for tag, boxes in self.c.quiz.items():
                for b in boxes:
                    self.assertFalse(inside(p, b), (p, tag, b))

    def test_tagged_elements_above_head_or_solid(self):
        """R9: a tagged mesh starting below 2 m is solid and its footprint is a collider."""
        for tag, boxes in self.c.quiz.items():
            for lo, hi in boxes:
                if lo[2] < 2.0:
                    self.assertIn(tag, LOW_TAGS, (tag, lo, hi))
                    self.assertIn((lo[0], hi[0], lo[1], hi[1], hi[2]), self.c.colliders, (tag, lo, hi))

    def test_apse_walls_keep_player_out(self):
        """Walking from outside never brings the player centre within 0.3 m of the apse wall's
        outer faces, and no reachable cell lies inside the wall."""
        inner, outer = R.apse_outlines()
        for x, y in self.walk.points_in(R.XA + 1e-9, R.XA + 8.5, -8.5, 8.5):
            if point_in_convex((x, y), outer):
                self.assertTrue(point_in_convex((x, y), inner), (x, y))
            else:
                self.assertGreaterEqual(dist_to_polyline((x, y), outer), 0.3, (x, y))

    def test_height(self):
        lo, hi = self.bounds()
        self.assertGreaterEqual(hi[2] - lo[2], 25)
        self.assertLessEqual(hi[2] - lo[2], 36)

    def test_door(self):
        self.assertEqual(self.c.door[2], 3)
        self.assertEqual(self.c.door[:2], (0.0, 0.0))

    def test_windows_clear(self):
        self.assertGreater(len(self.c.windows), 0)
        for w in self.c.windows:
            self.assertEqual(w.glass, "clear", w.id)

    def test_road_to_altar(self):
        self.assertTrue(reachable(self.c.colliders, (-10, 0), (R.ALTAR[0] - 0.5, 0), 0.3))

    def test_arcade_gaps(self):
        """Each bay: nave centre line to aisle centre line, fenced off from the other bays."""
        for side in (1, -1):
            for i in range(R.BAYS):
                xa, xb = R.X0 + i * R.BAY, R.X0 + (i + 1) * R.BAY
                fences = [(xa - 0.05, xa + 0.05, -30, 30), (xb - 0.05, xb + 0.05, -30, 30)]
                xm = (xa + xb) / 2
                with self.subTest(side=side, bay=i):
                    ok = reachable(self.c.colliders + fences, (xm, side * 2), (xm, side * R.AISLE_MID), 0.6)
                    self.assertTrue(ok)

    # --- furnishings (plan 2026-11-29, ruling R9 for the tags) ---

    def test_road_to_apse_through_the_choir(self):
        """The choir axis between the stall rows is open: fence off the space behind the stalls and
        the aisles, and the road still reaches the apse."""
        sx0, sx1 = R.STALLS_X
        fences = [(sx0, sx1, R.STALLS_Y, 30), (sx0, sx1, -30, -R.STALLS_Y)]
        self.assertTrue(reachable(self.c.colliders + fences, (-10, 0), (R.XA + 1, 0), 0.3))
        self.assertTrue(reachable(self.c.colliders + fences, (-10, 0), (R.ALTAR[0] - 0.5, 0), 0.3))
        # the passage between the desk fronts is a wide floor (at least 4 m clear), not just a gap
        self.assertTrue(reachable(self.c.colliders, (sx0 + 1, 0), (sx1 - 1, 0), 2.0))

    def test_aisle_to_sanctuary(self):
        """With the choir axis and the slots behind the stalls fenced off, each aisle still reaches the
        stair to the high altar round the east end of the stalls, by a passage 1.2 m wide."""
        sx0, sx1 = R.STALLS_X
        back = R.STALLS_Y + R.STALLS_DEPTH
        fence = [(sx0 - 3, sx1, -R.STALLS_Y, R.STALLS_Y),
                 (sx0, sx1, back - 0.01, R.NAVE_HALF), (sx0, sx1, -R.NAVE_HALF, -(back - 0.01))]
        for side in (1, -1):
            self.assertTrue(reachable(self.c.colliders + fence, (20, side * R.AISLE_MID), (R.STAIR_X0 + 1, 0), 0.6), side)

    def test_crypt(self):
        """Both ways in lead from the arms to the crypt's altar, under the choir, by a way 1.2 m wide; the
        choir floor above is reached by the stair only."""
        for side in (1, -1):
            fence = [(R.XC1, R.XE, min(0, -side * 9), max(0, -side * 9))]
            self.assertTrue(reachable(self.c.colliders + fence, (45, side * 9), (R.CRYPT_ALTAR[0] - 0.7, 0), 0.6), side)
        x = R.CRYPT_ALTAR[0] - 0.5
        self.assertTrue(self.on_floor((x, 0), 0.0) and self.on_floor((R.XE + 1, 0), R.CHOIR_Z))
        blocked = flood(self.c.colliders + [(R.STAIR_X0, R.STAIR_X0 + 0.3, -R.STAIR_HALF, R.STAIR_HALF)], (-10, 0), 0.3)
        g = blocked._g
        self.assertFalse(any(h > 3 for hs in g.seen.values() for h in hs))

    def test_transept_walk(self):
        """Each arm is walked from its aisle through the arch, to the end wall and to the chapel's altar."""
        for side in (1, -1):
            fence = [(R.X0, R.X1, -R.SUPPORT_Y, R.SUPPORT_Y), (R.X1, R.XE, -R.Y_NW, R.Y_NW)]
            for p in ((R.XM, R.ARM_END - 0.7), (R.SIDE_ALTAR[0] - 0.7, R.CHAPEL_Y)):
                self.assertTrue(reachable(self.c.colliders + fence, (20, side * R.AISLE_MID), (p[0], side * p[1]), 0.5), (side, p))

    def test_altar_standing_point(self):
        """The priest's place before the high altar is reachable and clear of the candlesticks."""
        for x, y in ((R.ALTAR[0] - 0.5, 0.0), (R.ALTAR[0] - 0.5, 0.8), (R.ALTAR[0] - 0.5, -0.8)):
            self.assertTrue(self.walk.reached(x, y), (x, y))

    def test_font_clear_of_the_door(self):
        """The doorway strip from the threshold 8 m into the nave stays walkable, and the font can be
        walked round."""
        half = R.DOOR_W / 2 - 0.35
        for x in [R.X0 + 0.1 * k for k in range(81)]:
            for y in (-half, 0.0, half):
                self.assertTrue(self.walk.reached(x, y), (x, y))
        (fx, fy), r, _ = R.FONT
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p = (fx + dx * (r + 0.45), fy + dy * (r + 0.45))
            self.assertTrue(self.walk.reached(*p), p)

    def test_holy_cross_altar_walk_round(self):
        x0, x1, y0, y1, _ = R.HOLY_CROSS
        xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
        for p in ((x0 - 0.5, ym), (x1 + 0.5, ym), (xm, y0 - 0.5), (xm, y1 + 0.5)):
            self.assertTrue(self.walk.reached(*p), p)

    def test_night_lanterns_flank_the_west_portal(self):
        """Two lanterns on the porch's back wall, clear of it and of the portal, above head height;
        the church has a baked night."""
        self.assertTrue(self.c.night)
        self.assertEqual(len(self.c.lanterns), 2)
        (x1, y1, z1, w1), (x2, y2, z2, w2) = self.c.lanterns
        self.assertEqual((x1, z1, w1), (x2, z2, w2))
        self.assertEqual(y1, -y2)
        self.assertEqual(w1, (1.0, 0.0))  # the wall is east of them
        self.assertAlmostEqual(-R.X0 - x1, R.LANTERN_OFF)
        self.assertGreater(abs(y1), 2.46 + 1.0)  # beside the portal's jambs (y +-2.46)
        self.assertLess(abs(y1), 6.0 - 1.0)  # and inside the porch between the towers (y +-6)
        self.assertGreater(z1, 2.2)
        m = manifest(self.c)
        self.assertEqual(len(m["lanterns"]), 2)
        self.assertEqual(m["lanterns"][0]["wall"], [1.0, 0.0, 0.0])
        self.assertIn("looks", m["night"])

    def test_candles_on_the_candlesticks_and_lamps_on_the_beam(self):
        self.assertEqual(sorted((round(x, 6), round(y, 6)) for x, y, _ in self.c.candles),
                         sorted((round(x, 6), y) for x, y in R.CANDLESTICKS))
        for p in self.c.candles:
            self.assertAlmostEqual(p[2], R.CHOIR_Z + R.CANDLESTICK_H)
        self.assertEqual(len(self.c.lamps), 5)
        self.assertEqual([(x, y) for x, y, _ in self.c.lamps[3:]], list(R.CRYPT_LIGHTS))
        for x, y, z in self.c.lamps[:3]:
            self.assertLess(abs(x - R.BEAM_X), R.BEAM_W / 2)
            self.assertLess(abs(y), R.NAVE_HALF - 0.4)
            self.assertGreater(z, R.BEAM_Z)
            self.assertLess(z, R.BEAM_Z + 0.1)
        # the light in front of the rood stands on the west half of the beam, on the axis
        front = min(self.c.lamps[:3], key=lambda p: abs(p[1]))
        self.assertAlmostEqual(front[1], 0.0)
        self.assertLess(front[0], R.BEAM_X)

    def test_beam_rests_in_the_jambs(self):
        (beam,) = [m for m in self.raw.meshes if m.material == "wood_furniture" and geom.bounds(m)[0][2] > 5]
        lo, hi = geom.bounds(beam)
        self.assertAlmostEqual(hi[2], R.BEAM_Z)
        self.assertAlmostEqual((lo[0] + hi[0]) / 2, R.BEAM_X)
        self.assertGreater(hi[1], R.NAVE_HALF)  # into the arch's jambs
        self.assertLess(hi[1], R.Y_NW)
        self.assertLess(lo[1], -R.NAVE_HALF)

    def test_furniture_triangles(self):
        n = sum(furnish.triangles(m) for m in self.raw.meshes if not furnish.measures_ambient(m.material))
        self.assertGreater(n, 1000)
        self.assertLessEqual(n, FURNITURE_TRIANGLES)

    def wall_bench_meshes(self):
        """The stone wall benches: altar-stone meshes with their back on an aisle wall's inner face."""
        out = []
        for m in self.raw.meshes:
            lo, hi = geom.bounds(m)
            if m.material == "altar" and m.tag is None and abs(max(abs(lo[1]), abs(hi[1])) - R.Y_AI) < 1e-9:
                out.append(m)
        return out

    def test_wall_benches(self):
        """Stone benches on a step (F156) along both aisle walls, one per bay between the responds:
        backs on the wall's inner face, on the floor, under the window sills, solid for the player."""
        d = furnish.wall_bench_depth()
        top = furnish.WALL_BENCH_STEP_H + furnish.WALL_BENCH_SEAT_H
        got = sorted((round(lo[0], 6), round(hi[0], 6), round(lo[1], 6), round(hi[1], 6))
                     for lo, hi in map(geom.bounds, self.wall_bench_meshes()))
        want = sorted((round(x0, 6), round(x1, 6), round(y0, 6), round(y1, 6)) for x0, x1 in R.wall_benches()
                      for y0, y1 in ((R.Y_AI - d, R.Y_AI), (-R.Y_AI, -R.Y_AI + d)))
        self.assertEqual(len(R.wall_benches()), R.BAYS)
        self.assertEqual(got, want)
        for m in self.wall_bench_meshes():
            lo, hi = geom.bounds(m)
            self.assertEqual(lo[2], 0.0)
            self.assertAlmostEqual(hi[2], top)
            self.assertLess(hi[2], R.AISLE_WIN[2])
            self.assertIn((lo[0], hi[0], lo[1], hi[1], hi[2]), self.c.colliders)
            self.assertFalse(furnish.measures_ambient(m.material))

    def test_wall_benches_leave_gaps(self):
        """Each bench stops at the responds (no overlap with their colliders); the player can stand in front of each."""
        benches = [geom.bounds(m) for m in self.wall_bench_meshes()]
        responds = [c for c in self.c.colliders if c[:4] not in [(lo[0], hi[0], lo[1], hi[1]) for lo, hi in benches]
                    and abs(abs((c[2] + c[3]) / 2) - R.Y_AI) < 0.5 and c[1] - c[0] < 1.0]
        self.assertGreaterEqual(len(responds), 2 * (R.BAYS - 1))
        d = furnish.wall_bench_depth()
        for lo, hi in benches:
            for c in responds:
                self.assertFalse(lo[0] < c[1] - 1e-9 and c[0] + 1e-9 < hi[0] and lo[1] < c[3] and c[2] < hi[1],
                                 (lo, hi, c))
            xm, s = (lo[0] + hi[0]) / 2, 1 if lo[1] > 0 else -1
            self.assertTrue(self.walk.reached(xm, s * (R.Y_AI - d - 0.35)), (xm, s))

    def test_aisles_walkable_beside_the_benches(self):
        """With the nave fenced off, each aisle is walked from its west end into the transept beside
        the benches on a way at least 1.2 m wide (radius 0.6)."""
        fence = [(R.X0, R.X1, -R.SUPPORT_Y, R.SUPPORT_Y)]
        for s in (1, -1):
            start = (R.X0 + 0.8, s * R.AISLE_MID)
            self.assertTrue(reachable(self.c.colliders + fence, start, (R.XM, s * R.AISLE_MID), 0.6), s)

    def test_furniture_on_the_floor(self):
        """Floor-standing furniture starts at the floor (z 0, the floor top is 2 cm higher)."""
        for m in self.raw.meshes:
            if m.tag in FURNISHING_TAGS:
                self.assertEqual(geom.bounds(m)[0][2], 0.0, m.tag)

    def test_arcade_support_spacing(self):
        """Clear gap between neighbouring arcade colliders along each arcade line is at least 1.2 m."""
        for side in (1, -1):
            yc = side * R.SUPPORT_Y
            xs = sorted((c[0], c[1]) for c in self.c.colliders if c[2] <= yc <= c[3] and c[1] > R.X0 and c[0] < R.X1)
            merged = []
            for a, b in xs:
                if merged and a <= merged[-1][1] + 1e-9:
                    merged[-1][1] = max(merged[-1][1], b)
                else:
                    merged.append([a, b])
            gaps = [q[0] - p[1] for p, q in zip(merged, merged[1:])]
            self.assertEqual(len(gaps), R.BAYS)
            self.assertGreaterEqual(min(gaps), 1.2)

    def test_door_gap_free(self):
        door = (-0.5, 0.5, -1.5, 1.5)
        self.assertEqual([c for c in self.c.colliders if overlaps(c, door)], [])

    # --- controller rulings ---

    def test_materials(self):
        mats = Counter(m.material for m in self.c.meshes)
        self.assertEqual(set(mats), MATERIALS)

    def faces_at(self, pred):
        return [(m.material, m.tag) for m in self.c.meshes for i in range(len(m.faces)) if pred(m, i)]

    def test_nave_wall_inner_plaster_outer_stone(self):
        def face_on(y, zmin, zmax):
            def pred(m, i):
                p = centroid(m, i)
                n = geom.face_normal(m, i)
                return (abs(p[1] - y) < 1e-6 and zmin < p[2] < zmax and R.X0 + 1 < p[0] < R.X1 - 1
                        and abs(abs(n[1]) - 1) < 1e-9 and m.material in ("stone_romanesque", "plaster_romanesque"))
            return pred
        for side in (1, -1):
            inner = self.faces_at(face_on(side * R.NAVE_HALF, R.ARCADE_SPRING, R.VAULT_SPRING))
            outer = self.faces_at(face_on(side * R.Y_NW, R.AISLE_ROOF_HIGH + 0.1, 30))
            self.assertGreater(len(inner), 10)
            self.assertGreater(len(outer), 10)
            self.assertEqual({mt for mt, _ in inner}, {"plaster_romanesque"})
            self.assertEqual({mt for mt, _ in outer}, {"stone_romanesque"})
            aisle_outer = self.faces_at(face_on(side * R.Y_AO, 0.5, 8))
            aisle_inner = self.faces_at(face_on(side * R.Y_AI, 0.5, 8))
            self.assertEqual({mt for mt, _ in aisle_outer}, {"stone_romanesque"})
            self.assertEqual({mt for mt, _ in aisle_inner}, {"plaster_romanesque"})

    def test_exterior_faces_stone(self):
        """Exterior faces near the interior boxes stay stone: the east wall's east face above the
        apse roof, the apse wall's outer faces and the facade's west face."""
        def pred(m, i):
            p = centroid(m, i)
            n = geom.face_normal(m, i)
            if m.material not in ("stone_romanesque", "plaster_romanesque"):
                return False
            east = abs(p[0] - R.XA) < 1e-6 and n[0] > 0.99 and p[2] > R.CHOIR_Z + R.apse_roof_underside(abs(p[1])) + 0.3
            r = math.hypot(p[0] - R.XA, p[1])
            apse_out = p[0] > R.XA + 0.01 and r > R.APSE_R + R.WALL_T - 0.2 and p[2] < R.CHOIR_Z + R.APSE_WALL_TOP - 0.1 \
                and abs(n[2]) < 0.1 and (n[0] * (p[0] - R.XA) + n[1] * p[1]) > 0
            west = abs(p[0] + R.X0) < 1e-6 and n[0] < -0.99
            return east or apse_out or west
        found = self.faces_at(pred)
        self.assertGreater(len(found), 20)
        self.assertEqual({mt for mt, _ in found}, {"stone_romanesque"})

    def test_vault_intrados_plaster(self):
        def under_vault(m, i):
            p = centroid(m, i)
            return abs(p[1]) < 4.5 and R.VAULT_SPRING + 1 < p[2] < R.VAULT_CROWN and geom.face_normal(m, i)[2] < -0.3
        mats = {mt for mt, tag in self.faces_at(under_vault) if tag == "barrel-vault"}
        self.assertIn("plaster_romanesque", mats)
        apse = {mt for mt, tag in self.faces_at(lambda m, i: geom.face_normal(m, i)[2] < -0.3) if tag == "apse"}
        self.assertIn("plaster_romanesque", apse)

    def test_columns_and_piers_stone(self):
        near = [m for m in self.c.meshes if self.support_mesh(m)]
        self.assertGreaterEqual(len(near), 2 * 7)
        self.assertEqual({m.material for m in near}, {"limewash"})

    def support_mesh(self, m):
        lo, hi = geom.bounds(m)
        return lo[2] <= 0.01 and hi[2] <= R.ARCADE_SPRING + 0.01 and abs((lo[1] + hi[1]) / 2) > 5.5 and \
            abs((lo[1] + hi[1]) / 2) < 6.3 and R.X0 + 2 < lo[0] < R.X1 - 2

    def test_window_geometry(self):
        ids = [w.id for w in self.c.windows]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(sum(1 for i in ids if i.startswith("clerestory")), 2 * R.BAYS)
        self.assertEqual(sum(1 for i in ids if i.startswith("aisle")), 2 * R.BAYS)
        self.assertEqual(sum(1 for i in ids if i.startswith("apse")), 3)
        for w in self.c.windows:
            self.assertEqual(w.shape, "round")
            n = [0.0, 0.0, 0.0]
            pts = w.corners
            for i in range(4):
                (x0, y0, z0), (x1, y1, z1) = pts[i], pts[(i + 1) % 4]
                n[0] += (y0 - y1) * (z0 + z1)
                n[1] += (z0 - z1) * (x0 + x1)
                n[2] += (x0 - x1) * (y0 + y1)
            self.assertGreater(sum(a * b for a, b in zip(n, w.inward)), 0, w.id)
            mid = [sum(p[a] for p in pts) / 4 + 0.5 * w.inward[a] for a in range(3)]
            self.assertTrue(any(inside(mid, b) for b in self.c.interiors), w.id)
            self.assertAlmostEqual(abs(w.corners[2][2] - w.corners[0][2]),
                                   {"clerestory": R.CLERESTORY[1], "aisle": R.AISLE_WIN[1],
                                    "apse": R.APSE_WIN[1], "west": R.WEST_WIN[1], "choir": R.CHOIR_WIN[1],
                                    "crypt": R.CRYPT_WIN[1], "chapel": R.CHAPEL_WIN[1], "arm-w": R.ARM_WIN_W[1],
                                    "arm-e": R.ARM_WIN_E[1] if w.id.startswith("arm-e-") else R.ARM_WIN_LOW[1]}[
                                       w.id[:5] if w.id.startswith("arm") else w.id.split("-")[0]])

    def test_window_corner_order(self):
        """Every window: corner 0 bottom left seen from inside, c0->c1 runs left to right, c3 straight
        above c0 (the glass texture and pane uvs rely on it; mirrored south windows included)."""
        for w in self.c.windows:
            c0, c1, c2, c3 = w.corners
            view = (-w.inward[0], -w.inward[1], -w.inward[2])  # looking out from inside
            right = (view[1], -view[0], 0.0)  # view x up(0,0,1)
            e01 = [c1[a] - c0[a] for a in range(3)]
            self.assertGreater(sum(e01[a] * right[a] for a in range(3)), 0.1, (w.id, "c0->c1 not left to right"))
            self.assertAlmostEqual(e01[2], 0.0, msg=w.id)
            self.assertGreater(c3[2] - c0[2], 0.5, (w.id, "c3 not above c0"))
            self.assertAlmostEqual(math.hypot(c3[0] - c0[0], c3[1] - c0[1]), 0.0, msg=w.id)
            self.assertGreater(c2[2] - c1[2], 0.5, w.id)

    def test_window_heights(self):
        for w in self.c.windows:
            top = max(p[2] for p in w.corners)
            bot = min(p[2] for p in w.corners)
            if w.id.startswith("clerestory"):
                self.assertLessEqual(top, R.VAULT_SPRING)
                self.assertGreater(bot, R.AISLE_ROOF_HIGH)
            if w.id.startswith("aisle"):
                self.assertLessEqual(top, R.AISLE_CROWN - 2.5)
            if w.id.startswith("apse"):
                self.assertLessEqual(top, R.APSE_SPRING + R.CHOIR_Z)
            if w.id.startswith("crypt"):
                self.assertLess(top, R.CRYPT_SPRING + R.CRYPT_RISE)

    def test_quiz_boxes_leave_nave_axis_free(self):
        """Looking up from the nave centre line must not hit the arcade or aisle quiz boxes first."""
        for tag, boxes in self.c.quiz.items():
            if tag == "barrel-vault":
                continue
            for box in boxes:
                for x in (R.X0 + 2.5, (R.X0 + R.X1) / 2, R.X1 - 2.5):
                    for z in (1.6, 6, 10, 17):
                        self.assertFalse(inside((x, 0, z), box), (tag, x, z))

    # --- integrity ---

    def test_raw_meshes_closed(self):
        for m in self.raw.meshes:
            if m.material == "paint_romanesque" and m.verts[0][2] != R.HANGING_Z[0] or m.material == "apse_band":
                continue  # painted wall panels are open shells: no back inside the wall (romanesque_paint.without)
            c = Counter()
            for f in m.faces:
                for k in range(len(f)):
                    c[(f[k], f[(k + 1) % len(f)])] += 1
            bad = [e for e, n in c.items() if n != 1 or c.get((e[1], e[0]), 0) != 1]
            self.assertEqual(bad[:3], [], (m.material, m.tag, geom.bounds(m)))
            self.assertGreater(geom.signed_volume(m), 0, (m.material, m.tag))

    def test_no_mesh_problems_and_uvs(self):
        for m in self.c.meshes:
            self.assertEqual(geom.mesh_problems(m), [], (m.material, m.tag))
            self.assertIsNotNone(m.uvs)

    def test_split_preserves_faces(self):
        self.assertEqual(sum(len(m.faces) for m in self.raw.meshes), sum(len(m.faces) for m in self.c.meshes))

    def test_paint_panels_carry_uvs_inside_their_strip(self):
        import romanesque_paint as rp
        h = rp.SIZE[1]
        bands = [(1 - (r0 + rows) / h, 1 - r0 / h) for r0, rows, _, _ in rp.STRIPS.values()]
        panels = [m for m in R.compose().meshes if m.material == rp.MATERIAL]
        # per side: 4 masonry fields, 4 friezes, 8 dado bays, a hanging, the transept end wall's dado and frieze; and the apse dado
        self.assertEqual(len(panels), 2 * (4 + 4 + R.BAYS + 1 + 2) + 1)
        for m in panels:
            self.assertEqual(geom.mesh_problems(m), [])
            vs = [v for f in m.uvs for _, v in f]
            self.assertTrue(any(lo <= min(vs) and max(vs) <= hi for lo, hi in bands), (min(vs), max(vs)))

    # --- the apostle band (romanesque_apse.py) ---

    def band_panels(self):
        import romanesque_apse as ra
        return [m for m in self.raw.meshes if m.material == ra.MATERIAL]

    def test_band_layout_matches_the_church(self):
        import romanesque_apse as ra
        self.assertEqual((ra.RADIUS, ra.FACETS, ra.SPRING), (R.APSE_R, R.APSE_FACETS, R.APSE_SPRING))
        V, _ = R._apse_plan()
        for i in range(R.APSE_FACETS):
            for p, q in zip(ra.facet_ends(i), (V[i + 1], V[i])):
                self.assertAlmostEqual(p[0] + R.XA, q[0], places=9)
                self.assertAlmostEqual(p[1], q[1], places=9)
        # the half dome's viewpoint: CAMERA_PX is APSE_PAINT_PX in px of the original photograph
        s0 = R.APSE_PAINT_SIZE[0] / 3000
        cx, horizon, focal = R.APSE_PAINT_PX
        for a, b in zip(ra.CAMERA_PX, (cx / s0, 200 + horizon / s0, focal / s0)):
            self.assertAlmostEqual(a, b, places=6)
        self.assertEqual((ra.CAMERA_BACK, ra.CAMERA_BELOW), (R.APSE_PAINT_BACK, R.APSE_PAINT_BELOW))
        # the band starts above the wall split and the drapery, and stops under the springing
        self.assertLess(R.APSE_QUIZ_Z, ra.Z[0])
        self.assertLess(R.APSE_DADO_Z[1], ra.Z[0])
        self.assertLess(ra.Z[1], R.APSE_SPRING)
        self.assertEqual(sorted(sum(ra.HALVES, ())), list(range(R.APSE_FACETS)))

    def test_band_source_lock(self):
        import romanesque_apse as ra
        with open(os.path.join(os.path.dirname(__file__), "..", "..", "assets", "cc0", "LOCK.json")) as fh:
            a = json.load(fh)["assets"][ra.SOURCE]
        x0, y0, x1, y1 = a["crop"]
        self.assertEqual(ra.SOURCE_ORIGIN, (x0 * 3000, y0 * 4000))
        self.assertEqual(a["derivatives"]["color"]["px"], [round((x1 - x0) * 3000), round((y1 - y0) * 4000)])
        self.assertEqual(a["used_by"], ["romanesque"])

    def test_band_side_windows_in_losses(self):
        """The side windows' facets lie in lost segments (the photograph's figures are not cut), the
        axial window's in the photograph's own window."""
        import romanesque_apse as ra
        for i in R.APSE_WINDOW_FACETS:
            lo, hi = -90 + 180 * i / R.APSE_FACETS, -90 + 180 * (i + 1) / R.APSE_FACETS
            mid = (lo + hi) / 2
            k, shift = ra.segment(mid)
            if abs(mid) < 1e-9:
                self.assertEqual(shift, 0.0)
                continue
            self.assertIsNone(shift, i)
            a, b, _ = ra.SEGMENTS[k]
            # the window's splayed opening (half width about 9.3 degrees) stays inside the loss
            half = math.degrees((R.APSE_WIN[0] / 2 + R.SPLAY_APSE + ra.WINDOW_GAP) / R.APSE_R)
            self.assertLessEqual(a + ra.EDGE, mid - half + 1e-6, i)
            self.assertGreaterEqual(b - ra.EDGE, mid + half - 1e-6, i)
        cover = [ra.SEGMENTS[0][0]] + [b for _, b, _ in ra.SEGMENTS]
        self.assertEqual((cover[0], cover[-1]), (-90.0, 90.0))
        for (_, b, _), (a, _, _) in zip(ra.SEGMENTS, ra.SEGMENTS[1:]):
            self.assertEqual(a, b)

    def test_band_panels_embedded_open_shells(self):
        """One panel per facet, PROUD in front of the wall's inner face and EMBED into it; it has no
        back, so every open edge lies behind the wall face; its uvs stay in its half of the image."""
        import romanesque_apse as ra
        V, normals = R._apse_plan()
        panels = self.band_panels()
        self.assertEqual(len(panels), R.APSE_FACETS)
        for i, m in enumerate(panels):
            self.assertEqual(m.tag, "apse")
            (ax, ay), n = V[i + 1], normals[i]
            depth = [(v[0] - ax) * n[0] + (v[1] - ay) * n[1] for v in m.verts]
            self.assertAlmostEqual(min(depth), -ra.PROUD, places=9)
            self.assertAlmostEqual(max(depth), ra.EMBED, places=9)
            self.assertAlmostEqual(min(v[2] for v in m.verts), R.CHOIR_Z + ra.Z[0], places=9)
            self.assertAlmostEqual(max(v[2] for v in m.verts), R.CHOIR_Z + ra.Z[1], places=9)
            c = Counter()
            for f in m.faces:
                for k in range(len(f)):
                    c[(f[k], f[(k + 1) % len(f)])] += 1
            for (a, b), cnt in c.items():
                if c.get((b, a), 0) != 1:
                    self.assertGreater(min(depth[a], depth[b]), 0.0, (i, m.verts[a], m.verts[b]))
            h, _, _ = ra.half_of(i)
            vs = [v for f in m.uvs for _, v in f]
            lo, hi = (0.5, 1.0) if h == 0 else (0.0, 0.5)
            self.assertTrue(lo <= min(vs) and max(vs) <= hi, (i, min(vs), max(vs)))
            self.assertEqual(geom.mesh_problems(m), [])

    def test_band_opening_clears_the_window(self):
        """On a window facet the painted plaster stops WINDOW_GAP outside the wall's splayed opening."""
        import romanesque_apse as ra
        op = Opening(1.0, R.APSE_WIN[0], R.APSE_WIN[2] - R.APSE_QUIZ_Z,
                     R.APSE_WIN[2] - R.APSE_QUIZ_Z + R.APSE_WIN[1] - R.APSE_WIN[0] / 2, "round", splay=R.SPLAY_APSE)
        b = R.apse_band_opening(op)
        g = R.SPLAY_APSE + ra.WINDOW_GAP
        self.assertAlmostEqual(b.u0, op.u0 - g)
        self.assertAlmostEqual(b.width, op.width + 2 * g)
        self.assertAlmostEqual(b.sill + ra.Z[0], op.sill + R.APSE_QUIZ_Z - g)
        self.assertAlmostEqual(b.spring + ra.Z[0] + b.rise, op.spring + R.APSE_QUIZ_Z + op.width / 2 + g)
        self.assertGreater(b.sill, 0.0)
        self.assertLess(b.spring + b.rise, ra.Z[1] - ra.Z[0])
        self.assertLess(b.width, ra.facet_length())

    def test_roofs_clear_vaults(self):
        """Every vault vertex lies below the underside of the roof that covers it (the south side
        is an exact mirror of the north, and the roof functions take |y|)."""
        checked = Counter()
        for m in self.raw.meshes:
            lo, hi = geom.bounds(m)
            if m.tag == "barrel-vault":
                arm = R.XC0 - 0.7 <= lo[0] and hi[0] <= R.XC1 + 0.7  # the arms' roofs run north and south
                lim = lambda x, y, arm=arm: R.nave_roof_underside(abs(x - R.XM) if arm else abs(y))  # noqa: E731
            elif m.tag == "groin-vault":
                cross = lo[0] > R.X1  # the crossing's vault, under the tower
                lim = lambda x, y, cross=cross: R.CTOWER_SOLID if cross else R.aisle_roof_underside(abs(y))  # noqa: E731
            elif (m.tag == "apse" and m.material != "roof_tile" and lo[2] >= R.CHOIR_Z + R.APSE_SPRING - 0.01
                  and hi[2] > R.CHOIR_Z + R.APSE_WALL_TOP + 0.5):  # the half dome (the set-back walls tuck into the roof)
                lim = lambda x, y: R.CHOIR_Z + R.apse_roof_underside(math.hypot(x - R.XA, y))  # noqa: E731
            else:
                continue
            checked[m.tag] += 1
            for x, y, z in m.verts:
                self.assertLess(z, lim(x, y), (m.tag, x, y, z))
        self.assertEqual(checked, {"barrel-vault": 9, "groin-vault": 2 * R.BAYS + 1, "apse": 2})  # the dome and its painting

    def test_apse_wall_clear_of_half_dome(self):
        """No apse wall vertex, and no sample point on an apse wall face, lies inside the half
        dome (its shell or the space under it) above the springing: the flat facets used to poke
        through the dome between z 9.9 and 11.95 (ruling R12)."""
        r_out = R.APSE_R + R.DOME_T
        walls = []
        for m in self.raw.meshes:
            (x0, _, z0), (_, _, z1) = geom.bounds(m)
            if m.material == R.STONE and x0 > R.XA - 0.5 and R.CHOIR_Z - 1e-6 <= z0 and z1 <= R.CHOIR_Z + R.APSE_WALL_TOP + 1e-6:
                walls.append(m)
        self.assertGreaterEqual(len(walls), 2 * R.APSE_FACETS)  # facet walls and wedges

        def bad(p):
            x, y, z = p
            return (x > R.XA + 1e-6 and z > R.CHOIR_Z + R.APSE_SPRING + 1e-6
                    and math.dist(p, (R.XA, 0.0, R.CHOIR_Z + R.APSE_SPRING)) < r_out - 1e-6)

        def samples(m, f, k=6):
            p0 = m.verts[f[0]]
            for t in range(1, len(f) - 1):
                p1, p2 = m.verts[f[t]], m.verts[f[t + 1]]
                for i in range(k + 1):
                    for j in range(k + 1 - i):
                        a, b = i / k, j / k
                        yield tuple(p0[c] + a * (p1[c] - p0[c]) + b * (p2[c] - p0[c]) for c in range(3))

        for m in walls:
            for v in m.verts:
                self.assertFalse(bad(v), ("vertex", v))
            for f in m.faces:
                for p in samples(m, f):
                    self.assertFalse(bad(p), ("face point", p))

    def test_manifest_serialises(self):
        m = manifest(self.c)
        s = json.dumps(m)
        self.assertNotIn("NaN", s)
        self.assertEqual(m["id"], "romanesque")
        self.assertEqual(m["door"], {"x": 0, "z": 0, "width": 3})
        self.assertEqual(m["panel"], [-12, 0, -6])
        self.assertEqual(len(m["candles"]), 2)
        self.assertEqual(len(m["lamps"]), 5)
        self.assertEqual([r["id"] for r in m["rooms"]], ["crypt"])
        self.assertEqual({q["id"] for q in m["quiz"]}, TAGS)
        self.assertEqual(len(m["quiz"]), sum(len(b) for b in self.c.quiz.values()))

    def bounds(self):
        bs = [geom.bounds(m) for m in self.c.meshes]
        return (tuple(min(b[0][a] for b in bs) for a in range(3)), tuple(max(b[1][a] for b in bs) for a in range(3)))

    def test_deterministic(self):
        self.assertEqual(json.dumps(manifest(R.build())), json.dumps(manifest(self.c)))


if __name__ == "__main__":
    unittest.main()
