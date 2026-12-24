"""Tests for smoothing.py: the fast version against the plain first one, kept here as the reference.
Run: python3 -I tools/blender/test_smoothing.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import numpy as np
    import smoothing
except ImportError:
    np = smoothing = None

TOL = 1e-6  # allowed difference relative to the map's brightest texel (measured: none at all)


def _shift(a, s, axis):
    """a shifted by s (+1 or -1) along axis, zero-filled: no wraparound at the map border."""
    out = np.zeros_like(a)
    src = [slice(None)] * a.ndim
    dst = [slice(None)] * a.ndim
    if s > 0:
        src[axis], dst[axis] = slice(0, -s), slice(s, None)
    else:
        src[axis], dst[axis] = slice(-s, None), slice(0, s)
    out[tuple(dst)] = a[tuple(src)]
    return out


def ref_diffuse(v, mask, steps):
    v = np.where(mask[..., None], v, 0.0).astype(np.float32)
    mf = mask.astype(np.float32)
    for _ in range(steps):
        acc = v.copy()
        cnt = mf.copy()
        for axis, shift in ((0, 1), (0, -1), (1, 1), (1, -1)):
            nm = _shift(mf, shift, axis) * mf
            acc += _shift(v, shift, axis) * nm[..., None]
            cnt += nm
        v = np.where(mask[..., None], acc / np.maximum(cnt, 1.0)[..., None], 0.0).astype(np.float32)
    return v


def ref_smooth(irr, mask):
    local = ref_diffuse(irr, mask, smoothing.FIREFLY_STEPS)
    clamped = np.minimum(irr, smoothing.FIREFLY_FACTOR * local + 1e-7)
    return ref_diffuse(clamped, mask, smoothing.SMOOTH_STEPS)


def ref_dilate(irr, mask, steps=4):
    out = irr.copy()
    mask = mask.copy()
    for _ in range(steps):
        acc = np.zeros_like(out)
        cnt = np.zeros(mask.shape, np.float32)
        for axis, shift in ((0, 1), (0, -1), (1, 1), (1, -1)):
            m = _shift(mask, shift, axis)
            acc += _shift(out, shift, axis) * m[..., None]
            cnt += m
        grow = (~mask) & (cnt > 0)
        if not grow.any():
            break
        out[grow] = acc[grow] / cnt[grow][:, None]
        mask = mask | grow
    return out


def cases():
    """(name, irradiance, mask): sizes around the row blocks, odd and one-texel maps, islands at the border."""
    rng = np.random.default_rng(3)
    for h, w in ((1, 1), (1, 9), (9, 1), (31, 32), (33, 47), (64, 64), (97, 130)):
        v = rng.random((h, w, 3), np.float32) ** 8 * 50  # a few fireflies
        islands = np.zeros((h, w), bool)
        for _ in range(12):
            y, x = rng.integers(0, h), rng.integers(0, w)
            islands[y:y + rng.integers(1, 20), x:x + rng.integers(1, 20)] = True
        for name, m in (("full", np.ones((h, w), bool)), ("empty", np.zeros((h, w), bool)),
                        ("islands", islands), ("specks", rng.random((h, w)) < 0.3)):
            yield f"{name} {h}x{w}", v, m
    v = np.zeros((40, 40, 3), np.float32)  # a lit island beside a black one
    m = np.zeros((40, 40), bool)
    m[2:12, 2:12] = m[14:39, 0:40] = True
    v[2:12, 2:12] = 1e-4
    yield "black island", v, m


@unittest.skipIf(np is None, "numpy not available")
class TestSmoothing(unittest.TestCase):
    def same(self, new, ref, name):
        self.assertEqual((new.shape, new.dtype), (ref.shape, ref.dtype), name)
        self.assertTrue(new.flags.c_contiguous, name)
        self.assertLessEqual(float(np.abs(new - ref).max()), TOL * max(float(ref.max()), 1e-3), name)

    def test_smooth_equals_the_plain_version(self):
        for name, v, m in cases():
            with self.subTest(name):
                before = v.copy()
                self.same(smoothing.smooth_lightmap(v, m), ref_smooth(v, m), name)
                self.assertTrue(np.array_equal(v, before), "the input is left alone")

    def test_diffuse_equals_the_plain_version(self):
        for name, v, m in cases():
            for steps in (0, 1, 2, 7):
                with self.subTest(name, steps=steps):
                    self.same(smoothing.masked_diffuse(v, m, steps), ref_diffuse(v, m, steps), name)

    def test_dilate_equals_the_plain_version(self):
        for name, v, m in cases():
            for dtype in (np.float32, np.float64):
                for background in (0.0, 5.0):  # what lies outside the mask is never read
                    a = np.where(m[..., None], v, background).astype(dtype)
                    before = a.copy(), m.copy()
                    with self.subTest(name, dtype=dtype.__name__, background=background):
                        self.same(smoothing.dilate(a, m), ref_dilate(a, m), name)
                        self.assertTrue(np.array_equal(a, before[0]) and np.array_equal(m, before[1]))

    def test_not_a_number_stays_in_its_island(self):
        v = np.ones((40, 40, 3), np.float32)
        m = np.zeros((40, 40), bool)
        m[2:12, 2:12] = m[14:39, 5:30] = True
        v[5, 5, 1] = np.nan
        new = smoothing.masked_diffuse(v, m, 20)
        np.testing.assert_array_equal(new, ref_diffuse(v, m, 20))
        self.assertTrue(np.isfinite(new[13:]).all())

    def test_same_bytes_every_run(self):
        rng = np.random.default_rng(5)
        v, m = rng.random((301, 257, 3), np.float32), rng.random((301, 257)) < 0.8
        first = smoothing.smooth_lightmap(v, m).tobytes()
        for _ in range(10):
            self.assertEqual(smoothing.smooth_lightmap(v, m).tobytes(), first)


if __name__ == "__main__":
    unittest.main()
