"""Pure logic for full-light builds (`build_church.py --full-light`, manifest `lighting: "full"`):
the lightmaps hold all light, the sun's direct light included, for the sun standing still at
TUNING.sun.hour. No Blender: tested by test_fulllight.py.

- The sun: the same formulas as src/sim/sun.js (sunAngles, sunStrength), so the baked sun, the page's
  sky disc and the live sun (still used for unbaked props) agree. Tests check the numbers against
  src/tuning.js and the JS formulas.
- Log encoding: sunlit stone is hundreds of times brighter than a nave in shade, too much for 8-bit
  sRGB (about 5:1 at 2% steps). A lightmap stores t = 1 + log2(E / intensity) / stops per channel,
  clamped to [0, 1], 8-bit, no transfer curve; the page decodes E = intensity * 2^((t - 1) * stops).
  Every code is the same ratio (stops / 255, 3.3% at 8.5 stops) from the brightest texel down.
- The ground apron: a level ground mesh around the church, big enough for its shadow, baked with the
  church, then corrected so its sunlit texels equal the page's open ground (sky groundIrradiance
  plus the live sun on a level surface) and blended to exactly that over its outer band.
"""
from __future__ import annotations

import math

import numpy as np

# Mirrors of src/tuning.js (test_fulllight.py reads tuning.js and checks them).
HOUR = 14.5  # TUNING.sun.hour
MAX_ELEVATION = 45.0  # TUNING.sun.maxElevationDeg
REF_ELEVATION = 50.0  # TUNING.sun.bakeElevationDeg: sunStrength is 1 there (the lightmaps' unit)
GROUND_IRRADIANCE = 0.081  # TUNING.sky.groundIrradiance
GROUND_TINT = (0.8, 0.9, 1.0)  # TUNING.sky.groundTint
SUN_COLOR = (1.0, 0.97, 0.92)  # bake and live sun colour (linear)
LUMA = (0.2126, 0.7152, 0.0722)

# Night (a second, fully baked light state; build_church.py "night" section). Mirrors of
# TUNING.night in src/tuning.js (test_fulllight.py checks them). The unit is the lightmaps' (a sun of
# strength 1); CANDELA is one candle's intensity in it (TUNING.candles.intensity), so 1 lux is CANDELA.
CANDELA = 0.004
NIGHT_MOON_AZIMUTH, NIGHT_MOON_ELEVATION = 200.0, 24.0  # degrees; a full moon low in the south-south-west
NIGHT_MOON_COLOR = (0.62, 0.76, 1.0)  # linear: cool moonlight
NIGHT_SKY_TINT = (0.5, 0.68, 1.0)  # the night sky's light on open ground
NIGHT_SKY_SHARE = 0.2  # the sky's light on open level ground, as a share of the moon's there (luminance)
NIGHT_FIRE_COLOR = (1.0, 0.58, 0.28)  # candles, lamps and lanterns (linear)
NIGHT_ELECTRIC_COLOR = (1.0, 0.72, 0.42)  # incandescent electric light (linear; Church.electric, the modern period)
NIGHT_LAMP, NIGHT_LANTERN = 1.0, 12.0  # candelas of an oil lamp and of a portal lantern (a candle is 1)
# The looks: the moon's perpendicular irradiance in lux. One look (owner, 2026-12-12): 0.4 of the way
# (geometric) from a real full moon low in the sky (0.15 lux) to one bright enough to walk by (1.2).
NIGHT_LOOKS = {"moonlit": 0.345}
NIGHT_CAP = 256.0  # a night map's brightest stored texel, as a multiple of its median: beside a flame a
#                    wall is hundreds of times brighter than the rest, and would take the map's codes


def night_moon(look):
    """The moon's perpendicular irradiance (lightmap units) in a night look."""
    return NIGHT_LOOKS[look] * CANDELA


def night_sky(look):
    """The night sky's irradiance on open level ground (linear rgb): NIGHT_SKY_SHARE of the moon's
    light there in luminance, tinted NIGHT_SKY_TINT."""
    level = night_moon(look) * math.sin(math.radians(NIGHT_MOON_ELEVATION)) * luminance(NIGHT_MOON_COLOR)
    k = NIGHT_SKY_SHARE * level / luminance(NIGHT_SKY_TINT)
    return tuple(k * t for t in NIGHT_SKY_TINT)


def night_open_ground(look):
    """Irradiance (linear rgb) on open level ground at night in the page: the sky plus the moon."""
    s = night_moon(look) * math.sin(math.radians(NIGHT_MOON_ELEVATION))
    return tuple(a + s * c for a, c in zip(night_sky(look), NIGHT_MOON_COLOR))


def night_set(look):
    return f"night_{look}"


def night_record():
    """The night's light for a manifest (church.manifest `night`): the moon, the fires and, per look,
    the moon's strength and the open ground the page must show (its sky, and sky plus moon)."""
    toward = sun_vector(NIGHT_MOON_ELEVATION, NIGHT_MOON_AZIMUTH)
    r = lambda vs: [round(float(v), 9) + 0.0 for v in vs]  # noqa: E731
    return {
        "moon": {"azimuthDeg": NIGHT_MOON_AZIMUTH, "elevationDeg": NIGHT_MOON_ELEVATION,
                 "direction": r((toward[0], toward[2], -toward[1])), "color": list(NIGHT_MOON_COLOR)},
        "fire": {"color": list(NIGHT_FIRE_COLOR), "candle": CANDELA, "lamp": NIGHT_LAMP * CANDELA,
                 "lantern": NIGHT_LANTERN * CANDELA},
        "looks": {look: {"set": night_set(look), "moon": round(night_moon(look), 9), "sky": r(night_sky(look)),
                         "open": r(night_open_ground(look))} for look in NIGHT_LOOKS},
    }


# log encoding
MIN_STOPS, MAX_STOPS = 6.0, 14.0
LOW_PERCENTILE = 0.5  # the darkest 0.5% of a map's covered texels may clamp at its floor


def sun_angles(hour=HOUR, max_elevation=MAX_ELEVATION):
    """(azimuth, elevation) in degrees, azimuth clockwise from north: sim/sun.js sunAngles."""
    return 90.0 + 15.0 * (hour - 6.0), max_elevation * math.sin(math.pi * (hour - 6.0) / 12.0)


def _air_mass(elevation):
    z = 90.0 - max(0.0, elevation)
    return 1.0 / (math.cos(math.radians(z)) + 0.50572 * math.pow(96.07995 - z, -1.6364))


def sun_strength(elevation, ref_elevation=REF_ELEVATION):
    """Direct sun relative to a sun at ref_elevation (Meinel): sim/sun.js sunStrength."""
    dni = lambda el: math.pow(0.7, math.pow(_air_mass(el), 0.678))  # noqa: E731
    return dni(elevation) / dni(ref_elevation)


def sun_vector(elevation, azimuth):
    """Unit vector toward the sun in Blender axes (x east, y north, z up)."""
    e, a = math.radians(elevation), math.radians(azimuth)
    return (math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))


def open_ground(strength, elevation):
    """Irradiance (linear rgb, bake-sun units) on open level ground in the page: the constant sky
    (groundIrradiance * groundTint, world/ground.js applySkyLight) plus the sun's direct light."""
    s = strength * math.sin(math.radians(elevation))
    return tuple(GROUND_IRRADIANCE * t + s * c for t, c in zip(GROUND_TINT, SUN_COLOR))


def sky_target():
    """The page's sky irradiance on open level ground (linear rgb)."""
    return tuple(GROUND_IRRADIANCE * t for t in GROUND_TINT)


def luminance(rgb):
    return sum(w * v for w, v in zip(LUMA, rgb))


# --- log encoding ---

def log_stops(emax, floor):
    """Stops a map spans: from its brightest texel `emax` down to `floor`, clamped to
    [MIN_STOPS, MAX_STOPS]; a floor of 0 (or below) gives MAX_STOPS."""
    if not emax > 0:
        return MIN_STOPS
    if not floor > 0:
        return MAX_STOPS
    return float(min(MAX_STOPS, max(MIN_STOPS, math.log2(emax / floor))))


def encode_log(irr, emax, stops):
    """Irradiance (any shape, >= 0) -> t in [0, 1]: 1 + log2(E / emax) / stops, clamped."""
    e = np.maximum(np.asarray(irr, np.float64), emax * 2.0 ** (-stops - 1))
    return np.clip(1.0 + np.log2(e / emax) / stops, 0.0, 1.0)


def decode_log(t, emax, stops):
    """t in [0, 1] -> irradiance emax * 2^((t - 1) * stops) (what the page's shader does)."""
    return emax * np.exp2((np.asarray(t, np.float64) - 1.0) * stops)


def quantize(t):
    """What an 8-bit lossless store keeps: round(t * 255) / 255."""
    return np.round(np.asarray(t, np.float64) * 255.0) / 255.0


# --- apron ---

def apron_rect(points, toward_sun, margin):
    """Axis-aligned rectangle (x0, y0, x1, y1), Blender ground plane, holding every point's footprint
    and its shadow on z = 0 (the point moved away from the sun down to the ground), grown by margin."""
    dx, dy, dz = toward_sun
    if dz <= 0:
        raise ValueError("the sun must be above the horizon")
    xs, ys = [], []
    for x, y, z in points:
        h = max(z, 0.0)
        xs += [x, x - dx * h / dz]
        ys += [y, y - dy * h / dz]
    return (min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin)


def edge_weight(x, y, rect, band):
    """0 on the rectangle's border, rising smoothly (smoothstep) to 1 at `band` metres inside it."""
    x0, y0, x1, y1 = rect
    d = np.minimum(np.minimum(np.asarray(x) - x0, x1 - np.asarray(x)), np.minimum(np.asarray(y) - y0, y1 - np.asarray(y)))
    t = np.clip(d / band, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def correct_apron(sky_part, sun_part, sky_probe, open_rgb, weight, target=None):
    """The apron's final irradiance (h, w, 3): its baked sky and bounce light (`sky_part`) rescaled per
    channel so that open level sky equals the page's (sky_target() / sky_probe, the bake sky measured
    on an open level probe), plus its baked direct sun (`sun_part`), then blended toward the page's
    open ground `open_rgb` where `weight` (h, w) is below 1 (the outer band). target: the page's sky
    irradiance on open level ground when it is not the day's (night_sky)."""
    ratio = np.array(sky_target() if target is None else target) / np.maximum(np.array(sky_probe, np.float64), 1e-12)
    baked = np.asarray(sky_part) * ratio + np.asarray(sun_part)
    w = np.asarray(weight)[..., None]
    return np.array(open_rgb) + (baked - np.array(open_rgb)) * w
