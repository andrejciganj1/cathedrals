"""Tests for fulllight.py (full-light builds). Run: python3 -I tools/blender/test_fulllight.py"""
import math
import os
import re
import sys
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(HERE))

import fulllight as fl  # noqa: E402


def tuning_number(path):
    """A number from src/tuning.js by its dotted path inside TUNING (e.g. 'sun.hour')."""
    with open(os.path.join(ROOT, "src", "tuning.js")) as fh:
        src = fh.read()
    group, key = path.split(".")
    block = re.search(r"\b" + group + r":\s*\{(.*?)\n\s*\},?\n", src, re.S)
    if block is None:
        block = re.search(r"\b" + group + r":\s*\{([^}]*)\}", src, re.S)
    m = re.search(r"\b" + key + r":\s*(\[[^\]]*\]|[-0-9.e]+)", block.group(1))
    v = m.group(1)
    return [float(x) for x in v.strip("[]").split(",")] if v.startswith("[") else float(v)


class Mirrors(unittest.TestCase):
    def test_constants_match_tuning_js(self):
        self.assertEqual(fl.HOUR, tuning_number("sun.hour"))
        self.assertEqual(fl.MAX_ELEVATION, tuning_number("sun.maxElevationDeg"))
        self.assertEqual(fl.REF_ELEVATION, tuning_number("sun.bakeElevationDeg"))
        self.assertEqual(fl.GROUND_IRRADIANCE, tuning_number("sky.groundIrradiance"))
        self.assertEqual(list(fl.GROUND_TINT), tuning_number("sky.groundTint"))


def tuning_night():
    """The numbers of TUNING.night that the bake mirrors, read from src/tuning.js."""
    with open(os.path.join(ROOT, "src", "tuning.js")) as fh:
        src = fh.read()
    block = src[src.index("\n  night: {"):]
    num = lambda pat: float(re.search(pat + r":\s*([-0-9.e]+)", block).group(1))
    arr = lambda pat: [float(x) for x in re.search(pat + r":\s*\[([^\]]*)\]", block).group(1).split(",")]
    return {
        "azimuth": num(r"moon: \{ azimuthDeg"), "elevation": num(r"elevationDeg"), "moonColor": arr(r"elevationDeg: [-0-9.e]+, color"),
        "skyTint": arr("skyTint"), "skyShare": num("skyShare"), "fireColor": arr("fireColor"),
        "lamp": num(r"\blamp"), "lantern": num(r"\blantern"),
        "looks": {k: num(k + r": \{ moonLux") for k in fl.NIGHT_LOOKS},
        "candela": float(re.search(r"candles: \{.*?\bintensity:\s*([-0-9.e]+)", src, re.S).group(1)),
    }


class Night(unittest.TestCase):
    def test_constants_match_tuning_js(self):
        t = tuning_night()
        self.assertEqual(fl.CANDELA, t["candela"])
        self.assertEqual((fl.NIGHT_MOON_AZIMUTH, fl.NIGHT_MOON_ELEVATION), (t["azimuth"], t["elevation"]))
        self.assertEqual(list(fl.NIGHT_MOON_COLOR), t["moonColor"])
        self.assertEqual(list(fl.NIGHT_SKY_TINT), t["skyTint"])
        self.assertEqual(fl.NIGHT_SKY_SHARE, t["skyShare"])
        self.assertEqual(list(fl.NIGHT_FIRE_COLOR), t["fireColor"])
        self.assertEqual((fl.NIGHT_LAMP, fl.NIGHT_LANTERN), (t["lamp"], t["lantern"]))
        self.assertEqual(fl.NIGHT_LOOKS, t["looks"])

    def test_one_lux_is_one_candela_at_a_metre(self):
        for look, lux in fl.NIGHT_LOOKS.items():
            self.assertAlmostEqual(fl.night_moon(look), lux * fl.CANDELA)

    def test_sky_is_its_share_of_the_level_moonlight(self):
        for look in fl.NIGHT_LOOKS:
            level = fl.night_moon(look) * math.sin(math.radians(fl.NIGHT_MOON_ELEVATION))
            self.assertAlmostEqual(fl.luminance(fl.night_sky(look)) / (level * fl.luminance(fl.NIGHT_MOON_COLOR)), fl.NIGHT_SKY_SHARE)
            for o, s, c in zip(fl.night_open_ground(look), fl.night_sky(look), fl.NIGHT_MOON_COLOR):
                self.assertAlmostEqual(o, s + level * c)

    def test_record(self):
        r = fl.night_record()
        self.assertEqual(set(r["looks"]), set(fl.NIGHT_LOOKS))
        for look, v in r["looks"].items():
            self.assertEqual(v["set"], fl.night_set(look))
        d = r["moon"]["direction"]
        self.assertAlmostEqual(math.hypot(*d), 1.0, places=6)
        self.assertAlmostEqual(d[1], math.sin(math.radians(fl.NIGHT_MOON_ELEVATION)), places=6)
        self.assertEqual(r["fire"]["lantern"], fl.NIGHT_LANTERN * fl.CANDELA)


class Sun(unittest.TestCase):
    def test_sun_at_14_30_matches_sim_sun_js(self):
        # node: sunAngles(14.5) and sunStrength(elevation) from src/sim/sun.js
        az, el = fl.sun_angles(14.5)
        self.assertAlmostEqual(az, 217.5, places=12)
        self.assertAlmostEqual(el, 35.700900313105585, places=10)
        self.assertAlmostEqual(fl.sun_strength(el), 0.9174419320427154, places=10)
        self.assertAlmostEqual(fl.sun_strength(50.0), 1.0, places=12)

    def test_sun_vector_matches_sim_sun_js_direction(self):
        # sunDirection(14.5) in three.js axes is (-0.494360, 0.583554, 0.644262); Blender (x, -z, y)
        az, el = fl.sun_angles(14.5)
        v = fl.sun_vector(el, az)
        for a, b in zip(v, (-0.49435954624704836, -0.6442619039754189, 0.5835539719000982)):
            self.assertAlmostEqual(a, b, places=10)
        self.assertAlmostEqual(math.hypot(*v), 1.0, places=12)

    def test_open_ground_is_sky_plus_level_sun(self):
        az, el = fl.sun_angles(14.5)
        s = fl.sun_strength(el)
        o = fl.open_ground(s, el)
        self.assertAlmostEqual(o[0], 0.081 * 0.8 + s * math.sin(math.radians(el)) * 1.0, places=12)
        self.assertAlmostEqual(o[2], 0.081 * 1.0 + s * math.sin(math.radians(el)) * 0.92, places=12)
        self.assertGreater(fl.luminance(o), 8 * fl.luminance(fl.sky_target()) - 1)


class LogEncoding(unittest.TestCase):
    def test_round_trip_within_half_a_code(self):
        emax, stops = 0.8, 10.0
        rng = np.random.default_rng(1)
        e = emax * np.exp2(-stops * rng.random((64, 64, 3)))  # every value the range holds
        back = fl.decode_log(fl.quantize(fl.encode_log(e, emax, stops)), emax, stops)
        ratio = np.abs(np.log2(back / e))
        self.assertLessEqual(ratio.max(), 0.5 * stops / 255 + 1e-9)  # half a code, in stops
        self.assertLess(np.exp2(stops / 255) - 1, 0.03)  # one code is under 3% at 10 stops

    def test_extremes_clamp(self):
        emax, stops = 2.0, 8.0
        self.assertEqual(float(fl.encode_log(emax, emax, stops)), 1.0)
        self.assertEqual(float(fl.encode_log(10 * emax, emax, stops)), 1.0)  # clips at the top
        self.assertEqual(float(fl.encode_log(0.0, emax, stops)), 0.0)  # black: the floor
        self.assertAlmostEqual(float(fl.decode_log(0.0, emax, stops)), emax / 256, places=12)

    def test_stops_from_range(self):
        self.assertEqual(fl.log_stops(1.0, 1.0 / 1000), math.log2(1000))
        self.assertEqual(fl.log_stops(1.0, 0.5), fl.MIN_STOPS)
        self.assertEqual(fl.log_stops(1.0, 1e-9), fl.MAX_STOPS)
        self.assertEqual(fl.log_stops(1.0, 0.0), fl.MAX_STOPS)

    def test_beats_srgb_in_the_shade(self):
        # a sun patch (0.5) and nave shade (0.001) in one map: sRGB 8-bit scaled to the patch keeps
        # the shade at about 6 codes (17% steps); the log code keeps it at the same 3% as the patch
        emax, shade = 0.5, 0.001
        stops = fl.log_stops(emax, shade / 2)
        t = fl.encode_log(shade, emax, stops)
        step = fl.decode_log(t + 1 / 255, emax, stops) / fl.decode_log(t, emax, stops) - 1
        self.assertLess(step, 0.035)
        lin = shade / emax
        srgb = 1.055 * lin ** (1 / 2.4) - 0.055 if lin > 0.0031308 else 12.92 * lin
        code = round(srgb * 255)
        lo = (code / 255) / 12.92
        hi = ((code + 1) / 255) / 12.92
        self.assertGreater(hi / lo - 1, 0.1)


class Apron(unittest.TestCase):
    def test_rect_holds_footprint_and_shadow(self):
        az, el = fl.sun_angles(14.5)
        d = fl.sun_vector(el, az)
        pts = [(0, 0, 0), (10, 5, 0), (0, 0, 20), (10, 5, 20)]
        x0, y0, x1, y1 = fl.apron_rect(pts, d, 2.0)
        for x, y, z in pts:
            sx, sy = x - d[0] * z / d[2], y - d[1] * z / d[2]
            for px, py in ((x, y), (sx, sy)):
                self.assertTrue(x0 + 2 - 1e-9 <= px <= x1 - 2 + 1e-9 and y0 + 2 - 1e-9 <= py <= y1 - 2 + 1e-9)
        # the sun stands in the south-west, so the shadow falls north-east: the rect reaches further
        # north (+y) and east (+x) than the footprint
        self.assertGreater(y1, 5 + 2 + 20)
        self.assertGreater(x1, 10 + 2 + 10)
        with self.assertRaises(ValueError):
            fl.apron_rect(pts, (0, 1, 0), 1)

    def test_edge_weight(self):
        rect = (0, 0, 100, 50)
        self.assertEqual(float(fl.edge_weight(0, 25, rect, 10)), 0.0)
        self.assertEqual(float(fl.edge_weight(50, 25, rect, 10)), 1.0)
        self.assertAlmostEqual(float(fl.edge_weight(5, 25, rect, 10)), 0.5)
        self.assertEqual(float(fl.edge_weight(50, 49.9999, rect, 10)) < 1e-6, True)

    def test_correct_apron_matches_open_ground(self):
        az, el = fl.sun_angles(14.5)
        s = fl.sun_strength(el)
        open_rgb = fl.open_ground(s, el)
        probe = (0.06, 0.07, 0.09)  # the bake's own open sky, a bit off the page's
        sun = s * math.sin(math.radians(el)) * np.array(fl.SUN_COLOR)
        sky = np.array(probe)
        lit = np.tile(np.r_[sky], (2, 3, 1))  # open ground: bake sky, plus the sun
        sun_part = np.tile(sun, (2, 3, 1))
        w = np.ones((2, 3))
        out = fl.correct_apron(lit, sun_part, probe, open_rgb, w)
        self.assertTrue(np.allclose(out, open_rgb, atol=1e-12))
        # in the church's shadow: no sun, sky partly occluded -> sky scaled the same way
        shade = fl.correct_apron(lit * 0.7, sun_part * 0, probe, open_rgb, w)
        self.assertTrue(np.allclose(shade, 0.7 * np.array(fl.sky_target())))
        # on the border: exactly open ground whatever was baked
        edge = fl.correct_apron(lit * 0.7, sun_part * 0, probe, open_rgb, np.zeros((2, 3)))
        self.assertTrue(np.allclose(edge, open_rgb))


if __name__ == "__main__":
    unittest.main()
