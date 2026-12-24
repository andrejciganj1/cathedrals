"""Tests for weather.py (needs numpy; skipped without it). Run: python3 -I tools/blender/test_weather.py"""
import os
import sys
import unittest
import unittest.mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import numpy as np
    import weather
except ImportError:
    np = weather = None

# a small hall: interior x 1..20, y -5..5, z 0..10; door at the west wall (x 0), altar candle at x 18
CTX = {"interiors": [((1.0, -5.0, 0.0), (20.0, 5.0, 10.0))], "lights": [(18.0, 0.0, 1.2)],
       "doors": [(0.0, 0.0, 2.0)], "axis": (0.0, 18.0), "sanctuary": [(18.0, 0.0)], "seed": 7}


def wall_points(x, ys, zs, nx):
    """Points on a wall plane x = const facing nx (+-1)."""
    P = np.array([(x, y, z) for y in ys for z in zs], np.float32)
    N = np.tile(np.array([nx, 0.0, 0.0], np.float32), (len(P), 1))
    return P, N


def lum(m):
    return m @ np.array([0.2126, 0.7152, 0.0722], np.float32)


@unittest.skipIf(np is None, "numpy not available")
class TestWeather(unittest.TestCase):
    def test_range(self):
        rng = np.random.default_rng(1)
        P = rng.uniform([-5, -8, 0], [25, 8, 12], (4000, 3)).astype(np.float32)
        N = rng.normal(size=(4000, 3)).astype(np.float32)
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        for mat in ("stone_romanesque", "floor_flag", "roof_tile"):
            m = weather.factor(P, N, mat, CTX)
            self.assertEqual(m.shape, (4000, 3))
            self.assertGreaterEqual(float(m.min()), 0.0)
            self.assertLessEqual(float(m.max()), 1.0)

    def test_deterministic(self):
        P, N = wall_points(-1.0, np.linspace(-4, 4, 20), np.linspace(0, 3, 20), -1.0)
        a = weather.factor(P, N, "stone_romanesque", CTX)
        b = weather.factor(P, N, "stone_romanesque", CTX)
        self.assertEqual(a.tobytes(), b.tobytes())

    def test_chunks_change_nothing(self):
        """Working in chunks over threads gives what one pass over all points gives, ledges included."""
        rng = np.random.default_rng(2)
        P = rng.uniform([-5, -8, 0], [25, 8, 12], (5000, 3)).astype(np.float32)
        N = rng.normal(size=(5000, 3)).astype(np.float32)
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        calls = []

        def ledge(p, n):
            calls.append(len(p))
            return np.maximum(p[:, 2].max() - p[:, 2], 0)  # depends on the whole set, as the grouping into cells does

        ctx = {**CTX, "ledge": ledge}
        for mat in ("stone_romanesque", "floor_flag", "roof_tile"):
            whole = weather.factor(P, N, mat, ctx)
            with unittest.mock.patch.object(weather, "CHUNK", 333):
                parts = weather.factor(P, N, mat, ctx)
            self.assertLessEqual(float(np.abs(whole - parts).max()), 1e-6, mat)
        self.assertEqual(len(calls), 2)  # once per call for the stone, never for floors and roofs
        self.assertEqual(weather.factor(P[:0], N[:0], "stone_romanesque", CTX).shape, (0, 3))

    def test_splash_at_the_foot_outside(self):
        """An outside west wall (facing the weather) is darker at its foot than at 2 m."""
        ys = np.linspace(-4.5, 4.5, 60)
        foot = lum(weather.factor(*wall_points(-1.0, ys, [0.05], -1.0), "stone_romanesque", CTX)).mean()
        mid = lum(weather.factor(*wall_points(-1.0, ys, [2.0], -1.0), "stone_romanesque", CTX)).mean()
        self.assertLess(foot, mid - 0.08)
        self.assertGreater(mid, 0.8)  # a bare wall is toned and streaked, not dirty (stronger since 2026-12-23)

    def test_weather_side(self):
        """The foot of a wall facing south-west is darker, against the wall above it, than one facing north-east."""
        ys = np.linspace(-4.5, 4.5, 60)

        def foot(x, nx):
            low, high = (lum(weather.factor(*wall_points(x, ys, [z], nx), "stone_romanesque", CTX)).mean() for z in (0.1, 1.6))
            return low / high
        tone, weather.TONE_K = weather.TONE_K, 0.0        # the slow changes of tone differ from wall to wall by chance
        try:
            sw, ne = foot(-1.0, -1.0), foot(30.0, 1.0)
        finally:
            weather.TONE_K = tone
        self.assertLess(sw, ne)

    def test_streaks_below_a_ledge(self):
        """Under a ledge at 6 m the wall is darker than without it, less so further down, never above it."""
        ctx = {**CTX, "ledge": lambda P, N: np.where(P[:, 2] < 6.0, 6.0 - P[:, 2], np.inf).astype(np.float32)}
        ys = np.linspace(-4.5, 4.5, 90)

        def loss(z):
            with_ledge, bare = (lum(weather.factor(*wall_points(-1.0, ys, [z], -1.0), "stone_romanesque", c)).mean() for c in (ctx, CTX))
            return 1 - with_ledge / bare
        self.assertGreater(loss(5.9), 0.08)
        self.assertGreater(loss(5.9), loss(4.5) + 0.03)
        self.assertLess(loss(2.0), 0.03)
        self.assertAlmostEqual(loss(6.5), 0.0, places=5)

    def test_soot_above_the_candle_only(self):
        """Inside, a surface right above the candle is sooted; one beside it at the same height and
        one below the flame are not."""
        def ceiling(x, y, z):
            return np.array([(x, y, z)], np.float32), np.array([(0.0, 0.0, -1.0)], np.float32)
        above = lum(weather.factor(*ceiling(18.0, 0.0, 2.0), "plaster_romanesque", CTX))[0]
        beside = lum(weather.factor(*ceiling(14.0, 0.0, 2.0), "plaster_romanesque", CTX))[0]
        below = lum(weather.factor(*ceiling(18.0, 0.0, 0.8), "plaster_romanesque", CTX))[0]
        self.assertLess(above, beside - 0.05)
        self.assertGreater(below, 0.98)

    def test_floor_path(self):
        """The floor is darker on the main axis near the door than at the side of the hall."""
        up = np.array([(0.0, 0.0, 1.0)], np.float32)
        on = lum(weather.factor(np.array([(3.0, 0.0, 0.0)], np.float32), up, "floor_flag", CTX))[0]
        off = lum(weather.factor(np.array([(10.0, 4.5, 0.0)], np.float32), up, "floor_flag", CTX))[0]
        self.assertLess(on, off - 0.05)
        wall = lum(weather.factor(np.array([(3.0, 0.0, 0.0)], np.float32), up, "stone_romanesque", CTX))[0]
        self.assertGreater(wall, on)  # only floors get trodden paths

    @unittest.mock.patch("weather.TONE_K", 0.0)  # the wall's own patches of tone would hide a small difference
    def test_hand_grime_at_the_door(self):
        jamb = lum(weather.factor(*wall_points(0.5, [1.3], [1.2], 1.0), "stone_romanesque", CTX))[0]
        far = lum(weather.factor(*wall_points(0.5, [4.5], [1.2], 1.0), "stone_romanesque", CTX))[0]
        self.assertLess(jamb, far - 0.03)


class TestInputs(unittest.TestCase):
    def test_input_hashes(self):
        import inputs
        h = inputs.input_hashes()
        self.assertEqual(set(h), {"textures.py", "scanload.py", "weather.py", "assets"})
        self.assertTrue(all(len(v) == 64 for v in h.values()))


if __name__ == "__main__":
    unittest.main()
