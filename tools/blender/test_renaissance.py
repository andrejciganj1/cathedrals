"""Tests for churches/renaissance.py. Run: python3 -I tools/blender/test_renaissance.py"""
import json
import os
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import math  # noqa: E402

import geom  # noqa: E402
from church import manifest  # noqa: E402
from churches import renaissance as R  # noqa: E402
from reach import flood, reachable  # noqa: E402

TAGS = {
    "facade", "portal", "pilasters", "volutes", "oculus", "pediment",
    "orders", "coffered-ceiling", "pietra-serena", "clerestory",
    "pendentives", "dome", "barrel-vault", "sail-vault", "pulpit", "side-altar", "choir-stalls", "tabernacle",
} | set(R.AP.TAGS.values())  # one tag per altarpiece canvas
MATERIALS = {"plaster_early_christian", "pietra_serena", "pietra_serena_carved", "coffer_gilded", "stone_gothic", "stone_gothic_pier", "marble_column", "floor_marble",
             "roof_tile", "wood_furniture", "timber_early_christian", "metal_brass", "altar", "cloth_linen",
             "wood_door", "glass_clear", "altarpieces", "frontal_renaissance"}


def _tagged(c, tag):
    return [m for m in c.meshes if m.tag == tag]


def _face_points(m):
    for f in m.faces:
        pts = [m.verts[i] for i in f]
        yield tuple(sum(p[k] for p in pts) / len(pts) for k in range(3))


class RenaissanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = R.build()
        cls.raw = R.compose()
        cls.walk = flood(cls.c.colliders, (-10, 0), 0.3)

    def test_identity(self):
        self.assertEqual(self.c.id, "renaissance")
        self.assertEqual(self.c.era, 5)

    def test_quiz_tags(self):
        self.assertEqual(set(self.c.quiz), TAGS)
        for tag, boxes in self.c.quiz.items():
            self.assertGreater(len(boxes), 0, tag)

    def test_walkability(self):
        # Road -> nave -> crossing -> sanctuary (no rail across it)
        self.assertTrue(reachable(self.c.colliders, (-10, 0), (R.CX, 0), 0.3))
        self.assertTrue(reachable(self.c.colliders, (R.CX, 0), (R.ALTAR_X - 1.5, 0), 0.3))
        # Aisles & transepts reachable
        for p in ((15.0, 9.0), (15.0, -9.0), (R.CX, 14.0), (R.CX, -14.0), (R.X_CHOIR1 + 2.0, 0.0)):
            self.assertTrue(self.walk.reached(*p), p)
        # The nave beside the pulpit and the old pulpit column stay open
        self.assertTrue(self.walk.reached(R.PULPIT_X, -2.8))
        self.assertTrue(self.walk.reached(24.0, -4.0))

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
        self.assertEqual(m["id"], "renaissance")
        self.assertEqual(m["era"], 5)
        self.assertEqual(len(m["candles"]), 2 + 2 * len(R.SIDE_ALTARS))  # high altar, two per side altar
        self.assertGreaterEqual(len(m["windows"]), 35)

    def test_orders_are_pietra_serena(self):
        # F4: grey pietra serena for the columns, arches, pilasters and entablatures inside
        for tag in ("orders", "pietra-serena"):
            mats = {m.material for m in _tagged(self.raw, tag)}
            self.assertEqual(mats - {R.CARVED}, {R.TRIM}, tag)
        # F4 speaks of interiors: the front stays limestone
        for tag in ("facade", "pilasters", "portal", "oculus", "pediment", "volutes"):
            self.assertNotIn(R.TRIM, {m.material for m in _tagged(self.raw, tag)}, tag)

    def test_capital_leaf_closed_and_outward(self):
        """Every edge of a leaf is used once in each direction, and its faces look out."""
        m = R._leaf(0.4, 0.0, 0.5, 0.115)
        edges = [(tuple(m.verts[f[i]]), tuple(m.verts[f[(i + 1) % len(f)]])) for f in m.faces for i in range(len(f))]
        self.assertEqual(len(edges), len(set(edges)))
        self.assertEqual({(b, a) for a, b in edges}, set(edges))
        vol = 0.0
        for f in m.faces:
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (m.verts[i] for i in f)
            vol += ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz) + az * (bx * cy - by * cx)
        self.assertGreater(vol, 0.0)

    def test_no_unattested_furnishings(self):
        # Open questions: no pews, communion rail or high altar retable; no polychrome floor
        low = [m for m in self.raw.meshes if m.material == R.WOOD and geom.bounds(m)[0][2] < 8.0]
        self.assertEqual({m.tag for m in low}, {"choir-stalls"})
        self.assertNotIn("balustrade", self.c.quiz)
        self.assertFalse(any(m.material == "floor_sectile" for m in self.raw.meshes))
        # Only the altar with its cross and candlesticks and the stalls stand east of the sanctuary steps' top
        east = [m for m in self.raw.meshes if geom.bounds(m)[0][0] > R.X_CROSS1 + 0.9 and geom.bounds(m)[1][2] < 3.0
                and geom.bounds(m)[0][1] < R.NAVE_HALF]  # the bell tower stands outside
        self.assertEqual({m.material for m in east if m.tag != "choir-stalls"}, {R.MARBLE, R.ALTAR_MAT, R.LINEN, R.BRASS})

    def test_choir_stalls(self):
        """One row along each wall of the choir bay (renaissance-choir-furnishings.md F2 to F4, F10, F12): on the
        raised floor, back in the wall, the way between them and the altar open."""
        stalls = [m for m in self.raw.meshes if m.tag == "choir-stalls" and m.material == R.WOOD]
        self.assertEqual(len(stalls), 2)
        for m in stalls:
            lo, hi = geom.bounds(m)
            self.assertGreater(lo[0], R.X_CROSS1 + R.PIER_W / 2)
            self.assertLess(hi[0], R.X_CHOIR1)
            self.assertAlmostEqual(hi[2] - R.SANCT_Z, 2.35)
            self.assertAlmostEqual(max(abs(lo[1]), abs(hi[1])), R.CHOIR_WALL + 0.05)
        for y in (3.4, -3.4):
            self.assertTrue(self.walk.reached(R.ALTAR_X, y))
        self.assertFalse(self.walk.reached(45.0, 5.6))

    def test_tabernacle(self):
        """The marble tabernacle hangs on the north transept's end wall under its window (F19, F21)."""
        lo, hi = geom.bounds(next(m for m in self.raw.meshes if m.tag == "tabernacle" and m.material == R.MARBLE))
        self.assertLess(hi[2], R.TRANS_WIN[1])
        self.assertTrue(2.2 < hi[2] - lo[2] < 2.5)
        self.assertTrue(lo[1] < R.Y_TRANS < hi[1] < R.Y_TRANS + 0.1)
        self.assertEqual(len(self.c.lamps), 1 + 2 * 2 * len(R.AISLE_ALTARS))  # its lamp and the aisle altars' candles

    def test_aisle_altars(self):
        """An altar under the window of every aisle bay but the first, its cross below the sill, the aisle open past it."""
        self.assertEqual(len(R.AISLE_ALTARS), 4)
        self.assertLess(R.SIDE_MENSA + 0.6, R.AISLE_WIN[1])
        for x in R.AISLE_ALTARS:
            for s in (1, -1):
                self.assertFalse(self.walk.reached(x, s * 11.6))
                self.assertTrue(self.walk.reached(x, s * 9.4))
        self.assertEqual(len(self.c.candles), 2 + 2 * len(R.SIDE_ALTARS))  # no more live lights than before

    def test_bell_tower_stands_free(self):
        """Clear of the transept, the choir and the apse, and one walks round it."""
        x, y = R.TOWER
        h = R.TOWER_HALF + 0.65
        self.assertGreater(x - h, R.X_CROSS1 + R.WALL_T)
        self.assertGreater(y - h, R.NAVE_HALF + R.WALL_T)
        top = max(geom.bounds(m)[1][2] for m in self.raw.meshes if abs(geom.bounds(m)[0][0] - x) < 3 and geom.bounds(m)[0][1] > 7.5)
        self.assertTrue(28 < top < 34, top)

    def test_altarpieces(self):
        """Six canvases, one per slot and tagged with its painting, each a box whose front face maps its
        painting's atlas rectangle at the painting's proportions; every other face maps one point."""
        AP = R.AP
        canvases = [m for m in self.c.meshes if m.material == R.CANVAS]
        self.assertEqual(len(canvases), len(AP.SLOTS))
        self.assertEqual(set(AP.SLOTS), set(R.SIDE_ALTARS))
        self.assertEqual(self.c.artwork, {R.CANVAS: AP.IMAGE, R.FRONTAL: R.rf.IMAGE})
        rects = {AP.uv_rect(slot): slot for slot in AP.SLOTS}
        self.assertEqual(len(rects), len(AP.SLOTS))
        for m in canvases:
            front = [(f, uv) for f, uv in zip(m.faces, m.uvs) if len({tuple(u) for u in uv}) > 1]
            self.assertEqual(len(front), 1)
            f, uv = front[0]
            us, vs = [u for u, _ in uv], [v for _, v in uv]
            rect = (min(us), min(vs), max(us), max(vs))
            slot = next(sl for r, sl in rects.items() if all(abs(a - b) < 1e-9 for a, b in zip(r, rect)))
            self.assertEqual(m.tag, AP.TAGS[slot])
            pts = [m.verts[k] for k in f]
            ext = [max(p[k] for p in pts) - min(p[k] for p in pts) for k in range(3)]
            self.assertAlmostEqual(max(ext[0], ext[1]), AP.canvas(slot)[0], places=6)
            self.assertAlmostEqual(ext[2], AP.canvas(slot)[1], places=6)
            for f2, uv2 in zip(m.faces, m.uvs):
                if f2 is not f:
                    self.assertEqual(len({tuple(u) for u in uv2}), 1)

    def test_materials(self):
        """Every material is a texture recipe or an artwork image (build_church.py needs one or the other)."""
        import textures
        mats = {m.material for m in self.c.meshes}
        self.assertEqual(mats - {"glass_clear"}, MATERIALS - {"glass_clear"})
        for mat in mats:
            self.assertTrue(mat in textures.RECIPES or mat in self.c.artwork or mat.startswith("glass_"), mat)
        import furnish
        self.assertFalse(furnish.measures_ambient(R.FRONTAL))

    def _local(self, slot, p):
        """A church point in a side altar's local frame (wall at y = 0, front facing -y)."""
        xw, yc, deg = R.SIDE_ALTARS[slot]
        a = math.radians(-deg)
        dx, dy = p[0] - xw, p[1] - yc
        return (dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a), p[2])

    def _slot_of(self, p):
        return min(R.SIDE_ALTARS, key=lambda s: math.hypot(p[0] - R.SIDE_ALTARS[s][0], p[1] - R.SIDE_ALTARS[s][1]))

    def test_high_altar_candles(self):
        """Two candlesticks on the high altar's linen, at its ends (two were usual until the 16th century)."""
        self.assertEqual(len(R.HIGH_CANDLES), 2)
        for (x, y, z), dy in zip(self.c.candles[:2], R.HIGH_CANDLES):
            self.assertEqual((x, y), (R.ALTAR_X, dy))
            self.assertAlmostEqual(z, R.SANCT_Z + 0.28 + 1.10 + R.HIGH_CANDLESTICK_H)
            self.assertLess(abs(y) + 0.07, 1.62)             # on the linen (half width 1.62)

    def test_side_altar_candles(self):
        """Two candlesticks on every side altar's mensa, at its back corners, each carrying a candle light;
        candlestick and candle stay clear of the base, the frame and the canvas behind them."""
        self.assertEqual(len(manifest(self.c)["candles"]), len(self.c.candles))
        pts = self.c.candles[2:]
        self.assertEqual(len(pts), 2 * len(R.SIDE_ALTARS))
        per = Counter(self._slot_of(p) for p in pts)
        self.assertEqual(set(per.values()), {2})
        for p in pts:
            slot = self._slot_of(p)
            x, y, z = self._local(slot, p)
            self.assertAlmostEqual(z, R.SIDE_MENSA + R.SIDE_CANDLESTICK_H, places=6)
            self.assertTrue(any(abs(x - cx) < 1e-6 and abs(y - cy) < 1e-6 for cx, cy in R.SIDE_CANDLES), (slot, x, y))
        for cx, cy in R.SIDE_CANDLES:
            m, _ = R.furnish.candlestick(R.SIDE_CANDLESTICK_H)
            (x0, y0, _), (x1, y1, _) = geom.bounds(m)
            self.assertLess(abs(cx) + x1, 1.16 - 0.03)   # on the mensa, 3 cm in from its ends
            self.assertLess(cy + y1, -0.32 - 0.05)       # 5 cm in front of the base, the frame and canvas
            self.assertGreater(cy + y0, -1.06 + 0.3)     # well back from the mensa's front edge
        # candlesticks and the frame pieces never share space (bounds, in the local frame)
        for slot in R.SIDE_ALTARS:
            frame, _ = R._altar_frame(slot)
            for cx, cy in R.SIDE_CANDLES:
                m, _ = R.furnish.candlestick(R.SIDE_CANDLESTICK_H)
                lo, hi = geom.bounds(m)
                lo = (lo[0] + cx, lo[1] + cy, lo[2] + R.SIDE_MENSA)
                hi = (hi[0] + cx, hi[1] + cy, hi[2] + R.SIDE_MENSA + 0.3)  # with the candle and flame
                for f in frame:
                    flo, fhi = geom.bounds(f)
                    self.assertFalse(all(lo[k] < fhi[k] and flo[k] < hi[k] for k in range(3)), slot)

    def test_side_altar_frontals(self):
        """A velvet frontal on the front of every side altar's support: its front face maps the whole
        frontal image, every other face one texel; it reaches into the support, the step and the mensa."""
        rf = R.rf
        fronts = [m for m in self.c.meshes if m.material == R.FRONTAL]
        self.assertEqual(len(fronts), len(R.SIDE_ALTARS) + 2 * len(R.AISLE_ALTARS))
        self.assertEqual({m.tag for m in fronts}, {"side-altar"})
        self.assertEqual(rf.SIZE[0], rf.SIZE[1])  # square: the lightmap unwrap follows the image's aspect
        m = rf.frontal(R.SIDE_FRONT)
        (x0, y0, z0), (x1, y1, z1) = geom.bounds(m)
        self.assertLess(y0, R.SIDE_FRONT)
        self.assertGreater(y1, R.SIDE_FRONT + 0.04)          # 5 cm into the support
        self.assertLess(z0, 0.14 - 0.04)                     # into the marble step
        self.assertGreater(z1, 0.92 + 0.02)                  # into the mensa
        self.assertLess(y0, -1.06 + 0.06)                    # under the mensa's overhang (6 cm)
        self.assertGreater(y0, -1.06)
        self.assertGreater(x1, 1.1)                          # past the support's sides, never flush
        self.assertLess(x1, 1.16)                            # inside the mensa
        front = [(f, uv) for f, uv in zip(m.faces, m.uvs) if len({tuple(u) for u in uv}) > 1]
        self.assertEqual(len(front), 1)
        us = [u for u, _ in front[0][1]]
        vs = [v for _, v in front[0][1]]
        self.assertEqual((min(us), max(us), min(vs), max(vs)), (0.0, 1.0, 0.0, 1.0))
        # the placed frontals face out of their walls, under their altars' mensas
        for fr in fronts:
            lo, hi = geom.bounds(fr)
            if hi[0] < R.X_NAVE1:                               # an aisle altar: the mensa is as deep as the others
                self.assertAlmostEqual(R.Y_AISLE + R.AISLE_ALTAR_BACK - abs(lo[1] + hi[1]) / 2, -(y0 + y1) / 2, places=6)
                continue
            slot = self._slot_of(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0.0))
            ly = self._local(slot, ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0.0))[1]
            self.assertAlmostEqual(ly, (y0 + y1) / 2, places=6)

    def test_side_altars_fit_their_walls(self):
        """Every frame stands on a plain stretch of transept wall: clear of the crossing piers, the end
        wall, and on the west side the arch into the aisle; the frames stay below the vault springing."""
        for slot, (xw, yc, deg) in R.SIDE_ALTARS.items():
            half = R.retable_width(slot) / 2 + 0.18           # the cornice reaches 0.18 m past the pilasters
            lo, hi = abs(yc) - half, abs(yc) + half
            self.assertGreater(lo, R.NAVE_HALF + R.PIER_W / 2 + 0.3, slot)
            self.assertLess(hi, R.Y_TRANS - 0.3, slot)
            if deg == 90:                                       # west wall: beyond the aisle arch
                self.assertGreater(lo, R.Y_AISLE - 0.4 + 0.3, slot)
            _, top = R._altar_frame(slot)
            self.assertLess(top, R.TRANS_SPRING - 1.0, slot)
            self.assertTrue(self.walk.reached(xw + (-2.5 if deg == -90 else 2.5), yc), slot)

    def test_pulpit_on_corbels_from_the_stair_pier(self):
        # F14, F38: on corbels from a pier, not standing on the floor; the stair is inside the pier
        parts = _tagged(self.raw, "pulpit")
        gilt = [p for p in parts if p.material == R.BRASS]
        parts = [p for p in parts if p.material != R.BRASS]
        self.assertEqual({p.material for p in parts}, {R.MARBLE})   # choir file F25: marble, partly gilded
        self.assertEqual((len(parts), len(gilt)), (8, 7))     # corbels with the floor, 7 parapet panels
        px, py = R.STAIR_PIER
        face = py + R.PIER_W / 2
        for p in parts:
            lo, hi = geom.bounds(p)
            self.assertGreater(lo[2], 0.8)
            self.assertGreater(lo[1], face - 0.1)             # reaches at most 10 cm into the pier
        corbels = parts[0]
        lo, hi = geom.bounds(corbels)
        self.assertLess(lo[1], face)                          # set into the pier face
        self.assertLess(abs((lo[0] + hi[0]) / 2 - R.PULPIT_X), 0.01)
        floor = [c for c in self.c.colliders if len(c) == 6 and c[4] == R.PULPIT_FLOOR]
        self.assertEqual(len(floor), 1)
        self.assertLess(floor[0][5], 1.6)                     # cannot walk under it

    def test_pulpit_reached_by_the_stair_in_the_pier(self):
        # F38: from the south aisle through a door in the pier, up inside it, out onto the pulpit
        px, py = R.STAIR_PIER
        self.assertIn(R.PULPIT_FLOOR, {round(f, 4) for f in self.walk.floors(R.PULPIT_X, R.PULPIT_Y)})
        self.assertTrue(self.walk.floors(px - 1.6, py - 0.4))   # the aisle in front of the door
        rises = sorted({t[4] for t in R._stair_treads()})
        steps = [b - a for a, b in zip([0.0] + rises, rises)]
        self.assertTrue(all(s <= 0.25 + 1e-9 for s in steps), steps)
        self.assertAlmostEqual(rises[-1], R.PULPIT_FLOOR)
        # Every stair block stays inside the pier's shell
        pw = R.PIER_W / 2 - R.SHELL
        for x0, x1, y0, y1, _ in R._stair_treads():
            self.assertTrue(px - pw - 1e-9 <= x0 < x1 <= px + pw + 1e-9 and py - pw - 1e-9 <= y0 < y1 <= py + pw + 1e-9)
        # Nobody falls more than 1 m anywhere (stair, landing, pulpit)
        self.assertEqual(list(self.walk.drops(1.0))[:3], [])

    def test_pulpit_quiz_boxes_hold_no_player(self):
        for lo, hi in self.c.quiz["pulpit"]:
            hits = [(p, f) for p in self.walk.points_in(lo[0], hi[0], lo[1], hi[1])
                    for f in self.walk.floors(*p) if any(lo[2] <= f + dz <= hi[2] for dz in (0.05, 1.0, 1.65))]
            self.assertEqual(hits[:3], [], (lo, hi))

    def test_sail_vaults_clear_arches_and_roof(self):
        vaults = _tagged(self.raw, "sail-vault")
        self.assertEqual(len(vaults), 2 * R.N_BAYS)
        # Intrados points lie on the sphere through the bay corners (a sail vault, F15)
        for m in vaults:
            (x0, y0, _), (x1, y1, _) = geom.bounds(m)
            cx = round((x0 + x1) / 2 / R.BAY - 0.5) * R.BAY + R.BAY / 2
            cy = math.copysign(R.NAVE_HALF + R.AISLE_W / 2, y0 + y1)
            low = [v for v in m.verts if abs(v[2] - R.DADO_TOP - R.sail_z(v[0] - cx, v[1] - cy)) < 1e-6]
            self.assertGreater(len(low), 100)
        self.assertAlmostEqual(R.sail_z(R.SAIL_HALF, R.SAIL_HALF), 0.0)
        # Above the nave arcade arches at the arcade wall's aisle face (5 cm clear)
        v_face = R.ARCADE_T / 2 - R.SAIL_HALF
        for i in range(21):
            u = -2.5 + 5.0 * i / 20
            arch = 0.05 + math.sqrt(max(0.0, 2.5 ** 2 - u * u))
            self.assertGreater(R.sail_z(u, v_face) - 0.02, arch + 0.05, u)
        # The extrados stays under the lean-to aisle roof (underside from 12.2 at the clerestory
        # wall down to the eave), 5 cm clear
        y_in, z_in = R.NAVE_HALF + R.ARCADE_T / 2 + 0.02, R.AISLE_ROOF_TOP
        y_out, z_out = R.Y_AISLE + R.WALL_T + R.OVERHANG, R.AISLE_TOP - R.ROOF_T + 0.15
        for j in range(31):
            v = -R.SAIL_HALF + 2 * R.SAIL_HALF * j / 30
            y = R.NAVE_HALF + R.AISLE_W / 2 + v
            roof = z_in + (y - y_in) * (z_out - z_in) / (y_out - y_in)
            top = R.DADO_TOP + max(R.sail_z(0.0, v), R.sail_z(R.SAIL_HALF - R.BAND_W, v) + 0.05) + R.SAIL_T
            self.assertLess(top, roof - 0.05, v)
        # The arch from the aisle into the transept stays under the last transverse arch
        for j in range(21):
            v = -2.6 + 5.2 * j / 20
            arch = R.DADO_TOP - 0.6 + math.sqrt(max(0.0, 2.6 ** 2 - v * v))
            self.assertLess(arch, R.DADO_TOP + R.sail_z(R.SAIL_HALF, v) - R.BAND_D - 0.05, v)

    def test_double_shell_dome_with_sixteen_ribs(self):
        # F26: double shell, sixteen ribs; the drum has a window per rib
        self.assertEqual(R.DOME_RIBS, 16)
        drum = [w for w in manifest(self.c)["windows"] if w["id"].startswith("drum-")]
        self.assertEqual(len(drum), R.DOME_RIBS)
        # A void between the shells all the way up
        for j in range(11):
            phi = math.acos(R.OCULUS_R / R.DRUM_R) * j / 10
            r_in, z_in = (R.DRUM_R + R.DOME_IN_T) * math.cos(phi), R.DOME_Z0 + (R.DOME_IN_H + 0.9 * R.DOME_IN_T) * math.sin(phi)
            # outer intrados height at the same radius
            c = min(1.0, r_in / R.DOME_OUT_R)
            z_out = R.DOME_OUT_Z0 + R.DOME_OUT_H * math.sqrt(1 - c * c)
            self.assertGreater(z_out - z_in, 0.15, j)
        ribs = [m for m in _tagged(self.raw, "dome") if m.material in (R.TRIM, R.OUTER_TRIM) and len(m.faces) == 4 * 14 + 2]
        self.assertEqual(len(ribs), 2 * R.DOME_RIBS)
        self.assertEqual(sum(m.material == R.TRIM for m in ribs), R.DOME_RIBS)  # inside grey-blue, outside limestone

    def test_round_drum_plastered_inside_only(self):
        n_in = n_out = 0
        for m in self.c.meshes:
            if m.material not in (R.PLASTER, R.FACADE) or m.tag != "dome":
                continue
            for x, y, z in _face_points(m):
                if not (R.DRUM_Z0 + 0.1 < z < R.DRUM_Z1 - 0.1):
                    continue
                r = math.hypot(x - R.CX, y)
                if r > R.DRUM_R + R.DRUM_T - 0.05:
                    n_out += 1
                    self.assertEqual(m.material, R.FACADE, (x, y, z))
                elif r < R.DRUM_R + 0.05:
                    n_in += 1
                    self.assertEqual(m.material, R.PLASTER, (x, y, z))
        self.assertGreater(n_in, 50)
        self.assertGreater(n_out, 50)

    def test_relief_colliders_stop_at_wall_faces(self):
        xf = -R.FACADE_T
        front = [c for c in self.c.colliders if len(c) == 4 and c[1] == xf and c[0] < xf]
        self.assertEqual(len(front), 8 + 2)   # lower pilasters and portal columns
        for c in front:
            self.assertGreater(c[0], xf - 0.7)
        # Pilasters on the aisle walls and the west responds
        aisle = [c for c in self.c.colliders if len(c) == 4 and c[3] == R.Y_AISLE and c[2] > R.Y_AISLE - 0.3]
        self.assertEqual(len(aisle), R.N_BAYS - 1)
        responds = [c for c in self.c.colliders if len(c) == 4 and c[0] == 0.0 and c[1] < 0.5]
        self.assertEqual(len(responds), 2)

    def test_deterministic(self):
        self.assertEqual(json.dumps(manifest(R.build())), json.dumps(manifest(self.c)))


if __name__ == "__main__":
    unittest.main()
