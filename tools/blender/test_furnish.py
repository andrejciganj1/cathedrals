"""Tests for furnish.py. Run: python3 -I tools/blender/test_furnish.py"""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import altarpiece_layout as AL  # noqa: E402
import church  # noqa: E402
import furnish as F  # noqa: E402
import geom  # noqa: E402
from test_kit import assert_clean, assert_closed_outward, ray_hits  # noqa: E402

EPS = 1e-6
CROSS = F.painted_cross(AL.ROMANESQUE_ROOD, "rood")


def tris(m):
    return F.triangles(m)


def up_faces_at(m, z):
    """Faces facing straight up at height z."""
    return [i for i in range(len(m.faces))
            if geom.face_normal(m, i)[2] > 0.999 and abs(m.verts[m.faces[i][0]][2] - z) < EPS]


def assert_bounds(tc, m, lo, hi, name, places=6):
    blo, bhi = geom.bounds(m)
    for a in range(3):
        tc.assertAlmostEqual(blo[a], lo[a], places=places, msg=f"{name}: min[{a}]")
        tc.assertAlmostEqual(bhi[a], hi[a], places=places, msg=f"{name}: max[{a}]")


# The plan's sizes (docs/superpowers/plans/2026-11-29-interior-furnishings.md, section 1).
ROM_STALLS = dict(length=8.6, seats=12, depth=1.0, back_h=2.0, desk=True)
GOT_FRONT = dict(length=10.5, seats=15, depth=1.1, back_h=1.4, desk=True, tipped=range(2, 15, 3))
GOT_BACK = dict(length=10.5, seats=15, depth=1.1, back_h=2.8, canopy=(3.6, 3.9), tipped=range(2, 15, 3))


def all_meshes():
    """(name, mesh) for every builder at the plan's sizes."""
    out = [
        ("stall_row romanesque", F.stall_row(**ROM_STALLS)),
        ("stall_row gothic front", F.stall_row(**GOT_FRONT)),
        ("stall_row gothic back", F.stall_row(**GOT_BACK)),
        ("relic_chest", F.relic_chest(0.5, 0.3, 0.3)),
        ("candlestick floor", F.candlestick(1.2)[0]),
        ("candlestick altar", F.candlestick(0.35)[0]),
        ("altar_cross", F.altar_cross(0.7)),
        ("sedilia", F.sedilia(3, 0.8, 0.7, 3.0)),
        ("piscina", F.piscina(0.6, 0.9)),
        ("painted_cross", F.painted_cross(AL.ROMANESQUE_ROOD, "rood")),
        ("painted_cross gothic", F.painted_cross(AL.GOTHIC_ROOD, "rood")),
        ("bench", F.bench(2.0)),
        ("wall_bench", F.wall_bench(4.2)),
        ("stool", F.stool()),
        ("hanging_lamp", F.hanging_lamp(3.0, 12.0)[0]),
        ("lamp_cup", F.lamp_cup()[0]),
        ("panel", F.panel(1.8, 2.2, "frontal_gothic")),
    ]
    for kind in ("block", "chest", "table"):
        for i, m in enumerate(F.altar(kind, 44.9, 46.1, -1.1, 1.1, 1.05, frontal="frontal_romanesque")):
            out.append((f"altar {kind} {i}", m))
    for kind, r, h in (("tub", 0.6, 0.85), ("pedestal", 0.5, 0.95)):
        for i, m in enumerate(F.font(kind, r, h)):
            out.append((f"font {kind} {i}", m))
    lower, upper, loft, parapet = F.screen(12.6, 3.0, 2.4, 2.52, 5.0, 1.1)
    out += [("screen lower 0", lower[0]), ("screen lower 1", lower[1]), ("screen upper", upper),
            ("screen loft", loft), ("screen parapet", parapet)]
    beam, rood, cups, _ = F.rood_beam(9.2, 7.0, CROSS)
    out += [("rood_beam beam", beam), ("rood_beam rood", rood), ("rood_beam cups", cups)]
    out += [("ciborium", F.ciborium(*EC_CIBORIUM)[0]), ("chancel_barrier", F.chancel_barrier(5.35)),
            ("chancel_barrier plain", F.chancel_barrier(4.05, relief=False)), ("ambo", F.ambo(1.6, 1.4, 1.5)),
            ("synthronon", F.synthronon(5.02)), ("cathedra", F.cathedra()), ("cantharus", F.cantharus(0.95, 1.15))]
    return out


EC_CIBORIUM = (2.8, 2.8, 0.13, 2.5, 0.8)  # the Early Christian church's sizes


class TestAllMeshes(unittest.TestCase):
    def test_closed_outward_clean(self):
        for name, m in all_meshes():
            with self.subTest(name):
                assert_clean(self, m, name)
                assert_closed_outward(self, m, name)

    def test_no_uvs_and_named_materials(self):
        for name, m in all_meshes():
            if m.material != "rood_panel":  # it maps its painting
                self.assertIsNone(m.uvs, name)
            self.assertIn(m.material, ("wood_furniture", "rood_panel", "altar", "metal_brass", "cloth_linen",
                                       "frontal_romanesque", "frontal_gothic"), name)

    def test_triangle_estimates(self):
        """Plan section 2 estimates (about): allow 25% over."""
        est = {
            "relic_chest": 30, "candlestick floor": 150, "candlestick altar": 150, "altar_cross": 40,
            "sedilia": 400, "piscina": 60, "painted_cross": 400, "painted_cross gothic": 500, "bench": 40, "wall_bench": 36, "stool": 40,
            "hanging_lamp": 100, "panel": 12,
        }
        got = dict(all_meshes())
        for name, n in est.items():
            self.assertLessEqual(tris(got[name]), 1.25 * n, name)
        for kw in (ROM_STALLS, GOT_FRONT, GOT_BACK):
            self.assertLessEqual(tris(F.stall_row(**kw)), 30 * kw["seats"] + 150)
        for kind in ("block", "chest", "table"):
            self.assertLessEqual(sum(tris(m) for m in F.altar(kind, 0, 1, -1, 1, 1, frontal="frontal_gothic")), 120)
        for kind, r, h in (("tub", 0.6, 0.85), ("pedestal", 0.5, 0.95)):
            n = sum(tris(m) for m in F.font(kind, r, h))
            self.assertGreaterEqual(n, 200)
            self.assertLessEqual(n, 600)
        lower, upper, loft, parapet = F.screen(12.6, 3.0, 2.4, 2.52, 5.0, 1.1)
        self.assertLessEqual(sum(tris(m) for m in lower + [upper, loft, parapet]), 1500)

    def test_church_budgets(self):
        """Furnishings at the plan's counts stay within 6k (Romanesque) and 15k (Gothic) triangles."""
        rom = 2 * tris(F.stall_row(**ROM_STALLS))
        rom += sum(tris(m) for m in F.altar("block", 44.9, 46.1, -1.1, 1.1, 1.05, frontal="frontal_romanesque"))
        rom += tris(F.relic_chest(0.5, 0.3, 0.3)) + 2 * tris(F.candlestick(1.2)[0])
        rom += 2 * (sum(tris(m) for m in F.altar("block", 39.85, 40.85, 8.4, 10.2, 1.0)) + tris(F.panel(1.8, 1.5, "p")))
        rom += sum(tris(m) for m in F.font("tub", 0.6, 0.85))
        beam, rood, cups, _ = F.rood_beam(9.2, 7.0, CROSS)
        rom += tris(beam) + tris(rood) + tris(cups)
        rom += sum(tris(m) for m in F.altar("block", 29.4, 30.4, -0.8, 0.8, 1.0, frontal="frontal_romanesque"))
        rom += 16 * tris(F.wall_bench(4.2))  # one per aisle bay
        self.assertLessEqual(rom, 6000)
        got = 2 * (tris(F.stall_row(**GOT_FRONT)) + tris(F.stall_row(**GOT_BACK)))
        lower, upper, loft, parapet = F.screen(12.6, 3.0, 2.4, 2.52, 5.0, 1.1)
        got += sum(tris(m) for m in lower + [upper, loft, parapet])
        got += tris(F.painted_cross(AL.GOTHIC_ROOD, "rood")) + 3 * tris(F.lamp_cup()[0])
        altar_t = sum(tris(m) for m in F.altar("block", 0, 1, 0, 2, 1.05, frontal="frontal_gothic"))
        got += 6 * (altar_t + tris(F.panel(2.0, 2.2, "p")))  # lay, side and pier altars
        got += sum(tris(m) for m in F.altar("table", 70.6, 71.8, -1.3, 1.3, 1.05, frontal="frontal_gothic"))
        got += 2 * tris(F.candlestick(0.35)[0]) + tris(F.altar_cross(0.7))
        got += tris(F.sedilia(3, 0.8, 0.7, 3.0)) + tris(F.piscina(0.6, 0.9))
        got += tris(F.hanging_lamp(3.0, 12.0)[0]) + sum(tris(m) for m in F.font("pedestal", 0.5, 0.95))
        got += 2 * tris(F.bench(2.0)) + 3 * tris(F.stool())
        got += 16 * tris(F.wall_bench(7.0))  # one per aisle bay
        self.assertLessEqual(got, 15000)


class TestAmbientFilter(unittest.TestCase):
    def test_furniture_excluded_from_interior_ambient(self):
        """Ruling R24: build_church.py skips furnishing materials when measuring interiorAmbient."""
        for mat in ("altar", "wood_furniture", "frontal_romanesque", "frontal_gothic", "metal_brass", "cloth_linen"):
            self.assertFalse(F.measures_ambient(mat), mat)
        for mat in ("stone_romanesque", "plaster_romanesque", "stone_romanesque_pier", "stone_gothic",
                    "stone_gothic_pier", "floor_flag", "roof_tile", "roof_lead", "wood_door"):
            self.assertTrue(F.measures_ambient(mat), mat)
        for name, m in all_meshes():  # every builder's material is a furnishing material
            self.assertFalse(F.measures_ambient(m.material), name)


class TestStallRow(unittest.TestCase):
    def test_romanesque_size_and_seats(self):
        m = F.stall_row(**ROM_STALLS)
        assert_bounds(self, m, (0, 0, 0), (8.6, 1.0, 2.0), "rom stalls")
        self.assertEqual(len(up_faces_at(m, 0.45)), 12)  # one seat top per seat
        # the seats sit against the back panel and leave the desk zone in front
        ys = [m.verts[k][1] for i in up_faces_at(m, 0.45) for k in m.faces[i]]
        self.assertAlmostEqual(min(ys), 1.0 - F.STALL_BACK_T - F.STALL_SEAT_D)
        self.assertAlmostEqual(max(ys), 1.0 - F.STALL_BACK_T)

    def test_desk_slopes_toward_the_seat(self):
        m = F.stall_row(**ROM_STALLS)
        inside = (F.STALL_END_T - EPS, 8.6 - F.STALL_END_T + EPS)
        front = max(v[2] for v in m.verts if abs(v[1]) < EPS and inside[0] < v[0] < inside[1])
        back = max(v[2] for v in m.verts if abs(v[1] - F.STALL_DESK_D) < EPS and inside[0] < v[0] < inside[1])
        self.assertAlmostEqual(front, F.STALL_DESK_H)
        self.assertAlmostEqual(back, F.STALL_DESK_H - F.STALL_DESK_SLOPE)

    def test_tipped_seats_and_canopy(self):
        m = F.stall_row(**GOT_BACK)
        assert_bounds(self, m, (0, 0, 0), (10.5, 1.1, 3.9), "got back")
        self.assertEqual(len(up_faces_at(m, 0.45)), 15 - 5)
        self.assertEqual(len(up_faces_at(m, 3.9)), 3)  # canopy and the two end panels
        # posts at divisions 3, 6, 9 and 12 reach the canopy underside
        self.assertEqual(len([i for i in range(len(m.faces)) if geom.face_normal(m, i)[2] > 0.999
                              and abs(m.verts[m.faces[i][0]][2] - 3.6) < EPS]), 4)

    def test_no_desk_no_canopy(self):
        m = F.stall_row(6.0, 8, 0.6)
        assert_bounds(self, m, (0, 0, 0), (6.0, 0.6, 2.0), "plain")
        self.assertEqual(len(up_faces_at(m, 0.45)), 8)

    def test_errors(self):
        with self.assertRaises(ValueError):
            F.stall_row(8, 10, 0.6, desk=True)  # no room for desk and seats
        with self.assertRaises(ValueError):
            F.stall_row(8, 10, 1.0, back_h=0.6)
        with self.assertRaises(ValueError):
            F.stall_row(8, 10, 1.0, canopy=(1.5, 1.8))
        with self.assertRaises(ValueError):
            F.stall_row(8, 10, 1.0, tipped=(10,))


class TestAltar(unittest.TestCase):
    def test_block_with_frontal(self):
        stone, frontal = F.altar("block", 44.9, 46.1, -1.1, 1.1, 1.05, frontal="frontal_romanesque")
        assert_bounds(self, stone, (44.82, -1.18, 0), (46.18, 1.18, 1.05), "stone")
        assert_bounds(self, frontal, (44.88, -1.05, 0.05), (44.9, 1.05, 0.9), "frontal")
        self.assertEqual(frontal.material, "frontal_romanesque")
        self.assertEqual(stone.material, "altar")

    def test_chest_frontal_above_plinth(self):
        stone, frontal = F.altar("chest", 44.9, 46.1, -1.1, 1.1, 1.05, frontal="frontal_romanesque")
        flo, fhi = geom.bounds(frontal)
        self.assertAlmostEqual(flo[2], F.CHEST_PLINTH[1])
        self.assertAlmostEqual(fhi[2], 0.9)
        # the plinth projects beyond the frontal, which stands on it
        self.assertLess(geom.bounds(stone)[0][0], flo[0])

    def test_against_a_wall(self):
        stone = F.altar("block", 39.85, 40.85, 8.4, 10.2, 1.0, against="x1")[0]
        assert_bounds(self, stone, (39.85 - F.MENSA_OVER, 8.4 - F.MENSA_OVER, 0),
                      (40.85, 10.2 + F.MENSA_OVER, 1.0), "against x1")
        stone = F.altar("block", 0, 1, 0, 2, 1.0, against=("x1", "y1"))[0]
        assert_bounds(self, stone, (-F.MENSA_OVER, -F.MENSA_OVER, 0), (1, 2, 1.0), "against x1 y1")
        with self.assertRaises(ValueError):
            F.altar("block", 0, 1, 0, 2, 1.0, against="north")
        with self.assertRaises(ValueError):
            F.altar("block", 0, 1, 0, 2, 1.0, frontal="frontal_gothic", against="x0")

    def test_kinds(self):
        for kind in ("block", "chest", "table"):
            out = F.altar(kind, 0, 1, -0.5, 0.5, 1.0)
            self.assertEqual(len(out), 1)
            self.assertAlmostEqual(geom.bounds(out[0])[1][2], 1.0)
        # a table altar is open underneath: a ray along +x at mid height passes between the legs
        table = F.altar("table", 0, 1.2, -1.3, 1.3, 1.05)[0]
        self.assertEqual(ray_hits(table, (-1, 0, 0.5), (1, 0, 0)), [])
        block = F.altar("block", 0, 1.2, -1.3, 1.3, 1.05)[0]
        self.assertEqual(len(ray_hits(block, (-1, 0, 0.5), (1, 0, 0))), 2)
        with self.assertRaises(ValueError):
            F.altar("cube", 0, 1, 0, 1, 1)


class TestSmallObjects(unittest.TestCase):
    def test_relic_chest(self):
        m = F.relic_chest(0.5, 0.3, 0.3)
        lo, hi = geom.bounds(m)
        self.assertAlmostEqual(hi[2], 0.3)
        self.assertAlmostEqual(lo[2], 0)
        self.assertAlmostEqual(hi[0] - lo[0], 0.54)  # 2 cm lid overhang each end
        self.assertEqual(m.material, "wood_furniture")

    def test_candlestick_point(self):
        for h in (1.2, 0.35):
            m, p = F.candlestick(h)
            self.assertEqual(p, (0.0, 0.0, h))
            lo, hi = geom.bounds(m)
            self.assertAlmostEqual(hi[2], h)
            self.assertAlmostEqual(lo[2], 0)
            self.assertGreaterEqual(hi[0], 0.04)  # the pan is wider than the page's wax candle

    def test_altar_cross(self):
        m = F.altar_cross(0.7)
        lo, hi = geom.bounds(m)
        self.assertAlmostEqual(hi[2], 0.7)
        self.assertAlmostEqual(hi[0] - lo[0], 0.35)
        self.assertLess(hi[1] - lo[1], hi[0] - lo[0])  # broad face toward -y

    def test_stool_bench(self):
        assert_bounds(self, F.bench(2.0), (0, 0, 0), (2.0, 0.3, 0.45), "bench")
        assert_bounds(self, F.stool(), (-0.175, -0.175, 0), (0.175, 0.175, 0.45), "stool")

    def test_panel(self):
        m = F.panel(1.8, 2.2, "frontal_gothic")
        assert_bounds(self, m, (0, 0, 0), (1.8, F.PANEL_T, 2.2), "panel")
        self.assertEqual(m.material, "frontal_gothic")

    def test_hanging_lamp(self):
        m, p = F.hanging_lamp(3.0, 12.0)
        lo, hi = geom.bounds(m)
        self.assertAlmostEqual(lo[2], 3.0)
        self.assertAlmostEqual(hi[2], 12.0)
        self.assertEqual(p[:2], (0.0, 0.0))
        self.assertTrue(3.0 < p[2] < 3.3)
        self.assertTrue(any(abs(v[2] - p[2]) < EPS and abs(v[0]) < EPS and abs(v[1]) < EPS for v in m.verts))
        # nothing hangs over the flame: the axis is clear from the flame up to 0.3 m under the top
        near = [v for v in m.verts if math.hypot(v[0], v[1]) < 0.05 and p[2] + EPS < v[2] < 12.0 - 0.3]
        self.assertEqual(near, [])
        # the stays leave from the rim, well clear of the flame
        rim = [v for v in m.verts if abs(v[2] - p[2]) < 0.02 and math.hypot(v[0], v[1]) > 0.05]
        self.assertGreaterEqual(len(rim), 3 * 2)
        with self.assertRaises(ValueError):
            F.hanging_lamp(3.0, 3.4)


class TestWallBench(unittest.TestCase):
    def test_step_and_seat(self):
        """F156: a seat on a low step, its back on the wall plane y = depth, the step's tread in front."""
        m = F.wall_bench(4.0)
        d = F.wall_bench_depth()
        self.assertAlmostEqual(d, F.WALL_BENCH_STEP_D + F.WALL_BENCH_SEAT_D)
        top = F.WALL_BENCH_STEP_H + F.WALL_BENCH_SEAT_H
        assert_bounds(self, m, (0, 0, 0), (4.0, d, top), "wall_bench")
        self.assertEqual(m.material, "altar")
        self.assertTrue(up_faces_at(m, F.WALL_BENCH_STEP_H))  # the tread
        self.assertTrue(up_faces_at(m, top))  # the seat
        seat = [v for v in m.verts if abs(v[2] - top) < EPS]
        self.assertAlmostEqual(min(v[1] for v in seat), F.WALL_BENCH_STEP_D)
        # measures: a step about 0.15 high, a seat about 0.45 above it and 0.4 deep
        self.assertTrue(0.1 <= F.WALL_BENCH_STEP_H <= 0.2)
        self.assertTrue(0.4 <= F.WALL_BENCH_SEAT_H <= 0.5)
        self.assertTrue(0.35 <= F.WALL_BENCH_SEAT_D <= 0.5)

    def test_errors(self):
        with self.assertRaises(ValueError):
            F.wall_bench(0.0)
        with self.assertRaises(ValueError):
            F.wall_bench(2.0, seat_d=0.02)


class TestFont(unittest.TestCase):
    def test_sizes(self):
        for kind, r, h in (("tub", 0.6, 0.85), ("pedestal", 0.5, 0.95)):
            stone, lid = F.font(kind, r, h)
            lo, hi = geom.bounds(stone)
            self.assertAlmostEqual(hi[2], h, msg=kind)
            self.assertAlmostEqual(lo[2], 0, msg=kind)
            self.assertLessEqual(max(math.hypot(v[0], v[1]) for v in stone.verts), r + EPS, kind)
            self.assertAlmostEqual(max(math.hypot(v[0], v[1]) for v in stone.verts), r, msg=kind)
            llo, lhi = geom.bounds(lid)
            self.assertAlmostEqual(llo[2], h, msg=kind)
            self.assertLessEqual(max(math.hypot(v[0], v[1]) for v in lid.verts), r + EPS, kind)
            self.assertEqual(lid.material, "wood_furniture")
        with self.assertRaises(ValueError):
            F.font("bucket", 0.5, 0.9)


class TestSedilia(unittest.TestCase):
    def test_size_and_recesses(self):
        m = F.sedilia(3, 0.8, 0.7, 3.0)
        assert_bounds(self, m, (0, 0, 0), (2.4, 0.7, 3.0), "sedilia")
        self.assertEqual(len(up_faces_at(m, F.SEDILIA_SEAT_H)), 3)
        t = 0.7 - F.SEDILIA_BACK
        # through a recess above the seat a ray from the front meets only the back slab
        hits = ray_hits(m, (0.4, -1, 1.2), (0, 1, 0))
        self.assertEqual(len(hits), 2)
        self.assertTrue(all(abs(m.verts[m.faces[i][0]][1] - t) < EPS or abs(m.verts[m.faces[i][0]][1] - 0.7) < EPS
                            for i in hits))
        # through a pier it meets the arcade front first
        self.assertEqual(len(ray_hits(m, (0.8, -1, 1.2), (0, 1, 0))), 4)

    def test_too_low(self):
        with self.assertRaises(ValueError):
            F.sedilia(3, 0.8, 0.7, 1.2)


class TestPiscina(unittest.TestCase):
    def test_size_and_niche(self):
        m = F.piscina(0.6, 0.9)
        assert_bounds(self, m, (0, 0, 0.8), (0.6, 0.25, 1.7), "piscina")
        # the niche above the shelf is open to the front down to the back slab
        hits = ray_hits(m, (0.3, -1, 1.1), (0, 1, 0))
        self.assertEqual(len(hits), 2)


class TestScreen(unittest.TestCase):
    def setUp(self):
        self.lower, self.upper, self.loft, self.parapet = F.screen(12.6, 3.0, 2.4, 2.52, 5.0, 1.1)

    def test_lower_blocks_leave_the_door(self):
        self.assertEqual(len(self.lower), 2)
        (l0, l1), (r0, r1) = geom.bounds(self.lower[0]), geom.bounds(self.lower[1])
        self.assertAlmostEqual(l1[0], 5.1)
        self.assertAlmostEqual(r0[0], 7.5)
        self.assertAlmostEqual(l1[2], 2.5)
        self.assertAlmostEqual(l1[1] - l0[1], 3.0)

    def test_upper_wall_door_head(self):
        lo, hi = geom.bounds(self.upper)
        self.assertAlmostEqual(lo[2], 2.5)
        self.assertAlmostEqual(hi[2], 5.0 - F.LOFT_T)
        head = 2.52 + 2.4 * math.sqrt(3) / 2
        self.assertAlmostEqual(head, 4.6, places=2)
        # the door is open through the full depth below its head and closed above it
        # (x 6.31: just off the apex, where two front faces meet)
        self.assertEqual(ray_hits(self.upper, (6.31, -1, head - 0.05), (0, 1, 0)), [])
        self.assertEqual(ray_hits(self.upper, (6.31, -1, 3.0), (0, 1, 0)), [])
        self.assertEqual(len(ray_hits(self.upper, (6.31, -1, head + 0.05), (0, 1, 0))), 2)
        self.assertEqual(len(ray_hits(self.upper, (4.0, -1, 3.0), (0, 1, 0))), 2)

    def test_loft_and_parapet(self):
        assert_bounds(self, self.loft, (0, -F.LOFT_OVER, 4.8), (12.6, 3.0 + F.LOFT_OVER, 5.0), "loft")
        assert_bounds(self, self.parapet, (0, -F.LOFT_OVER, 5.0), (12.6, 3.0 + F.LOFT_OVER, 6.1), "parapet")
        # the front parapet is an open arcade: a ray at an arch centre passes it, then meets the back wall
        bw = 12.6 / 13
        self.assertEqual(len(ray_hits(self.parapet, (bw / 2, -1, 5.0 + 0.5), (0, 1, 0))), 2)
        self.assertEqual(len(ray_hits(self.parapet, (bw, -1, 5.0 + 0.5), (0, 1, 0))), 4)

    def test_errors(self):
        with self.assertRaises(ValueError):
            F.screen(12.6, 3.0, 2.4, 2.0, 5.0, 1.1)  # door springs below the split
        with self.assertRaises(ValueError):
            F.screen(12.6, 3.0, 2.4, 2.52, 5.0, 0.5)  # parapet too low for its arcade


class TestRood(unittest.TestCase):
    def test_painted_cross(self):
        """At the real crosses' size, and only the painting itself on the front."""
        for lay, w, h in ((AL.ROMANESQUE_ROOD, 2.31, 2.77), (AL.GOTHIC_ROOD, 2.67, 3.36)):
            m = F.painted_cross(lay, "rood")
            lo, hi = geom.bounds(m)
            self.assertAlmostEqual(hi[2] - lo[2], h, delta=0.05)
            self.assertAlmostEqual(hi[0] - lo[0], w, delta=0.12)
            self.assertAlmostEqual(lo[2], 0.0)
            self.assertAlmostEqual(lo[0] + hi[0], 0.0, places=6)
            self.assertEqual(m.material, "rood_panel")
            u0, v0, u1, v1 = lay.uv_rect("rood")
            cut = lay.CUTS[lay.SLOTS["rood"][0]]
            painted = 0
            for i, uvs in enumerate(m.uvs):
                if len({tuple(u) for u in uvs}) == 1:
                    continue
                painted += 1
                self.assertLess(geom.face_normal(m, i)[1], -0.999)
                fx = sum((u - u0) / (u1 - u0) for u, _ in uvs) / len(uvs)
                fy = sum((v1 - v) / (v1 - v0) for _, v in uvs) / len(uvs)
                self.assertTrue(any(r[0] < fx < r[2] and r[1] < fy < r[3] for r in cut.rects)
                                or any(((fx - d[0]) / d[2]) ** 2 + ((fy - d[1]) / d[3]) ** 2 < 1 for d in cut.discs))
            self.assertGreater(painted, 6)

    def test_rood_beam(self):
        beam, rood, cups, flames = F.rood_beam(9.2, 7.0, CROSS)
        assert_bounds(self, beam, (-0.1, -0.15, 6.65), (9.3, 0.15, 7.0), "beam")  # 0.1 m into each support
        rlo, rhi = geom.bounds(rood)
        self.assertAlmostEqual((rlo[0] + rhi[0]) / 2, 4.6)
        self.assertAlmostEqual(rlo[2], 6.95)  # its foot 5 cm into the beam
        self.assertAlmostEqual(rhi[2], 6.95 + geom.bounds(CROSS)[1][2])
        self.assertEqual(len(flames), 3)
        self.assertEqual([round(f[0], 6) for f in flames], [2.3, 4.6, 6.9])
        clo, chi = geom.bounds(cups)
        self.assertGreaterEqual(clo[1], -0.15 - EPS)  # cups stand on the beam
        self.assertLessEqual(chi[1], 0.15 + EPS)
        self.assertAlmostEqual(clo[2], 7.0)
        for f in flames:
            self.assertAlmostEqual(f[2], chi[2])
        # the front cup clears the rood's foot by ROOD_CUP_GAP, and the rood stays on the beam
        foot = min(v[1] for v in rood.verts if v[2] < 7.5)
        cup = max(v[1] for v in cups.verts if abs(v[0] - 4.6) < 0.1)
        self.assertGreaterEqual(foot - cup, F.ROOD_CUP_GAP - EPS)
        self.assertLessEqual(max(v[1] for v in rood.verts if v[2] < 7.5), 0.15 + EPS)
        b0, _, _, _ = F.rood_beam(9.2, 7.0, CROSS, embed=0)
        self.assertEqual(geom.bounds(b0)[0][0], 0)
        self.assertEqual((beam.material, rood.material, cups.material), ("wood_furniture", "rood_panel", "metal_brass"))

    def test_even_and_no_lights(self):
        _, _, cups, flames = F.rood_beam(9.0, 7.0, CROSS, lights=2)
        self.assertEqual([round(f[0], 6) for f in flames], [2.25, 6.75])
        _, _, cups, flames = F.rood_beam(9.0, 7.0, CROSS, lights=0)
        self.assertIsNone(cups)
        self.assertEqual(flames, [])


class TestPlacement(unittest.TestCase):
    def test_points_follow_the_mesh(self):
        """Points are local; place them with the same rotation and origin as the mesh."""
        m, p = F.placed(F.candlestick(1.2), -90, (44.7, 1.5, 0.0))
        lo, hi = geom.bounds(m)
        self.assertAlmostEqual(p[0], (lo[0] + hi[0]) / 2)
        self.assertAlmostEqual(p[1], (lo[1] + hi[1]) / 2)
        self.assertAlmostEqual(p[2], hi[2])
        self.assertEqual(tuple(round(c, 9) for c in p), (44.7, 1.5, 1.2))
        # rood_beam flames, placed across the nave (beam along +y from y = -4.6 at x 30.9)
        beam, _, cups, flames = F.rood_beam(9.2, 7.0, CROSS)
        placed_flames = [F.place_point(f, 90, (30.9, -4.6, 0.0)) for f in flames]
        pb = geom.bounds(church.place(beam, 90, (30.9, -4.6, 0.0)))
        for f in placed_flames:
            self.assertTrue(pb[0][0] - EPS <= f[0] <= pb[1][0] + EPS)
            self.assertTrue(pb[0][1] <= f[1] <= pb[1][1])
        self.assertAlmostEqual(placed_flames[1][1], 0.0)


class TestEarlyChristian(unittest.TestCase):
    """Ciborium, chancel barrier, ambo, synthronon, cathedra, cantharus (research/periods/01-early-christian.md)."""

    def test_ciborium(self):
        """Four columns at the corners, a gabled roof with the ridge along x (F143: gabled in the West)."""
        w, d, cr, cs, rise = EC_CIBORIUM
        m, zc = F.ciborium(w, d, cr, cs, rise)
        import kit
        self.assertAlmostEqual(zc, kit.column_height(cr, cs))
        lo, hi = geom.bounds(m)
        self.assertAlmostEqual(lo[2], 0.0)
        bh, bw = F.CIBORIUM_BEAM
        self.assertAlmostEqual(hi[2], zc + bh + F.CIBORIUM_ROOF_T + rise)
        ridge = [v for v in m.verts if abs(v[2] - hi[2]) < 1e-9]
        self.assertTrue(ridge and all(abs(v[1]) < 1e-9 for v in ridge))
        self.assertGreater(max(v[0] for v in ridge) - min(v[0] for v in ridge), w)  # along x
        for sx in (-1, 1):  # the space under the canopy is clear between the columns
            for sy in (-1, 1):
                self.assertTrue(any(abs(v[0] - sx * w / 2) < 0.5 and abs(v[1] - sy * d / 2) < 0.5 and v[2] < 0.1
                                    for v in m.verts))
        self.assertEqual(ray_hits(m, (0, 0, -1), (0, 0, 1)) != [], True)  # the roof covers the centre
        self.assertEqual(ray_hits(m, (-5, 0, 1.0), (1, 0, 0)), [])  # nothing between the columns at 1 m

    def test_chancel_barrier(self):
        """Panels 0.95 m high (F151: 0.89 and 0.96 m) and 11 cm thick between taller posts; relief on
        the front (-y) only; at most BARRIER_PANEL_MAX between posts."""
        m = F.chancel_barrier(5.35)
        lo, hi = geom.bounds(m)
        ps, ph = F.BARRIER_POST
        self.assertAlmostEqual(hi[0], 5.35)
        self.assertAlmostEqual(hi[2], ph)
        self.assertAlmostEqual(hi[1], ps)
        self.assertAlmostEqual(lo[1], 0.0)  # the posts' fronts

        def fronts_at(mesh, y):
            return [i for i in range(len(mesh.faces)) if geom.face_normal(mesh, i)[1] < -0.999
                    and abs(mesh.verts[mesh.faces[i][0]][1] - y) < EPS]
        relief_y = (ps - F.BARRIER_PANEL_T) / 2 - F.BARRIER_RELIEF
        plain = F.chancel_barrier(5.35, relief=False)
        self.assertGreaterEqual(len(fronts_at(m, relief_y)), 4 * (4 + 8 + 3))  # frame, ring, cross per panel
        self.assertEqual(fronts_at(plain, relief_y), [])
        self.assertEqual(fronts_at(m, ps - (ps - F.BARRIER_PANEL_T) / 2 + F.BARRIER_RELIEF), [])  # front only
        posts = [i for i in range(len(plain.faces)) if geom.face_normal(plain, i)[2] > 0.999
                 and abs(plain.verts[plain.faces[i][0]][2] - ph) < EPS]
        self.assertEqual(len(posts), 5)  # 4 panels of 1.29 m
        self.assertEqual(len(up_faces_at(plain, 0.95)), 4)
        self.assertLess(tris(m), 1000)
        with self.assertRaises(ValueError):
            F.chancel_barrier(0.3)

    def test_ambo(self):
        """Stairs on both sides up to a platform (F162) and a semicircular parapet projecting at the front (F165)."""
        m = F.ambo(1.6, 1.4, 1.5)
        lo, hi = geom.bounds(m)
        rise, tread = F.AMBO_STEP
        run = 6 * tread
        self.assertAlmostEqual(hi[0], 2 * run + 1.6)
        self.assertAlmostEqual(lo[1], -0.6)
        self.assertAlmostEqual(hi[2], 1.5 + F.AMBO_PARAPET[0])
        self.assertTrue(up_faces_at(m, 1.5))
        for k in range(1, 6):  # a step at every rise on both flights
            self.assertGreaterEqual(len(up_faces_at(m, k * rise)), 2, k)
        with self.assertRaises(ValueError):
            F.ambo(1.0, 1.4, 1.5, bulge_r=0.6)

    def test_ciborium_parts(self):
        """The pieces are the merged ciborium: four columns from the floor, a canopy above them."""
        cols, canopy, zc = F.ciborium_parts(*EC_CIBORIUM)
        m, _ = F.ciborium(*EC_CIBORIUM)
        self.assertEqual(len(cols), 4)
        self.assertEqual(sum(len(p.faces) for p in cols) + len(canopy.faces), len(m.faces))
        self.assertGreaterEqual(geom.bounds(canopy)[0][2], zc - 1e-9)
        for p in cols + [canopy]:
            assert_closed_outward(self, p, "ciborium part")
        w, d = EC_CIBORIUM[:2]
        for p in cols:
            (x0, y0, _), (x1, y1, _) = geom.bounds(p)
            self.assertLess(x1 - x0, w / 2)
            self.assertLess(y1 - y0, d / 2)

    def test_ambo_parts(self):
        """Ten steps (five a flight), the platform and two parapets, the same faces as the merged ambo;
        each step rises AMBO_STEP's rise over the one below it."""
        parts = F.ambo_parts(1.6, 1.4, 1.5)
        self.assertEqual(len(parts), 2 * 5 + 3)
        self.assertEqual(sum(len(p.faces) for p in parts), len(F.ambo(1.6, 1.4, 1.5).faces))
        tops = sorted(round(geom.bounds(p)[1][2], 9) for p in parts)
        self.assertEqual(tops, [0.25, 0.25, 0.5, 0.5, 0.75, 0.75, 1.0, 1.0, 1.25, 1.25, 1.5, 2.45, 2.45])
        for p in parts:
            assert_closed_outward(self, p, "ambo part")
        # no two steps overlap in height: stacked slabs, so their side faces never lie on each other
        steps = sorted((geom.bounds(p)[0][0], geom.bounds(p)[0][2], geom.bounds(p)[1][2]) for p in parts[1:11:2])
        for (_, z0, z1), (_, n0, _) in zip(steps, steps[1:]):
            self.assertAlmostEqual(z1 - z0, 0.25)
            self.assertAlmostEqual(n0, z1)

    def test_synthronon_sectors(self):
        """Nine closed pieces round the half ring, each within it, the outermost meeting the chord."""
        parts = F.synthronon_sectors(5.02, sectors=9)
        self.assertEqual(len(parts), 9)
        for p in parts:
            assert_closed_outward(self, p, "synthronon sector")
            (x0, y0, z0), (x1, y1, z1) = geom.bounds(p)
            self.assertAlmostEqual(z1, 0.85)
            self.assertTrue(all(5.02 - 1.0 - 1e-6 <= math.hypot(v[0], v[1]) <= 5.02 + 1e-6 for v in p.verts))
        self.assertAlmostEqual(geom.bounds(parts[0])[0][0], 0.0)
        self.assertAlmostEqual(geom.bounds(parts[-1])[1][1], 5.02)
        with self.assertRaises(ValueError):
            F.synthronon_sectors(5.02, segments=18, sectors=4)

    def test_synthronon_and_cathedra(self):
        m = F.synthronon(5.02)
        lo, hi = geom.bounds(m)
        self.assertAlmostEqual(lo[0], 0.0)
        self.assertAlmostEqual(hi[0], 5.02)
        self.assertAlmostEqual(hi[2], 0.85)
        self.assertTrue(up_faces_at(m, 0.4) and up_faces_at(m, 0.85))
        with self.assertRaises(ValueError):
            F.synthronon(1.0, tiers=((1.2, 0.4),))
        c = F.cathedra()
        lo, hi = geom.bounds(c)
        self.assertAlmostEqual(hi[2], 1.5)
        self.assertAlmostEqual(hi[1], 0.325)

    def test_cantharus(self):
        """A bowl on a column-like foot (F53): the rim at the given height, a dished top."""
        m = F.cantharus(0.95, 1.15)
        lo, hi = geom.bounds(m)
        self.assertAlmostEqual(hi[2], 1.15)
        self.assertAlmostEqual(hi[0], 0.95 + 0.35)
        hits = ray_hits(m, (0, 0, 3), (0, 0, -1))
        self.assertTrue(hits)
        self.assertLess(min(m.verts[k][2] for k in m.faces[hits[0]]), 1.15)  # the centre is lower than the rim


if __name__ == "__main__":
    unittest.main()
