"""Tests for churches/protestant.py. Run: python3 -I tools/blender/test_protestant.py"""
import json
import os
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import geom  # noqa: E402
from church import manifest  # noqa: E402
from churches import protestant as P  # noqa: E402
from reach import flood, reachable  # noqa: E402

PLAYER_Z = (0.05, 1.0, 1.65)  # feet, waist, eye
MATERIALS = {"brick_dutch", "limewash", "stone_gothic", "roof_slate", "roof_lead", "timber_vault", "oak_dutch", "oak_pews",
             "wood_chair", "wood_door", "metal_brass", "metal_iron", "metal_tin", "linen_white", "floor_grave",
             "text_board", "board_black", "glass_clear"}
TAGS = {"clear-windows", "piers", "timber-vault", "turret", "west-door", "organ-gallery", "organ", "pulpit",
        "sounding-board", "baptism-garden", "baptism-basin", "supper-table", "pews", "magistrates-bench",
        "chandelier", "ten-commandments", "chairs", "mourning-boards", "gravestones"}


class ProtestantTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = P.build()
        cls.raw = P.compose()
        cls.walk = flood(cls.c.colliders, (-6, 0), 0.3)

    def test_identity_and_tags(self):
        self.assertEqual((self.c.id, self.c.era), ("protestant", 9))
        self.assertEqual(set(self.c.quiz), TAGS)

    def test_walk(self):
        """Square -> door -> crossing -> the baptism garden, the pulpit, the Supper table and every corner bay."""
        self.assertTrue(reachable(self.c.colliders, (-6, 0), (13.0, 0), 0.3))
        for p in ((19.5, 0), (27.9, 0), (18, 9.6), (26, -8), (8, -10)):
            self.assertTrue(self.walk.reached(*p), p)
        self.assertIn(round(P.PULPIT_Z, 3), {round(f, 3) for f in self.walk.floors(P.PX, 0)})

    def test_gallery_is_walkable(self):
        for p in ((7.5, 0), (7.5, 5)):
            self.assertTrue(any(abs(f - P.GAL_Z) < 0.02 for f in self.walk.floors(*p)), p)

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
                if not z0 < z < z1:
                    continue
                for a, b in slice_segments(m, z + 1e-4):
                    checked += 1
                    for p in self.walk.points_in(min(a[0], b[0]) - 0.2, max(a[0], b[0]) + 0.2,
                                                 min(a[1], b[1]) - 0.2, max(a[1], b[1]) + 0.2):
                        if any(f + 0.3 <= z <= f + 1.75 for f in self.walk.floors(*p)) and seg_dist(p, a, b) < 0.15:
                            bad.append((m.material, m.tag, round(z, 2), p))
        self.assertGreater(checked, 1000)
        self.assertEqual(sorted({(b[0], b[1] or "") for b in bad}), [], bad[:8])

    def test_label_boxes_hold_no_player(self):
        for tag, boxes in {**self.c.quiz, **self.c.marks}.items():
            for lo, hi in boxes:
                self.assertTrue(all(a < b for a, b in zip(lo, hi)), tag)
                hits = [(p, f) for p in self.walk.points_in(lo[0], hi[0], lo[1], hi[1])
                        for f in self.walk.floors(*p) if any(lo[2] <= f + dz <= hi[2] for dz in PLAYER_Z[1:])]
                self.assertEqual(hits[:3], [], (tag, lo, hi))

    def test_materials(self):
        self.assertEqual({m.material for m in self.c.meshes}, MATERIALS)

    def test_raw_meshes_closed(self):
        for m in self.raw.meshes:
            c = Counter((f[k], f[(k + 1) % len(f)]) for f in m.faces for k in range(len(f)))
            bad = [e for e, n in c.items() if n != 1 or c.get((e[1], e[0]), 0) != 1]
            self.assertEqual(bad[:3], [], (m.material, m.tag, geom.bounds(m)))
            self.assertGreater(geom.signed_volume(m), 0, (m.material, m.tag))

    def test_no_mesh_problems_and_uvs(self):
        for m in self.c.meshes:
            self.assertEqual(geom.mesh_problems(m), [], (m.material, m.tag))
            self.assertIsNotNone(m.uvs)

    def test_text_board_keeps_its_own_uvs(self):
        """The lettered board shows its picture once, upright and unmirrored."""
        for m in self.c.meshes:
            if m.material == "text_board":
                for f in m.uvs:
                    self.assertTrue(all(-1e-6 <= u <= 1 + 1e-6 and -1e-6 <= v <= 1 + 1e-6 for u, v in f))

    def test_the_square_is_centred_on_the_crossing(self):
        """A preaching church is gathered round its middle: as long as it is wide, to within the porch."""
        (_, y0, _), (_, y1, _) = geom.bounds(next(m for m in self.raw.meshes if m.material == "roof_slate"))
        self.assertAlmostEqual(y0, -y1, places=3)

    def test_manifest(self):
        a = json.dumps(manifest(self.c), sort_keys=True)
        self.assertEqual(a, json.dumps(manifest(P.build()), sort_keys=True))

    def test_interiors(self):
        self.assertLessEqual(len(self.c.interiors), 24)
        for x, y in self.walk.points_in(P.X_M0 + 1.5, 30, -12, 12):
            inside = any(b[0][0] <= x <= b[1][0] and b[0][1] <= y <= b[1][1] for b in self.c.interiors)
            self.assertTrue(inside, (x, y))


if __name__ == "__main__":
    unittest.main()
