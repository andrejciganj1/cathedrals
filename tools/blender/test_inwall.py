"""Nobody can step into a wall: every reachable eye position is outside the solids (inwall.py)."""
import importlib
import math
import os
import sys
import unittest
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import church  # noqa: E402
import inwall  # noqa: E402
import kit  # noqa: E402
import recollide  # noqa: E402
from test_models_fresh import IDS  # noqa: E402

NEAR = 0.17  # m: about the camera's near plane at the picture's corner
CLEAR = ("neoclassical", "baroque")  # churches also held to that distance


def places(cid):
    c = importlib.import_module(f"churches.{cid}").build()
    offsets = [(0.0, 0.0)]
    if cid in CLEAR:
        offsets += [(NEAR * math.cos(k * math.pi / 4), NEAR * math.sin(k * math.pi / 4)) for k in range(8)]
    return inwall.groups(inwall.eyes_in_walls(c.meshes, c.colliders, offsets=offsets))


class EyesOutsideWalls(unittest.TestCase):
    def test_a_solid_is_found(self):
        box = kit.box(0, 2, -1, 1, 0, 3, "stone")
        self.assertTrue(inwall.eyes_in_walls([box], [(5, 6, -1, 1)]))
        self.assertEqual(inwall.eyes_in_walls([box], [(0, 2, -1, 1)]), [])

    def test_no_eye_in_a_wall(self):
        with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as ex:
            for cid, bad in zip(IDS, ex.map(places, IDS)):
                with self.subTest(church=cid):
                    self.assertEqual(bad, [])


class Recollide(unittest.TestCase):
    def test_only_colliders(self):
        old = {"id": "x", "colliders": [1], "bounds": 5}
        built = {**old, "source": church.source_hash(old), "lightmaps": 7}
        new = {**old, "colliders": [2]}
        self.assertEqual(recollide.recollide(built, new), {**new, "source": church.source_hash(new), "lightmaps": 7})
        with self.assertRaises(ValueError):
            recollide.recollide(built, {**new, "bounds": 6})


if __name__ == "__main__":
    unittest.main()
