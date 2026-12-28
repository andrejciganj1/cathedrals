"""Tests for church.py and reach.py. Run: python3 -I tools/blender/test_church.py"""
import json
import os
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import geom  # noqa: E402
import kit  # noqa: E402
from church import (Church, Window, cut, extrude, half_lathe, interior_split, manifest,  # noqa: E402
                    mirror_window, opening_window, placed_wall)
from kit import Opening  # noqa: E402
from reach import STEP_UP, flood, reachable  # noqa: E402
from test_fulllight import tuning_number  # noqa: E402


def assert_closed_outward(tc, m, name):
    c = Counter()
    for f in m.faces:
        for k in range(len(f)):
            c[(f[k], f[(k + 1) % len(f)])] += 1
    bad = [e for e, n in c.items() if n != 1 or c.get((e[1], e[0]), 0) != 1]
    tc.assertEqual(bad[:5], [], f"{name}: open or inconsistent edges")
    tc.assertGreater(geom.signed_volume(m), 0, f"{name}: inside out")
    tc.assertEqual(geom.mesh_problems(m), [], name)


def newell(pts):
    n = [0.0, 0.0, 0.0]
    for i in range(len(pts)):
        (x0, y0, z0), (x1, y1, z1) = pts[i], pts[(i + 1) % len(pts)]
        n[0] += (y0 - y1) * (z0 + z1)
        n[1] += (z0 - z1) * (x0 + x1)
        n[2] += (x0 - x1) * (y0 + y1)
    return n


class ManifestTest(unittest.TestCase):
    def small(self):
        c = Church(id="t", era=1)
        c.add(kit.box(0, 4, 1, 2, 0, 3, "stone"))
        c.windows.append(Window("w0", [(1, 2, 3), (2, 2, 3), (2, 2, 4), (1, 2, 4)], (0, -1, 0), "clear", 7, "round"))
        c.door = (0, 0, 3)
        c.panel = (-12, 6, 0)
        c.candles = [(5, 1, 1)]
        c.interiors = [((0, 0, 0), (10, 5, 8))]
        return c

    def test_collider_and_corner_conversion(self):
        m = manifest(self.small())
        self.assertEqual(m["colliders"], [{"x0": 0, "x1": 4, "z0": -2, "z1": -1, "top": 3}])
        self.assertEqual(m["windows"][0]["corners"][0], [1, 3, -2])
        self.assertEqual(m["windows"][0]["inward"], [0, 0, 1])

    def test_keys_and_json(self):
        m = manifest(self.small())
        self.assertEqual(set(m), {"id", "era", "door", "bounds", "colliders", "interiors", "windows",
                                  "quiz", "panel", "candles"})
        self.assertEqual(m["door"], {"x": 0, "z": 0, "width": 3})
        self.assertEqual(m["panel"], [-12, 0, -6])
        self.assertEqual(m["candles"], [[5, 1, -1]])
        self.assertEqual(m["bounds"], {"min": [0, 0, -2], "max": [4, 3, -1]})
        self.assertEqual(m["interiors"], [{"min": [0, 0, -5], "max": [10, 8, 0]}])
        self.assertEqual(set(m["windows"][0]), {"id", "corners", "inward", "glass", "shape"})
        self.assertNotIn("-0.0", json.dumps(m))

    def test_lamps_only_when_present(self):
        """`lamps` (flame-only lights) appears only when the church has any, in three.js axes."""
        c = self.small()
        self.assertNotIn("lamps", manifest(c))
        c.lamps = [(30.9, 2.3, 7.07), (30.9, -2.3, 7.07)]
        m = manifest(c)
        self.assertEqual(m["lamps"], [[30.9, 7.07, -2.3], [30.9, 7.07, 2.3]])
        self.assertEqual(m["candles"], [[5, 1, -1]])

    def test_side_doors_only_when_present(self):
        """`sideDoors` (doorways besides the main door) appears only when the church has any, in
        three.js axes, each with its inward direction."""
        c = self.small()
        self.assertNotIn("sideDoors", manifest(c))
        c.side_doors = [(0.0, 12.0, 3.0, (1.0, 0.0)), (20.0, -9.5, 2.5, (0.0, 1.0))]
        m = manifest(c)
        self.assertEqual(m["sideDoors"], [{"x": 0, "z": -12, "width": 3, "inward": [1, 0, 0]},
                                          {"x": 20, "z": 9.5, "width": 2.5, "inward": [0, 0, -1]}])
        self.assertEqual(m["door"], {"x": 0, "z": 0, "width": 3})

    def test_add_skips_collider_above_two_metres(self):
        c = Church(id="t", era=1)
        c.add(kit.box(0, 1, 0, 1, 5, 6, "stone"))
        self.assertEqual(c.colliders, [])
        c.add(kit.box(0, 1, 0, 1, 1.9, 6, "stone"))
        self.assertEqual(c.colliders, [(0, 1, 0, 1, 6)])
        c.add(kit.box(3, 4, 0, 1, 0, 6, "stone"), collide=False)
        self.assertEqual(len(c.colliders), 1)
        self.assertEqual(len(c.meshes), 3)

    def test_quiz_one_box_per_tagged_mesh(self):
        c = Church(id="t", era=1)
        c.add(kit.box(0, 1, 0, 1, 0, 1, "stone", tag="apse"))
        c.add(kit.box(5, 6, 2, 3, 4, 5, "stone", tag="apse"))
        c.add(kit.box(9, 10, 0, 1, 0, 1, "stone"))
        c.add(kit.box(2, 3, 0, 1, 3, 4, "stone", tag="arch"))
        self.assertEqual(c.quiz, {"apse": [((0, 0, 0), (1, 1, 1)), ((5, 2, 4), (6, 3, 5))],
                                  "arch": [((2, 0, 3), (3, 1, 4))]})
        q = manifest(c)["quiz"]
        self.assertEqual(q, [{"id": "apse", "min": [0, 0, -1], "max": [1, 1, 0]},
                             {"id": "apse", "min": [5, 4, -3], "max": [6, 5, -2]},
                             {"id": "arch", "min": [2, 3, -1], "max": [3, 4, 0]}])


class InteriorSplitTest(unittest.TestCase):
    def test_splits_by_face_centroid(self):
        m = geom.box_uv(kit.box(0, 4, 0, 1, 0, 1, "stone", tag="t"), 2.0)
        out = interior_split([m], [((-1, -1, -1), (1, 2, 2))], {"stone": "plaster"})
        self.assertEqual(sorted((p.material, len(p.faces)) for p in out), [("plaster", 1), ("stone", 5)])
        for p in out:
            self.assertEqual(p.tag, "t")
            self.assertEqual(len(p.uvs), len(p.faces))
            self.assertEqual(geom.mesh_problems(p), [])
        plaster = next(p for p in out if p.material == "plaster")
        self.assertEqual(geom.face_normal(plaster, 0), (-1.0, 0.0, 0.0))
        # same faces (as point lists) and uvs as the original
        orig = sorted((tuple(m.verts[k] for k in f), tuple(uv)) for f, uv in zip(m.faces, m.uvs))
        got = sorted((tuple(p.verts[k] for k in f), tuple(uv)) for p in out for f, uv in zip(p.faces, p.uvs))
        self.assertEqual(orig, got)

    def test_tolerance_whole_and_unmapped(self):
        inside = kit.box(0, 1, 0, 1, 0, 1, "stone")
        other = kit.box(0, 1, 0, 1, 0, 1, "wood")
        far = kit.box(10, 11, 0, 1, 0, 1, "stone")
        box = [((0.04, 0.04, 0.04), (0.96, 0.96, 0.96))]  # faces lie 0.04 outside: within tol
        out = interior_split([inside, other, far], box, {"stone": "plaster"})
        self.assertEqual([p.material for p in out], ["plaster", "wood", "stone"])
        self.assertEqual(len(out[0].faces), 6)
        out = interior_split([inside], box, {"stone": "plaster"}, tol=0.01)
        self.assertEqual([p.material for p in out], ["stone"])


class CutTest(unittest.TestCase):
    def test_a_wall_divided_twice_stays_closed(self):
        """Every face lies on one side of the plane, edges still match, area, volume and uvs are kept."""
        raw = kit.wall(6.0, 4.0, 0.5, [Opening(2.0, 1.5, 0.0, 2.0, "round")], "stone")
        for m in (raw, geom.box_uv(raw, 2.0)):
            c = cut(cut(m, 0, 2.6), 2, 2.4)
            self.assertGreater(len(c.faces), len(m.faces))
            for axis, at in ((0, 2.6), (2, 2.4)):
                for f in c.faces:
                    vals = [c.verts[k][axis] - at for k in f]
                    self.assertFalse(min(vals) < -1e-6 and max(vals) > 1e-6)
            edges = Counter((f[k], f[(k + 1) % len(f)]) for f in c.faces for k in range(len(f)))
            self.assertTrue(all(n == 1 and edges[(b, a)] == 1 for (a, b), n in list(edges.items())))
            self.assertAlmostEqual(geom.area(c), geom.area(m))
            self.assertAlmostEqual(geom.signed_volume(c), geom.signed_volume(m))
            self.assertEqual(geom.mesh_problems(c), [])
            if m.uvs is not None:
                want = geom.box_uv(cut(cut(raw, 0, 2.6), 2, 2.4), 2.0)
                for a, b in zip(c.uvs, want.uvs):
                    for p, q in zip(a, b):
                        self.assertAlmostEqual(p[0], q[0])
                        self.assertAlmostEqual(p[1], q[1])


class HelperTest(unittest.TestCase):
    def test_placed_wall_along_y(self):
        ops = [Opening(2, 1, 0, 1.5, "round")]
        m, fps = placed_wall(5, 4, 0.5, ops, "stone", 90, (1, 10, 0))
        lo, hi = geom.bounds(m)
        self.assertAlmostEqual(lo[0], 0.5)
        self.assertAlmostEqual(hi[0], 1.0)
        self.assertAlmostEqual(lo[1], 10.0)
        self.assertAlmostEqual(hi[1], 15.0)
        self.assertEqual([tuple(round(v, 6) for v in f) for f in fps], [(0.5, 1.0, 10.0, 12.0), (0.5, 1.0, 13.0, 15.0)])
        assert_closed_outward(self, m, "placed wall")

    def test_opening_window_ccw_from_inside(self):
        op = Opening(2, 1, 1, 2, "round")
        for deg, origin, inner in [(0, (0, 5, 3), "front"), (90, (1, 0, 0), "front"), (37, (2, 3, 0), "back")]:
            w, pane = opening_window("w", op, 0.8, deg, origin, inner, seed=4)
            self.assertEqual((w.glass, w.shape, w.seed), ("clear", "round", 4))
            self.assertEqual(len(w.corners), 4)
            n = newell(w.corners)
            self.assertGreater(sum(a * b for a, b in zip(n, w.inward)), 0, (deg, inner))
            self.assertAlmostEqual(sum(a * a for a in w.inward), 1.0)
            zs = sorted(p[2] for p in w.corners)
            self.assertAlmostEqual(zs[0], origin[2] + 1)
            self.assertAlmostEqual(zs[-1], origin[2] + 2.5)
            assert_closed_outward(self, pane, "pane")
            self.assertEqual(pane.material, "glass_clear")

    def test_mirror_window_keeps_corner_roles(self):
        # north wall window seen from inside (looking +y): c0 bottom left = smaller x
        w = Window("n", [(0, 5, 1), (2, 5, 1), (2, 5, 3), (0, 5, 3)], (0, -1, 0), "clear", 1, "round")
        m = mirror_window(w, "s")
        # mirrored to y=-5, seen from inside (looking -y): left is +x
        self.assertEqual(m.corners, [(2, -5, 1), (0, -5, 1), (0, -5, 3), (2, -5, 3)])
        self.assertEqual(m.inward, (0, 1, 0))
        self.assertGreater(sum(a * b for a, b in zip(newell(m.corners), m.inward)), 0)

    def test_extrude_and_half_lathe_closed(self):
        tri = [(0, 0), (2, 0), (1, 3)]
        for axis in "xyz":
            assert_closed_outward(self, extrude(tri, axis, 0, 1, "m"), "extrude " + axis)
            assert_closed_outward(self, extrude(list(reversed(tri)), axis, 0, 1, "m"), "extrude rev " + axis)
        prof = [(0, 4.7), (3, 2.7), (3, 3.0), (0, 5.0)]
        hl = half_lathe(prof, 12, "roof", center=(10, 0))
        assert_closed_outward(self, hl, "half lathe")
        lo, hi = geom.bounds(hl)
        self.assertAlmostEqual(lo[0], 10)
        self.assertAlmostEqual(hi[0], 13)
        self.assertAlmostEqual(lo[1], -3)
        self.assertAlmostEqual(hi[2], 5.0)


class ReachTest(unittest.TestCase):
    def test_open_field(self):
        self.assertTrue(reachable([], (0, 0), (5, 5), 0.3))

    def test_enclosed_goal(self):
        ring = [(-1, 1, -1, -0.9), (-1, 1, 0.9, 1), (-1, -0.9, -1, 1), (0.9, 1, -1, 1)]
        self.assertFalse(reachable(ring, (-5, 0), (0, 0), 0.3))

    def test_gap_width(self):
        def fence(gap):  # a closed room split by a wall at x=0 with a gap of `gap`
            room = [(-4, 4, -4, -3.9), (-4, 4, 3.9, 4), (-4, -3.9, -4, 4), (3.9, 4, -4, 4)]
            return room + [(-0.1, 0.1, -4, -gap / 2), (-0.1, 0.1, gap / 2, 4)]
        self.assertTrue(reachable(fence(1.4), (-2, 0), (2, 0), 0.6, margin=1))
        self.assertFalse(reachable(fence(1.0), (-2, 0), (2, 0), 0.6, margin=1))

    def test_flood_cells(self):
        room = [(-4, 4, -4, -3.9), (-4, 4, 3.9, 4), (-4, -3.9, -4, 4), (3.9, 4, -4, 4)]
        f = flood(room, (0, 0), 0.3, margin=1)
        pts = list(f.points())
        # cells reached: centres more than 0.3 from the walls, inside the room
        self.assertTrue(all(-3.6 < x < 3.6 and -3.6 < y < 3.6 for x, y in pts))
        self.assertGreater(len(pts), 60 * 60)
        self.assertTrue(f.reached(0, 0) and f.reached(3.5, -3.5))
        self.assertFalse(f.reached(3.95, 0) or f.reached(6, 0) or f.reached(100, 100))
        self.assertEqual(sorted(f.points_in(-0.2, 0.2, -0.2, 0.2)), sorted(
            p for p in pts if -0.2 <= p[0] <= 0.2 and -0.2 <= p[1] <= 0.2))
        self.assertEqual(len(list(f.points_in(-0.2, 0.2, -0.2, 0.2))), 16)

    def test_blocked_start(self):
        self.assertFalse(reachable([(-1, 1, -1, 1)], (0, 0), (5, 0), 0.3))

    def test_step_up_matches_tuning(self):
        self.assertEqual(STEP_UP, tuning_number("player.stepUp"))

    def test_stairs(self):
        """Three 0.15 m steps up to a 0.45 m platform in a closed room: reached step by step (and the
        platform at its own height); a 0.45 m rise without the steps, or a box without a top, is not."""
        room = [(-4, 8, -4, -3.9), (-4, 8, 3.9, 4), (-4, -3.9, -4, 4), (7.9, 8, -4, 4)]
        steps = [(0, 1, -1, 1, 0.15), (1, 2, -1, 1, 0.3)]
        platform = (2, 7.9, -3.9, 3.9, 0.45)
        f = flood(room + steps + [platform], (-2, 0), 0.3, margin=1)
        self.assertTrue(f.reached(5, 2))
        self.assertEqual(f.floors(5, 2), {0.45})
        self.assertEqual(f.floors(0.5, 0), {0.15})
        self.assertFalse(reachable(room + [platform], (-2, 0), (5, 2), 0.3, margin=1))
        self.assertFalse(reachable(room + [p[:4] for p in steps] + [platform], (-2, 0), (5, 2), 0.3, margin=1))
        # step_up=0 turns every box into a wall
        self.assertFalse(reachable(room + steps + [platform], (-2, 0), (5, 2), 0.3, margin=1, step_up=0))


if __name__ == "__main__":
    unittest.main()
