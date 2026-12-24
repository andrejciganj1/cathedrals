"""Gate for the iconostasis icons (assets/icons/LOCK.json): the licence rules of tools/cc0.py, no
asset that needs a credit, every derivative's sha256, and the atlas against the current layout.
Run: python3 -I tools/blender/test_icons.py"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import iconostasis  # noqa: E402
import icons  # noqa: E402


class IconsTest(unittest.TestCase):
    def test_lock_and_atlas(self):
        self.assertEqual(icons.verify(), [])

    def test_rules_are_enforced(self):
        lock = icons.load_lock()
        name = sorted(lock["assets"])[0]
        a = dict(lock["assets"][name])
        for change, needle in (({"licence": "CC-BY-ND-4.0"}, "is not one of"), ({"pd_basis": ""}, "pd_basis"),
                               ({"page": ""}, "source page"), ({"licence": "CC-BY-SA-4.0"}, "credit")):
            bad = {"assets": {**lock["assets"], name: {**a, **change}}}
            self.assertTrue(any(needle in e for e in icons.verify(bad)), (change, icons.verify(bad)))

    def test_atlas_rects_inside_and_apart(self):
        rects = iconostasis.atlas()
        self.assertEqual(set(rects), set(iconostasis.icons()))
        pad = iconostasis.PAD
        cells = [(x0 - pad, y0 - pad, x1 + pad, y1 + pad) for x0, y0, x1, y1 in rects.values()]
        for x0, y0, x1, y1 in cells:
            self.assertTrue(0 <= x0 < x1 <= iconostasis.ATLAS_W and 0 <= y0 < y1 <= iconostasis.ATLAS_H)
        for i, a in enumerate(cells):
            for b in cells[i + 1:]:
                self.assertFalse(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3], (a, b))

    def test_panels_fit_the_screen(self):
        for name, yn, ys, z0, z1, tier in iconostasis.panels():
            self.assertGreater(yn, ys)
            self.assertLessEqual(abs(yn), iconostasis.HALF - 0.1, name)  # 5 cm clear of the side wall
            self.assertLessEqual(abs(ys), iconostasis.HALF - 0.1, name)  # 5 cm clear of the side wall
            if tier == "forefathers":
                self.assertLessEqual(max(abs(yn), abs(ys)), iconostasis.FOREFATHERS_HALF - 0.1, name)
            if tier == "local":  # clear of the deacon doors
                self.assertTrue(min(abs(yn), abs(ys)) > iconostasis.DEACON_Y + iconostasis.DEACON_HALF + 0.1 or
                                max(abs(yn), abs(ys)) < iconostasis.DEACON_Y - iconostasis.DEACON_HALF - 0.1, name)


if __name__ == "__main__":
    unittest.main()
