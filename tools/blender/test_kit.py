"""Tests for kit.py. Run: python3 -I tools/blender/test_kit.py"""
import math
import os
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import geom  # noqa: E402
import kit  # noqa: E402
from kit import Opening  # noqa: E402

EPS = 1e-6


def directed_edges(m):
    c = Counter()
    for f in m.faces:
        for k in range(len(f)):
            c[(f[k], f[(k + 1) % len(f)])] += 1
    return c


def assert_closed_outward(tc, m, name):
    """Every edge shared by exactly two faces in opposite directions, and positive volume."""
    c = directed_edges(m)
    bad = [e for e, n in c.items() if n != 1 or c.get((e[1], e[0]), 0) != 1]
    tc.assertEqual(bad[:5], [], f"{name}: open or inconsistent edges")
    tc.assertGreater(geom.signed_volume(m), 0, f"{name}: inside out")


def assert_clean(tc, m, name):
    tc.assertTrue(m.faces, f"{name}: no faces")
    tc.assertEqual(geom.mesh_problems(m), [], name)


def ray_hits(m, origin, direction):
    """Indices of faces hit by the ray (fan triangulation, Moller-Trumbore)."""
    hits = []
    for fi, f in enumerate(m.faces):
        p0 = m.verts[f[0]]
        for k in range(1, len(f) - 1):
            p1, p2 = m.verts[f[k]], m.verts[f[k + 1]]
            e1 = [p1[a] - p0[a] for a in range(3)]
            e2 = [p2[a] - p0[a] for a in range(3)]
            d = direction
            h = [d[1] * e2[2] - d[2] * e2[1], d[2] * e2[0] - d[0] * e2[2], d[0] * e2[1] - d[1] * e2[0]]
            det = sum(e1[a] * h[a] for a in range(3))
            if abs(det) < 1e-12:
                continue
            s = [origin[a] - p0[a] for a in range(3)]
            u = sum(s[a] * h[a] for a in range(3)) / det
            q = [s[1] * e1[2] - s[2] * e1[1], s[2] * e1[0] - s[0] * e1[2], s[0] * e1[1] - s[1] * e1[0]]
            v = sum(d[a] * q[a] for a in range(3)) / det
            t = sum(e2[a] * q[a] for a in range(3)) / det
            if u >= 0 and v >= 0 and u + v <= 1 and t > 0:
                hits.append(fi)
                break
    return hits


def vert_z_at(m, x, y, pick=min):
    zs = [v[2] for v in m.verts if abs(v[0] - x) < EPS and abs(v[1] - y) < EPS]
    return pick(zs) if zs else None


def all_kit_meshes():
    """(name, mesh) for every kit builder."""
    out = [
        ("box", kit.box(0, 2, 0, 3, 0, 4, "stone")),
        ("lathe column", kit.lathe([(0, 0), (0.7, 0), (0.7, 5), (0, 5)], 16, "stone")),
        ("lathe offset", kit.lathe([(0, 0), (1, 0), (0.8, 1), (0.8, 3), (0, 3.5)], 12, "stone", center=(3, -2))),
        ("gable_roof", kit.gable_roof(0, 40, -6, 6, 18, 24, 0.6, "tile")),
        ("wall plain", kit.wall(10, 8, 1.5, [], "stone")),
        ("wall door", kit.wall(10, 8, 1.5, [Opening(4, 2, 0, 3, "round")], "stone")),
        ("wall windows", kit.wall(40, 13, 1.8, [Opening(2 + 5 * i, 1.0, 9, 10.7, "round") for i in range(8)], "stone")),
        ("wall pointed", kit.wall(20, 20, 1.2, [Opening(3, 2, 4, 10, "pointed"), Opening(8, 3, 0, 4, "pointed", rise=3)], "stone")),
        ("wall rect", kit.wall(10, 6, 1, [Opening(2, 2, 1, 3, "rect"), Opening(6, 2, 0, 3, "rect", rise=0.5)], "stone")),
        ("wall rose", kit.wall(30, 30, 1.5, [Opening(10, 10, 0, 20, "circle"), Opening(13, 4, 0, 6, "pointed")], "stone", n=24)),
        ("barrel round", kit.barrel_vault(10, 40, 0.5, "round", "stone")),
        ("barrel pointed", kit.barrel_vault(14, 30, 0.6, "pointed", "stone")),
        ("half_dome", kit.half_dome(5, "stone")),
        ("arc_beam", kit.arc_beam((0, 0, 10), (6, 0, 14), 2, 0.6, 0.8, "stone")),
        ("arc_beam diag", kit.arc_beam((1, 2, 10), (-3, 5, 15), 1.5, 0.5, 0.7, "stone")),
        ("spire", kit.spire(3.5, 20, "stone")),
        ("spire square", kit.spire(3.5, 8, "tile", sides=4)),
    ]
    for kind in ("round", "pointed"):
        for i, m in enumerate(kit.cross_vault(14, 7.5, 10, kind, "stone", rib=(0.4, 0.5, "rib"))):
            out.append((f"cross_vault {kind} {i}", m))
    for i, m in enumerate(kit.compound_pier(0.8, 0.25, 12, "stone")):
        out.append((f"compound_pier {i}", m))
    for kind in ("round", "pointed"):
        for i, m in enumerate(kit.apse_vault(7, 5, 10, kind, "stone", rib=(0.35, 0.4, "rib"))):
            out.append((f"apse_vault {kind} {i}", m))
    out.append(("apse_vault 3 facets", kit.apse_vault(5, 3, 6, "pointed", "stone", n=8)[0]))
    out += [
        ("tapered_block", kit.tapered_block(0.9, 0.9, 1.2, 0.9, 0.4, "stone")),
        ("column", kit.column(0.3, 4.6, "marble")),
        ("column small", kit.column(0.13, 2.5, "marble", segments=8)),
        ("sloped_slab", kit.sloped_slab([(0, 0), (4, 0), (3, 2), (1, 2)], (0.1, 0.3, 5), 0.2, "tile")),
        ("sloped_slab cw", kit.sloped_slab([(0, 0), (0, 2), (4, 0)], (0, -0.35, 7), 0.3, "tile")),
        ("grille round", kit.grille(Opening(0, 1.6, 0, 2.6, "round"), 0.08, 0.3, 0.2, "t")[0]),
        ("grille pointed", kit.grille(Opening(1, 1.2, 0.5, 2.5, "pointed"), 0.1, 0.25, 0.15, "t")[0]),
    ]
    return out


class TestArch(unittest.TestCase):
    def test_shape_ends_and_apex(self):
        for kind in ("round", "pointed", "circle"):
            self.assertAlmostEqual(kit.arch_shape(kind, -1), 0, places=9)
            self.assertAlmostEqual(kit.arch_shape(kind, 1), 0, places=9)
            self.assertAlmostEqual(kit.arch_shape(kind, 0), 1, places=9)
        self.assertAlmostEqual(kit.arch_shape("round", 0.6), 0.8)
        # pointed: arc of radius 2 (normalised span) centred on the opposite springing
        u = -0.5
        self.assertAlmostEqual(kit.arch_shape("pointed", u), math.sqrt(4 - (u - 1) ** 2) / math.sqrt(3))
        self.assertAlmostEqual(kit.arch_shape("rect", 0.3), 1)

    def test_shape_unknown_kind(self):
        with self.assertRaises(ValueError):
            kit.arch_shape("ogee", 0)

    def test_round_curve(self):
        c = kit.arch_curve("round", 4)
        self.assertEqual(len(c), 17)
        self.assertAlmostEqual(c[0][0], -2)
        self.assertAlmostEqual(c[0][1], 0)
        self.assertAlmostEqual(c[-1][0], 2)
        self.assertAlmostEqual(c[-1][1], 0)
        apex = max(c, key=lambda p: p[1])
        self.assertAlmostEqual(apex[0], 0)
        self.assertAlmostEqual(apex[1], 2)
        for u, z in c:
            self.assertAlmostEqual(z, 2 * kit.arch_shape("round", u / 2))

    def test_pointed_curve(self):
        c = kit.arch_curve("pointed", 4)
        self.assertEqual(len(c), 17)
        apex = max(c, key=lambda p: p[1])
        self.assertLess(abs(apex[0]), 1e-6)
        self.assertLess(abs(apex[1] - 4 * math.sqrt(3) / 2), 1e-6)
        for u, z in c:
            self.assertAlmostEqual(z, 4 * math.sqrt(3) / 2 * kit.arch_shape("pointed", u / 2))

    def test_odd_n_pointed_keeps_apex(self):
        c = kit.arch_curve("pointed", 4, n=7)
        self.assertEqual(len(c), 8)
        self.assertAlmostEqual(max(z for _, z in c), 4 * math.sqrt(3) / 2)

    def test_monotonic_to_apex(self):
        for kind in ("round", "pointed"):
            c = kit.arch_curve(kind, 4, rise=3, n=12)
            us = [u for u, _ in c]
            self.assertEqual(us, sorted(us))
            top = max(range(len(c)), key=lambda i: c[i][1])
            for i in range(top):
                self.assertLess(c[i][1], c[i + 1][1])
            for i in range(top, len(c) - 1):
                self.assertGreater(c[i][1], c[i + 1][1])
            self.assertAlmostEqual(c[top][1], 3)

    def test_rect_curve_default_flat(self):
        c = kit.arch_curve("rect", 2)
        self.assertTrue(all(z == 0 for _, z in c))
        c = kit.arch_curve("rect", 2, rise=1)
        self.assertTrue(all(abs(z - 1) < 1e-12 for _, z in c))


class TestBox(unittest.TestCase):
    def test_box(self):
        m = kit.box(0, 2, 0, 3, 0, 4, "stone", tag="t")
        self.assertEqual(geom.bounds(m), ((0, 0, 0), (2, 3, 4)))
        self.assertEqual(m.tag, "t")
        self.assertAlmostEqual(geom.signed_volume(m), 24)


class TestWall(unittest.TestCase):
    def setUp(self):
        self.door = [Opening(4, 2, 0, 3, "round")]
        self.m = kit.wall(10, 8, 1.5, self.door, "stone")

    def test_bounds(self):
        self.assertEqual(geom.bounds(self.m), ((0, 0, 0), (10, 1.5, 8)))

    def test_front_area(self):
        front = sum(geom.face_area(self.m, i) for i in range(len(self.m.faces))
                    if geom.face_normal(self.m, i)[1] < -0.999)
        want = 10 * 8 - (2 * 3 + math.pi * 1 * 1 / 2)
        self.assertLess(abs(front - want) / want, 0.01, (front, want))

    def test_back_area_matches_front(self):
        def side(sign):
            return sum(geom.face_area(self.m, i) for i in range(len(self.m.faces))
                       if geom.face_normal(self.m, i)[1] * sign > 0.999)
        self.assertAlmostEqual(side(-1), side(1))

    def test_ray_through_door(self):
        self.assertEqual(ray_hits(self.m, (5, -1, 2), (0, 1, 0)), [])
        # control: the same ray beside the door hits front and back
        self.assertEqual(len(ray_hits(self.m, (2, -1, 2), (0, 1, 0))), 2)
        # and above the arch
        self.assertEqual(len(ray_hits(self.m, (5.1, -1, 4.5), (0, 1, 0))), 2)

    def test_ray_through_rose(self):
        m = kit.wall(30, 30, 1.5, [Opening(10, 10, 0, 20, "circle")], "stone", n=24)
        self.assertEqual(ray_hits(m, (15, -1, 20), (0, 1, 0)), [])
        self.assertEqual(ray_hits(m, (12, -1, 22), (0, 1, 0)), [])
        self.assertEqual(len(ray_hits(m, (15.2, -1, 14), (0, 1, 0))), 2)
        self.assertEqual(len(ray_hits(m, (10.5, -1, 15.5), (0, 1, 0))), 2)

    def test_rose_above_door(self):
        # a portal directly below the rose: openings share an x range but not area
        ops = [Opening(10, 10, 0, 20, "circle"), Opening(13, 4, 0, 6, "pointed")]
        m = kit.wall(30, 30, 1.5, ops, "stone", n=24)
        self.assertEqual(ray_hits(m, (15.2, -1, 3), (0, 1, 0)), [])
        self.assertEqual(ray_hits(m, (15.2, -1, 20), (0, 1, 0)), [])
        self.assertEqual(len(ray_hits(m, (15.2, -1, 12), (0, 1, 0))), 2)
        front = sum(geom.face_area(m, i) for i in range(len(m.faces)) if geom.face_normal(m, i)[1] < -0.999)
        door = 4 * 6 + 2 * (4 * 4 * math.acos(0.5) / 2 - 0.5 * 4 * 4 * math.sin(math.acos(0.5))) + 0.5 * 4 * 4 * math.sqrt(3) / 2
        want = 30 * 30 - math.pi * 25 - door
        self.assertLess(abs(front - want) / want, 0.01, (front, want))
        self.assertEqual(kit.wall_footprint(30, 1.5, ops), [(0, 13, 0, 1.5), (17, 30, 0, 1.5)])

    def test_rejects_stacked_overlap(self):
        with self.assertRaises(ValueError):
            kit.wall(30, 30, 1.5, [Opening(10, 10, 0, 20, "circle"), Opening(13, 4, 0, 14, "round")], "stone")

    def test_window_with_sill(self):
        m = kit.wall(10, 8, 1.5, [Opening(4, 2, 2, 4, "round")], "stone")
        self.assertEqual(ray_hits(m, (5.1, -1, 3), (0, 1, 0)), [])
        self.assertEqual(len(ray_hits(m, (5.1, -1, 1), (0, 1, 0))), 2)
        # the sill reveal faces up, at the sill height, 2 m by the wall thickness
        sill = [i for i in range(len(m.faces)) if geom.face_normal(m, i)[2] > 0.999
                and all(abs(m.verts[k][2] - 2) < 1e-9 for k in m.faces[i])]
        self.assertAlmostEqual(sum(geom.face_area(m, i) for i in sill), 2 * 1.5)

    def test_reveal_area(self):
        # jambs 2 x 3 x 1.5 plus soffit pi * 1 * 1.5 (the inscribed polygon is slightly shorter)
        m = self.m
        reveal = 0.0
        for i, f in enumerate(m.faces):
            pts = [m.verts[k] for k in f]
            if (abs(geom.face_normal(m, i)[1]) < 1e-9 and all(4 - 1e-9 <= p[0] <= 6 + 1e-9 for p in pts)
                    and max(p[2] for p in pts) < 8 - 1e-9):
                reveal += geom.face_area(m, i)
        want = 2 * 3 * 1.5 + math.pi * 1.5
        self.assertLess(abs(reveal - want) / want, 0.01, (reveal, want))

    def test_rejects_bad_openings(self):
        for ops in ([Opening(-1, 2, 0, 3, "round")], [Opening(9, 2, 0, 3, "round")],
                    [Opening(2, 2, 0, 3, "round"), Opening(3, 2, 0, 3, "round")],
                    [Opening(4, 2, 0, 7.5, "round")], [Opening(4, 2, 4, 3, "round")],
                    [Opening(2, 6, 0, 6, "circle")], [Opening(4, 2, 0, 3, "ogee")]):
            with self.assertRaises(ValueError, msg=str(ops)):
                kit.wall(10, 8, 1.5, ops, "stone")

    def test_rejects_openings_closer_than_weld(self):
        with self.assertRaises(ValueError):
            kit.wall(10, 8, 1.5, [Opening(2, 2, 0, 3, "rect"), Opening(4 + 5e-7, 2, 0, 3, "rect")], "stone")
        with self.assertRaises(ValueError):
            kit.wall(10, 8, 1.5, [Opening(5e-7, 2, 0, 3, "rect")], "stone")
        # a clear gap is fine
        kit.wall(10, 8, 1.5, [Opening(2, 2, 0, 3, "rect"), Opening(4.01, 2, 0, 3, "rect")], "stone")

    def test_footprint(self):
        self.assertEqual(kit.wall_footprint(10, 1.5, self.door), [(0, 4, 0, 1.5), (6, 10, 0, 1.5)])

    def test_footprint_window_does_not_split(self):
        self.assertEqual(kit.wall_footprint(10, 1.5, [Opening(4, 2, 2, 3, "round")]), [(0, 10, 0, 1.5)])
        self.assertEqual(kit.wall_footprint(10, 1.5, []), [(0, 10, 0, 1.5)])

    def test_footprint_unsorted_openings(self):
        ops = [Opening(6, 1, 0, 2, "rect"), Opening(2, 1, 0, 2, "rect")]
        self.assertEqual(kit.wall_footprint(10, 1, ops), [(0, 2, 0, 1), (3, 6, 0, 1), (7, 10, 0, 1)])


class TestCrossVault(unittest.TestCase):
    def setUp(self):
        self.parts = kit.cross_vault(14, 7.5, 12, "pointed", "stone")
        self.shell = self.parts[0]

    def test_corners_and_centre(self):
        for x in (0, 7.5):
            for y in (-7, 7):
                self.assertAlmostEqual(vert_z_at(self.shell, x, y), 0, places=9)
                self.assertAlmostEqual(kit.cross_vault_z(x, y, 14, 7.5, 12, "pointed"), 0, places=9)
        self.assertLess(abs(vert_z_at(self.shell, 3.75, 0) - 12), 1e-6)
        self.assertLess(abs(kit.cross_vault_z(3.75, 0, 14, 7.5, 12, "pointed") - 12), 1e-6)

    def test_intrados_on_formula(self):
        for x, y, z in self.shell.verts:
            want = kit.cross_vault_z(x, y, 14, 7.5, 12, "pointed")
            self.assertTrue(abs(z - want) < 1e-9 or abs(z - want - 0.4) < 1e-9, (x, y, z, want))

    def test_symmetric_in_y(self):
        keys = {(round(x, 6) + 0.0, round(y, 6) + 0.0, round(z, 6) + 0.0) for x, y, z in self.shell.verts}
        for x, y, z in keys:
            self.assertIn((x, -y + 0.0, z), keys)

    def test_diagonal_non_decreasing(self):
        pts = sorted({(round(x, 9), round(y, 9)) for x, y, _ in self.shell.verts
                      if abs((x / 7.5) - ((y + 7) / 14)) < 1e-9 and x <= 3.75 + 1e-9})
        self.assertGreater(len(pts), 4)
        zs = [vert_z_at(self.shell, x, y) for x, y in pts]
        for a, b in zip(zs, zs[1:]):
            self.assertLessEqual(a, b + 1e-12)
        self.assertAlmostEqual(zs[0], 0)
        self.assertAlmostEqual(zs[-1], 12)

    def test_formula_symmetric_and_round(self):
        for x, y in ((1, 2), (2.5, -6), (5, 3.3)):
            self.assertAlmostEqual(kit.cross_vault_z(x, y, 14, 7.5, 12, "round"),
                                   kit.cross_vault_z(x, -y, 14, 7.5, 12, "round"))
        self.assertAlmostEqual(kit.cross_vault_z(3.75, 0, 14, 7.5, 12, "round"), 12)

    def test_shell_thickness(self):
        (x0, y0, z0), (x1, y1, z1) = geom.bounds(self.shell)
        self.assertAlmostEqual(z1, 12.4)
        self.assertEqual((x0, y0, z0, x1, y1), (0, -7, 0, 7.5, 7))

    def test_ribs(self):
        parts = kit.cross_vault(14, 7.5, 10, "pointed", "stone", rib=(0.4, 0.5, "rib"))
        self.assertEqual(len(parts), 2)
        ribs = parts[1]
        self.assertEqual(ribs.material, "rib")
        lo, hi = geom.bounds(ribs)
        self.assertGreater(hi[2], 10)  # reaches up into the shell, no gap
        # the rib is directly below the groin at the centre and at the transverse arch
        self.assertTrue(any(abs(v[0] - 3.75) < 0.3 and abs(v[1]) < 0.3 and abs(v[2] - 9.5) < 0.05 for v in ribs.verts))
        self.assertTrue(any(abs(v[0]) < 0.25 and abs(v[1]) < 0.01 and abs(v[2] - 9.5) < 0.05 for v in ribs.verts))
        # no rib below the springing plane by more than a rib depth
        self.assertGreater(lo[2], -0.6)

    def test_rib_tops_clear_the_web(self):
        for kind in ("round", "pointed"):
            rings = kit._cross_vault_rib_rings(14, 7.5, 12, kind, 16, 0.4, 0.5)
            ribs = kit.cross_vault(14, 7.5, 12, kind, "stone", rib=(0.4, 0.5, "rib"))[1]
            keys = {tuple(round(c, 6) for c in v) for v in ribs.verts}
            checked = 0
            for rib in rings:
                for ring in rib:
                    for v in ring:
                        self.assertIn(tuple(round(c, 6) for c in v), keys)
                    for x, y, z in ring[:2]:  # top corners
                        if 0 <= x <= 7.5 and -7 <= y <= 7:
                            checked += 1
                            self.assertGreaterEqual(z, kit.cross_vault_z(x, y, 14, 7.5, 12, kind) - 1e-9,
                                                    (kind, x, y, z))
            self.assertGreater(checked, 50)

    def test_rib_underside_at_depth(self):
        # the visible underside stays `depth` below the groin: at the crown it is at rise - depth
        for kind in ("round", "pointed"):
            rings = kit._cross_vault_rib_rings(14, 7.5, 12, kind, 16, 0.4, 0.5)
            mid = rings[0][8]
            for x, y, z in mid[2:]:
                self.assertAlmostEqual(z, 11.5, places=6)

    def test_rejects_rect(self):
        with self.assertRaises(ValueError):
            kit.cross_vault(14, 7.5, 12, "rect", "stone")


class TestApseVault(unittest.TestCase):
    R, F, RISE = 7.0, 5, 10.0

    def setUp(self):
        self.shell, self.ribs = kit.apse_vault(self.R, self.F, self.RISE, "pointed", "stone", rib=(0.35, 0.4, "rib"))

    def apothem(self):
        return self.R * math.cos(math.pi / (2 * self.F))

    def test_bounds(self):
        (x0, y0, z0), (x1, y1, z1) = geom.bounds(self.shell)
        for got, want in zip((x0, y0, z0, x1, y1, z1), (0, -self.R, 0, self.apothem(), self.R, self.RISE + kit.SHELL_T)):
            self.assertAlmostEqual(got, want, places=9)

    def test_intrados_on_formula(self):
        for x, y, z in self.shell.verts:
            want = kit.apse_vault_z(x, y, self.R, self.F, self.RISE, "pointed")  # the pointed arch's sqrt
            self.assertTrue(abs(z - want) < 1e-6 or abs(z - want - kit.SHELL_T) < 1e-6, (x, y, z, want))

    def test_springing_crown_and_wall_arches(self):
        f = lambda x, y: kit.apse_vault_z(x, y, self.R, self.F, self.RISE, "pointed")  # noqa: E731
        self.assertAlmostEqual(f(0, 0), self.RISE)
        a, h = self.apothem(), self.R * math.sin(math.pi / (2 * self.F))
        for k in range(self.F + 1):  # polygon vertices: springing
            t = math.radians(-90 + 180 * k / self.F)
            self.assertAlmostEqual(f(self.R * math.cos(t), self.R * math.sin(t)), 0.0, places=6)
        for k in range(self.F):  # facet midpoints: wall arch crown; the wall arch is the arch over the facet
            t = math.radians(-90 + 180 * (k + 0.5) / self.F)
            n, tv = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))
            for s in (-0.9, -0.4, 0.0, 0.3, 0.8):
                x, y = a * n[0] + s * h * tv[0], a * n[1] + s * h * tv[1]
                self.assertAlmostEqual(f(x, y), self.RISE * kit.arch_shape("pointed", s), places=9)

    def test_meets_a_cross_vault_bay(self):
        """At x = 0 the vault has the profile of the transverse arch of a cross vault of span 2R."""
        for y in (-6.9, -5, -2.5, 0, 1, 4.4, 6.99):
            self.assertAlmostEqual(kit.apse_vault_z(0, y, self.R, self.F, self.RISE, "pointed"),
                                   kit.cross_vault_z(7.5, y, 2 * self.R, 7.5, self.RISE, "pointed"), places=9)

    def test_inside_the_polygon(self):
        a = self.apothem()
        for m in (self.shell,):
            for x, y, z in m.verts:
                self.assertGreaterEqual(x, -1e-9)
                self.assertLessEqual(kit.apse_polygon_distance(x, y, self.R, self.F), a + 1e-9, (x, y))

    def test_ribs_on_the_rays_clear_the_web(self):
        self.assertEqual(self.ribs.material, "rib")
        lo, hi = geom.bounds(self.ribs)
        self.assertGreater(hi[2], self.RISE)
        for k in range(self.F + 1):  # a rib underside 0.4 below each ray halfway up
            t = math.radians(-90 + 180 * k / self.F)
            x, y = 3.5 * math.cos(t), 3.5 * math.sin(t)
            z = kit.apse_vault_z(x, y, self.R, self.F, self.RISE, "pointed")
            near = [v for v in self.ribs.verts if math.hypot(v[0] - x, v[1] - y) < 0.6 and v[2] < z - 0.2]
            self.assertTrue(near, k)
        rings = kit._apse_rib_rings(self.R, self.F, self.RISE, "pointed", 12, 0.35, 0.4)
        self.assertEqual(len(rings), self.F + 1)
        checked = 0
        for rib in rings:
            for ring in rib:
                for x, y, z in ring[:2]:
                    if kit.apse_polygon_distance(x, y, self.R, self.F) <= self.apothem() and x >= 0:
                        checked += 1
                        self.assertGreaterEqual(z, kit.apse_vault_z(x, y, self.R, self.F, self.RISE, "pointed") - 1e-9)
        self.assertGreater(checked, 20)

    def test_rejects_bad_arguments(self):
        with self.assertRaises(ValueError):
            kit.apse_vault(7, 1, 10, "pointed", "stone")
        with self.assertRaises(ValueError):
            kit.apse_vault(7, 5, 10, "rect", "stone")


class TestOtherPieces(unittest.TestCase):
    def test_half_dome_bounds(self):
        (x0, y0, z0), (x1, y1, z1) = geom.bounds(kit.half_dome(5, "stone"))
        for got, want in zip((x0, y0, z0, x1, y1, z1), (0, -5, 0, 5, 5, 5)):
            self.assertAlmostEqual(got, want, places=9)

    def test_half_dome_inner_faces_centre(self):
        m = kit.half_dome(5, "stone", thickness=0.5)
        inner = [i for i in range(len(m.faces))
                 if all(abs(math.dist(m.verts[k], (0, 0, 0)) - 4.5) < 1e-9 for k in m.faces[i])]
        self.assertTrue(inner)
        for i in inner:
            n = geom.face_normal(m, i)
            c = [sum(m.verts[k][a] for k in m.faces[i]) / len(m.faces[i]) for a in range(3)]
            self.assertLess(sum(n[a] * c[a] for a in range(3)), 0)

    def test_arc_beam_endpoints(self):
        m = kit.arc_beam((0, 0, 10), (6, 0, 14), 2, 0.6, 0.8, "stone")
        for p in ((0, 0, 10), (6, 0, 14)):
            self.assertLess(min(math.dist(v, p) for v in m.verts), 0.5)

    def test_arc_beam_follows_bezier(self):
        m = kit.arc_beam((0, 0, 10), (6, 0, 14), 2, 0.6, 0.8, "stone")
        # top centre line at t = 0.5: x = 3, z = 0.25 * 10 + 0.5 * 14 + 0.25 * 14 = 13
        for y in (-0.3, 0.3):
            self.assertLess(min(math.dist(v, (3, y, 13)) for v in m.verts), 1e-9)

    def test_compound_pier(self):
        parts = kit.compound_pier(0.8, 0.25, 12, "stone", shafts=4)
        self.assertEqual(len(parts), 5)
        (x0, y0, z0), (x1, y1, z1) = geom.bounds(geom.merge(parts))
        self.assertAlmostEqual(x1, 1.05, places=6)
        self.assertAlmostEqual(y0, -1.05, places=6)
        self.assertEqual((z0, z1), (0, 12))

    def test_spire(self):
        m = kit.spire(3.5, 20, "stone", sides=4)
        (x0, y0, z0), (x1, y1, z1) = geom.bounds(m)
        for got, want in zip((x0, y0, z0, x1, y1, z1), (-3.5, -3.5, 0, 3.5, 3.5, 20)):
            self.assertAlmostEqual(got, want, places=9)
        m = kit.spire(3.5, 20, "stone")
        self.assertAlmostEqual(geom.bounds(m)[1][0], 3.5, places=9)

    def test_gable_roof(self):
        m = kit.gable_roof(0, 40, -6, 6, 18, 24, 0.6, "tile")
        (x0, y0, z0), (x1, y1, z1) = geom.bounds(m)
        self.assertAlmostEqual(x0, -0.6)
        self.assertAlmostEqual(x1, 40.6)
        self.assertAlmostEqual(y0, -6.6)
        self.assertAlmostEqual(y1, 6.6)
        self.assertAlmostEqual(z1, 24)
        self.assertLess(z0, 18)
        # roof surface passes through the eave line at y=-6, z=18
        tops = [i for i in range(len(m.faces)) if geom.face_normal(m, i)[2] > 0.1 and geom.face_normal(m, i)[1] < 0]
        self.assertEqual(len(tops), 1)
        n = geom.face_normal(m, tops[0])
        p = m.verts[m.faces[tops[0]][0]]
        self.assertAlmostEqual(n[0] * (0 - p[0]) + n[1] * (-6 - p[1]) + n[2] * (18 - p[2]), 0)

    def test_barrel_vault(self):
        m = kit.barrel_vault(10, 40, 0.5, "round", "stone")
        (x0, y0, z0), (x1, y1, z1) = geom.bounds(m)
        for got, want in zip((x0, y0, z0, x1, y1, z1), (0, -5.5, 0, 40, 5.5, 5.5)):
            self.assertAlmostEqual(got, want, places=9)
        # the intrados apex is at rise 5
        self.assertAlmostEqual(vert_z_at(m, 0, 0), 5)
        m = kit.barrel_vault(14, 30, 0.6, "pointed", "stone")
        self.assertAlmostEqual(vert_z_at(m, 0, 0), 14 * math.sqrt(3) / 2)
        self.assertAlmostEqual(geom.bounds(m)[0][1], -7.6)

    def test_small_n_rejected(self):
        for kind in ("round", "pointed", "rect", "circle"):
            with self.assertRaises(ValueError):
                kit.arch_curve(kind, 4, n=1)
        self.assertEqual(len(kit.arch_curve("pointed", 4, n=2)), 3)
        with self.assertRaises(ValueError):
            kit.barrel_vault(10, 4, 0.5, "round", "stone", n=1)
        with self.assertRaises(ValueError):
            kit.wall(30, 30, 1.5, [Opening(10, 10, 0, 20, "circle")], "stone", n=2)
        with self.assertRaises(ValueError):
            kit.wall(10, 8, 1.5, [Opening(4, 2, 0, 3, "round")], "stone", n=1)
        kit.wall(10, 8, 1.5, [Opening(4, 2, 0, 3, "round")], "stone", n=2)
        kit.wall(30, 30, 1.5, [Opening(10, 10, 0, 20, "circle")], "stone", n=3)
        with self.assertRaises(ValueError):
            kit.lathe([(0, 0), (1, 0), (1, 1), (0, 1)], 2, "stone")

    def test_lathe_pole_is_one_vertex(self):
        m = kit.lathe([(0, 0), (1, 0), (1, 2), (0, 2)], 8, "stone")
        self.assertEqual(len(m.verts), 2 + 16)
        self.assertAlmostEqual(geom.signed_volume(m), 8 * 0.5 * math.sin(2 * math.pi / 8) * 2)


class TestColumnsSlabsGrilles(unittest.TestCase):
    """Pieces added for the Early Christian basilica (reusable: columns for later periods too)."""

    def test_tapered_block(self):
        m = kit.tapered_block(0.9, 0.8, 1.2, 0.6, 0.4, "stone")
        lo, hi = geom.bounds(m)
        for got, want in zip(lo + hi, (-0.6, -0.4, 0, 0.6, 0.4, 0.4)):
            self.assertAlmostEqual(got, want)
        top = [v for v in m.verts if v[2] == 0.4]
        self.assertEqual(sorted({round(abs(v[0]), 9) for v in top} | {round(abs(v[1]), 9) for v in top}), [0.3, 0.6])
        mid = (0.9 + 1.2) / 2 * (0.8 + 0.6) / 2  # prismatoid: h/6 (bottom + 4 middle + top)
        self.assertAlmostEqual(geom.signed_volume(m), 0.4 / 6 * (0.72 + 4 * mid + 0.72))
        with self.assertRaises(ValueError):
            kit.tapered_block(0, 1, 1, 1, 1, "stone")

    def test_column_parts_and_height(self):
        r, h = 0.3, 4.6
        ps, ph, bh, sh, ch, asd, ah = kit.column_parts(r, h)
        self.assertAlmostEqual(kit.column_height(r, h), ph + bh + sh + ch + ah)
        m = kit.column(r, h, "marble")
        lo, hi = geom.bounds(m)
        self.assertAlmostEqual(lo[2], 0.0)
        self.assertAlmostEqual(hi[2], kit.column_height(r, h))
        self.assertAlmostEqual(hi[0], max(ps, asd) / 2)  # plinth and abacus are the widest parts
        # the shaft starts at the shaft radius on the base and ends tapered under the capital
        foot = [math.hypot(v[0], v[1]) for v in m.verts if abs(v[2] - (ph + bh)) < 1e-9]
        head = [math.hypot(v[0], v[1]) for v in m.verts if abs(v[2] - (ph + bh + sh)) < 1e-9]
        self.assertTrue(any(abs(d - r) < 1e-9 for d in foot))
        self.assertTrue(any(abs(d - 0.88 * r) < 1e-9 for d in head))
        with self.assertRaises(ValueError):
            kit.column(0.3, 4.6, "m", taper=1.5)
        with self.assertRaises(ValueError):
            kit.column_parts(0.3, 4.6, plinth=(0.5, 0.2))

    def test_clip_convex(self):
        sq = [(0, 0), (4, 0), (4, 4), (0, 4)]
        self.assertEqual(kit.clip_convex(sq, 1, 1, 4), [(0, 0), (4, 0), (0, 4)])
        self.assertEqual(kit.clip_convex(sq, 1, 0, 10), sq)
        self.assertEqual(kit.clip_convex(sq, 1, 0, -1), [])
        half = kit.clip_convex(sq, 1, 0, 2)
        self.assertAlmostEqual(geom.polygon_area([(x, y, 0) for x, y in half]), 8.0)

    def test_sloped_slab_top_on_its_plane(self):
        plane = (0.1, 0.3, 5)
        m = kit.sloped_slab([(0, 0), (4, 0), (3, 2), (1, 2)], plane, 0.2, "tile")
        tops = [i for i in range(len(m.faces)) if geom.face_normal(m, i)[2] > 0.5]
        self.assertEqual(len(tops), 1)
        for k in m.faces[tops[0]]:
            x, y, z = m.verts[k]
            self.assertAlmostEqual(z, 0.1 * x + 0.3 * y + 5)
        self.assertAlmostEqual(geom.signed_volume(m), 0.2 * 6.0)  # a trapezoid of area 6, 0.2 thick
        with self.assertRaises(ValueError):
            kit.sloped_slab([(0, 0), (1, 0)], plane, 0.2, "tile")

    def test_grille_cells_inside_the_jambs(self):
        op = Opening(2, 1.6, 1, 3.6, "round")
        cols, rows = kit.grille_cells(op, 0.3, 0.2, 0.1)
        self.assertEqual(len(cols), 5)
        self.assertAlmostEqual(cols[0] - op.u0, op.u0 + op.width - (cols[-1] + 0.2))  # centred
        self.assertGreaterEqual(cols[0], op.u0 + 0.1 - 1e-9)
        self.assertAlmostEqual(rows[0], op.sill + 0.1)
        self.assertLessEqual(rows[-1] + 0.2, op.spring + op.width / 2 - 0.1 + 1e-9)
        self.assertEqual(kit.grille_cells(Opening(0, 0.25, 0, 1, "round"), 0.3, 0.2, 0.1), ([], []))
        with self.assertRaises(ValueError):
            kit.grille_cells(op, 0.2, 0.3, 0.1)

    def test_grille_holes_are_open(self):
        """A ray through the middle of each cell passes the lattice; one through a bar hits it."""
        op = Opening(0, 1.6, 0, 2.6, "round")
        m, (cols, rows) = kit.grille(op, 0.08, 0.3, 0.2, "t")
        lo, hi = geom.bounds(m)
        self.assertAlmostEqual(lo[0], -0.1)
        self.assertAlmostEqual(hi[0], 1.7)
        self.assertAlmostEqual(hi[2], 2.6 + 0.8 + 0.1)
        for u in cols:
            for z in rows:
                self.assertEqual(ray_hits(m, (u + 0.1, -1, z + 0.1), (0, 1, 0)), [], (u, z))
        self.assertNotEqual(ray_hits(m, (cols[0] - 0.05, -1, rows[0] + 0.1), (0, 1, 0)), [])
        self.assertNotEqual(ray_hits(m, (cols[0] + 0.1, -1, rows[0] - 0.05), (0, 1, 0)), [])
        self.assertLess(sum(len(f) - 2 for f in m.faces), 300)  # cheap: bars, not a pierced wall


class TestAllMeshes(unittest.TestCase):
    def test_clean(self):
        for name, m in all_kit_meshes():
            with self.subTest(name):
                assert_clean(self, m, name)

    def test_closed_and_outward(self):
        for name, m in all_kit_meshes():
            with self.subTest(name):
                assert_closed_outward(self, m, name)

    def test_box_uv_on_kit(self):
        for name, m in all_kit_meshes():
            with self.subTest(name):
                u = geom.box_uv(m, 2.0)
                self.assertEqual(geom.mesh_problems(u), [])


if __name__ == "__main__":
    unittest.main()
