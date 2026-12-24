"""Light weathering as at the church's own date (docs/superpowers/specs/2026-12-02-realistic-materials-design.md):
a few years to a few decades of use, not centuries. Pure numpy (runs in Blender's Python and in tests).

`factor(P, N, material, ctx)` gives, for texels at world positions P (n, 3; Blender axes, metres, z up,
ground at z = 0) with unit normals N (n, 3), an rgb multiplier (n, 3), at most 1. The build multiplies
it into the baked irradiance (the page shows albedo x lightmap), so each effect lands where its cause
acts and needs no texture of its own. Effects:

- outside, on walls: soil splashed up by rain at the foot (the lowest ~0.35 m, stronger on the weather
  side, south-west); faint vertical rain trails; dark streaks running down below ledges, cornices and
  sills (ctx "ledge"), slow changes of tone from one part of a wall to the next, dirt lying on ledges;
- outside, on roofs: slight mottling of tiles and lead;
- inside: candle and lamp soot rising above each flame, widening as it rises; a little smoke darkening
  high in the vaults; dust and mop marks at the foot of walls and piers;
- at doorways, inside and out: grime at hand height on the jambs;
- floors: a darker trodden path at the doors, along the main axis and around the sanctuary.

ctx: {"interiors": [((x0, y0, z0), (x1, y1, z1)), ...], "lights": [(x, y, z), ...] (candles and lamps),
"doors": [(x, y, width), ...], "axis": (x_from, x_to) (the main axis y = 0 from the west door to the
sanctuary), "sanctuary": [(x, y), ...] (points the clergy walk around: altar candles), "seed": int,
"ledge": optional function (P, N) -> metres from each point up to whatever projects over it (inf: nothing)}.
"""
from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np

SOIL = np.array([0.72, 0.64, 0.52], np.float32)    # splashed soil, relative to the stone (multiplier)
SOOT = np.array([0.80, 0.78, 0.76], np.float32)    # candle soot: dark, slightly warm grey
GRIME = np.array([0.90, 0.88, 0.85], np.float32)   # hands, mops, feet
WEATHER = np.array([-0.8, -0.6, 0.0], np.float32)  # toward where rain mostly comes from: south-west (x east, y north)

SPLASH_H = 0.35       # m: splash decays as exp(-z / SPLASH_H)
SPLASH_K = 1.0        # strength at the foot of a wall facing the weather
TRAIL_K = 0.22        # rain trails
STREAK = np.array([0.40, 0.38, 0.34], np.float32)  # what water carries off a ledge: dust, soot, algae
STREAK_K = 0.70       # strongest streak right under a ledge on the weather side
STREAK_H = 2.4        # m: streaks fade as exp(-d / STREAK_H) below the ledge
TONE_K = 0.24         # slow changes of tone over a wall (patches of a few metres)
LEDGE_TOP_K = 0.32    # dirt lying on the tops of ledges
ROOF_K = 0.08         # roof mottling
SOOT_K = 0.8          # soot directly above a flame, 1 m up
SOOT_RISE = 6.0       # m: soot fades as exp(-dz / SOOT_RISE) above the flame
SMOKE_K = 0.10        # vault darkening at the top of a tall interior
BASE_K = 0.12         # foot of interior walls and piers
HAND_K = 0.15         # door jambs at hand height
PATH_K = 0.18         # trodden floor


def _hash(ix, iy, iz, seed):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791) ^ (seed * 2654435761)
    h = (h ^ (h >> 13)) * 1274126177
    h = h ^ (h >> 16)
    return (h & 0xFFFFFF).astype(np.float32) / float(0xFFFFFF)


def noise3(p, seed=0):
    """Smooth value noise in 0..1 at points p (n, 3), lattice spacing 1."""
    f = np.floor(p)
    t = p - f
    t = t * t * (3 - 2 * t)
    i = f.astype(np.int64)
    out = np.zeros(len(p), np.float32)
    for dx in (0, 1):
        wx = t[:, 0] if dx else 1 - t[:, 0]
        for dy in (0, 1):
            wy = t[:, 1] if dy else 1 - t[:, 1]
            for dz in (0, 1):
                wz = t[:, 2] if dz else 1 - t[:, 2]
                out += (wx * wy * wz) * _hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return out


def fbm(p, seed=0, octaves=3):
    total, amp, norm = np.zeros(len(p), np.float32), 1.0, 0.0
    for o in range(octaves):
        total += amp * noise3(p * (2 ** o), seed + o)
        norm += amp
        amp *= 0.5
    return total / norm


def inside(P, N, interiors, offset=0.1, tol=0.3):
    """True where the point `offset` in front of the surface lies in an interior box (grown by tol)."""
    q = P + offset * N
    out = np.zeros(len(P), bool)
    for lo, hi in interiors:
        m = np.ones(len(P), bool)
        for k in range(3):
            m &= (q[:, k] >= lo[k] - tol) & (q[:, k] <= hi[k] + tol)
        out |= m
    return out


def _mix(mult, tint, s):
    """mult * lerp(1, tint, s) per texel (s in 0..1)."""
    return mult * (1 - s[:, None] * (1 - tint[None, :]))


CHUNK = 65536  # points worked on at once: small enough for the cache, and fixed, so the result never depends on the machine


def factor(P, N, material, ctx):
    """The multipliers of all points, in chunks of CHUNK over the processor's threads (every effect but
    the ledges is a function of the point alone; the ledges, which group points, are found first)."""
    P = np.asarray(P, np.float32)
    N = np.asarray(N, np.float32)
    n = len(P)
    ledge = None
    if ctx.get("ledge") is not None and not material.startswith(("roof", "floor")):
        ledge = np.full(n, np.inf, np.float32)
        m = ~inside(P, N, ctx.get("interiors", [])) & (np.abs(N[:, 2]) < 0.5)
        ledge[m] = ctx["ledge"](P[m], N[m])
    out = np.empty((n, 3), np.float32)

    def one(i):
        s = slice(i, i + CHUNK)
        out[s] = _factor(P[s], N[s], material, ctx, None if ledge is None else ledge[s])

    with ThreadPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        list(pool.map(one, range(0, n, CHUNK)))
    return out


def _factor(P, N, material, ctx, ledge):
    """factor for one chunk; ledge: metres up to what projects over each point (inf: nothing), or None."""
    n = len(P)
    seed = int(ctx.get("seed", 0))
    mult = np.ones((n, 3), np.float32)
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    nz = N[:, 2]
    wall = np.abs(nz) < 0.5
    floor_up = nz > 0.7
    roof = material.startswith("roof")
    floorish = material.startswith("floor")
    ins = inside(P, N, ctx.get("interiors", []))
    out = ~ins

    # outside walls: splash at the foot, stronger toward the weather; rain trails
    if not roof:
        expo = np.clip((N @ WEATHER) / np.linalg.norm(WEATHER), 0, 1)  # facing the rain
        rough = 0.55 + 0.45 * fbm(P * np.array([4.0, 4.0, 6.0], np.float32), seed + 1)
        s = SPLASH_K * np.exp(-np.clip(z, 0, None) / SPLASH_H) * rough * (0.55 + 0.45 * expo)
        mult = _mix(mult, SOIL, np.where(out & wall, s, 0).astype(np.float32))
        u = x * np.abs(N[:, 1]) + y * np.abs(N[:, 0])  # along the wall
        trail = fbm(np.stack([u * 6.0, np.zeros_like(u), z * 0.35], 1), seed + 2)
        trail = np.clip((trail - 0.55) / 0.25, 0, 1) * (0.5 + 0.5 * expo)
        mult = _mix(mult, GRIME, np.where(out & wall, TRAIL_K / (1 - GRIME.mean()) * trail * 0.5, 0).astype(np.float32))
        if not floorish:
            tone = np.clip((fbm(P * np.array([0.45, 0.45, 0.3], np.float32), seed + 8) - 0.35) / 0.4, 0, 1)
            mult *= np.where(out & wall, 1 - TONE_K * tone, 1)[:, None].astype(np.float32)
            top = LEDGE_TOP_K * (0.6 + 0.4 * fbm(P * 3.0, seed + 9))
            mult = _mix(mult, STREAK, np.where(out & floor_up & (z > 0.5), top, 0).astype(np.float32))
        if ledge is not None:
            d, m = ledge, out & wall
            run = fbm(np.stack([u * 3.2, np.zeros_like(u), z * 0.12], 1), seed + 10)  # where water runs over the edge
            run = np.clip((run - 0.42) / 0.28, 0, 1)
            reach = STREAK_H * (0.4 + 1.2 * noise3(np.stack([u * 2.1, np.zeros_like(u), np.zeros_like(u)], 1), seed + 11))
            s = STREAK_K * (0.25 + 0.75 * run) * np.exp(-d / reach) * (0.6 + 0.4 * expo)
            mult = _mix(mult, STREAK, np.where(m, s, 0).astype(np.float32))
    else:
        m = fbm(P * 0.6, seed + 3)
        mult *= (1 - ROOF_K * m)[:, None]

    # inside: soot above each flame, smoke high up, dust at the foot of walls and piers
    lights = np.asarray(ctx.get("lights", []), np.float32).reshape(-1, 3)
    soot = np.zeros(n, np.float32)
    for lx, ly, lz in lights:
        dz = z - lz
        above = dz > 0.05
        r = 0.12 + 0.3 * np.clip(dz, 0, None)
        d2 = (x - lx) ** 2 + (y - ly) ** 2
        soot += np.where(above, np.exp(-d2 / (r * r)) * np.exp(-np.clip(dz, 0, None) / SOOT_RISE)
                         * np.clip(dz / 0.5, 0, 1) / (0.4 + r), 0)
    soot = SOOT_K * np.clip(soot * 0.35, 0, 1) * (0.7 + 0.3 * fbm(P * 3.0, seed + 4))
    mult = _mix(mult, SOOT, np.where(ins, soot, 0).astype(np.float32))
    tops = [hi[2] for lo, hi in ctx.get("interiors", [])]
    if tops:
        smoke = SMOKE_K * np.clip((z - 4.0) / max(max(tops) - 4.0, 1.0), 0, 1)
        mult = _mix(mult, SOOT, np.where(ins & ~floor_up, smoke, 0).astype(np.float32))
    base = BASE_K * np.exp(-np.clip(z, 0, None) / 0.12) * (0.6 + 0.4 * fbm(P * 5.0, seed + 5))
    mult = _mix(mult, GRIME, np.where(ins & wall, base, 0).astype(np.float32) / (1 - GRIME.min()))

    # door jambs at hand height (both faces of each doorway)
    hand = np.zeros(n, np.float32)
    for dx, dy, w in ctx.get("doors", []):
        d = np.hypot(x - dx, y - dy)
        near = np.clip(1 - (d - w / 2) / 0.9, 0, 1) * (d > w / 2 - 0.3)
        band = np.exp(-((z - 1.2) / 0.45) ** 2)
        hand = np.maximum(hand, near * band)
    hand = HAND_K * hand * (0.6 + 0.4 * fbm(P * 6.0, seed + 6))
    mult = _mix(mult, GRIME, np.where(wall, hand, 0).astype(np.float32) / (1 - GRIME.min()))

    # floors: trodden paths
    if floorish:
        path = np.zeros(n, np.float32)
        x0, x1 = ctx.get("axis", (0.0, 0.0))
        along = (x >= x0 - 1.0) & (x <= x1 + 1.0)
        path = np.maximum(path, np.where(along, np.exp(-(y / 1.3) ** 2), 0))
        for dx, dy, w in ctx.get("doors", []):
            path = np.maximum(path, np.exp(-np.hypot(x - dx, y - dy) / (1.0 + w / 2)))
        for sx, sy in ctx.get("sanctuary", []):
            path = np.maximum(path, 0.6 * np.exp(-np.hypot(x - sx, y - sy) / 2.5))
        path = PATH_K * path * (0.55 + 0.45 * fbm(P * np.array([1.5, 1.5, 1.0], np.float32), seed + 7))
        mult = _mix(mult, GRIME, np.where(floor_up, path, 0).astype(np.float32) / (1 - GRIME.min()))
    return np.clip(mult, 0.0, 1.0)
