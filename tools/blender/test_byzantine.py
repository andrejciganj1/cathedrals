"""Tests for churches/byzantine.py. Run: python3 -I tools/blender/test_byzantine.py"""
import json
import os
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import math  # noqa: E402

import geom  # noqa: E402
from church import manifest  # noqa: E402
from churches import byzantine as B  # noqa: E402
from reach import flood, reachable  # noqa: E402

PLAYER_Z = (0.05, 1.0, 1.65)  # feet, waist, eye
MATERIALS = {"brick_early_christian", "plaster_early_christian", "marble_column",
             "wall_marble", "mosaics", "marble_red", "silk_purple", "cloth_linen", "transenna", "floor_marble", "roof_lead", "mosaic_gold", "mosaic_apse_virgin", "wood_door",
             "metal_brass", "altar", "glass_clear", "icons"}
TAGS = {
    "dome", "pendentives", "drum-windows", "narthex", "templon",
    "apse-mosaic", "barrel-vault", "proskynetaria", "polycandelon", "synthronon",
    "hodegetria", "christ-merciful",  # the proskynetaria icons (altarpiece_layout.BYZANTINE.TAGS)
    "floor-marble", "podea", "kandila",  # the cloths below the icons and the hanging lamps
}


class ByzantineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = B.build()
        cls.raw = B.compose()
        cls.walk = flood(cls.c.colliders, (-10, 0), 0.3)

    def test_identity(self):
        self.assertEqual(self.c.id, "byzantine")
        self.assertEqual(self.c.era, 2)

    def test_quiz_tags(self):
        self.assertEqual(set(self.c.quiz), TAGS)
        for tag, boxes in self.c.quiz.items():
            self.assertGreater(len(boxes), 0, tag)

    def test_road_to_altar_and_corner_bays(self):
        # Road -> narthex -> central dome -> through templon Royal Doors -> up steps to high altar
        self.assertTrue(reachable(self.c.colliders, (-10, 0), (B.CX, 0), 0.3))
        self.assertTrue(reachable(self.c.colliders, (B.CX, 0), (B.ALTAR[0] - 0.5, 0), 0.3))
        # Behind the altar in the main apse: reachable AND has a floor collider at BEMA_Z (0.36 m)
        self.assertTrue(self.walk.reached(B.XA + 2.0, 0))
        tops = [c[4] for c in self.c.colliders if len(c) > 4 and c[0] <= B.XA + 2.0 <= c[1] and c[2] <= 0 <= c[3]]
        self.assertEqual(max(tops, default=0.0), B.BEMA_Z)
        # Cross arms & corner bays reachable
        for p in ((B.CX, 8.0), (B.CX, -8.0), (B.X_NAOS + 2.0, 8.0), (B.X_NAOS + 2.0, -8.0),
                  (B.X_P3 + 2.0, 8.0), (B.X_P3 + 2.0, -8.0)):
            self.assertTrue(self.walk.reached(*p), p)

    def test_no_falls(self):
        """Nowhere can the player walk off a ledge more than 0.5 m high."""
        self.assertEqual(list(self.walk.drops(0.5))[:5], [])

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

    def test_no_invisible_walls_round_the_apses(self):
        """Just outside every apse facet (0.45 m off its outer face: cells stick out at most 0.1 m) the ground is reached: the curved
        walls collide as small cells, not one rectangle per facet."""
        for x_chord, y_mid, r_in, wall_t, facets in ((B.XA, 0.0, B.APSE_R, B.EAST_T, B.APSE_FACETS),
                                                     (B.XA, B.SIDE_APSE_Y, B.SIDE_APSE_R, 0.75, B.SIDE_APSE_FACETS),
                                                     (B.XA, -B.SIDE_APSE_Y, B.SIDE_APSE_R, 0.75, B.SIDE_APSE_FACETS)):
            for i in range(facets):
                a = math.radians(-90 + 180 * (i + 0.5) / facets)
                d = r_in * math.cos(math.pi / (2 * facets)) + wall_t + 0.45
                p = (x_chord + d * math.cos(a), y_mid + d * math.sin(a))
                others = [(ym, r + t) for ym, r, t in ((0.0, B.APSE_R, B.EAST_T), (B.SIDE_APSE_Y, B.SIDE_APSE_R, 0.75),
                                                       (-B.SIDE_APSE_Y, B.SIDE_APSE_R, 0.75)) if ym != y_mid]
                if any(math.hypot(p[0] - x_chord, p[1] - ym) < ro + 0.6 for ym, ro in others):
                    continue  # in the narrow pocket between two apses
                self.assertEqual(self.walk.floors(*p), {0.0}, (y_mid, i, p))

    def test_quiz_boxes_hold_no_player(self):
        """No quiz box contains a walkable player position (feet, waist, eye above its floor)."""
        for tag, boxes in self.c.quiz.items():
            for lo, hi in boxes:
                hits = [(p, f) for p in self.walk.points_in(lo[0], hi[0], lo[1], hi[1])
                        for f in self.walk.floors(*p) if any(lo[2] <= f + dz <= hi[2] for dz in PLAYER_Z)]
                self.assertEqual(hits[:3], [], (tag, lo, hi))

    def test_synthronon_rises_toward_the_wall(self):
        """The benches step up toward the apse wall (F18), each standing on the bema floor."""
        parts = [m for m in self.raw.meshes if m.tag == "synthronon" and m.material == "altar"]  # not the throne
        benches = []
        for m in parts:
            (x0, y0, z0), (x1, y1, z1) = geom.bounds(m)
            self.assertLessEqual(z0, B.BEMA_Z, (x0, y0, z0))  # nothing floats
            r = max(math.hypot(x - B.XA, y) for x, y, _ in m.verts)
            benches.append((r, z1))
        tiers = sorted({(round(r, 3), round(z, 3)) for r, z in benches if r < B.APSE_R + 0.1})
        heights = [z for _, z in tiers]
        self.assertEqual(heights, sorted(heights), tiers)

    def test_roofs_are_lead(self):
        """The vaults shown outside are covered with lead (F5): no tile roofs."""
        mats = {m.material for m in self.c.meshes}
        self.assertNotIn("roof_tile", mats)
        self.assertIn("roof_lead", mats)

    def test_arm_roofs_clear_vaults_and_drum_windows(self):
        """The segmental arm roofs stay above the barrel vaults' extrados and below the drum windows."""
        for y in [i * 0.5 for i in range(0, 11)]:
            extrados = B.PIER_TOP + math.sqrt(max(0.0, (B.HALF_C + B.VAULT_T) ** 2 - y * y))
            self.assertGreater(B.arm_roof_under(y), extrados + 0.1, y)
        self.assertLess(B.arm_roof_under(0.0) + B.ROOF_T, B.DRUM_WIN[2])
        self.assertAlmostEqual(B.arm_roof_under(B.Y_P1) + B.TUCK, B.ARM_WALL_TOP)

    def test_materials(self):
        self.assertEqual({m.material for m in self.c.meshes}, MATERIALS)

    def test_round_rooms_plastered_inside_only(self):
        # the drum and the apses are round: plaster only on their inner faces, brick outside
        def centroid(m, f):
            return [sum(m.verts[i][k] for i in f) / len(f) for k in range(3)]
        drum_in = B.R_DRUM / math.cos(math.pi / B.DRUM_FACETS)
        for m in self.c.meshes:
            if m.material not in (B.BRICK, B.PLASTER):
                continue
            for f in m.faces:
                x, y, z = centroid(m, f)
                r = math.hypot(x - B.CX, y)
                if B.DRUM_Z0 + 0.2 < z < B.DRUM_Z1 - 0.2:
                    if m.material == B.PLASTER:
                        self.assertLess(r, drum_in + 0.15, ("plaster outside the drum", x, y, z))
                    elif r < drum_in:
                        self.fail(("brick inside the drum", x, y, z))
                if m.material == B.PLASTER and x > B.XA + 0.05:
                    near = min(math.hypot(x - B.XA, y - ym) - ra for ym, ra in
                               ((0.0, B.APSE_R), (B.SIDE_APSE_Y, B.SIDE_APSE_R), (-B.SIDE_APSE_Y, B.SIDE_APSE_R)))
                    self.assertLess(near, 0.15, ("plaster outside an apse", x, y, z))
                if m.material == B.PLASTER and abs(x - B.XA) < 0.02:
                    self.fail(("plaster on the east wall's outer face", x, y, z))
                if m.material == B.PLASTER and z > B.PIER_TOP and \
                        B.HALF_C + B.PIER_W * 0.75 - 0.06 <= max(abs(x - B.CX), abs(y)) <= B.BASE_LEDGE:
                    self.fail(("plaster on the drum base facing", x, y, z))

    def test_drum_base_gold_hidden(self):
        # the gold backs of the pendentives and plinth (square |s| = half) lie under the arm roofs
        # or behind the brick facing, which reaches up into the lead ledge
        half = B.HALF_C + B.PIER_W * 0.75
        want = [geom.bounds(m) for m in B._base_facing(half)]
        plates = [b for b in (geom.bounds(m) for m in self.c.meshes if m.material == B.BRICK) if b in want]
        self.assertEqual(len(plates), 4)
        for (x0, y0, z0), (x1, y1, z1) in plates:
            self.assertGreaterEqual(z1, B.DRUM_Z0 - 0.05 + 0.04)  # inside the ledge
            self.assertLess(max(x1 - x0, y1 - y0), 2 * B.BASE_LEDGE)
        golds = [m for m in self.c.meshes if m.material == B.MOSAIC_GOLD]
        checked = 0
        for m in golds:
            for i, f in enumerate(m.faces):
                n = geom.face_normal(m, i)
                x, y, z = [sum(m.verts[j][k] for j in f) / len(f) for k in range(3)]
                if abs(n[2]) > 0.1 or z < B.PIER_TOP or z > B.DRUM_Z0:
                    continue
                dx, dy = x - B.CX, y
                if abs(abs(dx) - half) < 0.01 and abs(n[0]) > 0.9 and n[0] * dx > 0:
                    t = dy
                elif abs(abs(dy) - half) < 0.01 and abs(n[1]) > 0.9 and n[1] * dy > 0:
                    t = dx
                else:
                    continue
                checked += 1
                if z < B.arm_roof_under(t):
                    continue
                covered = any(x0 - 0.01 <= x + 0.06 * n[0] <= x1 + 0.01 and y0 - 0.01 <= y + 0.06 * n[1] <= y1 + 0.01
                              and z0 <= z <= z1 for (x0, y0, z0), (x1, y1, z1) in plates)
                self.assertTrue(covered, ("gold shows outside the drum base", round(x, 2), round(y, 2), round(z, 2)))
        self.assertGreater(checked, 50)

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
        self.assertEqual(m["id"], "byzantine")
        self.assertEqual(m["era"], 2)
        # two floor candlesticks by the altar, one in front of each proskynetarion (a wax candle each)
        self.assertEqual(len(m["candles"]), 4)
        self.assertEqual(sorted(p[0] for p in m["candles"])[-2:], [24.5, 24.5])
        self.assertGreaterEqual(len(m["windows"]), 20)

    def test_weathering_sanctuary_is_the_altar(self):
        # the candles at the proskynetaria leave the trodden floor round the altar as it was
        self.assertEqual(sorted(self.c.sanctuary_points()), sorted(B.CANDLESTICKS))

    def test_deterministic(self):
        self.assertEqual(json.dumps(manifest(B.build())), json.dumps(manifest(self.c)))

    def test_proskynetaria_icons(self):
        """One icon per proskynetarion, the Virgin north and Christ south, each a thin box on the pier's
        west face whose front face (facing west) maps its atlas rectangle at the icon's proportions,
        sunk into the gold ground behind it and inside the frame's colonnettes and lintel."""
        AP = B.AP
        self.assertEqual(self.c.artwork.get(B.ICONS), AP.IMAGE)
        slots = [s for s in AP.SLOTS if s.startswith("proskynetarion")]
        icons = [m for m in self.c.meshes if m.material == B.ICONS and m.tag != "podea"]
        self.assertEqual(len(icons), len(slots))
        rects = {AP.uv_rect(slot): slot for slot in slots}
        self.assertEqual(len(rects), len(slots))
        for m in icons:
            front = [(f, uv) for f, uv in zip(m.faces, m.uvs) if len({tuple(u) for u in uv}) > 1]
            self.assertEqual(len(front), 1)
            f, uv = front[0]
            us, vs = [u for u, _ in uv], [v for _, v in uv]
            rect = (min(us), min(vs), max(us), max(vs))
            slot = next(rects[r] for r in rects if all(abs(a - b) < 1e-9 for a, b in zip(r, rect)))
            self.assertEqual(m.tag, AP.TAGS[slot])
            pts = [m.verts[k] for k in f]
            xs, ys, zs = ([p[k] for p in pts] for k in range(3))
            self.assertLess(max(xs) - min(xs), 1e-9)  # the front face is a plane x = const ...
            self.assertAlmostEqual(xs[0], B.X_P2 - 0.11, places=9)  # ... 3 cm proud of the gold ground
            self.assertAlmostEqual(max(ys) - min(ys), AP.canvas(slot)[0], places=6)
            self.assertAlmostEqual(max(zs) - min(zs), AP.canvas(slot)[1], places=6)
            north = sum(ys) / len(ys) > 0
            self.assertEqual(north, slot == "proskynetarion_n")
            # the image's left edge (u0) is on the north, as seen from the nave looking east
            u_north = [u for (u, _), p in zip(uv, pts) if p[1] == max(ys)]
            self.assertTrue(all(abs(u - rect[0]) < 1e-9 for u in u_north))
            lo, hi = geom.bounds(m)
            self.assertGreater(hi[0], B.X_P2 - 0.08 + 0.04)  # reaches into the gold ground (no flush faces)
            self.assertGreaterEqual(lo[2], B.PROSK_SILL + B.PROSK_MARGIN - 1e-9)
            self.assertLessEqual(hi[2], B.PROSK_SILL + B.PROSK_MARGIN + AP.canvas(slot)[1] + 1e-9)
            for f2, uv2 in zip(m.faces, m.uvs):
                if f2 is not f:
                    self.assertEqual(len({tuple(u) for u in uv2}), 1)

    def test_apse_dome_uv(self):
        """The main apse's half dome takes its image once, projected from the middle of the naos
        (byzantine_apse.uv)."""
        import byzantine_apse as ba
        (dome,) = [m for m in self.c.meshes if m.material == B.MOSAIC_APSE]
        v_top = ba.uv(0.0, 0.0, B.APSE_R + 0.35)[1]  # the shell's outer crown
        for f, uv in zip(dome.faces, dome.uvs):
            for k, (u, v) in zip(f, uv):
                x, y, z = dome.verts[k]
                eu, ev = ba.uv(x - B.XA, y, z - B.APSE_SPRING)
                self.assertAlmostEqual(u, eu)
                self.assertAlmostEqual(v, ev)
                self.assertGreaterEqual(v, -1e-9)
                self.assertLessEqual(v, v_top + 1e-9)

    def test_apse_image(self):
        """The half dome carries the Hagia Sophia image (Church.artwork), laid out for this apse."""
        import byzantine_apse as ba
        self.assertEqual(ba.RADIUS, B.APSE_R)
        self.assertEqual(self.c.artwork.get(B.MOSAIC_APSE), ba.IMAGE)
        self.assertEqual(ba.SIZE[0], ba.SIZE[1])  # square: the lightmap unwrap follows the image's aspect
        back, below = ba.VIEW
        self.assertAlmostEqual(back, B.XA - B.CX, places=2)  # the naos centre
        self.assertAlmostEqual(below, B.APSE_SPRING - B.FLOOR_TOP - 1.7, places=2)  # at eye height
        h = ba.PHOTO_Z[1] - ba.PHOTO_Z[0]
        w = h * 1444 / 2048  # the photograph's derivative is 1444 x 2048 px
        for fx, fy in ba.OUTLINE:  # what is kept of the photograph lands on the dome, clear of its rim
            py, pz = ba.PHOTO_Y + (fx - 0.5) * w, ba.PHOTO_Z[1] - fy * h
            # the ray from the view point through (py, pz) on the chord plane leaves the dome's sphere at
            ox, oz = -back, -below  # origin: chord centre at the springing
            d = (back, py, pz + below)
            a2 = sum(c * c for c in d)
            b2 = 2 * (ox * d[0] + oz * d[2])
            c2 = ox * ox + oz * oz - B.APSE_R ** 2
            t = (-b2 + math.sqrt(b2 * b2 - 4 * a2 * c2)) / (2 * a2)  # the far intersection
            hx, hy, hz = ox + t * d[0], t * d[1], oz + t * d[2]
            self.assertGreater(hx, 0.0, (fx, fy))
            self.assertGreater(hz, ba.FEATHER, (fx, fy))  # above the springing
        self.assertGreater(ba.PHOTO_Z[0], ba.Z_LO)
        self.assertLess(ba.PHOTO_Z[1], B.APSE_R)

    def test_podea_below_each_icon(self):
        """A silk podea hangs below each icon over the sill's front: its front face (facing west) maps
        the silk's atlas rectangle, its top just below the sill, its back 4 cm into the sill."""
        AP = B.AP
        cloths = [m for m in self.c.meshes if m.material == B.ICONS and m.tag == "podea"]
        self.assertEqual(len(cloths), 2)
        rect = AP.uv_rect("podea_n")
        self.assertEqual(rect, AP.uv_rect("podea_s"))  # one image for both
        for m in cloths:
            front = [(f, uv) for f, uv in zip(m.faces, m.uvs) if len({tuple(u) for u in uv}) > 1]
            self.assertEqual(len(front), 1)
            f, uv = front[0]
            us, vs = [u for u, _ in uv], [v for _, v in uv]
            for a, b in zip((min(us), min(vs), max(us), max(vs)), rect):
                self.assertAlmostEqual(a, b, places=9)
            lo, hi = geom.bounds(m)
            self.assertAlmostEqual(lo[0], B.X_P2 - 0.31, places=9)
            self.assertAlmostEqual(hi[0], B.X_P2 - 0.26, places=9)  # inside the sill (front at -0.30)
            self.assertLess(hi[2], B.PROSK_SILL)
            self.assertGreater(lo[2], B.FLOOR_TOP + 0.1)

    def test_lamps(self):
        """Lamps (flames only in the page): one before each icon, three before the templon's middle and
        thirteen on the polykandelon under the dome; every lamp hangs clear of a walker's head."""
        lamps = self.c.lamps
        self.assertEqual(len(lamps), 2 + 3 + 13)
        icon = [p for p in lamps if abs(p[0] - (B.X_P2 - 0.45)) < 1e-9]
        self.assertEqual(sorted(round(p[1], 6) for p in icon), [-5.4, 5.4])
        templon = [p for p in lamps if abs(p[0] - (B.TEMPLON_X - 0.50)) < 1e-9]
        self.assertEqual(sorted(p[1] for p in templon), [-0.7, 0.0, 0.7])
        self.assertTrue(all(p[2] - 0.09 > B.BEMA_Z + 2.0 for p in templon))  # over the bema step a head passes
        dome = [p for p in lamps if math.hypot(p[0] - B.CX, p[1]) < 0.5]
        self.assertEqual(len(dome), 13)
        self.assertEqual(len([m for m in self.c.meshes if m.tag == "kandila"]), 5)

    def test_icons_fit_their_frames(self):
        for slot, (_, (h, w_max)) in B.AP.SLOTS.items():
            if not slot.startswith("proskynetarion"):
                continue
            w, hh = B.AP.canvas(slot)
            self.assertLessEqual(w, w_max + 1e-9, slot)
            self.assertLessEqual(hh, h + 1e-9, slot)
            self.assertLess(w / 2, 0.46 - 0.07, slot)  # clear of the colonnettes at ±0.46


    def test_walkable_rooms_are_indoors(self):
        # eye points the exposure must count as inside (src/sim/exposure.js reads the interiors; a
        # spot in no box is lit as out of doors, 2026-12-13); the glass light uses 24 boxes at most
        def indoors(p):
            return any(all(lo[k] <= p[k] <= hi[k] for k in range(3)) for lo, hi in self.c.interiors)
        self.assertLessEqual(len(self.c.interiors), 24)
        for s in (1, -1):
            for p in [(B.XA + 0.9, s * B.SIDE_APSE_Y, 1.65), (B.XA + 0.5, s * (B.SIDE_APSE_Y + 1.2), 1.65),
                      (B.X_EAST + 0.5, s * B.SIDE_APSE_Y, 1.65),  # side apse and the arch into it
                      ((B.X_NAR_E + B.X_NAOS) / 2, s * B.SIDE_APSE_Y, 1.65)]:  # side doorway from the narthex
                self.assertTrue(indoors(p), p)
        self.assertTrue(indoors(((B.X_NAR_E + B.X_NAOS) / 2, 0.0, 1.65)))  # the Royal Door

if __name__ == "__main__":
    unittest.main()
