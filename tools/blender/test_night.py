"""Tests of the night's portal lanterns on every church. Run: python3 -I tools/blender/test_night.py"""
import importlib
import json
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import church  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CLEAR = 0.3  # nothing but the wall it hangs on comes this close to a flame
DIRS = [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)]


def night_periods():
    with open(os.path.join(ROOT, "src", "world", "periods.json")) as f:
        return [p["id"] for p in json.load(f)["periods"] if p.get("night")]


def triangles(c):
    out = []
    for m in c.meshes:
        for f in m.faces:
            for i in range(1, len(f) - 1):
                out.append((m.verts[f[0]], m.verts[f[i]], m.verts[f[i + 1]]))
    return np.array(out, float)


def ray(tris, origin, direction):
    """Distance along the unit direction to the nearest triangle, or inf (Moller-Trumbore)."""
    o, d = np.array(origin, float), np.array(direction, float)
    d = d / np.linalg.norm(d)
    a, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    p = np.cross(d, e2)
    det = (e1 * p).sum(1)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    t = o - a
    u = (t * p).sum(1) * inv
    q = np.cross(t, e1)
    v = (q * d).sum(1) * inv
    dist = (e2 * q).sum(1) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (dist > 1e-9)
    return float(dist[hit].min()) if hit.any() else float("inf")


class NightLanterns(unittest.TestCase):
    def test_every_night_church_has_lanterns_clear_of_its_walls(self):
        ids = night_periods()
        self.assertIn("romanesque", ids)
        for cid in ids:
            c = importlib.import_module("churches." + cid).build()
            with self.subTest(church=cid):
                self.assertTrue(c.night)
                self.assertGreaterEqual(len(c.lanterns), 2)
                self.assertEqual(len(c.lanterns) % 2, 0)
                tris = triangles(c)
                for (x, y, z, wall), (x2, y2, z2, wall2) in zip(c.lanterns[::2], c.lanterns[1::2]):
                    self.assertEqual((x, -y, z, wall), (x2, y2, z2, wall2))  # a pair, mirrored on the axis
                    self.assertGreater(abs(y), c.door[2] / 2 + 0.5)  # beside the doorway, not in it
                    self.assertGreater(z, 2.2)  # above head height
                for x, y, z, (wx, wy) in c.lanterns:
                    at = (x, y, z + 0.02)
                    self.assertAlmostEqual(ray(tris, at, (wx, wy, 0.0)), church.LANTERN_OFF, delta=0.03)
                    for d in DIRS:
                        if d != (wx, wy, 0):
                            self.assertGreater(ray(tris, at, d), CLEAR, (cid, at, d))
                man = church.manifest(c)
                self.assertEqual(len(man["lanterns"]), len(c.lanterns))
                self.assertIn("looks", man["night"])

    def test_no_night_without_the_period_flag(self):
        with open(os.path.join(ROOT, "src", "world", "periods.json")) as f:
            periods = json.load(f)["periods"]
        for p in periods:
            if not os.path.exists(os.path.join(ROOT, "models", p["id"], "manifest.json")):
                continue  # waits for its first full bake, which brings the night and the flag
            if "layout" in p and not p.get("night"):
                c = importlib.import_module("churches." + p["id"]).build()
                self.assertFalse(c.night, p["id"])


if __name__ == "__main__":
    unittest.main()
