"""Tests for churches/baroque.py. Run: python3 -I tools/blender/test_baroque.py"""
import json
import math
import os
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import geom  # noqa: E402
from church import manifest  # noqa: E402
from churches import baroque as B  # noqa: E402
from reach import flood, reachable  # noqa: E402

TAGS = {
    "facade", "facade-columns", "portal", "volutes", "pediment",
    "pilasters", "entablature", "nave-vault", "lunette", "chapel", "side-altar", "gallery",
    "transept", "confessional", "pendentives", "dome",
    "communion-rail", "high-altar", "pulpit", "organ", "vault-painting", "dome-painting",
    # one per altarpiece canvas (altarpiece_layout.TAGS)
    "petronilla", "ignatius", "xavier", "entombment", "loreto", "jerome", "crucifixion-peter", "romuald",
    "processus",
}


def _tagged(c, tag):
    return [m for m in c.meshes if m.tag == tag]


def _face_points(m):
    for f in m.faces:
        pts = [m.verts[i] for i in f]
        yield tuple(sum(p[k] for p in pts) / len(pts) for k in range(3))


class BaroqueTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = B.build()
        cls.raw = B.compose()
        cls.walk = flood(cls.c.colliders, (-10, 0), 0.3)

    def test_identity(self):
        self.assertEqual(self.c.id, "baroque")
        self.assertEqual(self.c.era, 7)

    def test_quiz_tags(self):
        self.assertEqual(set(self.c.quiz), TAGS)
        for tag, boxes in self.c.quiz.items():
            self.assertGreater(len(boxes), 0, tag)

    def test_walkability(self):
        # Road -> nave -> crossing; the communion rail's gate leads into the sanctuary
        self.assertTrue(reachable(self.c.colliders, (-10, 0), (B.CX, 0), 0.3))
        self.assertTrue(reachable(self.c.colliders, (B.CX, 0), (B.ALTAR_X - 1.0, 0), 0.3))
        # Every chapel, both transept arms, the choir, and the nave beside the pulpit
        for i in range(B.N_CHAPELS):
            xc = i * B.BAY + B.CHAPEL_W / 2
            for s in (-1, 1):
                self.assertTrue(self.walk.reached(xc, s * 11.0), (i, s))
        for p in ((B.CX, 11.0), (B.CX, -11.0), (B.X_APSE - 2.0, 4.0), (B.PULPIT_C[0], -4.0)):
            self.assertTrue(self.walk.reached(*p), p)
        # The side doors lead into the first chapels
        for s in (-1, 1):
            self.assertTrue(reachable(self.c.colliders, (-10, s * B.SIDE_DOOR_Y), (2.5, s * 11.0), 0.3), s)
        self.assertEqual(list(self.walk.drops(1.0))[:3], [])

    def test_front_figures(self):
        """Four scanned figures on the front, each inside its frame, clear of the orders beside it and of the window."""
        self.assertEqual(sorted(self.c.sculpture), sorted(f[0] for f in B.FRONT_FIGURES))
        self.assertEqual(self.c.artwork[B.SCULPTURE], B.SCULPTURE_STONE)
        figures = [geom.bounds(m) for m in self.raw.meshes if m.material == B.SCULPTURE]
        self.assertEqual(len(figures), 4)
        for (name, y, xf, z, height), (lo, hi) in zip(B.FRONT_FIGURES, figures):
            self.assertAlmostEqual(hi[2] - lo[2], height, places=2)
            self.assertTrue(xf - 0.05 < hi[0] <= xf, name)
            self.assertAlmostEqual((lo[1] + hi[1]) / 2, y, places=2)
            half = (hi[1] - lo[1]) / 2 + 0.26
            free = (9.1 + 0.31, 13.1 - 0.31) if abs(y) > 9 else (B.WEST_WIN[0] / 2 + 0.55, 4.35 - 0.48)
            self.assertTrue(free[0] < abs(y) - half and abs(y) + half < free[1], (name, half))

    def test_belfry_stands_on_the_solid_pier(self):
        x, y = B.BELFRY
        h = B.BELFRY_HALF + 0.08
        self.assertTrue(B.X_CROSS1 < x - h and x + h < B.PIER_E1 and B.Y_WALL < y - h and y + h < B.CHAPEL_Y1)
        self.assertGreater(math.hypot(x - h - B.CX, y - h), B.DRUM_R + B.DRUM_T + 1.5)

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
        self.assertEqual(m["id"], "baroque")
        self.assertEqual(m["era"], 7)
        self.assertEqual(len(m["candles"]), 6)
        # flames without a live light: the sanctuary lamp, one in each of the six chapels, two candles on each of eight altars
        self.assertEqual(len(m["lamps"]), 1 + 6 + 2 * 8)
        # F23: high windows only (lunettes, transept ends, drum, choir, apse, west window), none in the chapels
        ids = [w["id"] for w in m["windows"]]
        self.assertEqual(len([i for i in ids if i.startswith("lunette-")]), 2 * B.N_CHAPELS)
        self.assertEqual(len([i for i in ids if i.startswith("drum-")]), B.DRUM_FACETS // 2)
        for w in m["windows"]:
            self.assertGreater(min(p[1] for p in w["corners"]) if "corners" in w else 9.0, 8.0, w["id"])

    def test_lunette_vault(self):
        # F16: a barrel vault cut by lunettes over each chapel bay, the window under each lunette
        self.assertAlmostEqual(B.lunette_z(B.CHAPEL_W / 2), B.LUN_RISE)
        self.assertEqual(B.lunette_z(B.CHAPEL_W + 1.5), 0.0)
        ww, sill, spring = B.LUN_WIN
        self.assertLess(spring + ww / 2, B.SPRING + B.LUN_RISE - 0.3)   # window crown under the lunette
        self.assertGreater(sill, B.ENT_Z1 + 0.3)                        # sill above the cornice
        vault = _tagged(self.raw, "nave-vault")
        self.assertEqual(len(vault), 1)
        lo, hi = geom.bounds(vault[0])
        self.assertAlmostEqual(hi[2], B.CROWN + B.VAULT_T, places=3)
        self.assertLess(lo[0], 0.0)
        self.assertGreater(hi[0], B.X_NAVE1 - B.ARCH_T)

    def test_chapels_and_galleries(self):
        # F13, F15: three chapels a side, arches well below the entablature, small galleries above
        aw, asp = B.CHAPEL_ARCH
        self.assertLess(asp + aw / 2, B.ENT_Z0 - 3.0)
        self.assertEqual(len(_tagged(self.raw, "gallery")), 2 * B.N_CHAPELS)
        for g in _tagged(self.raw, "gallery"):
            lo, hi = geom.bounds(g)
            self.assertGreater(lo[2], asp + aw / 2 + 0.3)
            self.assertLess(hi[2], B.ENT_Z0)
        # the chapel altars (stone and frontal each); their canvases carry the paintings' own tags
        self.assertEqual(len(_tagged(self.raw, "side-altar")), 2 * 2 * B.N_CHAPELS)
        for m in _tagged(self.raw, "side-altar"):
            self.assertLess(geom.bounds(m)[1][2], B.CHAPEL_STEP + 1.05)

    def test_entablature_breaks_forward_only_at_the_crossing(self):
        # F14: the only blocks breaking forward of the nave cornice stand on the last wall-pillars
        deep = [m for m in self.raw.meshes if m.material == B.PLASTER
                and abs(geom.bounds(m)[0][2] - (B.ENT_Z0 + 1.35)) < 1e-6
                and abs(geom.bounds(m)[1][2] - (B.ENT_Z1 + 0.01)) < 1e-6]
        self.assertEqual(len(deep), 2)
        for m in deep:
            lo, hi = geom.bounds(m)
            self.assertGreater(lo[0], (B.N_CHAPELS - 1) * B.BAY + B.CHAPEL_W - 1.0)

    def test_dome_on_drum(self):
        drum = [w for w in manifest(self.c)["windows"] if w["id"].startswith("drum-")]
        self.assertEqual(len(drum), 8)
        # The drum is plastered inside and stone outside
        n_in = n_out = 0
        for m in self.c.meshes:
            if m.material not in (B.PLASTER, B.FACADE) or m.tag != "dome":
                continue
            for x, y, z in _face_points(m):
                if not (B.DRUM_Z0 + 0.1 < z < B.DRUM_Z1 - 0.6):
                    continue
                r = math.hypot(x - B.CX, y)
                if r > B.DRUM_R + B.DRUM_T + 0.2:
                    continue
                if r > B.DRUM_R / math.cos(math.pi / B.DRUM_FACETS) + B.DRUM_T * 0.5:
                    n_out += 1
                    self.assertEqual(m.material, B.FACADE, (x, y, z))
                elif r < B.DRUM_R + 0.05:
                    n_in += 1
                    self.assertEqual(m.material, B.PLASTER, (x, y, z))
        self.assertGreater(n_in, 50)
        self.assertGreater(n_out, 50)

    def test_brick_outside_plaster_inside(self):
        # F36: plain brick flanks; every brick face inside a room is plastered
        inside = B._inside([b for b in self.c.interiors if b is not B.DRUM_BOX and b not in B.ARCH_BOXES],
                           [w for w in self.c.windows if not w.id.startswith("west")])
        for m in self.c.meshes:
            if m.material != B.BRICK:
                continue
            for p in _face_points(m):
                self.assertFalse(inside(p), (m.tag, p))

    def test_apse_brick_outside(self):
        # The apse's outer faces stay brick (its room is a polygon, not the bounding box)
        for m in self.c.meshes:
            if m.material != B.PLASTER:
                continue
            for x, y, z in _face_points(m):
                if x > B.X_APSE + 0.1 and z > 1.0:
                    self.assertLess(math.hypot(x - B.X_APSE, y), B.APSE_R + 0.6, (m.tag, x, y, z))

    def test_sanctuary_furnishings(self):
        # F4, F39: communion rail across the crossing, tabernacle on the high altar against its retable
        rail = _tagged(self.raw, "communion-rail")
        self.assertEqual(len(rail), 2)
        for m in rail:
            lo, hi = geom.bounds(m)
            self.assertGreaterEqual(lo[0], B.X_NAVE1)
            self.assertLessEqual(hi[0], B.X_CROSS1)
        alt = _tagged(self.raw, "high-altar")
        self.assertTrue(alt)
        xs = [geom.bounds(m)[1][0] for m in alt]
        self.assertLess(max(xs), B.X_APSE + B.APSE_R)

    def test_pulpit_and_confessionals(self):
        # F42: a pulpit with a sounding board on a nave pier; F43: confessionals
        parts = _tagged(self.raw, "pulpit")
        self.assertEqual(len(parts), 2)
        lo = min(geom.bounds(p)[0][1] for p in parts)
        hi = max(geom.bounds(p)[1][1] for p in parts)
        self.assertGreaterEqual(hi, B.NAVE_HALF - 0.30)      # north: reaches back to the pier's pilasters
        self.assertGreater(lo, 2.0)                          # leaves the nave open
        self.assertEqual(len(_tagged(self.raw, "confessional")), 2)

    def test_relief_colliders_stop_at_wall_faces(self):
        xf = -B.FACADE_T
        fx0 = xf - B.FRONT_D
        for c in self.c.colliders:
            if len(c) != 4 or c[0] >= fx0 or c[1] < fx0 - 1.2:
                continue
            self.assertIn(c[1], (xf, fx0), c)
            self.assertGreater(c[0], c[1] - 1.0, c)
        # Nave pilasters: from the wall face 0.42 m into the nave
        nave = [c for c in self.c.colliders if len(c) == 4 and c[3] == B.NAVE_HALF and c[2] == B.NAVE_HALF - 0.42 and c[1] < B.X_NAVE1]
        self.assertEqual(len(nave), 2 * B.N_CHAPELS)

    def test_dome_and_pendentive_paintings(self):
        """Paradise has the altar side (Christ) at the bottom of its region and the south on the right; every pendentive
        fills its own region, its foot at the bottom."""
        V = B.BV.VAULT

        def spots(m, name):
            """(vertex, s, t) of the vertices whose uv lies in the region."""
            x, y, w, h = V.regions[name]
            for f, uv in zip(m.faces, m.uvs):
                for k, (u, v) in zip(f, uv):
                    s, t = (u * V.size[0] - x) / w, 1 - ((1 - v) * V.size[1] - y) / h
                    if 0 <= s <= 1 and 0 <= t <= 1:
                        yield m.verts[k], s, t
        dome, = [m for m in self.c.meshes if m.tag == "dome-painting"]
        got = list(spots(dome, "dome"))
        self.assertGreater(len(got), 1000)
        for p, s, t in got:
            self.assertLess(math.hypot(s - 0.5, t - 0.5), 0.5)
            self.assertGreaterEqual((s - 0.5) * -p[1], -1e-6)
            self.assertGreaterEqual((t - 0.5) * -(p[0] - B.CX), -1e-6)
        pend = [m for m in self.c.meshes if m.tag == "pendentives" and m.material == V.material]
        self.assertEqual(len(pend), 4)
        for k, m in enumerate(pend):
            got = list(spots(m, f"pendentive_{k}"))
            self.assertLess(min(s for _, s, _ in got), 0.02)
            self.assertGreater(max(s for _, s, _ in got), 0.98)
            low, high = min(p[2] for p, _, _ in got), max(p[2] for p, _, _ in got)
            for p, _, t in got:
                self.assertAlmostEqual(t, (p[2] - low) / (high - low), delta=0.02)

    def test_altarpieces(self):
        """Nine canvases, one per slot, each a box whose front face maps its painting's atlas rectangle at
        the painting's proportions; every other face maps one point."""
        AP = B.AP
        canvases = [m for m in self.c.meshes if m.material == B.CANVAS]
        self.assertEqual(len(canvases), len(AP.SLOTS))
        self.assertEqual(set(AP.TAGS), set(AP.SLOTS))
        self.assertEqual(self.c.artwork, {B.CANVAS: AP.IMAGE, B.SCULPTURE: B.SCULPTURE_STONE, B.BV.VAULT.material: B.BV.VAULT.image})
        rects = {AP.uv_rect(slot) for slot in AP.SLOTS}
        self.assertEqual(len(rects), len(AP.SLOTS))
        seen = set()
        for m in canvases:
            front = [(f, uv) for f, uv in zip(m.faces, m.uvs) if len({tuple(u) for u in uv}) > 1]
            self.assertEqual(len(front), 1)
            f, uv = front[0]
            us, vs = [u for u, _ in uv], [v for _, v in uv]
            rect = (min(us), min(vs), max(us), max(vs))
            match = [r for r in rects if all(abs(a - b) < 1e-9 for a, b in zip(r, rect))]
            self.assertEqual(len(match), 1, rect)
            seen.add(match[0])
            pts = [m.verts[k] for k in f]
            ext = [max(p[k] for p in pts) - min(p[k] for p in pts) for k in range(3)]
            width, height = max(ext[0], ext[1]), ext[2]
            slot = next(s for s in AP.SLOTS if AP.uv_rect(s) == match[0])
            self.assertEqual(m.tag, AP.TAGS[slot])
            self.assertAlmostEqual(width, AP.canvas(slot)[0], places=6)
            self.assertAlmostEqual(height, AP.canvas(slot)[1], places=6)
            # every other face maps a single point (no texels of the painting on the sides)
            for f2, uv2 in zip(m.faces, m.uvs):
                if f2 is not f:
                    self.assertEqual(len({tuple(u) for u in uv2}), 1)
        self.assertEqual(seen, rects)

    def test_canvases_fit_their_retables(self):
        AP = B.AP
        for slot, (_, (h, w_max)) in AP.SLOTS.items():
            w, hh = AP.canvas(slot)
            self.assertLessEqual(w, w_max + 1e-9, slot)
            self.assertLessEqual(hh, h + 1e-9, slot)

    def test_deterministic(self):
        self.assertEqual(json.dumps(manifest(B.build())), json.dumps(manifest(self.c)))


    def test_walkable_rooms_are_indoors(self):
        # eye points the exposure must count as inside (src/sim/exposure.js reads the interiors; a
        # spot in no box is lit as out of doors, 2026-12-13); the glass light uses 24 boxes at most
        def indoors(p):
            return any(all(lo[k] <= p[k] <= hi[k] for k in range(3)) for lo, hi in self.c.interiors)
        self.assertLessEqual(len(self.c.interiors), 24)
        for i in range(B.N_CHAPELS):
            for s in (1, -1):  # under each chapel arch, through the nave wall
                self.assertTrue(indoors((i * B.BAY + B.CHAPEL_W / 2, s * (B.NAVE_HALF + B.Y_WALL) / 2, 1.82)), (i, s))


class TestChapels(unittest.TestCase):
    def test_chapel_floors_do_not_lie_in_the_nave_walls_plane(self):
        # the slab's front beside the arch once shared the plane y = 8 with the wall: black specks
        for m in B.compose().meshes:
            (x0, y0, _), (x1, y1, z1) = B.ch.bounds(m)
            if m.material == B.FLOOR_SANCT and x1 <= B.X_NAVE1:
                self.assertFalse(any(abs(abs(y) - B.NAVE_HALF) < 1e-6 for y in (y0, y1)))

    def test_marble_facing_leaves_the_west_doors_free(self):
        door = (B.SIDE_DOOR_Y - B.PORTAL_SIDE[0] / 2, B.SIDE_DOOR_Y + B.PORTAL_SIDE[0] / 2)
        for m in B.compose().meshes:
            (x0, y0, z0), (x1, y1, _) = B.ch.bounds(m)
            if m.material in (B.REVET, B.MARBLE, B.RED) and -0.06 < x0 and x1 < 0.2 and y0 > B.Y_WALL - 0.1 and z0 < 4.4:
                self.assertTrue(y1 <= door[0] or y0 >= door[1], (y0, y1))


class TestOrgans(unittest.TestCase):
    def test_organs_face_the_arm_with_their_backs_in_the_wall(self):
        organs = _tagged(B.compose(), "organ")
        self.assertEqual(len(organs), 2)
        for m in organs:
            xs = [p[0] for p in m.verts]
            self.assertLess(max(xs), B.X_CROSS1 - 0.3)  # the pipes stand in front of the case, not behind it


if __name__ == "__main__":
    unittest.main()
