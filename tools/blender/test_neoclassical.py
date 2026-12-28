"""Tests for churches/neoclassical.py. Run: python3 -I tools/blender/test_neoclassical.py"""
import json
import math
import os
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import geom  # noqa: E402
import textures  # noqa: E402
from church import manifest  # noqa: E402
from churches import neoclassical as N  # noqa: E402
from reach import flood  # noqa: E402

TAGS = {
    "portico", "pediment", "straight-entablature", "rotunda", "outer-dome",
    "colonnade", "capital", "entablature", "gallery", "dome", "oculus", "marble-floor",
    "chancel-vault", "communion-rail", "high-altar", "confessional", "crucifixion", "vow-louis", "st-roch",
}


def _tagged(c, tag):
    return [m for m in c.meshes if m.tag == tag]


def _centres(m):
    for f in m.faces:
        pts = [m.verts[i] for i in f]
        yield tuple(sum(p[k] for p in pts) / len(pts) for k in range(3))


class NeoclassicalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = N.build()
        cls.raw = N.compose()
        cls.walk = flood(cls.c.colliders, (-16, 0), 0.3)

    def test_identity_and_tags(self):
        self.assertEqual((self.c.id, self.c.era), ("neoclassical", 10))
        self.assertEqual(set(self.c.quiz), TAGS)

    def test_raw_meshes_closed(self):
        for m in self.raw.meshes:
            c = Counter()
            for f in m.faces:
                for k in range(len(f)):
                    c[(f[k], f[(k + 1) % len(f)])] += 1
            bad = [e for e, n in c.items() if n != 1 or c.get((e[1], e[0]), 0) != 1]
            self.assertEqual(bad[:3], [], (m.material, m.tag, geom.bounds(m)))
            self.assertGreater(geom.signed_volume(m), 0, (m.material, m.tag))

    def test_no_mesh_problems_and_known_materials(self):
        for m in self.c.meshes:
            self.assertEqual(geom.mesh_problems(m), [], (m.material, m.tag))
            self.assertIsNotNone(m.uvs)
            if not m.material.startswith("glass") and m.material not in self.c.artwork:
                self.assertIn(m.material, textures.RECIPES)

    def test_walk_ground(self):
        w = self.walk
        for name, (x, y), z in (("porch", (-6, 5), N.FL), ("vestibule", (3, 0), N.FL), ("centre", (N.CX, 0), N.FL),
                                ("ambulatory", N.pol(12.0, 45), N.FL), ("chancel", (N.CX + 15, 0), N.FL + N.PLAT),
                                ("before the altar", (N.AX - 0.7, 0), N.FL + N.PLAT)):
            self.assertTrue(any(abs(f - z) < 0.16 for f in w.floors(x, y)), (name, w.floors(x, y)))
        for s in (1, -1):    # before the side altars
            self.assertTrue(w.reached(N.CX, s * (N.R - 1.75)))

    def test_stations_pulpit_belfry(self):
        """Seven stations a side, the first on the north by the altar; one climbs the pulpit; the belfry stands on the
        chancel, clear of the round room's top cornice."""
        self.assertEqual(len(N.STATION_ANGLES), 14)
        self.assertEqual([360 - a for a in reversed(N.STATION_ANGLES)], list(N.STATION_ANGLES))
        self.assertLess(N.STATION_ANGLES[0], 45)
        self.assertTrue(any(abs(f - N.FL - 1.65) < 1e-6 for f in self.walk.floors(*N.PULPIT_C)))
        self.assertGreater(N.BELFRY_X - N.BELFRY_HALF - 0.1, N.CX + N.RO + 0.62)
        self.assertLess(N.BELFRY_X + N.BELFRY_HALF + 0.1, N.AX)

    def test_walk_gallery(self):
        """Both stairs lead to the gallery, and it can be walked from end to end."""
        for a in (24, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330, 336):
            self.assertTrue(any(abs(f - N.GAL) < 1e-3 for f in self.walk.floors(*N.pol(12.3, a))), a)
        for s in (1, -1):
            self.assertTrue(any(abs(f - N.GAL) < 1e-3 for f in self.walk.floors(7.0, s * 8.5)), s)
        self.assertEqual(list(self.walk.drops(1.0))[:3], [])
        self.assertAlmostEqual(50 * N.RISE, N.GAL - N.FL)

    def test_upper_pilaster_clear_of_the_chancel_arch(self):
        """The nearest corner of its base stays behind the arch's inner face (it came through, 2026-12-23)."""
        half = math.degrees(0.35 / N.R) * 1.13
        self.assertGreater((N.R - 0.21) * math.sin(math.radians(N.ARCH_PIL - half)), N.CH - 0.04)

    def test_gallery_slab_hidden_in_the_entablature(self):
        """No underside of the floor slab where the entablature's mouldings show theirs (it baked black)."""
        for x, y, z in _centres(_tagged(self.raw, "gallery")[0]):
            if abs(z - (N.GAL - N.GAL_T)) < 1e-3:
                lo = N.RC - 0.34 - 0.09      # the inner face of the moulding below
                self.assertGreater(math.hypot(x - N.CX, y), lo + 0.05)
        inner = [math.hypot(v[0] - N.CX, v[1]) for v in _tagged(self.raw, "gallery")[0].verts if v[2] < N.GAL - 0.1]
        self.assertGreater(min(inner), N.RC - 0.34 - 0.05)

    def test_pantheon_proportion(self):
        # F21: height to the crown close to the width; F22: five rings of coffers, a round opening at the crown
        self.assertLess(abs((N.SPRING + N.R - N.FL) / (2 * N.R) - 1), 0.08)
        gilt = [m for m in self.raw.meshes if m.material == N.GILT and geom.bounds(m)[1][2] > N.SPRING + 8 and geom.bounds(m)[0][2] > N.SPRING]
        self.assertEqual(max(len(m.faces) for m in gilt), 5 * 24 * 32)
        lo, hi = geom.bounds(_tagged(self.raw, "dome")[0])
        self.assertAlmostEqual(hi[0] - N.CX, N.R + 0.52, delta=0.05)
        for m in self.raw.meshes:    # nothing but the iron bars crosses the opening
            for x, y, z in _centres(m):
                if z > N.SPRING + 5 and math.hypot(x - N.CX, y) < N.OC_R - 0.3:
                    self.assertEqual(m.material, N.ROOF, (m.tag, x, y, z))

    def test_free_columns_on_the_floor(self):
        # F8: free-standing, on the pavement, no pedestal; F10: one straight entablature on them, no breaks forward
        self.assertEqual(len(N.COL_ANGLES), 22)
        lo, hi = geom.bounds(_tagged(self.raw, "colonnade")[0])
        self.assertAlmostEqual(lo[2], N.FL)
        self.assertAlmostEqual(hi[2], N.FL + N.COL_H, places=6)
        self.assertGreater(N.R - N.RC - 0.6, 2.0)          # clear of the wall: an ambulatory to walk
        self.assertNotIn(180.0, N.COL_ANGLES)              # the way in runs between two columns
        ent = _tagged(self.raw, "entablature")
        self.assertEqual(len(ent), 1)

    def test_portico(self):
        # F34, F38: six columns under a triangular pediment
        self.assertEqual(2 * len(N.PCOL_Y), 6)
        lo, hi = geom.bounds(_tagged(self.raw, "pediment")[0])
        self.assertAlmostEqual(lo[1], -hi[1], places=6)
        self.assertGreater(N.RIDGE, N.EAVE + 2.5)

    def test_windows_and_panes(self):
        panes = [m for m in self.raw.meshes if m.material == "glass_clear"]
        self.assertEqual(len(panes), len(self.raw.windows))
        self.assertEqual(len([w for w in self.raw.windows if w.id.startswith("round-")]), len(N.WIN_ANGLES))
        import glass_pattern
        for w in self.raw.windows:
            self.assertEqual(glass_pattern.corner_problems(w.corners, w.inward), [], w.id)

    def test_wall_colour(self):
        """The round wall is stone outside and painted inside."""
        for m in self.c.meshes:
            if m.material == N.STONE:
                for x, y, z in _centres(m):
                    r = math.hypot(x - N.CX, y)
                    self.assertFalse(r < N.R + 0.3 and N.FL < z < N.WALL_TOP - 0.1, (x, y, z))
            elif m.material == N.WALL:
                for x, y, z in _centres(m):
                    if x > 10.6 and x < N.CX + 12:
                        self.assertLess(math.hypot(x - N.CX, y), N.R + 1.2, (x, y, z))

    def test_stair_passage(self):
        """Over the gallery door the passage is painted up to its ceiling and the drum above the block's roof is
        stone; the passage ends beside the door, with no dark corner behind it (2026-12-28)."""
        seen = set()
        for m in self.c.meshes:
            if m.material in (N.STONE, N.WALL):
                for i, (x, y, z) in enumerate(_centres(m)):
                    n = geom.face_normal(m, i)
                    r = math.hypot(x - N.CX, y)
                    if abs(r - N.RO) < 0.02 and abs(n[2]) < 0.01 and x < 9 and N.PASS_Y < abs(y) < 9 and z > N.GAL + 2.3:
                        self.assertEqual(m.material, N.WALL if z < N.PASS_TOP else N.STONE, (x, y, z))
                        seen.add(m.material)
        self.assertEqual(seen, {N.STONE, N.WALL})
        gal = {p for p in self.walk.points_in(N.ST_X[1] + 0.35, 9.0, -N.IN, N.IN) if any(abs(f - N.GAL) < 0.1 for f in self.walk.floors(*p))}
        for s in (1, -1):
            self.assertTrue(any(s * y > 7.5 for _, y in gal))
        self.assertFalse([p for p in gal if abs(p[1]) < N.PASS_Y and p[0] < 7.0])
        # nothing invisible stands in the gallery doors, and the gallery beside them is indoors for the exposure
        for a in N.AMB_DOORS:
            for k in range(8):
                x, y = N.pol(N.R + 0.05 + k * 0.2, a)
                self.assertFalse([b for b in self.c.colliders if b[0] - 0.3 < x < b[1] + 0.3 and b[2] - 0.3 < y < b[3] + 0.3
                                  and (len(b) < 5 or b[4] > N.GAL + 0.3) and (len(b) < 6 or b[5] < N.GAL + 1.7)], (a, x, y))
        for s in (1, -1):
            p = (9.8, s * 6.4, N.GAL + 1.65)
            self.assertTrue(any(all(lo[k] <= p[k] <= hi[k] for k in range(3)) for lo, hi in self.c.interiors), p)

    def test_altarpieces(self):
        canv = [m for m in self.c.meshes if m.material == N.CANVAS]
        self.assertEqual({m.tag for m in canv}, set(N.AP.TAGS.values()))
        self.assertEqual(self.c.artwork, {N.CANVAS: N.AP.IMAGE})

    def test_manifest_serialises(self):
        m = manifest(self.c)
        self.assertNotIn("NaN", json.dumps(m))
        self.assertEqual(len(m["candles"]), 6 + 4)
        self.assertEqual(len(m["lamps"]), 3)
        self.assertEqual(len(m["lanterns"]), 2)


if __name__ == "__main__":
    unittest.main()
