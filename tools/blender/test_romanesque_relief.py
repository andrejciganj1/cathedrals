"""Tests for romanesque_relief.py. Run: python3 -I tools/blender/test_romanesque_relief.py"""
import os
import sys
import math
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import geom  # noqa: E402
import romanesque_relief as rr  # noqa: E402


class RomanesqueReliefTest(unittest.TestCase):
    def assertClosed(self, m):
        self.assertEqual(geom.mesh_problems(m), [])
        self.assertGreater(geom.signed_volume(m), 0)

    def test_portal_closed_and_clear_of_doorway(self):
        meshes, cols = rr.portal(3.0, 5.0, -0.9, "stone_romanesque_pier")
        self.assertEqual(len(meshes), 1)
        self.assertClosed(meshes[0])
        self.assertEqual(len(cols), 2)
        for x0, x1, y0, y1, z1 in cols:
            self.assertAlmostEqual(x1, -0.9)
            self.assertLess(x0, -0.9)
            # Completely outside the 3.0 m doorway opening (|y| <= 1.5)
            self.assertTrue(y0 > 1.5 or y1 < -1.5, (y0, y1))

    def test_portal_jamb_reveals_are_whole_faces(self):
        # each jamb is one stepped block: a reveal (a face in a plane y = const beside the doorway)
        # never runs on behind the next order, where the never-visible test would take it for hidden
        orders = ((0.06, 0.28, 0.28), (0.36, 0.28, 0.56), (0.66, 0.30, 0.84))
        for s in (-1, 1):
            m = rr._stepped_jamb(s, 1.5, orders, -0.9, 3.36, "stone_romanesque_pier")
            self.assertClosed(m)
            self.assertAlmostEqual(geom.signed_volume(m), 3.36 * (0.30 * 0.33 + 0.30 * 0.61 + 0.30 * 0.89), places=6)
            reveals = {}
            for f in m.faces:
                pts = [m.verts[k] for k in f]
                if max(p[1] for p in pts) - min(p[1] for p in pts) < 1e-9 and max(p[2] for p in pts) > 1:
                    reveals[round(abs(pts[0][1]), 2)] = (min(p[0] for p in pts), max(p[0] for p in pts))
            self.assertEqual(sorted(reveals), [1.56, 1.86, 2.16, 2.46])
            self.assertAlmostEqual(reveals[1.86][0], -1.46)
            self.assertAlmostEqual(reveals[1.86][1], -1.18)
            self.assertAlmostEqual(reveals[2.16][0], -1.74)
            self.assertAlmostEqual(reveals[2.16][1], -1.46)

    def test_portal_shafts_stand_in_the_angles(self):
        # two detached shafts a side, each in the open angle in front of an order and beside the next
        # one's reveal, clear of both faces (a shaft inside the jamb showed only its base and capital)
        meshes, _ = rr.portal(3.0, 5.0, -0.9, "stone_romanesque_pier")
        m = meshes[0]
        fronts = (-1.18, -1.46)  # fronts of the first and second orders
        reveals = (1.86, 2.16)  # reveals of the second and third
        for s in (-1, 1):
            for xf, yr in zip(fronts, reveals):
                vs = [v for v in m.verts if xf - 0.279 < v[0] < xf - 0.001 and yr - 0.299 < s * v[1] < yr - 0.001
                      and 0.52 < v[2] < 3.1]
                self.assertGreaterEqual(len(vs), 20, (s, xf, yr))  # the shaft's two rings of 10
                self.assertLess(max(v[0] for v in vs), xf - 0.02)
                self.assertLess(max(s * v[1] for v in vs), yr - 0.02)

    def test_arch_roll_closed_and_over_the_shaft(self):
        m = rr._arch_roll(-1.32, 1.71, 3.5, 0.065, 0.03, "stone_romanesque_pier")
        self.assertClosed(m)
        (x0, y0, z0), (x1, y1, z1) = geom.bounds(m)
        self.assertAlmostEqual(x0, -1.385)
        self.assertAlmostEqual(x1, -1.255)
        self.assertAlmostEqual(y1, 1.775)
        self.assertAlmostEqual(y0, -1.775)
        self.assertAlmostEqual(z0, 3.47)
        self.assertAlmostEqual(z1, 3.5 + 1.775)
        # about the volume of a half torus plus two feet
        self.assertAlmostEqual(geom.signed_volume(m), math.pi * 0.065 ** 2 * (math.pi * 1.71 + 0.06), delta=0.012)

    def test_blind_arcade_and_lombard_band_closed(self):
        arc = rr.round_blind_arcade(-5.6, 5.6, 7, 6.75, 8.30, -0.9, "stone_romanesque_pier")
        self.assertClosed(arc)
        band = rr.lombard_band(-5.8, 5.8, 11, 15.03, -0.9, "stone_romanesque_pier")
        self.assertClosed(band)
        gable = rr.gable_lombard_band(6.0, 15.65, 0.65, 5, -0.9, "stone_romanesque_pier")
        self.assertClosed(gable)

    def test_relief_arcade_is_one_closed_panel_that_unwraps_whole(self):
        """Every side face leans 45 degrees from the front (under smart_project's 66), and the
        panel is one connected closed mesh: one lightmap island a run."""
        m = rr.relief_arcade(-9.2, 0.0, 9, 7.55, 7.8, 8.95, 9.6, 5.0, "stone_romanesque_pier")
        self.assertClosed(m)
        import math
        for f in m.faces:
            p = [m.verts[i] for i in f[:3]]
            u = [p[1][k] - p[0][k] for k in range(3)]
            v = [p[2][k] - p[0][k] for k in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            ln = math.sqrt(sum(c * c for c in n))
            lean = math.degrees(math.acos(max(-1.0, min(1.0, -n[0] / ln))))
            self.assertTrue(lean < 46 or lean > 179, f"face leans {lean:.0f} degrees from the front")
        xs = [v[0] for v in m.verts]
        self.assertAlmostEqual(min(xs), 5.0 - 0.14)
        self.assertAlmostEqual(max(xs), 5.0 + rr.EMBED)

    def test_window_frame_and_tower_relief_closed(self):
        win = rr.window_frame(1.3, 2.6, 10.0, 0.0, -0.9, "stone_romanesque_pier")
        self.assertClosed(win)
        tower = rr.tower_relief(-7.9, -0.9, 6.0, 13.0, 18.5, 23.5, "stone_romanesque_pier")
        self.assertEqual(len(tower), 4)
        for m in tower:
            self.assertClosed(m)


if __name__ == "__main__":
    unittest.main()
