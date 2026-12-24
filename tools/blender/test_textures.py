"""Tests for textures.py (needs numpy; skipped without it). Run: python3 -I tools/blender/test_textures.py"""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import numpy as np
    import textures
except ImportError:  # textures.py runs in Blender's Python; system Python may lack numpy
    np = textures = None
try:
    import PIL  # noqa: F401  (reads the CC0 scans in system Python)
    import scanload
    if textures is not None:
        textures.SCAN_LOADER = scanload.pil_loader
except ImportError:
    scanload = None

# sha256 (first 16 hex) of the procedural textures before the CC0 scans, at 256 px (commit 60ee47f)
FROZEN_NO_SCAN = {"ashlar": "3fbe867681792323", "flagstones": "f738f413e4220ac4", "roof": "31e634963a9d808d",
                  "brick": "489437fc2e7d6ba1"}

NEW = ("wood_furniture", "frontal_romanesque", "frontal_gothic", "metal_brass", "cloth_linen")


def planks_before_furnishings(seed, size=512):
    """textures.planks as it was before the furnishing arguments (boards, tone, gap) were added,
    frozen here so the `wood_door` texture is proved unchanged."""
    rng = np.random.default_rng(seed)
    n = 8
    u = (np.arange(size, dtype=np.float32) + 0.5) / size
    k = np.floor(u * n).astype(int)
    pu = (u * n) % 1.0
    tint = rng.uniform(-0.1, 0.1, n).astype(np.float32)[k][None, :]
    g = textures.tile_noise(rng, size, 4, 4)
    g2 = textures.tile_noise(rng, size, 32, 3)
    grain = 0.5 * g + 0.5 * g2[:, (np.arange(size) * 4) % size]
    base = textures._rgb((112, 76, 46))
    color = base[None, None, :] * (1.0 + tint + 0.25 * (grain - 0.5))[..., None]
    gap = (np.minimum(pu, 1 - pu) * size / n < 2.5)[None, :] * np.ones((size, 1), bool)
    color[gap] = textures._rgb((40, 28, 20))
    height = np.where(gap, 0.1, 0.6 + 0.2 * grain)
    return textures._pack(color, height)


def seam_and_interior(a, axis):
    """Mean absolute step across the wrap-around seam, and per interior row/column steps, along `axis`
    (1 = u, across columns; 0 = v, across rows)."""
    steps = np.abs(np.diff(a, axis=axis)).mean(axis=tuple(i for i in range(a.ndim) if i != axis))
    first = np.take(a, 0, axis=axis)
    last = np.take(a, -1, axis=axis)
    return float(np.abs(first - last).mean()), steps


@unittest.skipIf(np is None or scanload is None, "numpy or Pillow not available")
class TestTextures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.made = {}
        for name in NEW + ("wood_door",):
            gen, kw, strength, rough = textures.recipe(name)
            cls.made[name] = gen(**kw)

    def test_wood_door_unchanged(self):
        """Without its scan the door's planks are the texture they were before (the scan only adds grain)."""
        gen, kw, _, _ = textures.recipe("wood_door")
        self.assertEqual(kw, {"seed": 18, "size": 512, "scan": "old_planks_02", "highpass": 8})
        want = planks_before_furnishings(18, 512)
        self.assertEqual(textures.planks(18, 512).tobytes(), want.tobytes())

    def test_recipes(self):
        for name in NEW:
            gen, kw, strength, rough = textures.recipe(name)
            self.assertGreater(strength, 0, name)
            self.assertTrue(0 < rough <= 1, name)
        self.assertEqual(textures.recipe("metal_brass")[3], 0.35)
        self.assertEqual(textures.recipe("wood_furniture")[1]["boards"], 4)
        sizes = {n: textures.recipe(n)[1]["size"] for n in NEW}
        self.assertEqual(sizes, {"wood_furniture": 512, "frontal_romanesque": 512, "frontal_gothic": 512,
                                 "metal_brass": 256, "cloth_linen": 256})
        seeds = [kw["seed"] for _, kw, _, _ in textures.RECIPES.values()]
        self.assertEqual(len(seeds), len(set(seeds)), "recipe seeds repeat")

    def test_shape_and_range(self):
        for name, a in self.made.items():
            size = textures.recipe(name)[1]["size"]
            self.assertEqual(a.shape, (size, size, 4), name)
            self.assertEqual(a.dtype, np.float32, name)
            self.assertGreaterEqual(float(a.min()), 0.0, name)
            self.assertLessEqual(float(a.max()), 1.0, name)

    def test_tiles(self):
        """The wrap-around step (last to first column, last to first row) is no larger than the
        largest step inside the texture, colour and height alike."""
        for name, a in self.made.items():
            for axis in (0, 1):
                seam, steps = seam_and_interior(a, axis)
                with self.subTest(name=name, axis=axis):
                    self.assertLessEqual(seam, float(steps.max()) + 1e-6)
                    self.assertLessEqual(seam, 4 * float(steps.mean()) + 1e-6)

    def test_planks_arguments(self):
        a = self.made["wood_furniture"]
        # 4 boards per tile: dark gaps at u = 0, 1/4, 1/2, 3/4 (columns at the board edges)
        col = a[..., :3].mean(axis=(0, 2))
        dark = col < 0.5 * float(np.median(col))
        edges = [0, 128, 256, 384]
        for e in edges:
            self.assertTrue(dark[e] or dark[e - 1], e)
        self.assertEqual(int(dark.sum()), 4 * 2)  # 1.5 px either side of each joint: 2 columns
        # its own tone, not the door's (lighter than the door since the preview showed the stalls near
        # black at the interior exposure)
        self.assertGreater(abs(float(a[..., :3].mean()) - float(self.made["wood_door"][..., :3].mean())), 0.02)

    # Expected (field, motif, accent) shares of a cell from the diaper geometry (cell side 1).
    # lozenge: |du| + |dv| < r has area 2 r^2; motif ring 0.30..0.44, accent centre < 0.12 and the
    # four corner pieces beyond 0.88 (one lozenge of r 0.12 in all).
    # roundel: d (in half cells) < R is a disc of area pi R^2 / 4; motif rings 0.60..0.78 and
    # 0.22..0.48, accent centre < 0.22, and an accent band 0.04 either side of each cell row edge.
    _loz_motif = 2 * (0.44 ** 2 - 0.30 ** 2)
    _loz_accent = 2 * 2 * 0.12 ** 2
    _rnd_motif = (math.pi / 4) * (0.78 ** 2 - 0.60 ** 2 + 0.48 ** 2 - 0.22 ** 2)
    _rnd_accent = (math.pi / 4) * 0.22 ** 2 + 0.08
    areas = {
        "lozenge": (1 - _loz_motif - _loz_accent, _loz_motif, _loz_accent),
        "roundel": (1 - _rnd_motif - _rnd_accent, _rnd_motif, _rnd_accent),
    }

    def test_diaper_palettes(self):
        """Each palette colour covers the area the diaper geometry gives it."""
        for name in ("frontal_romanesque", "frontal_gothic"):
            kw = textures.recipe(name)[1]
            rgb = self.made[name][..., :3].reshape(-1, 3)
            dists = {k: np.linalg.norm(rgb - np.array(kw[k]) / 255.0, axis=1) for k in ("field", "motif", "accent")}
            nearest = np.argmin(np.stack([dists["field"], dists["motif"], dists["accent"]]), axis=0)
            share = np.bincount(nearest, minlength=3) / len(nearest)
            want = self.areas[kw["shape"]]
            with self.subTest(name):
                for i in range(3):
                    self.assertAlmostEqual(share[i], want[i], delta=0.02, msg=("field", "motif", "accent")[i])
                self.assertGreaterEqual(share[2], 0.03)
        with self.assertRaises(ValueError):
            textures.diaper(1, size=64, shape="star")


EC = ("brick_early_christian", "plaster_early_christian", "marble_column", "marble_revetment", "floor_sectile", "floor_marble",
      "mosaic_apse", "mosaic_gold", "timber_early_christian", "transenna")


def plaster_before_early_christian(seed, size=1024, courses=4):
    """textures.plaster as it was before the `joints` and `tone` arguments, frozen here so the
    `plaster_romanesque` texture is proved unchanged."""
    rng = np.random.default_rng(seed)
    base = textures._rgb((228, 214, 184))
    ochre = textures._rgb((168, 72, 42))
    mott = textures.tile_noise(rng, size, 8, 5)
    fine = textures.tile_noise(rng, size, 96, 2)
    color = base[None, None, :] * (1.0 + 0.07 * (mott - 0.5) + 0.03 * (fine - 0.5))[..., None]
    ch = size // courses
    bl = size // 2
    y = np.arange(size, dtype=np.float32)[:, None]
    x = np.arange(size, dtype=np.float32)[None, :]
    course = np.floor(y / ch)
    xs = (x + (course % 2) * (bl / 2)) % size

    def near(v, step):
        r = v % step
        return np.minimum(r, step - r)

    def double(d):
        return ((d >= 2) & (d < 5)).astype(np.float32)

    lines = np.maximum(double(near(y, ch) * np.ones_like(x)), double(near(xs, bl)))
    fade = 0.75 + 0.25 * textures.tile_noise(rng, size, 32, 3)
    a = (lines * fade)[..., None]
    color = color * (1 - a) + ochre * a
    height = 0.5 + 0.12 * mott + 0.05 * fine
    return textures._pack(color, height)


@unittest.skipIf(np is None or scanload is None, "numpy or Pillow not available")
class TestEarlyChristianTextures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.made = {}
        for name in EC:
            gen, kw, strength, rough = textures.recipe(name)
            cls.made[name] = gen(**kw)

    def test_plaster_romanesque_unchanged(self):
        """Without its scan the painted plaster is the texture it was before."""
        gen, kw, _, _ = textures.recipe("plaster_romanesque")
        kw = {k: v for k, v in kw.items() if k != "scan"}
        # the recipe's own blocks are 0.67 by 0.33 m since 2026-12-22 (medieval-wall-colour.md F11, F14); the
        # generator with the old block size is still the old texture
        self.assertEqual((kw.pop("courses"), kw.pop("cols")), (6, 3))
        self.assertEqual(gen(**kw).tobytes(), plaster_before_early_christian(**kw).tobytes())

    def test_plain_plaster_has_no_painted_joints(self):
        a = self.made["plaster_early_christian"][..., :3]
        ochre = np.array([168, 72, 42]) / 255.0
        self.assertGreater(float(np.linalg.norm(a - ochre, axis=-1).min()), 0.3)

    def test_shape_range_and_recipes(self):
        for name, a in self.made.items():
            gen, kw, strength, rough = textures.recipe(name)
            self.assertEqual(a.shape, (kw["size"], kw["size"], 4), name)
            self.assertEqual(a.dtype, np.float32, name)
            self.assertGreaterEqual(float(a.min()), 0.0, name)
            self.assertLessEqual(float(a.max()), 1.0, name)
            self.assertGreater(strength, 0, name)
            self.assertTrue(0 < rough <= 1, name)

    def test_tiles(self):
        """As TestTextures.test_tiles, for every recipe but the ones drawn once over a surface."""
        self.assertEqual(textures.NOT_TILED, {"mosaic_apse"})
        for name, a in self.made.items():
            if name in textures.NOT_TILED:
                continue
            for axis in (0, 1):
                seam, steps = seam_and_interior(a, axis)
                with self.subTest(name=name, axis=axis):
                    self.assertLessEqual(seam, float(steps.max()) + 1e-6)
                    self.assertLessEqual(seam, 4 * float(steps.mean()) + 1e-6)

    def test_apse_mosaic_cross_and_stars(self):
        """Blue ground, gold cross on the axis (u = 0.5) in a medallion, gold stars elsewhere; the
        crossing itself plain gold (no figure)."""
        a = self.made["mosaic_apse"][..., :3]
        size = a.shape[0]
        gold = np.array([206, 166, 74]) / 255.0
        blue = np.array([30, 46, 112]) / 255.0

        def near(c, rgb, tol=0.12):
            return float(np.linalg.norm(c - rgb)) < tol * 2

        centre_row = int(0.52 * size)  # the arms cross about 0.52 r above the springing
        self.assertTrue(near(a[centre_row, size // 2], gold))
        corner = a[int(0.05 * size):int(0.3 * size), :int(0.15 * size)].reshape(-1, 3)
        self.assertTrue(near(np.median(corner, axis=0), blue))  # the ground, away from the medallion
        share_gold = float((np.linalg.norm(a - gold, axis=-1) < 0.25).mean())
        self.assertGreater(share_gold, 0.03)
        self.assertLess(share_gold, 0.3)


@unittest.skipIf(np is None or scanload is None, "numpy or Pillow not available")
class TestScans(unittest.TestCase):
    """CC0 scan grain (assets/cc0): only grain inside our patterns, never the pattern itself."""

    SCANNED = sorted(n for n, (_, kw, _, _) in textures.RECIPES.items() if "scan" in kw) if textures else []

    def test_every_scan_is_locked_and_cc0(self):
        import cc0
        lock = cc0.load_lock()
        self.assertEqual(cc0.verify(lock), [])
        used = {textures.RECIPES[n][1]["scan"] for n in self.SCANNED}
        self.assertTrue(used <= set(lock["assets"]), used - set(lock["assets"]))  # noqa
        scans = {n for n, a in lock["assets"].items() if a.get("kind") != "image"}
        self.assertEqual(scans, used, "a locked scan is not used by any recipe")

    def test_scanned_recipes_shape_range_and_tiling(self):
        for name in self.SCANNED:
            gen, kw, _, _ = textures.recipe(name)
            a = gen(**kw)
            with self.subTest(name=name):
                self.assertEqual(a.shape, (kw["size"], kw["size"], 4))
                self.assertGreaterEqual(float(a.min()), 0.0)
                self.assertLessEqual(float(a.max()), 1.0)
                for axis in (0, 1):  # the wrap is no worse than an edge inside (a roof tile's edge is one)
                    seam, steps = seam_and_interior(a, axis)
                    self.assertLessEqual(seam, 1.05 * float(steps.max()) + 1e-6)

    def test_scan_keeps_the_pattern(self):
        """Joints stay where they were: the scan changes the block faces, not the mortar layout."""
        plain = textures.ashlar(11, 512, "sandstone")
        grain = textures.ashlar(11, 512, "sandstone", scan="worn_rock_natural_01")
        rng = np.random.default_rng(11)
        joint = plain[..., 3] < 0.25  # recessed joints
        self.assertTrue(np.allclose(plain[..., 3][joint], grain[..., 3][joint]))
        self.assertGreater(float(np.abs(plain[..., :3] - grain[..., :3])[~joint].mean()), 0.005)

    def test_without_scan_unchanged(self):
        """scan=None gives the committed procedural textures (frozen as sha256 of their bytes)."""
        import hashlib
        made = {"ashlar": textures.ashlar(11, 256), "flagstones": textures.flagstones(15, 256),
                "roof": textures.roof(16, 256), "brick": textures.brick(31, 256)}
        got = {k: hashlib.sha256(v.tobytes()).hexdigest()[:16] for k, v in made.items()}
        self.assertEqual(got, FROZEN_NO_SCAN)

    def test_blocks_differ(self):
        """Each block samples the scan at its own offset, so two equal blocks never repeat a patch."""
        rng = np.random.default_rng(3)
        label = np.zeros((256, 256), np.int32)
        label[:, 128:] = 1
        c = np.full((256, 256, 3), 0.5, np.float32)
        h = np.full((256, 256), 0.5, np.float32)
        col, _ = textures.apply_scan(c, h, "worn_rock_natural_01", rng, label)
        self.assertFalse(np.allclose(col[:, :128], col[:, 128:]))


if __name__ == "__main__":
    unittest.main()
