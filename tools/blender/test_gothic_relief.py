"""Tests for gothic_relief.py. Run: python3 -I tools/blender/test_gothic_relief.py"""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import geom  # noqa: E402
import gothic_relief as gr  # noqa: E402
import kit  # noqa: E402
from test_kit import assert_closed_outward  # noqa: E402

M = "stone_gothic_carved"
XF = -1.0  # wall face, facing -x


class TestRelief(unittest.TestCase):
    def sound(self, m, name):
        assert_closed_outward(self, m, name)
        self.assertEqual(geom.mesh_problems(m), [], name)
        self.assertEqual(m.material, M, name)

    def test_every_piece_closed_and_sound(self):
        pieces = {
            "hood": gr.hood(1.6, 15.6, 5.0, XF, M),
            "ring": gr.ring(5.08, 5.6, 0.0, 24.0, XF, M),
            "course": gr.string_course(-6.0, 6.0, 18.2, XF, M),
            "plinth": gr.plinth(4.0, 6.0, XF, M),
            "colonnette": gr.colonnette(0.1, 0.0, 6.0, M),
            "ringed colonnette": gr.colonnette(0.1, 0.0, 7.8, M, rings=2),
            "crocket": gr.crocket((1, 2, 3), 0.7, 0.3, M),
            "finial": gr.finial(0, 0, 10, 1.0, M),
            "spire": gr.spire_detail(4.0, 12.0, 50.0, 4.6, 25.0, M),
            "pinnacle": gr.pinnacle(0, 0, 40, 0.3, 1.8, 2.6, M),
            "gable": gr.gable_trim(0.0, 8.0, 13.5, 17.1, -1.8, M, finial_size=0.6),
            "arcade": gr.blind_arcade(-6.1, 6.1, 8, 30.35, 31.75, XF, M),
        }
        for name, m in pieces.items():
            self.sound(m, name)
        for i, m in enumerate(gr.buttress(6.2, 7.8, [(0, 12, 1.6), (12, 24, 1.1), (24, 42, 0.7)], XF, M)[0]):
            self.sound(m, f"buttress stage {i}")

    def test_wall_pieces_reach_into_the_wall_and_stand_out_west(self):
        for name, m in (("hood", gr.hood(1.6, 15.6, 5.0, XF, M)), ("ring", gr.ring(5.08, 5.6, 0, 24, XF, M)),
                        ("course", gr.string_course(-6, 6, 18.2, XF, M)), ("plinth", gr.plinth(4, 6, XF, M))):
            (x0, _, _), (x1, _, _) = geom.bounds(m)
            self.assertAlmostEqual(x1, XF + gr.EMBED, 6, name)
            self.assertLess(x0, XF - 0.1, name)

    def test_hood_clears_its_opening(self):
        """The hood starts `gap` outside the opening's arch: nothing of it inside the opening."""
        span, spring, y = 1.6, 15.6, 5.0
        m = gr.hood(span, spring, y, XF, M)
        (_, y0, z0), (_, y1, z1) = geom.bounds(m)
        self.assertLess(y0, y - span / 2)
        self.assertGreater(y1, y + span / 2)
        apex = spring + kit.default_rise("pointed", span)
        self.assertGreater(z1, apex + 0.05)
        for vx, vy, vz in m.verts:
            if vz > spring + 0.02:  # above the springing: outside the arch
                u = 2 * (vy - y) / span
                if abs(u) < 1:
                    self.assertGreater(vz - spring, kit.default_rise("pointed", span) * kit.arch_shape("pointed", u) - 1e-6)

    def test_buttress_steps_back_and_stacks(self):
        stages = [(0, 12, 1.6), (12, 24, 1.1), (24, 42, 0.7)]
        meshes, fp = gr.buttress(6.2, 7.8, stages, XF, M)
        self.assertEqual(fp, (XF - 1.6, XF, 6.2, 7.8))
        fronts = [geom.bounds(m)[0][0] for m in meshes]
        self.assertEqual([round(f, 6) for f in fronts], [XF - d for _, _, d in stages])
        for lower, upper in zip(meshes, meshes[1:]):
            self.assertAlmostEqual(geom.bounds(upper)[0][2], max(v[2] for v in lower.verts if v[0] > XF - 0.71), 6)
        self.assertGreater(geom.bounds(meshes[-1])[1][2], 42.0)

    def test_colonnette_height_and_plan(self):
        m = gr.colonnette(0.1, 30.35, 31.75, M)
        (x0, y0, z0), (x1, y1, z1) = geom.bounds(m)
        self.assertAlmostEqual(z0, 30.35, 6)
        self.assertAlmostEqual(z1, 31.75, 6)
        self.assertLessEqual(max(-x0, x1, -y0, y1), 0.17 + 1e-9)
        with self.assertRaises(ValueError):
            gr.colonnette(0.1, 0.0, 0.3, M)

    def test_spire_detail_crowns_the_apex(self):
        m = gr.spire_detail(4.0, 12.0, 50.0, 4.6, 25.0, M, finial_size=1.2)
        (x0, y0, z0), (x1, y1, z1) = geom.bounds(m)
        self.assertAlmostEqual(z0, 50.0, 1)
        self.assertGreater(z1, 75.0 + 0.5)  # the finial stands over the apex
        rad = 4.6 / math.cos(math.pi / 8)
        self.assertLess(max(4.0 - x0, x1 - 4.0), rad + 0.6)  # ribs and crockets hug the spire

    def test_gable_trim_crockets_keep_clear_of_the_apex(self):
        m = gr.gable_trim(12.0, 5.6, 11.0, 13.52, -1.6, M, crocket_clear=0.4)
        self.assertLess(max(v[2] for v in m.verts), 13.52 + 0.2)  # coping only above the apex line
        m2 = gr.gable_trim(12.0, 5.6, 11.0, 13.52, -1.6, M, crocket_clear=0.0, finial_size=0.6)
        self.assertGreater(max(v[2] for v in m2.verts), 13.9)

    def test_gable_inradius(self):
        self.assertAlmostEqual(gr.gable_inradius(6.0, 4.0), 1.5, 9)  # 3-4-5 halves: area 12, semi-perimeter 8

    def test_blind_arcade_spans_its_bay(self):
        m = gr.blind_arcade(-6.1, 6.1, 8, 30.35, 31.75, XF, M)
        (_, y0, z0), (_, y1, z1) = geom.bounds(m)
        self.assertAlmostEqual(z0, 30.35, 6)
        self.assertLess(y0, -6.1 + 0.01)
        self.assertGreater(y1, 6.1 - 0.01)
        self.assertLess(z1, 31.75 + kit.default_rise("pointed", 12.2 / 8) + 0.25)

    def test_deterministic(self):
        a = gr.spire_detail(4.0, 12.0, 50.0, 4.6, 25.0, M)
        b = gr.spire_detail(4.0, 12.0, 50.0, 4.6, 25.0, M)
        self.assertEqual((a.verts, a.faces), (b.verts, b.faces))


if __name__ == "__main__":
    unittest.main()
