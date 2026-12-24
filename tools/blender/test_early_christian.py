"""Tests for churches/early_christian.py. Run: python3 -I tools/blender/test_early_christian.py"""
import json
import math
import os
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import furnish  # noqa: E402
import geom  # noqa: E402
from church import manifest  # noqa: E402
from churches import early_christian as E  # noqa: E402
from reach import flood, reachable  # noqa: E402
from test_romanesque import centroid, dist_to_polyline, inside, overlaps, point_in_convex  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FURNISHING_TAGS = {"altar", "ciborium", "chancel-barrier", "ambo", "synthronon", "cathedra"}
TAGS = {"column", "arcade", "clerestory", "transenna", "open-truss", "apse", "triumphal-arch", "cantharus", "vela",
        "procession"} | FURNISHING_TAGS
LOW_TAGS = {"column", "cantharus", "vela"} | FURNISHING_TAGS  # tags that may start below 2 m: solid, footprint collides (R9)
MATERIALS = {"brick_early_christian", "plaster_early_christian", "marble_column", "marble_revetment", "floor_sectile", "floor_marble",
             "floor_flag", "roof_tile", "timber_early_christian", "mosaic_apse", "mosaic_gold", "transenna",
             "wood_door", "altar", "metal_brass", "vela_linen", "mosaic_procession", "mosaic_upper", "wall_marble", "cloth_linen", "silk_purple"}
TRIANGLES = 130000  # the whole church, atrium included; the curtains' folds are about 51,000 (2026-12-10), the upper
#                     mosaics' cut faces about 5,800 (2026-12-22)
FURNITURE_TRIANGLES = 8000
START = (-40.0, 0.0)  # on the road, west of the atrium gate


class EarlyChristianTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = E.build()
        cls.raw = E.compose()
        cls.walk = flood(cls.c.colliders, START, 0.3)

    def reach(self, goal, radius=0.3, extra=()):
        return reachable(self.c.colliders + list(extra), START, goal, radius)

    # --- brief ---

    def test_identity(self):
        self.assertEqual(self.c.id, "early_christian")
        self.assertEqual(self.c.era, 1)
        __import__("importlib").import_module("churches.early_christian")  # the period id is a module name

    def test_layout(self):
        """The period map: the church at (0, 0), the start west of the atrium gate facing east, on the
        road, which ends at the gate."""
        with open(os.path.join(ROOT, "src", "world", "periods", "early_christian.json")) as fh:
            lay = json.load(fh)
        self.assertEqual(lay["churches"], [{"id": "early_christian", "era": 1, "pos": [0, 0]}])
        sx, sz = lay["start"]["pos"]
        self.assertLess(sx, E.X_WOUT - 20)
        self.assertAlmostEqual(lay["start"]["yaw"], -math.pi / 2, places=3)
        end = lay["road"]["points"][-1]
        self.assertLess(abs(end[0] - E.X_WOUT), 0.5)
        self.assertLess(abs(end[1]), E.GATE_W / 2)
        with open(os.path.join(ROOT, "src", "world", "periods.json")) as fh:
            first = json.load(fh)["periods"][0]
        self.assertEqual(first, {"id": "early_christian", "era": 1, "stream": "common",
                                 "layout": "periods/early_christian.json", "night": True})

    def test_proportions(self):
        """Aisles about half the nave (F10, F11); arcade 0.43 to 0.52 of the nave height (F32); twelve
        columns a side (F18); a square court (F48); the church about 56 by 30 m (Classe, F17)."""
        nave = 2 * E.SUPPORT_Y
        aisle = E.Y_AI - E.SUPPORT_Y
        self.assertGreater(aisle / nave, 0.4)
        self.assertLess(aisle / nave, 0.55)
        crown = E.ARCADE_SPRING + (E.BAY - E.IMPOST[2]) / 2
        self.assertGreater(crown / E.NAVE_WALL_TOP, 0.43)
        self.assertLess(crown / E.NAVE_WALL_TOP, 0.52)
        self.assertEqual(self.c.quiz["column"].__len__(), 2 * 12)
        self.assertAlmostEqual(E.AX_E - E.AX_W, 2 * E.AY)
        length = E.XA + E.APSE_R + E.APSE_WALL_T + E.X0
        self.assertGreater(length, 50)
        self.assertLess(length, 60)
        self.assertGreater(2 * E.Y_AO, 26)
        self.assertLess(2 * E.Y_AO, 32)

    def test_quiz_tags(self):
        q = self.c.quiz
        self.assertEqual(set(q), TAGS)
        for tag in ("column", "arcade", "clerestory", "transenna", "chancel-barrier"):
            ys = [(lo[1] + hi[1]) / 2 for lo, hi in q[tag]]
            self.assertTrue(any(y > 3 for y in ys) and any(y < -3 for y in ys), tag)

    def test_quiz_boxes_hold_no_player(self):
        """No quiz box contains a walkable player position (feet to eye height 1.65 above the floor
        stood on there; standing on top of a step is not inside it)."""
        for tag, boxes in self.c.quiz.items():
            for lo, hi in boxes:
                hits = [(x, y, f) for x, y in self.walk.points_in(lo[0], hi[0], lo[1], hi[1])
                        for f in self.walk.floors(x, y)
                        if any(lo[2] <= f + dz <= hi[2] for dz in (0.05, 1.0, 1.65))]
                self.assertEqual(hits[:3], [], (tag, lo, hi))

    def test_tagged_elements_above_head_or_solid(self):
        """R9: a tagged mesh starting below 2 m is solid and its footprint is a collider."""
        for tag, boxes in self.c.quiz.items():
            for lo, hi in boxes:
                if lo[2] < 2.0:
                    self.assertIn(tag, LOW_TAGS, (tag, lo, hi))
                    self.assertIn((lo[0], hi[0], lo[1], hi[1], hi[2]), self.c.colliders, (tag, lo, hi))

    def test_doors(self):
        self.assertEqual(self.c.door, (0.0, 0.0, E.DOOR_W))
        self.assertEqual(sorted(self.c.side_doors), sorted([(0.0, E.AISLE_MID, E.SIDE_DOOR_W, (1.0, 0.0)),
                                                             (0.0, -E.AISLE_MID, E.SIDE_DOOR_W, (1.0, 0.0))]))
        for y, w in ((0.0, E.DOOR_W), (E.AISLE_MID, E.SIDE_DOOR_W), (-E.AISLE_MID, E.SIDE_DOOR_W)):
            gap = (-0.5, 0.5, y - w / 2 + 0.01, y + w / 2 - 0.01)
            self.assertEqual([c for c in self.c.colliders if overlaps(c, gap)], [], y)

    def test_no_glass(self):
        """Transennae, not glass (F98 to F100): no window records and no panes."""
        self.assertEqual(self.c.windows, [])
        self.assertFalse(any(m.material.startswith("glass_") for m in self.c.meshes))

    # --- walking: road, atrium, narthex, nave, aisles, chancel ---

    def test_road_through_the_atrium_to_the_chancel(self):
        for goal in ((E.X_WOUT - 1, 0), (E.CX - 4, 0), (E.CX, E.AY - 2), (-3, 0), (-3, 11), (5, 0),
                     (E.BARRIER_X - 0.5, 0), (E.BARRIER_X - 0.5, 5), (E.BARRIER_X - 0.5, -5)):
            self.assertTrue(self.walk.reached(*goal), goal)

    def test_atrium_only_through_the_gate(self):
        """Fence off the gate and the atrium (with the church behind it) cannot be entered from the road."""
        gate = [(E.X_WOUT - 0.05, E.X_WIN + 0.05, -E.GATE_W, E.GATE_W)]
        self.assertFalse(self.reach((E.CX, 0), extra=gate))
        self.assertTrue(self.reach((E.CX - 3, 0)))

    def test_walks_and_court(self):
        """Every walk is walked round the court on a way at least 1.2 m wide, and the fountain can be
        walked round."""
        for p in ((E.AX_W - 2, 0), (E.AX_W - 2, E.AY + 2), (E.CX, E.AY + 2), (E.CX, -E.AY - 2), (-3, -11)):
            self.assertTrue(reachable(self.c.colliders, (E.AX_W - 2, -E.AY - 2), p, 0.6), p)
        w = E.CANOPY[0] / 2 + 0.6
        for p in ((E.CX - w, 0), (E.CX + w, 0), (E.CX, w), (E.CX, -w)):
            self.assertTrue(self.walk.reached(*p), p)

    def test_aisle_doors(self):
        """With the main door fenced off, each aisle is entered from the narthex by its own door (F50)."""
        main = [(-0.5, 0.5, -E.DOOR_W / 2, E.DOOR_W / 2)]
        arcades = [(E.X0, E.X1, -E.SUPPORT_Y - 0.5, E.SUPPORT_Y + 0.5)]
        for s in (1, -1):
            self.assertTrue(self.reach((5, s * E.AISLE_MID), extra=main + arcades), s)
            other = [(-0.5, 0.5, s * E.AISLE_MID - 1, s * E.AISLE_MID + 1)]
            self.assertFalse(reachable(self.c.colliders + main + arcades + other, (-3, 0), (5, s * E.AISLE_MID), 0.3))

    def test_arcade_gaps(self):
        """Each bay west of the chancel: nave centre line to aisle centre line, fenced off from the
        other bays, past the curtain's tail by a disc of 0.45 m (the player's is 0.3 m); on the north
        side the bays beside the ambo are passed round it (not tested)."""
        ax = E.AMBO[0]
        for side in (1, -1):
            for i in range(E.BAYS):
                xa, xb = E.X0 + i * E.BAY, E.X0 + (i + 1) * E.BAY
                if xb > E.BARRIER_X or (side == 1 and xb > ax):
                    continue
                fences = [(xa - 0.05, xa + 0.05, -30, 30), (xb - 0.05, xb + 0.05, -30, 30)]
                xm = (xa + xb) / 2
                with self.subTest(side=side, bay=i):
                    self.assertTrue(reachable(self.c.colliders + fences, (xm, 0), (xm, side * E.AISLE_MID), 0.45))

    def test_aisles_walkable_to_the_east_wall(self):
        fence = [(E.X0, E.X1, -E.SUPPORT_Y, E.SUPPORT_Y)]
        for s in (1, -1):
            self.assertTrue(reachable(self.c.colliders + fence, (2, s * E.AISLE_MID), (E.X1 - 0.7, s * E.AISLE_MID), 0.6))

    def test_column_spacing(self):
        """Clear gap between neighbouring arcade colliders along each column line is at least 1.0 m
        (more than three player radii): each bay but the two end ones has a curtain's tail in its
        middle (two gaps a bay); an end bay's curtain is tied back against its respond (colliders
        closer than 0.3 m count as one)."""
        for side in (1, -1):
            yc = side * E.SUPPORT_Y
            xs = sorted((c[0], c[1]) for c in self.c.colliders
                        if c[2] <= yc <= c[3] and c[0] > E.X0 - 0.01 and c[1] < E.X1 + 0.01)
            merged = [list(xs[0])]
            for a, b in xs[1:]:
                if a - merged[-1][1] < 0.3:
                    merged[-1][1] = max(merged[-1][1], b)
                else:
                    merged.append([a, b])
            gaps = [q[0] - p[1] for p, q in zip(merged, merged[1:])]
            self.assertEqual(len(gaps), 2 * E.BAYS - 2)
            self.assertGreaterEqual(min(gaps), 1.0)

    def test_sanctuary_by_its_steps(self):
        """The sanctuary is entered through the barrier's opening on the axis and up the three steps:
        each step and the raised floor are reached at their own height, the floor round the altar
        under the ciborium and inside the clergy bench too; the altar, the bench, the cathedra and
        the nave floor beside the steps are not. Without the steps the raised floor is out of reach,
        and the side runs close the sanctuary to the aisles."""
        for k in range(2):  # 0.4 m short of the next step's front (the grid is 0.1 m): on step k only
            (f,) = self.walk.floors(E.PLATFORM_X - (1 - k) * E.STEP_D - 0.4, 0)
            self.assertAlmostEqual(f, E.FLOOR_TOP + (k + 1) * E.STEP_H - 0.02)
        platform = self.walk.floors(E.PLATFORM_X + 0.3, 0)
        for p in ((E.XA - 1.1, 0), (E.XA + 1.2, 0), (E.XA + 2, 0), (E.XA + 1, 3), (E.XA, 2.2), (E.XA, -2.2)):
            self.assertEqual(self.walk.floors(*p), platform, p)
        self.assertAlmostEqual(min(platform), E.APSE_FLOOR - 0.02)
        for p in ((E.XA - 0.6, 0), (E.XA + E.APSE_R - 0.5, 0), (E.XA + 0.3, E.APSE_R - 0.5), (E.XA + E.APSE_R - 0.5, 2.0),
                  (E.X1 - 0.5, E.BARRIER_Y - 0.5)):
            self.assertFalse(self.walk.reached(*p), p)
        stepless = [c for c in self.c.colliders if not (len(c) > 4 and c[4] < E.APSE_FLOOR - 0.1 and c[0] >= E.PLATFORM_X - 1)]
        self.assertFalse(reachable(stepless, START, (E.XA + 2, 0), 0.3))
        opening = [(E.BARRIER_X - 0.1, E.BARRIER_X + 0.3, -E.BARRIER_GAP - 0.1, E.BARRIER_GAP + 0.1)]
        self.assertFalse(self.reach((E.BARRIER_X + 1.0, 0), extra=opening))
        self.assertTrue(self.reach((E.BARRIER_X + 1.0, 0)))

    def test_ambo_walk_round(self):
        ax, ay, pl, dp, _ = E.AMBO
        rise, tread = furnish.AMBO_STEP
        run = round(1.5 / rise) * tread
        x1 = ax + 2 * run + pl
        for p in ((ax - 0.5, ay + dp / 2), (x1 + 0.4, ay + dp / 2), ((ax + x1) / 2, ay - 0.6 - 0.45),
                  ((ax + x1) / 2, ay + dp + 0.5)):
            self.assertTrue(self.walk.reached(*p), p)

    def test_ambo_climbed(self):
        """Both flights lead up to the platform, which is walked on at its height between the
        parapets; the parapets and the projecting drum are not entered."""
        ax, ay, pl, dp, ht = E.AMBO
        rise, tread = furnish.AMBO_STEP
        run = round(ht / rise) * tread
        mid = ay + dp / 2
        self.assertEqual(self.walk.floors(ax + run + pl / 2, mid), {ht})
        for x in (ax + run + 0.3, ax + run + pl - 0.3):
            self.assertEqual(self.walk.floors(x, mid), {ht}, x)
        (f,) = self.walk.floors(ax + 2.5 * tread, mid)  # on the west flight, part way up
        self.assertGreater(f, 0.4)
        self.assertLess(f, ht)
        pt = furnish.AMBO_PARAPET[1]
        for y in (ay + pt / 2, ay + dp - pt / 2, ay - 0.3):
            self.assertFalse(self.walk.reached(ax + run + pl / 2, y), y)
        east_only = [c for c in self.c.colliders if not (len(c) > 4 and c[0] == ax and c[4] < ht)]
        self.assertTrue(reachable(east_only, START, (ax + run + pl / 2, mid), 0.3))

    def test_apse_walls_keep_player_out(self):
        inner, outer = E.apse_outlines()
        for x, y in self.walk.points_in(E.XA + 1e-9, E.XA + 7.5, -7.5, 7.5):
            if point_in_convex((x, y), outer):
                self.assertTrue(point_in_convex((x, y), inner), (x, y))
            else:
                self.assertGreaterEqual(dist_to_polyline((x, y), outer), 0.3, (x, y))

    # --- roofs ---

    def test_trusses_under_the_roof(self):
        """Every truss and rafter vertex lies at or below the roof's underside (and above the tie
        beams' foot); the aisle rafters under the lean-to."""
        n = 0
        for m in self.raw.meshes:
            if m.material != E.TIMBER:
                continue
            lo, hi = geom.bounds(m)
            if lo[2] >= E.TIE_Z0 - 1e-6 and abs(lo[1]) < E.Y_NW and hi[0] < E.X1 + 1e-6:
                n += 1
                for x, y, z in m.verts:
                    self.assertLessEqual(z, E.nave_roof_underside(abs(y)) + 1e-6, (x, y, z))
            elif E.Y_NW - 0.3 < abs(lo[1]) and hi[2] < E.AISLE_ROOF_HIGH and m.tag is None and hi[0] - lo[0] < 0.3:
                n += 1
                for x, y, z in m.verts:
                    self.assertLessEqual(z, E.aisle_roof_underside(abs(y)) + 1e-6, (x, y, z))
        self.assertGreaterEqual(n, (E.BAYS - 1) + 1 + 2 * (E.BAYS - 1))

    def test_walk_roofs_meet_in_valleys(self):
        """Neighbouring walk roofs share their valley edge: both planes give the same height there,
        and the outlines do not overlap."""
        o, p = E.walk_outlines(), E.walk_planes()

        def z(plane, q):
            return plane[0] * q[0] + plane[1] * q[1] + plane[2]

        def mirror(poly):
            return [(x, -y) for x, y in poly]

        for a, b in (("north", "east"), ("north", "west")):
            shared = [q for q in o[a] if any(math.dist(q, r) < 1e-6 for r in o[b])]
            self.assertGreaterEqual(len(shared), 2, (a, b))
            for q in shared:
                self.assertAlmostEqual(z(p[a], q), z(p[b], q), places=6)
        for poly in o.values():
            area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))
            self.assertGreater(abs(area), 1.0)
        # the colonnade axes are covered at the walk's low height, the outer walls at its high one
        self.assertAlmostEqual(z(p["north"], (E.CX, E.AY)), E.WALK_LOW)
        self.assertAlmostEqual(z(p["east"], (E.AX_E, 0)), E.WALK_LOW)
        self.assertAlmostEqual(z(p["west"], (E.AX_W, 0)), E.WALK_LOW)
        self.assertAlmostEqual(z(p["north"], (E.CX, E.Y_IN)), E.WALK_HIGH)
        self.assertTrue(point_in_convex((E.X_F - 0.1, 0.0), _ccw(o["east"])))
        self.assertFalse(point_in_convex((E.X_F - 0.1, E.Y_IN), _ccw(mirror(o["west"]))))

    def test_atrium_walls_under_the_walk_roofs(self):
        """Arcade and outer wall tops stay inside the roof slabs above them (under the top surface)."""
        p = E.walk_planes()
        top_n = E._arcade_top(E.S_N)
        for y in (E.AY - E.A_WALL_T / 2, E.AY + E.A_WALL_T / 2):
            self.assertLess(top_n, p["north"][1] * y + p["north"][2])
            self.assertGreater(top_n, p["north"][1] * y + p["north"][2] - E.ROOF_T - 0.05)
        crown = E.A_SPRING + (E.A_SPAN - E.A_IMPOST[2]) / 2
        self.assertLess(crown, top_n - 0.2)

    # --- surfaces ---

    def faces_at(self, pred):
        return [(m.material, m.tag) for m in self.c.meshes for i in range(len(m.faces)) if pred(m, i)]

    def test_brick_outside_plaster_inside(self):
        def face_on(y, zmin, zmax, axis=1):
            def pred(m, i):
                p = centroid(m, i)
                n = geom.face_normal(m, i)
                return (abs(p[axis] - y) < 1e-6 and zmin < p[2] < zmax and E.X0 + 1 < p[0] < E.X1 - 1
                        and abs(abs(n[axis]) - 1) < 1e-9 and m.material in (E.BRICK, E.PLASTER))
            return pred
        for s in (1, -1):
            self.assertEqual({mt for mt, _ in self.faces_at(face_on(s * E.NAVE_HALF, 8.5, 16))}, {E.PLASTER})
            self.assertEqual({mt for mt, _ in self.faces_at(face_on(s * E.Y_NW, E.AISLE_ROOF_HIGH + 0.1, 16))}, {E.BRICK})
            self.assertEqual({mt for mt, _ in self.faces_at(face_on(s * E.Y_AI, 2.7, 7))}, {E.PLASTER})
            self.assertEqual({mt for mt, _ in self.faces_at(face_on(s * E.Y_AO, 0.5, 7))}, {E.BRICK})

    def test_reveals_plaster_inside(self):
        """Window reveals: the clerestory's and the aisles' turn plaster (their faces run through the
        wall, centred at mid-thickness), those of the apse too."""
        def reveal(m, i):
            p = centroid(m, i)
            n = geom.face_normal(m, i)
            return (abs(n[1]) < 0.1 and abs(n[0]) > 0.9 and E.Y_AI < abs(p[1]) < E.Y_AO and 3.3 < p[2] < 5
                    and E.X0 < p[0] < E.X1 and m.material != E.TRANSENNA)
        mats = {mt for mt, _ in self.faces_at(reveal)}
        self.assertEqual(mats, {E.PLASTER})

    def test_apse_inside_faced_outside_brick(self):
        """Marble slabs to the window sills (F113), gold mosaic over them; brick outside."""
        inner, outer = E.apse_outlines()
        found = {"in": set(), "out": set()}
        for m in self.c.meshes:
            if m.material not in (E.BRICK, E.PLASTER, "mosaic_upper", "wall_marble") or geom.bounds(m)[0][0] < E.XA - 1e-6:
                continue
            for i in range(len(m.faces)):
                p = centroid(m, i)
                if abs(geom.face_normal(m, i)[2]) > 0.1 or not 0.5 < p[2] < 8:
                    continue
                r = math.hypot(p[0] - E.XA, p[1])
                if r < E.APSE_R + 0.01:
                    found["in"].add(m.material)
                    if m.material == "wall_marble":
                        self.assertLess(p[2], E.APSE_MARBLE_TOP + 1e-6)
                elif r > E.APSE_R + E.APSE_WALL_T - 0.2:
                    found["out"].add(m.material)
        self.assertEqual(found, {"in": {"mosaic_upper", "wall_marble"}, "out": {E.BRICK}})

    def test_dome_uv(self):
        """The half dome's mosaic is projected from the nave: u across, v up, both in 0..1."""
        (dome,) = [m for m in self.c.meshes if m.material == E.MOSAIC_APSE]
        for f, uv in zip(dome.faces, dome.uvs):
            for k, (u, v) in zip(f, uv):
                x, y, z = dome.verts[k]
                self.assertAlmostEqual(u, (y + E.APSE_R) / (2 * E.APSE_R))
                self.assertGreaterEqual(v, -1e-9)
                self.assertLessEqual(v, (E.APSE_R + E.DOME_T) / E.APSE_R + 1e-9)

    def test_arch_soffits_mosaic(self):
        """Every arch of both arcades has a patterned soffit (F117), the pattern's height across the wall."""
        x, y, w, h = E.ECU.REGIONS["soffit"]
        size = E.ECU.SIZE
        bays = set()
        for m in (m for m in self.c.meshes if m.material == "mosaic_upper"):
            for i, uv in enumerate(m.uvs):
                p = centroid(m, i)
                if abs(p[1]) > E.NAVE_HALF + 0.02 and p[0] < E.X1:
                    self.assertGreater(p[2], E.ARCADE_SPRING)
                    for u, v in uv:
                        self.assertTrue(x <= u * size[0] <= x + w and y <= (1 - v) * size[1] <= y + h)
                    bays.add((p[1] > 0, int((p[0] - E.X0) / E.BAY)))
        self.assertEqual(len(bays), 2 * E.BAYS)

    def test_upper_mosaics(self):
        """Robed men between the windows and scenes over them, upright, on both nave walls (Sant'Apollinare
        Nuovo: early-christian-textiles-mosaics.md F30, F37); none is cut by a window."""
        w, h, sill = E.CLERESTORY
        for side, wall in E._upper_walls().items():
            pics = [it for it in wall.items if it[5] is None]
            self.assertEqual(len(pics), 3 * E.BAYS - 2)
            for u0, u1, z0, z1, name, _ in pics:
                mid = abs((u0 + u1) / 2)
                near = min(abs(mid - (E.X0 + (k + 0.5) * E.BAY)) for k in range(E.BAYS))
                if name in E.ECU.SAINTS:
                    self.assertGreater(near - (u1 - u0) / 2, w / 2)
                else:
                    self.assertGreater(z0, sill + h - 1e-9)
                self.assertLess(z1, E.TIE_Z1)

    def test_grilles_in_the_openings(self):
        """Each transenna stands at the middle of its wall: the aisle ones at the aisle wall's
        mid-thickness, covering the window from below its sill to above its head."""
        aisle = [m for m in self.c.meshes if m.tag == "transenna"]
        self.assertEqual(len(aisle), 2 * E.BAYS)
        w, h, sill = E.AISLE_WIN
        for m in aisle:
            lo, hi = geom.bounds(m)
            self.assertAlmostEqual((abs(lo[1]) + abs(hi[1])) / 2, E.Y_AI + E.AISLE_WALL_T / 2)
            self.assertAlmostEqual(hi[1] - lo[1], E.GRILLE_T)
            self.assertLess(lo[2], sill)
            self.assertGreater(hi[2], sill + h)
            self.assertAlmostEqual(hi[0] - lo[0], w + 0.2)

    # --- integrity and budgets ---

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

    def test_split_preserves_faces(self):
        """The splits and the facing cut faces up but lose no surface."""
        area = [sum(geom.polygon_area([m.verts[k] for k in f]) for m in ms for f in m.faces) for ms in (self.raw.meshes, self.c.meshes)]
        self.assertAlmostEqual(area[0], area[1], delta=1e-4 * area[0])

    def test_triangle_budgets(self):
        total = sum(furnish.triangles(m) for m in self.c.meshes)
        self.assertLessEqual(total, TRIANGLES)
        furniture = sum(furnish.triangles(m) for m in self.raw.meshes if not furnish.measures_ambient(m.material))
        self.assertGreater(furniture, 2000)
        self.assertLessEqual(furniture, FURNITURE_TRIANGLES)

    def test_lamps(self):
        """Hanging lamps (flame-only lights) on the nave axis under the tie beams and one in the ciborium."""
        self.assertEqual(len(self.c.lamps), len(E.LAMP_BAYS) + 1)
        for x, y, z in self.c.lamps:
            self.assertAlmostEqual(y, 0.0)
            self.assertLess(z, 5.0)
        self.assertEqual(self.c.candles, [])

    def test_manifest_serialises(self):
        m = manifest(self.c)
        s = json.dumps(m)
        self.assertNotIn("NaN", s)
        self.assertEqual(m["id"], "early_christian")
        self.assertEqual(m["door"], {"x": 0, "z": 0, "width": E.DOOR_W})
        self.assertEqual(len(m["sideDoors"]), 2)
        self.assertEqual(m["windows"], [])
        self.assertEqual({q["id"] for q in m["quiz"]}, TAGS)
        self.assertEqual(len(m["lamps"]), len(E.LAMP_BAYS) + 1)

    def test_deterministic(self):
        self.assertEqual(json.dumps(manifest(E.build())), json.dumps(manifest(self.c)))


def _ccw(poly):
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))
    return list(poly) if area > 0 else list(reversed(poly))


if __name__ == "__main__":
    unittest.main()
