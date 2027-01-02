"""Tests for churches/modern.py and slab_glass.py. Run: python3 -I tools/blender/test_modern.py"""
import json
import os
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import geom  # noqa: E402
import slab_glass  # noqa: E402
from church import manifest  # noqa: E402
from churches import modern as M  # noqa: E402
from reach import flood  # noqa: E402

PLAYER_Z = (0.05, 1.0, 1.65)
MATERIALS = {"concrete_board", "concrete_fine", "concrete_pale", "brick_modern", "plaster_white_modern", "floor_slate", "wood_modern",
             "roof_copper", "metal_dark", "metal_brass", "metal_tin", "opal_glass", "altar", "cloth_linen",
             "glass_clear", "glass_stained"}
TAGS = {"folded-roof", "piers", "brick", "slab-glass", "light-strip", "side-light", "organ", "altar", "cross", "seats", "benches",
        "tabernacle", "font", "bell-tower"}


class ModernTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = M.build()
        cls.raw = M.compose()
        cls.walk = flood(cls.c.colliders, (-10, 0), 0.3)

    def test_identity_and_tags(self):
        self.assertEqual((self.c.id, self.c.era), ("modern", 11))
        self.assertEqual(set(self.c.quiz), TAGS)
        self.assertEqual({m.material for m in self.c.meshes}, MATERIALS)

    def test_electric_light_stands_inside_its_glass(self):
        c = self.c
        glass = [geom.bounds(m) for m in c.meshes if m.material == c.electric_glass]
        self.assertEqual(len(glass), len(c.electric))  # nothing else is made of the glass: it glows at night
        for (lo, hi) in glass:
            self.assertEqual(sum(all(lo[k] < p[k] < hi[k] for k in range(3)) for p in c.electric), 1)
        self.assertTrue(c.night)
        self.assertEqual(len(manifest(c)["electric"]["lamps"]), len(c.electric))

    def test_walk(self):
        for p in ((3.0, 0.0), (7.4, 3.0), (20.0, 0.0), (20.0, 7.8), (20.0, -7.8), (12.0, 9.8), (AISLE_X, 11.6),
                  (M.ALTAR[0], 3.0), (30.0, 0.0), (28.0, 5.2), (1.5, M.SIDE_DOOR_Y), M.TOWER):
            self.assertTrue(self.walk.reached(*p), p)
        self.assertIn(M.PLAT_Z, self.walk.floors(30.0, 0.0))

    def test_gallery_by_the_stair(self):
        for p in ((3.0, -7.5), (4.7, 1.0), (3.0, 8.0), (1.0, -8.0)):
            self.assertTrue(any(abs(f - M.GAL_Z) < 0.01 for f in self.walk.floors(*p)), p)
        self.assertIn(0.0, self.walk.floors(4.5, 0.0))  # and one walks below it

    def test_no_falls(self):
        self.assertEqual(list(self.walk.drops(0.5))[:5], [])

    def test_colliders_full_depth(self):
        from test_gothic import seg_dist, slice_segments
        heights = sorted({round(f + dz, 4) for f in self.walk.levels() for dz in PLAYER_Z})
        checked, bad = 0, []
        for m in self.c.meshes:
            if m.material.startswith("glass_"):
                continue
            (_, _, z0), (_, _, z1) = geom.bounds(m)
            for z in heights:
                if not (z0 < z < z1):
                    continue
                for a, b in slice_segments(m, z + 1e-4):
                    checked += 1
                    for p in self.walk.points_in(min(a[0], b[0]) - 0.3, max(a[0], b[0]) + 0.3,
                                                 min(a[1], b[1]) - 0.3, max(a[1], b[1]) + 0.3):
                        if any(f + 0.02 <= z <= f + 1.75 for f in self.walk.floors(*p)) and seg_dist(p, a, b) < 0.3 - 1e-6:
                            bad.append((m.material, m.tag, z, p))
        self.assertEqual(bad[:5], [])
        self.assertGreater(checked, 1000)

    def test_label_boxes_hold_no_player(self):
        """A label answers from its box's first face, so no box may hold an eye, but those of the shell
        (their pieces are walls and floors, tested piece by piece in the page)."""
        for tag in ("altar", "font", "organ", "cross", "seats", "tabernacle", "slab-glass", "side-light", "piers"):
            for lo, hi in self.c.quiz[tag]:
                hits = [(p, f) for p in self.walk.points_in(lo[0], hi[0], lo[1], hi[1])
                        for f in self.walk.floors(*p) if lo[2] <= f + 1.65 <= hi[2]]
                self.assertEqual(hits[:3], [], (tag, lo, hi))

    def test_stations_and_confessionals(self):
        """Fourteen crosses above a walker's head and below the windows, eight on the north, six on the south; the
        confessionals clear of the side door, and one passes before them."""
        self.assertEqual((len(M.STATIONS_N), len(M.STATIONS_S)), (8, 6))
        crosses = [geom.bounds(m) for m in self.raw.meshes if m.material == M.WOOD and abs(geom.bounds(m)[0][2] - 1.92) < 1e-6]
        self.assertEqual(len(crosses), 14)
        for x in M.STATIONS_S:  # under a high enough sill
            self.assertGreater(M.SILLS[int((x - 2.7) // 5)] - 0.16, 2.27)
        self.assertLess(max(hi[2] for _, hi in crosses), 2.27)
        self.assertGreater(min(M.STATIONS_N), M.CONF_X + M.CONF_W / 2 + 0.3)
        self.assertGreater(M.AY1 - M.CONF_D, M.SIDE_DOOR_Y + M.SIDE_DOOR_W / 2 + 0.05)
        self.assertTrue(self.walk.reached(M.CONF_X, M.AY1 - M.CONF_D - 0.5))

    def test_raw_meshes_closed(self):
        for m in self.raw.meshes:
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

    def test_windows_rise_towards_the_altar(self):
        south = [w for w in self.c.windows if w.id.startswith("south-")]
        sills = [min(p[2] for p in w.corners) for w in sorted(south, key=lambda w: w.corners[0][0])]
        self.assertEqual(sills, sorted(sills))
        self.assertEqual(len(south), 4)
        for w in self.c.windows:
            self.assertEqual(w.style, "slab" if w.glass == "stained" else "", w.id)

    def test_window_corners(self):
        import glass_pattern
        for w in self.c.windows:
            self.assertEqual(glass_pattern.corner_problems(w.corners, w.inward), [], w.id)

    def test_only_this_church_has_styled_glass(self):
        self.assertTrue(any(w.get("style") == "slab" for w in manifest(self.c)["windows"]))

    def test_slab_glass_runs_from_dark_to_light(self):
        img = slab_glass.pattern(3, 192, 320)
        self.assertEqual((len(img), len(img[0])), (320 * slab_glass.SCALE, 192 * slab_glass.SCALE))
        self.assertEqual(img, slab_glass.pattern(3, 192, 320))

        def light(rows):
            return sum(sum(p) for r in rows for p in r)
        self.assertGreater(light(img[:200]), 1.5 * light(img[-200:]))

    def test_rooms_are_indoors(self):
        def indoors(p):
            return any(all(lo[k] <= p[k] <= hi[k] for k in range(3)) for lo, hi in self.c.interiors)
        self.assertLessEqual(len(self.c.interiors), 24)
        for p in ((3.0, 0.0, 1.65), (3.0, 0.0, M.GAL_Z + 1.65), (30.0, 0.0, 2.1), (25.2, 0.0, 2.1), (12.0, 11.5, 1.65), (5.2, 9.2, 1.65)):
            self.assertTrue(indoors(p), p)

    def test_deterministic(self):
        a = json.dumps(manifest(self.c))
        self.assertEqual(a, json.dumps(manifest(M.build())))
        self.assertNotIn("NaN", a)


AISLE_X = 6.0

if __name__ == "__main__":
    unittest.main()
