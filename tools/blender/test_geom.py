"""Tests for geom.py. Run: python3 -I tools/blender/test_geom.py"""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import geom  # noqa: E402
from geom import Mesh  # noqa: E402


def unit_box(x0, x1, y0, y1, z0, z1):
    """A box built by hand so geom is tested without kit."""
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return Mesh(v, f, "stone")


def centroid(m, i):
    pts = [m.verts[k] for k in m.faces[i]]
    return tuple(sum(p[a] for p in pts) / len(pts) for a in range(3))


def normals_point_out(tc, m):
    (x0, y0, z0), (x1, y1, z1) = geom.bounds(m)
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    for i in range(len(m.faces)):
        n = geom.face_normal(m, i)
        fc = centroid(m, i)
        d = sum(n[a] * (fc[a] - c[a]) for a in range(3))
        tc.assertGreater(d, 0, f"face {i} normal {n} points inward")


class TestThree(unittest.TestCase):
    def test_to_three(self):
        self.assertEqual(geom.to_three((1, 2, 3)), (1, 3, -2))

    def test_footprint_to_three(self):
        self.assertEqual(geom.footprint_to_three((0, 4, 1, 2)), {"x0": 0, "x1": 4, "z0": -2, "z1": -1})
        self.assertEqual(geom.footprint_to_three((0, 4, 1, 2, 0.5)), {"x0": 0, "x1": 4, "z0": -2, "z1": -1, "top": 0.5})

    def test_box_to_three(self):
        lo, hi = geom.box_to_three((0, 1, 2), (4, 3, 5))
        self.assertEqual(lo, (0, 2, -3))
        self.assertEqual(hi, (4, 5, -1))


class TestTransforms(unittest.TestCase):
    def test_box_normals_out(self):
        normals_point_out(self, unit_box(0, 1, 0, 2, 0, 3))

    def test_mirror_y_keeps_normals_out(self):
        m = geom.mirror_y(unit_box(1, 2, 1, 3, 0, 1))
        self.assertEqual(geom.bounds(m), ((1, -3, 0), (2, -1, 1)))
        normals_point_out(self, m)

    def test_mirror_y_reverses_uvs_with_faces(self):
        m = geom.box_uv(unit_box(0, 4, 0, 1, 0, 2), 2.0)
        mm = geom.mirror_y(m)
        for f0, f1, u0, u1 in zip(m.faces, mm.faces, m.uvs, mm.uvs):
            self.assertEqual(list(reversed(f0)), list(f1))
            self.assertEqual(list(reversed(u0)), list(u1))

    def test_translate(self):
        m = geom.translate(unit_box(0, 1, 0, 1, 0, 1), 2, 3, 4)
        self.assertEqual(geom.bounds(m), ((2, 3, 4), (3, 4, 5)))

    def test_translate_does_not_mutate(self):
        m = unit_box(0, 1, 0, 1, 0, 1)
        geom.translate(m, 5, 5, 5)
        self.assertEqual(geom.bounds(m), ((0, 0, 0), (1, 1, 1)))

    def test_rotate_z(self):
        m = geom.rotate_z(unit_box(1, 2, 0, 1, 0, 1), 90)
        (x0, y0, z0), (x1, y1, z1) = geom.bounds(m)
        for got, want in zip((x0, y0, z0, x1, y1, z1), (-1, 1, 0, 0, 2, 1)):
            self.assertAlmostEqual(got, want, places=9)
        normals_point_out(self, m)

    def test_rotate_z_origin(self):
        m = geom.rotate_z(unit_box(1, 2, 0, 1, 0, 1), 180, origin=(1, 0, 0))
        (x0, y0, _), (x1, y1, _) = geom.bounds(m)
        for got, want in zip((x0, y0, x1, y1), (0, -1, 1, 0)):
            self.assertAlmostEqual(got, want, places=9)

    def test_tag_and_material_ride_along(self):
        m = unit_box(0, 1, 0, 1, 0, 1)
        m.tag = "apse"
        for t in (geom.translate(m, 1, 0, 0), geom.rotate_z(m, 30), geom.mirror_y(m), geom.box_uv(m, 2)):
            self.assertEqual(t.tag, "apse")
            self.assertEqual(t.material, "stone")


class TestCut(unittest.TestCase):
    def setUp(self):
        import kit
        self.box = kit.box(0, 2, 0, 1, 0, 1, "stone")

    def test_cut_keeps_the_solid_and_divides_its_faces(self):
        m = geom.cut(self.box, 0, 0.5)
        self.assertEqual(geom.mesh_problems(m), [])
        self.assertEqual(len(m.faces), 10)

    def test_clip_keeps_one_side_closed(self):
        for keep, x in ((-1, (0, 0.5)), (1, (0.5, 2))):
            m = geom.clip(self.box, 0, 0.5, keep)
            self.assertEqual(geom.mesh_problems(m), [])
            self.assertEqual(len(m.faces), 6)
            lo, hi = geom.bounds(m)
            self.assertEqual((lo[0], hi[0]), x)

    def test_clip_of_a_mesh_on_one_side(self):
        self.assertEqual(len(geom.clip(self.box, 0, 3, -1).faces), 6)
        self.assertEqual(len(geom.clip(self.box, 0, 3, 1).faces), 0)


class TestMeasure(unittest.TestCase):
    def test_face_normal(self):
        m = unit_box(0, 1, 0, 1, 0, 1)
        self.assertEqual(geom.face_normal(m, 0), (0.0, 0.0, -1.0))
        self.assertEqual(geom.face_normal(m, 1), (0.0, 0.0, 1.0))

    def test_area(self):
        self.assertAlmostEqual(geom.area(unit_box(0, 1, 0, 2, 0, 3)), 2 * (2 + 3 + 6))
        self.assertAlmostEqual(geom.face_area(unit_box(0, 1, 0, 2, 0, 3), 0), 2)

    def test_signed_volume(self):
        self.assertAlmostEqual(geom.signed_volume(unit_box(0, 1, 0, 2, 0, 3)), 6)

    def test_mesh_problems_clean(self):
        self.assertEqual(geom.mesh_problems(unit_box(0, 1, 0, 1, 0, 1)), [])

    def test_mesh_problems_found(self):
        bad = Mesh([(0, 0, 0), (1, 0, 0), (2, 0, 0)], [(0, 1, 2), (0, 1, 5)], "x")
        probs = geom.mesh_problems(bad)
        self.assertTrue(any("degenerate" in p for p in probs), probs)
        self.assertTrue(any("index" in p for p in probs), probs)


class TestUV(unittest.TestCase):
    def test_box_uv_wall(self):
        m = geom.box_uv(unit_box(0, 4, 0, 1, 0, 3), 2.0)
        self.assertEqual(len(m.uvs), len(m.faces))
        for i, f in enumerate(m.faces):
            self.assertEqual(len(m.uvs[i]), len(f))
            n = geom.face_normal(m, i)
            if n[1] < -0.9:  # front face
                us = [uv[0] for uv in m.uvs[i]]
                vs = [uv[1] for uv in m.uvs[i]]
                self.assertAlmostEqual(max(us) - min(us), 2.0)
                self.assertAlmostEqual(max(vs) - min(vs), 1.5)

    def test_box_uv_top_uses_x_y(self):
        m = geom.box_uv(unit_box(0, 4, 0, 6, 0, 3), 2.0)
        us = [uv[0] for uv in m.uvs[1]]
        vs = [uv[1] for uv in m.uvs[1]]
        self.assertAlmostEqual(max(us) - min(us), 2.0)
        self.assertAlmostEqual(max(vs) - min(vs), 3.0)


class TestMerge(unittest.TestCase):
    def test_merge(self):
        a = unit_box(0, 1, 0, 1, 0, 1)
        b = unit_box(2, 3, 0, 1, 0, 1)
        m = geom.merge([a, b], tag="t")
        self.assertEqual(len(m.verts), 16)
        self.assertEqual(len(m.faces), 12)
        self.assertEqual(m.material, "stone")
        self.assertEqual(m.tag, "t")
        self.assertEqual(geom.mesh_problems(m), [])
        self.assertAlmostEqual(geom.signed_volume(m), 2)


class TestBakeHelpers(unittest.TestCase):
    BOX = ((0.0, 0.0, 0.0), (10.0, 4.0, 5.0))

    def test_segment_hits_box(self):
        f = geom.segment_hits_box
        self.assertTrue(f((-5, 2, 1), (15, 2, 1), self.BOX))  # straight through
        self.assertTrue(f((5, 2, 1), (5, 2, 30), self.BOX))  # starts inside
        self.assertTrue(f((-1, 2, 1), (1, 2, 1), self.BOX))  # ends inside
        self.assertFalse(f((-5, 2, 1), (-1, 2, 1), self.BOX))  # stops short
        self.assertFalse(f((-5, 6, 1), (15, 6, 1), self.BOX))  # passes beside
        self.assertFalse(f((-5, 2, 6), (15, 2, 6), self.BOX))  # passes above
        self.assertTrue(f((-2, -2, 1), (2, 2, 1), self.BOX))  # clips a corner
        self.assertFalse(f((-2, 1, 1), (1, -2, 1), self.BOX))  # misses the corner
        self.assertTrue(f((-5, 2, 1), (15, 2, 1), self.BOX, tol=0.0))
        self.assertTrue(f((-5, 4.2, 1), (15, 4.2, 1), self.BOX, tol=0.3))  # within tolerance

    def test_weighted_median(self):
        self.assertEqual(geom.weighted_median([3, 1, 2], [1, 1, 1]), 2)
        self.assertEqual(geom.weighted_median([1, 10], [1, 3]), 10)
        self.assertEqual(geom.weighted_median([1, 10], [3, 1]), 1)
        self.assertEqual(geom.weighted_median([5], [0.1]), 5)
        with self.assertRaises(ValueError):
            geom.weighted_median([], [])


if __name__ == "__main__":
    unittest.main()
