"""Tests for tools/blender/lecterns.py and the built lecterns in models/lecterns/ (run with python3 -I)."""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import geom  # noqa: E402
import lecterns  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))


def load(path):
    with open(path) as f:
        return json.load(f)


OUT = os.path.join(ROOT, "models", "lecterns")
PERIODS = [p["id"] for p in load(os.path.join(ROOT, "src", "world", "periods.json"))["periods"] if p.get("layout")]
# open sheets (the cloths) and curved pieces split into triangles: no closed-volume check
SHEETS = {"lectern_braid"} | {m for m in lecterns.MATERIALS if m.startswith("lectern_cloth")}


class TestLecterns(unittest.TestCase):
    def test_every_built_period_has_a_design(self):
        self.assertEqual(sorted(PERIODS), sorted(lecterns.DESIGNS))

    def test_meshes_are_valid(self):
        for p in lecterns.DESIGNS:
            lec = lecterns.build(p)
            for i, m in enumerate(lec.meshes):
                self.assertIn(m.material, lecterns.MATERIALS, f"{p} mesh {i}")
                probs = [e for e in geom.mesh_problems(m) if "not planar" not in e]
                self.assertEqual(probs, [], f"{p} mesh {i} ({m.material})")
                if m.material not in SHEETS and m.tag != "open":  # "open": one face group of a split solid
                    self.assertGreater(geom.signed_volume(m), 0, f"{p} mesh {i} ({m.material}) is inside out")
                if m.uvs is not None:
                    self.assertEqual(len(m.uvs), len(m.faces))

    def test_desk_and_footprint(self):
        for p in lecterns.DESIGNS:
            lec = lecterns.build(p)
            x, y, z = lec.desk
            self.assertTrue(0.95 <= z <= 1.5, f"{p} desk at {z:.2f} m")  # the Gothic eagle's at 1.43, as the real ones
            self.assertTrue(0.3 <= lec.tilt <= 0.5, f"{p} tilt {lec.tilt:.2f}")
            along, across = lec.desk_size
            self.assertGreaterEqual(across, 0.52, f"{p}: an open book (2 x 0.25 m) needs the desk's width")
            self.assertGreaterEqual(along, 0.36, p)
            x0, x1, y0, y1 = lec.footprint
            self.assertTrue(x0 < x < x1 and y0 < y < y1, p)
            self.assertLess(max(x1 - x0, y1 - y0), 1.2, f"{p}: the footprint must stay a small collider")
            lo, hi = zip(*(geom.bounds(m) for m in lec.meshes))
            self.assertAlmostEqual(min(v[2] for v in lo), 0.0, places=6, msg=f"{p} stands on the ground")

    def test_built_lecterns_are_fresh(self):
        for p in lecterns.DESIGNS:
            path = os.path.join(OUT, f"{p}.json")
            self.assertTrue(os.path.exists(path) and os.path.exists(os.path.join(OUT, f"{p}.glb")), f"{p} not built")
            man = load(path)
            self.assertEqual(man["source"], lecterns.source_hash(p),
                             f"models/lecterns/{p} is stale: rebuild it (tools/blender/build_lectern.py, AGENTS.md)")
            want = lecterns.manifest(lecterns.build(p))
            for k in ("desk", "footprint"):
                self.assertEqual(man[k], want[k], f"{p} {k}")


if __name__ == "__main__":
    unittest.main()
