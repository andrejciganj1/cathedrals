"""Tests for glass_pattern.py. Run: python3 -I tools/blender/test_glass_pattern.py"""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import glass_pattern as gp  # noqa: E402

BLACK = (0, 0, 0)


class PatternTest(unittest.TestCase):
    def test_same_seed_same_output(self):
        for stained in (True, False):
            self.assertEqual(gp.pattern(7, 64, 140, "round", stained), gp.pattern(7, 64, 140, "round", stained))

    def test_different_seeds_differ(self):
        for stained in (True, False):
            self.assertNotEqual(gp.pattern(1, 64, 140, "round", stained), gp.pattern(2, 64, 140, "round", stained))

    def test_size(self):
        img = gp.pattern(3, 50, 120, "pointed", True)
        self.assertEqual(len(img), 120)
        self.assertTrue(all(len(row) == 50 for row in img))
        self.assertTrue(all(0 <= c <= 255 for row in img for px in row for c in px))

    def test_stained_pixels_are_palette_or_lead(self):
        allowed = set(gp.PALETTE.values()) | {gp.LEAD}
        for shape in ("round", "pointed", "rect", "circle"):
            w, h = (80, 80) if shape == "circle" else (64, 160)
            img = gp.pattern(11, w, h, shape, True)
            inside = [img[y][x] for y in range(h) for x in range(w) if gp.inside(shape, x, y, w, h)]
            self.assertGreater(len(inside), w * h // 2, shape)
            bad = {px for px in inside if px not in allowed}
            self.assertEqual(bad, set(), shape)
            self.assertIn(gp.LEAD, inside, shape)
            self.assertGreaterEqual(len(set(inside) - {gp.LEAD}), 3, f"{shape}: too few colours")

    def test_outside_is_black(self):
        w, h = 64, 160
        for stained in (True, False):
            img = gp.pattern(5, w, h, "round", stained)
            self.assertEqual(img[0][0], BLACK)
            self.assertEqual(img[0][w - 1], BLACK)
            self.assertNotEqual(img[h - 3][w // 2], BLACK)
            for y in range(h):
                for x in range(w):
                    if not gp.inside("round", x, y, w, h):
                        self.assertEqual(img[y][x], BLACK)

    def test_round_head(self):
        w, h = 64, 160
        self.assertFalse(gp.inside("round", 0, 0, w, h))
        self.assertTrue(gp.inside("round", w // 2, 0, w, h))  # crown
        self.assertTrue(gp.inside("round", 0, h - w // 2 + 1, w, h))  # just below the springing
        self.assertTrue(gp.inside("rect", 0, 0, w, h))
        self.assertFalse(gp.inside("circle", 0, 0, 80, 80))
        self.assertFalse(gp.inside("pointed", 2, 2, w, h))

    def test_clear_glass_is_pale(self):
        img = gp.pattern(9, 64, 160, "round", False)
        px = [img[y][x] for y in range(160) for x in range(64) if gp.inside("round", x, y, 64, 160)]
        mean = [sum(p[i] for p in px) / len(px) for i in range(3)]
        self.assertGreater(min(mean), 150)  # pale
        self.assertGreater(mean[1], mean[0])  # greenish
        self.assertLess(max(mean) - min(mean), 30)  # grey-green, not saturated
        self.assertGreater(len(set(px)), 2)  # quarry leading shows

    def test_lead_lines_two_px(self):
        # a horizontal scan through the middle of a rect window crosses vertical cell leads 2 px wide
        w, h = 96, 200
        img = gp.pattern(4, w, h, "rect", True)
        runs, run = [], 0
        for x in range(4, w - 4):  # skip the border lead
            if img[h // 2][x] == gp.LEAD:
                run += 1
            elif run:
                runs.append(run)
                run = 0
        self.assertTrue(runs)
        self.assertTrue(all(r >= 2 for r in runs), runs)


class GothicGlassTest(unittest.TestCase):
    def test_rose_leads_follow_the_tracery(self):
        """Stained circle (rose): the stone rings and spokes of glass_pattern.ROSE are lead coloured,
        so a projected light patch shows the tracery; the pattern is mirror symmetric."""
        n = 200
        img = gp.pattern(3, n, n, "circle", True)
        R = n / 2
        spec = gp.ROSE

        def px(rf, deg):
            a = math.radians(deg)
            x = int(R + rf * R * math.cos(a))
            y = int(R - rf * R * math.sin(a))
            return img[y][x]

        for f0, f1 in spec["rings"][:-1]:
            for deg in (10, 100, 200, 300):
                self.assertEqual(px((f0 + f1) / 2, deg), gp.LEAD, (f0, f1, deg))
        f_in, f_out = spec["rings"][0][1], spec["rings"][-1][0]
        for k in range(spec["spokes"]):
            deg = spec["spoke0_deg"] + 360 * k / spec["spokes"]
            self.assertEqual(px((f_in + f_out) / 2 + 0.07, deg), gp.LEAD, k)
            mid = deg + 180 / spec["spokes"]  # between spokes: glass
            self.assertIn(px(0.45, mid), set(gp.PALETTE.values()), k)
        self.assertIn(px(0.0, 0), set(gp.PALETTE.values()))
        for y in range(n):
            for x in range(n // 2):
                self.assertEqual(img[y][x], img[y][n - 1 - x], (x, y))

    def test_large_stained_windows_have_metre_cells(self):
        """A 4 m wide lancet (512 px) is leaded in cells of about a metre, not two halves."""
        w, h = 4 * gp.PX_PER_M, 600
        img = gp.pattern(5, w, h, "rect", True)
        row = img[h // 2]
        leads, run = 0, False
        for x in range(8, w - 8):
            if row[x] == gp.LEAD and not run:
                leads += 1
            run = row[x] == gp.LEAD
        self.assertGreaterEqual(leads, 3 + 4)  # three cell joints and the motifs of four cells
        self.assertEqual(gp.pattern(5, 64, 160, "round", True), gp.pattern(5, 64, 160, "round", True))


class BakeTintTest(unittest.TestCase):
    def test_mean_linear_ignores_black(self):
        img = [[(0, 0, 0), (255, 255, 255)], [(0, 0, 0), (255, 255, 255)]]
        self.assertEqual(gp.mean_linear(img), (1.0, 1.0, 1.0))
        img = gp.pattern(3, 40, 90, "pointed", True)
        m = gp.mean_linear(img)
        self.assertTrue(all(0 < c < 1 for c in m))

    def test_bake_tint_transmits_t_through_two_faces(self):
        """The bake pane is a closed prism: light crosses two faces, so each face gets the square root
        of the window's transmission, whose luminance is TRANSMITTANCE and whose hue is the glass's."""
        mean = (0.05, 0.1, 0.2)
        c = gp.bake_tint(mean)
        two = [v * v for v in c]
        lum = 0.2126 * two[0] + 0.7152 * two[1] + 0.0722 * two[2]
        self.assertAlmostEqual(lum, gp.BAKE_TRANSMITTANCE, places=9)
        self.assertGreater(two[2], two[1])
        self.assertGreater(two[1], two[0])
        self.assertTrue(all(0 < v <= 1 for v in c))
        self.assertEqual(gp.BAKE_TRANSMITTANCE, 0.3)
        blue = gp.bake_tint((0.0, 0.0, 0.5))  # saturated: clamped to 1 per channel
        self.assertTrue(all(0 <= v <= 1 for v in blue))


class GeometryTest(unittest.TestCase):
    C = [(0.0, 5.0, 1.0), (2.0, 5.0, 1.0), (2.0, 5.0, 4.0), (0.0, 5.0, 4.0)]

    def test_window_size(self):
        self.assertEqual(gp.window_size(self.C), (2.0, 3.0))

    def test_pane_uv_maps_corners(self):
        got = [gp.pane_uv(self.C, p) for p in self.C]
        self.assertEqual(got, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
        u, v = gp.pane_uv(self.C, (1.0, 5.9, 2.5))  # off the plane: projected
        self.assertAlmostEqual(u, 0.5)
        self.assertAlmostEqual(v, 0.5)

    def test_corner_problems(self):
        inward = (0.0, -1.0, 0.0)  # window on a y=5 wall seen from y<5: right is +x
        self.assertEqual(gp.corner_problems(self.C, inward), [])
        c0, c1, c2, c3 = self.C
        self.assertTrue(gp.corner_problems([c1, c0, c3, c2], inward))  # mirrored left/right
        self.assertTrue(gp.corner_problems([c3, c2, c1, c0], inward))  # upside down

    def test_match_panes(self):
        wins = [(0, 0, 0), (10, 0, 0), (0, 10, 0)]
        panes = [(0.1, 10.9, 0), (9.9, 0.8, 0), (0, 0.9, 0)]
        self.assertEqual(gp.match_panes(wins, panes), [2, 1, 0])
        with self.assertRaises(ValueError):
            gp.match_panes(wins, panes[:2])
        with self.assertRaises(ValueError):
            gp.match_panes([(0, 0, 0), (0.1, 0, 0)], [(0, 0, 0), (5, 5, 5)])


class PanelTest(unittest.TestCase):
    """Real panels (glass_panel.py) set into the stained pattern in a lead frame."""

    def test_box_fills_the_width_and_stays_below_the_arch(self):
        w, h = 60, 300
        x0, y0, pw, ph = gp.panel_box(w, h, "pointed", 0.5)
        self.assertEqual((x0, pw), (gp.PANEL_MARGIN, w - 2 * gp.PANEL_MARGIN))
        self.assertEqual(ph, round(pw / 0.5))
        self.assertGreaterEqual(y0, gp.kit.default_rise("pointed", w))
        self.assertEqual(h - (y0 + ph), round(gp.PANEL_BOTTOM * h))
        with self.assertRaises(ValueError):
            gp.panel_box(w, 100, "pointed", 0.2)

    def test_panel_pixels_and_lead_frame(self):
        w, h = 60, 300
        x0, y0, pw, ph = gp.panel_box(w, h, "pointed", 0.5)
        rows = [[(1, 2, 3)] * pw for _ in range(ph)]
        img = gp.pattern(5, w, h, "pointed", True, panel=(x0, y0, rows))
        self.assertEqual(img[y0][x0], (1, 2, 3))
        self.assertEqual(img[y0 + ph - 1][x0 + pw - 1], (1, 2, 3))
        self.assertEqual(img[y0 - 1][x0 + 5], gp.LEAD)
        self.assertEqual(img[y0 + ph][x0 + 5], gp.LEAD)
        plain = gp.pattern(5, w, h, "pointed", True)
        self.assertEqual(img[5], plain[5])  # above the panel the pattern is unchanged

    def test_panel_only_in_stained_lancets(self):
        rows = [[(1, 2, 3)] * 4 for _ in range(4)]
        with self.assertRaises(ValueError):
            gp.pattern(1, 40, 80, "pointed", False, panel=(3, 40, rows))
        with self.assertRaises(ValueError):
            gp.pattern(1, 40, 40, "circle", True, panel=(3, 10, rows))

    def test_gothic_apse_panels_are_locked_images(self):
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import cc0
        from churches import gothic
        lock = cc0.load_lock()
        self.assertEqual(len(gothic.APSE_PANELS), gothic.APSE_FACETS)
        self.assertEqual(len(set(gothic.APSE_PANELS)), gothic.APSE_FACETS)
        for name in gothic.APSE_PANELS:
            self.assertEqual(lock["assets"][name].get("kind"), "image", name)
        self.assertEqual(cc0.verify(lock), [])


if __name__ == "__main__":
    unittest.main()
