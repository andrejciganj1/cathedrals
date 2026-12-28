"""Tests for churches/russian_orthodox.py. Run: python3 -I tools/blender/test_russian_orthodox.py"""
import json
import math
import os
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import geom  # noqa: E402
import iconostasis as I  # noqa: E402
import rus_frescoes as F  # noqa: E402
from church import manifest  # noqa: E402
from churches import russian_orthodox as R  # noqa: E402
from reach import flood, reachable  # noqa: E402

PLAYER_Z = (0.05, 1.0, 1.65)  # feet, waist, eye
MATERIALS = {"plaster_early_christian", "plaster_romanesque", "stone_gothic", "roof_lead", "metal_brass",
             "wood_furniture", "wood_door", "floor_flag", "icons", "frescoes", "cloth_linen", "glass_clear"}
TAGS = {"wall-paintings", "icon-cloths", "dome-christ", "chandelier", "royal-doors", "iconostasis", "deesis", "feasts", "prophets", "patriarchs", "zakomary", "kokoshniki",
        "onion-domes", "belfry"}


class RussianOrthodoxTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = R.build()
        cls.raw = R.compose()
        cls.walk = flood(cls.c.colliders, (-10, 0), 0.3)

    def test_identity(self):
        self.assertEqual(self.c.id, "russian_orthodox")
        self.assertEqual(self.c.era, 8)

    def test_painted_wall_labels_are_thin_and_on_the_walls(self):
        # a label box answers from its first face on, so one that filled the nave would label everything
        for lo, hi in self.c.marks["wall-paintings"]:
            self.assertLess(min(hi[k] - lo[k] for k in range(2)), 1.6)
        for boxes in self.c.marks.values():
            for lo, hi in boxes:
                self.assertTrue(all(a < b for a, b in zip(lo, hi)))
                self.assertFalse(all(a < p < b for a, p, b in zip(lo, (14.0, 1.0, 1.65), hi)))  # an eye in the nave

    def test_quiz_tags(self):
        self.assertEqual(set(self.c.quiz), TAGS)

    def test_road_to_altar_through_a_deacon_door(self):
        """Road -> porch -> naos -> solea -> a deacon door -> the sanctuary -> the holy table; the Royal
        Doors are closed."""
        self.assertTrue(reachable(self.c.colliders, (-10, 0), (R.CX, 0), 0.3))
        self.assertTrue(self.walk.reached(R.SCREEN_X0 - 0.5, 0.0))
        self.assertTrue(self.walk.reached(R.ALTAR[0] - 0.5, 0.0))
        self.assertTrue(self.walk.reached(R.XA + 2.0, 0.0))
        tops = [c[4] for c in self.c.colliders if len(c) > 4 and c[0] <= R.XA + 2.0 <= c[1] and c[2] <= 0 <= c[3]]
        self.assertEqual(max(tops, default=0.0), R.BEMA_Z)
        for p in ((R.CX, 8.0), (R.CX, -8.0), (R.X_N0 + 2.0, 7.5), (R.X_N0 + 2.0, -7.5), (R.X_P3 + 2.0, 7.5),
                  (R.X_P3 + 2.0, -7.5), (2.0, 0.0)):
            self.assertTrue(self.walk.reached(*p), p)

    def test_royal_doors_closed_deacon_doors_open(self):
        xm = (R.SCREEN_X0 + R.SCREEN_X1) / 2
        blocked = [c for c in self.c.colliders if c[0] <= xm <= c[1] and c[2] <= 0.3 <= c[3]]
        self.assertTrue(blocked)
        for s in (1, -1):
            self.assertFalse([c for c in self.c.colliders if c[0] <= xm <= c[1] and c[2] <= s * I.DEACON_Y <= c[3]
                              and (len(c) < 5 or c[4] > R.BEMA_Z + 0.4)], s)

    def test_kliros(self):
        """The singers' places stand against the western piers, open on the outer side: one walks in and stands there."""
        self.assertEqual(R.KLIROS_X[0], R.X_P1)
        self.assertLess(R.KLIROS_X[1] + 1.2, R.SOLEA_X[0])
        for s in (1, -1):
            y = s * sum(R.KLIROS_Y) / 2
            floors = [f for p in self.walk.points_in(R.X_P1 + 0.7, R.KLIROS_X[1] - 0.7, min(y - 0.2, y + 0.2), max(y - 0.2, y + 0.2)) for f in self.walk.floors(*p)]
            self.assertTrue(any(abs(f - R.KLIROS_FLOOR) < 1e-6 for f in floors), s)

    def test_no_falls(self):
        self.assertEqual(list(self.walk.drops(0.5))[:5], [])

    def test_colliders_full_depth(self):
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

    def test_no_invisible_walls_round_the_apses(self):
        for y_mid, r_in, wall_t, facets in ((0.0, R.APSE_R, R.WALL_T, R.APSE_FACETS),
                                            (R.SIDE_APSE_Y, R.SIDE_APSE_R, R.SIDE_APSE_T, R.SIDE_APSE_FACETS),
                                            (-R.SIDE_APSE_Y, R.SIDE_APSE_R, R.SIDE_APSE_T, R.SIDE_APSE_FACETS)):
            for i in range(facets):
                a = math.radians(-90 + 180 * (i + 0.5) / facets)
                d = r_in * math.cos(math.pi / (2 * facets)) + wall_t + 0.45
                p = (R.XA + d * math.cos(a), y_mid + d * math.sin(a))
                others = [(ym, r + t) for ym, r, t in ((0.0, R.APSE_R, R.WALL_T), (R.SIDE_APSE_Y, R.SIDE_APSE_R, R.SIDE_APSE_T),
                                                       (-R.SIDE_APSE_Y, R.SIDE_APSE_R, R.SIDE_APSE_T)) if ym != y_mid]
                if any(math.hypot(p[0] - R.XA, p[1] - ym) < ro + 0.6 for ym, ro in others):
                    continue
                self.assertEqual(self.walk.floors(*p), {0.0}, (y_mid, i, p))

    def test_icon_panels_map_the_atlas(self):
        """Every icon panel's west face maps its icon's atlas rectangle; the Royal Doors' two leaves
        share one."""
        rects = I.atlas()
        icons = [m for m in self.c.meshes if m.material == R.ICON]
        self.assertEqual(len(icons), len([p for p in I.panels() if p[5] != "doors"]) + 2)
        for m in icons:
            west = [i for i, f in enumerate(m.faces) if geom.face_normal(m, i)[0] < -0.9]
            self.assertEqual(len(west), 1)
            us = [u for u, _ in m.uvs[west[0]]]
            vs = [v for _, v in m.uvs[west[0]]]
            self.assertTrue(any(abs(min(us) - I.uv_rect(n, rects)[0]) < 1e-9 or abs(max(us) - I.uv_rect(n, rects)[2]) < 1e-9
                                for n in rects), m.tag)
            self.assertGreater(max(vs) - min(vs), 0.01)

    def test_onion_clear_of_inner_dome(self):
        """The central onion is a shell outside the inner dome (whose inside is seen from the church)."""
        on = [m for m in self.c.meshes if m.tag == "onion-domes" and abs(geom.bounds(m)[0][0] + geom.bounds(m)[1][0] - 2 * R.CX) < 0.01]
        self.assertEqual(len(on), 1)
        dome_r = R.R_DRUM + R.DOME_T
        for x, y, z in on[0].verts:
            r = math.hypot(x - R.CX, y)
            if z > R.DRUM_Z1:
                self.assertGreater(r * r + (z - R.DRUM_Z1) ** 2, dome_r ** 2 - 1e-6, (x, y, z))

    def test_roof_meets_the_tympana(self):
        """On every facade the roof's underside is TUCK below the top of the tympanum."""
        for a, b in R.BAYS_X:
            u_c, r = (a + b) / 2, (b - a) / 2
            for u in (-0.9 * r, 0.0, 0.5 * r):
                top = max(z for uu, z in R.tympanum_poly(0.0, r) if abs(uu - u) < r / 7 + 1e-9)
                self.assertLess(abs(R.roof_under(u_c + u, R.Y_OUT) + R.TUCK - top), 0.25 * r, (u_c, u))

    def test_materials(self):
        self.assertEqual({m.material for m in self.c.meshes}, MATERIALS)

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

    def test_artwork_is_the_icon_atlas(self):
        """The icon material's colour map is the atlas: the manifest records its sha256 (a new atlas
        makes the model stale), and it matches assets/icons/atlas.json."""
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        with open(os.path.join(root, "assets", "icons", "atlas.json")) as fh:
            meta = json.load(fh)
            icons = meta["sha256"]
        with open(os.path.join(root, os.path.splitext(F.IMAGE)[0] + ".json")) as fh:
            frescoes = json.load(fh)["sha256"]
        self.assertEqual(manifest(self.c)["artwork"], {R.ICON: icons, F.MATERIAL: frescoes})

    def test_fresco_uvs(self):
        """Every painted face stays inside one region of the atlas, nothing is mirrored on the walls, and the
        cloths, the figures and Christ in the dome are where the layout puts them."""
        w, h = F.SIZE
        seen = Counter()
        for m in self.c.meshes:
            if m.material != F.MATERIAL:
                continue
            for i, uv in enumerate(m.uvs):
                px = [(u * w, (1 - v) * h) for u, v in uv]
                mid = (sum(p[0] for p in px) / len(px), sum(p[1] for p in px) / len(px))
                name = next((n for n, (x, y, rw, rh) in F.REGIONS.items() if x <= mid[0] <= x + rw and y <= mid[1] <= y + rh), None)
                self.assertIsNotNone(name, mid)
                x, y, rw, rh = F.REGIONS[name]
                for a, b in px:
                    self.assertTrue(x + F.PAD - 0.1 <= a <= x + rw - F.PAD + 0.1 and y + F.PAD - 0.1 <= b <= y + rh - F.PAD + 0.1, (name, a, b))
                seen[name] += 1
                n = geom.face_normal(m, i)
                if abs(n[2]) < 0.01 and geom.face_area(m, i) > 1e-3 and len({round(p[0], 1) for p in px}) > 1 and len({round(p[1], 1) for p in px}) > 1:
                    area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(uv, uv[1:] + uv[:1]))
                    self.assertGreater(area, 0, (name, m.verts[m.faces[i][0]]))  # faces turn the same way as their picture
        self.assertEqual(set(seen), set(F.REGIONS))

    def test_no_plaster_left_bare(self):
        """The paintings cover the inside: what stays plaster is window reveals and the porch."""
        area = Counter()
        for m in self.c.meshes:
            for i in range(len(m.faces)):
                area[m.material] += geom.face_area(m, i)
        self.assertGreater(area[F.MATERIAL], 5 * area[R.WALL_IN])

    def test_prophets_have_david_on_the_axis(self):
        row = [p for p in I.panels() if p[5] == "prophets"]
        self.assertEqual(len(row), 7)
        david = next(p for p in row if "david" in p[0])
        self.assertAlmostEqual(david[1] + david[2], 0.0)

    def test_manifest_serialises(self):
        m = manifest(self.c)
        s = json.dumps(m)
        self.assertNotIn("NaN", s)
        self.assertEqual(m["id"], "russian_orthodox")
        self.assertEqual(len(m["candles"]), 2)
        self.assertGreaterEqual(len(m["windows"]), 30)

    def test_deterministic(self):
        self.assertEqual(json.dumps(manifest(R.build())), json.dumps(manifest(self.c)))


    def test_facade_beside_the_porch_is_whitewashed(self):
        """The west wall's outer face takes the inside plaster only within the porch (2026-12-28)."""
        found = {R.WALL: 0, R.WALL_IN: 0}
        for m in self.c.meshes:
            if m.material in found:
                for i, f in enumerate(m.faces):
                    ps = [m.verts[k] for k in f]
                    if all(abs(p[0] - R.X_W) < 1e-6 for p in ps) and geom.face_normal(m, i)[0] < -0.9:
                        ys, zs = [abs(p[1]) for p in ps], [p[2] for p in ps]
                        inside = max(ys) < R.PORCH_HALF_OUT and max(zs) < R.PORCH_CROWN + 0.01
                        self.assertEqual(m.material, R.WALL_IN if inside else R.WALL, (ys, zs))
                        found[m.material] += 1
        self.assertTrue(all(found.values()))

    def test_apse_walls_stay_behind_the_half_domes(self):
        """Over the springing no wall of an apse comes inside its half dome (it showed as a zigzag)."""
        for ym, r, spring in ((0.0, R.APSE_R, R.APSE_SPRING), (R.SIDE_APSE_Y, R.SIDE_APSE_R, R.SIDE_APSE_SPRING),
                              (-R.SIDE_APSE_Y, R.SIDE_APSE_R, R.SIDE_APSE_SPRING)):
            for m in self.c.meshes:
                if m.material not in (R.WALL, R.WALL_IN, R.F.MATERIAL):
                    continue
                for i, f in enumerate(m.faces):
                    ps = [m.verts[k] for k in f]
                    c = [sum(p[k] for p in ps) / len(ps) for k in range(3)]
                    if c[0] > R.XA + 0.02 and spring + 0.01 < c[2] and abs(geom.face_normal(m, i)[2]) < 0.01:
                        self.assertGreater(math.dist((c[0], c[1]), (R.XA, ym)), r - 0.02, (m.material, c))

    def test_walkable_rooms_are_indoors(self):
        # eye points the exposure must count as inside (src/sim/exposure.js reads the interiors; a
        # spot in no box is lit as out of doors, 2026-12-13); the glass light uses 24 boxes at most
        def indoors(p):
            return any(all(lo[k] <= p[k] <= hi[k] for k in range(3)) for lo, hi in self.c.interiors)
        self.assertLessEqual(len(self.c.interiors), 24)
        for s in (1, -1):
            for p in [(R.XA + 0.9, s * R.SIDE_APSE_Y, 2.1), (R.XA + 0.5, s * (R.SIDE_APSE_Y + 1.2), 2.1),
                      (R.X_E + 0.5, s * R.SIDE_APSE_Y, 2.1)]:  # side apse and the arch into it
                self.assertTrue(indoors(p), p)
        self.assertTrue(indoors(((R.X_PORCH_E + R.X_N0) / 2, 0.0, 1.65)))  # the west doorway

if __name__ == "__main__":
    unittest.main()
