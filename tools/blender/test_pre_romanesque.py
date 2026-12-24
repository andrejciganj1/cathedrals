"""Tests for churches/pre_romanesque.py. Run: python3 -I tools/blender/test_pre_romanesque.py"""
import json
import math
import os
import sys
import importlib
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import geom  # noqa: E402
from church import manifest  # noqa: E402
from churches import pre_romanesque as P  # noqa: E402
from reach import flood, reachable  # noqa: E402

PLAYER_Z = (0.05, 1.0, 1.65)  # feet, waist, eye
MATERIALS = {"plaster_brick_red", "stone_romanesque_pier", "plaster_early_christian", "marble_column", "mosaic_gold",
             "floor_flag", "floor_sectile", "cloth_linen", "silk_purple", "dome_mosaic", "painted_plaster", "roof_lead", "roof_tile", "metal_brass", "altar", "transenna",
             "timber_early_christian", "glass_clear"}
TAGS = {"cloister-vault", "ambulatory-vaults", "gallery-columns", "bronze-railings", "chancel-screen", "throne",
        "stair-turrets", "corona", "west-block"}
START = (-10.0, 0.0)


class PreRomanesqueTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = P.build()
        cls.raw = P.compose()
        cls.walk = flood(cls.c.colliders, START, 0.3)

    def test_identity(self):
        self.assertEqual(self.c.id, "pre_romanesque")
        self.assertEqual(self.c.era, 6)

    def test_quiz_tags(self):
        self.assertEqual(set(self.c.quiz), TAGS)

    def test_ground_floor(self):
        """Road -> niche -> door -> vestibule -> ambulatory -> octagon -> chancel and the altar."""
        self.assertTrue(reachable(self.c.colliders, START, (P.CX, 0.0), 0.3))
        for p in ((3.0, 0.0), (P.CX, 0.0), (P.CX, 11.0), (P.CX, -11.0), (P.CX + 9.4, 0.0), (P.CX + 12.7, 0.0), (P.CX - 8.0, 8.0),
                  (36.5, 0.0), (P.FOOTPACE[0] - 0.5, 0.0)):
            self.assertTrue(self.walk.reached(*p), p)
            self.assertIn(0.0, self.walk.floors(*p), p)

    def test_gallery_by_the_turrets(self):
        """Up either spiral stair to the landing, through the room in the block into the gallery, all
        round it, and up the throne's steps (F15, F55)."""
        for s in (1, -1):
            self.assertIn(P.ROOM_FLOOR, self.walk.floors(P.TUR_C[0], s * (P.TUR_C[1] - 1.2)), s)
        self.assertIn(P.ROOM_FLOOR, self.walk.floors(3.0, 0.0))
        for deg in range(0, 360, 15):
            r = 11.4
            p = (P.CX + r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)))
            if abs(deg - 180) < 20:
                continue  # the throne stands there
            self.assertIn(P.GAL_FLOOR, self.walk.floors(*p), deg)
        seat_front = (P.THRONE_C[0] + 0.62, 0.0)
        top = P.GAL_FLOOR + P.THRONE_RISE * P.THRONE_STEPS
        self.assertIn(round(top, 6), {round(f, 6) for f in self.walk.floors(*seat_front)})

    def test_no_falls(self):
        """Nowhere can the player walk off a ledge more than 0.5 m high."""
        self.assertEqual(list(self.walk.drops(0.5))[:5], [])

    def test_levels(self):
        lv = self.walk.levels(5)
        self.assertIn(0.0, lv)
        self.assertIn(P.GAL_FLOOR, lv)
        self.assertLessEqual(max(lv), P.GAL_FLOOR + 1.0)

    def test_colliders_full_depth(self):
        """The player centre never comes within 0.3 m of a solid face at feet, waist or eye height
        above any floor it stands on: every mesh it can walk up to collides over its full depth."""
        from test_gothic import seg_dist, slice_segments
        heights = sorted({round(f + dz, 4) for f in self.walk.levels() for dz in PLAYER_Z})
        checked = 0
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
                        if any(f + 0.02 <= z <= f + 1.75 for f in self.walk.floors(*p)):
                            self.assertGreaterEqual(seg_dist(p, a, b), 0.3 - 1e-6, (m.material, m.tag, z, p))
        self.assertGreater(checked, 1000)

    def test_quiz_boxes_hold_no_player(self):
        for tag, boxes in self.c.quiz.items():
            for lo, hi in boxes:
                hits = [(p, f) for p in self.walk.points_in(lo[0], hi[0], lo[1], hi[1])
                        for f in self.walk.floors(*p) if any(lo[2] <= f + dz <= hi[2] for dz in PLAYER_Z)]
                self.assertEqual(hits[:3], [], (tag, lo, hi))

    def test_sixteen_sides_and_alternating_bays(self):
        """Twice the octagon's sides outside (F9): 16 bays, alternately four- and three-sided, that
        tile the ring between the walls exactly."""
        comps = P.compartments()
        self.assertEqual([len(p) for _, _, p in comps], [4, 3] * 8)
        area = sum(abs(geom.polygon_area([(x, y, 0.0) for x, y in p])) for _, _, p in comps)
        oct_a = 8 * P.A8O ** 2 * math.tan(math.pi / 8)
        six_a = 16 * P.A16 ** 2 * math.tan(math.pi / 16)
        self.assertAlmostEqual(area, six_a - oct_a, places=6)

    def test_vaults_meet_on_the_transverse_edges(self):
        comps = P.compartments()
        for i, (kind, k, poly) in enumerate(comps):
            if kind != "trap":
                continue
            tri = comps[i + 1][2]
            o, v = poly[3], poly[2]
            for t in (0.1, 0.3, 0.5, 0.7, 0.9):
                x, y = o[0] + t * (v[0] - o[0]), o[1] + t * (v[1] - o[1])
                za = P.vault_z(poly, *P.AMB, "groin", x, y)
                zb = P.vault_z(tri, *P.AMB, "groin", x, y)
                self.assertAlmostEqual(za, zb, places=6)

    def test_roofs_clear_the_vaults(self):
        # the ring roof's underside over the gallery vaults' extrados, the tent roof's over the dome's
        for kind, k, poly in P.compartments():
            for f in (0.2, 0.5, 0.8):
                cx, cy = P._centroid(poly)
                x, y = cx + f * (poly[0][0] - cx), cy + f * (poly[0][1] - cy)
                ext = P.vault_z(poly, *P.GAL, "groin", x, y) + P.VAULT_T
                j = round(math.degrees(math.atan2(y, x - P.CX)) / 22.5) % 16
                d = P._d((x, y), 22.5 * j)
                under = P.RING_ROOF_Z + P.RING_SLOPE * (P.A16O - d) - P.ROOF_T
                self.assertGreater(under, ext + 0.1, (kind, k, f))
        oct_poly = [P._O(P.A8, 45 * k + 22.5) for k in range(8)]
        for r in (0.0, 2.0, 4.0, 6.0, 6.9):
            z = P.vault_z(oct_poly, P.DOME[0], P.DOME[1], "cloister", P.CX + r, 0.0) + P.DOME[2]
            self.assertGreater(P.TENT_APEX - P.ROOF_T - r, z + 0.3, r)

    def test_materials(self):
        self.assertEqual({m.material for m in self.c.meshes}, MATERIALS)

    def test_window_reveals_pale_walls_red(self):
        """The red plaster (F14) stays outside: no window reveal is red, and no room has a red wall."""
        import church
        inside = P._plastered(self.c.windows)
        red = pale = 0
        for m in self.c.meshes:
            if m.material not in (P.STONE, P.PLASTER):
                continue
            for f in m.faces:
                p = church._face_centroid(m, f)
                if m.material == P.STONE:
                    self.assertFalse(inside(p), p)
                    red += 1
                else:
                    pale += P._in_reveal(self.c.windows)(p)
        self.assertGreater(red, 100)
        self.assertGreater(pale, 4 * len(self.c.windows))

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

    def test_manifest_serialises(self):
        m = manifest(self.c)
        s = json.dumps(m)
        self.assertNotIn("NaN", s)
        self.assertEqual(m["id"], "pre_romanesque")
        self.assertEqual(len(m["candles"]), 2)
        self.assertGreaterEqual(len(m["windows"]), 40)
        self.assertEqual(len({w["id"] for w in m["windows"]}), len(m["windows"]))

    def test_deterministic(self):
        self.assertEqual(json.dumps(manifest(P.build())), json.dumps(manifest(self.c)))


    def test_walkable_rooms_are_indoors(self):
        # eye points the exposure must count as inside (src/sim/exposure.js reads the interiors; a
        # spot in no box is lit as out of doors, 2026-12-13); the glass light uses 24 boxes at most
        def indoors(p):
            return any(all(lo[k] <= p[k] <= hi[k] for k in range(3)) for lo, hi in self.c.interiors)
        self.assertLessEqual(len(self.c.interiors), 24)
        import math
        for z in (1.65, 9.65):  # ambulatory and gallery, 0.35 m off the sixteen-sided wall, all round
            for k in range(64):
                a = 2 * math.pi * k / 64
                r = P.A16 - 0.35
                d = r / max(math.cos(a - math.radians(22.5) * round(a / math.radians(22.5))), 1e-9)
                self.assertTrue(indoors((P.CX + d * math.cos(a), d * math.sin(a), z)), (k, z))
        for p in [(P.CX - P.A16 - 0.6, 0.0, 1.65), (P.CX + P.A16 + 0.6, 0.0, 1.65),  # through the wall, west and east
                  (P.TUR_C[0], 3.0, 1.65), (P.TUR_C[0], -3.0, 1.65),  # the turret doorways
                  (P.TUR_C[0] + 1.3, P.TUR_C[1], 1.65), (P.TUR_C[0], -P.TUR_C[1] - 1.3, 1.65)]:  # by the turret walls
            self.assertTrue(indoors(p), p)


class TestLampCrowns(unittest.TestCase):
    def test_each_crown_has_its_own_small_label_box(self):
        boxes = P.build().quiz["corona"]
        self.assertEqual(len(boxes), 7)
        for lo, hi in boxes:
            self.assertLess(max(b - a for a, b in zip(lo, hi)), 1.3)


class TestPaintedDado(unittest.TestCase):
    def test_both_storeys_carry_the_dado_all_round(self):
        # the sixteen-sided wall's faces run through both storeys: the lower dado was once left out
        P = importlib.import_module("churches.pre_romanesque")
        lo, hi = sorted(P.CP.WALL.region_uv("parapet", 0, k)[1] for k in (0, 1))
        for z0 in (0.0, P.GAL_FLOOR):
            area = other = 0.0
            for m in P.build().meshes:
                if m.material != P.CP.WALL.material:
                    continue
                for i, f in enumerate(m.faces):
                    pts = [m.verts[k] for k in f]
                    if abs(geom.face_normal(m, i)[2]) > 0.02 or not z0 < sum(p[2] for p in pts) / len(pts) < z0 + 1.2:
                        continue
                    if math.hypot(sum(p[0] for p in pts) / len(pts) - P.CX, sum(p[1] for p in pts) / len(pts)) < P.A8O - 0.01:
                        continue  # the octagon's own side: verses, no dado
                    v = sum(q[1] for q in m.uvs[i]) / len(pts)
                    area += geom.polygon_area(pts)
                    other += 0.0 if lo <= v <= hi else geom.polygon_area(pts)
            self.assertGreater(area, 80.0)
            self.assertLess(other, 0.02 * area)


if __name__ == "__main__":
    unittest.main()
