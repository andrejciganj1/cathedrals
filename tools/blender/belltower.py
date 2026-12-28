"""Bell towers and belfries of the Renaissance, Baroque and Neoclassical churches, and the small wooden
crosses of the Stations of the Cross (research/topics/added-furnishings.md, "F" ids there).

Pure Python like kit.py. A tower is built from stages, each a square block or an open bell chamber with
one arched opening a side, between cornices; its form and sizes are the game's own, the sources only
say that such towers stood there. Every piece reaches E into the one it stands on, and piers cover the
corners, so no two walls share a visible plane.
"""
from __future__ import annotations

import math

import kit
from church import extrude, placed_wall
from geom import merge, translate
from kit import Opening

E = 0.05


def shaft(cx, cy, half, z0, z1, wall, trim, pier=0.5, proud=0.08):
    """A closed stage: a solid block with a flat pier at each corner. Returns [block, piers]."""
    return [kit.box(cx - half, cx + half, cy - half, cy + half, z0, z1, wall), piers(cx, cy, half, z0, z1, trim, pier, proud)]


def piers(cx, cy, half, z0, z1, trim, pier=0.5, proud=0.08):
    out = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            xa, xb = sorted((cx + sx * (half - pier), cx + sx * (half + proud)))
            ya, yb = sorted((cy + sy * (half - pier), cy + sy * (half + proud)))
            out.append(kit.box(xa, xb, ya, yb, z0 - E, z1 + E, trim))
    return merge(out, material=trim)


def chamber(cx, cy, half, z0, z1, wall, trim, bell, width, sill, spring, t=0.45, pier=0.5, proud=0.08, bell_r=0.6, beam="wood_door"):
    """An open bell chamber: four walls with a round-headed opening (sill and springing above z0), corner
    piers, and a bell hanging from a wooden beam. Returns the meshes."""
    h, ln = z1 - z0, 2 * half
    out = []
    for y in (cy - half, cy + half - t):                      # full length; the other pair stands between them
        m, _ = placed_wall(ln, h, t, [Opening(half - width / 2, width, sill, spring, "round")], wall, 0, (cx - half, y, z0))
        out.append(m)
    inner = ln - 2 * (t - E)
    for x in (cx - half + t, cx + half):
        m, _ = placed_wall(inner, h, t, [Opening(inner / 2 - width / 2, width, sill, spring, "round")], wall, 90, (x, cy - inner / 2, z0))
        out.append(m)
    out.append(piers(cx, cy, half, z0, z1, trim, pier, proud))
    zb = z0 + spring + width / 2 - 0.1
    out.append(kit.box(cx - half + t - E, cx + half - t + E, cy - 0.09, cy + 0.09, zb, zb + 0.2, beam))
    r, hb = bell_r, 1.6 * bell_r
    prof = [(0.0, zb - hb), (r, zb - hb), (r * 0.92, zb - 0.88 * hb), (r * 0.64, zb - 0.45 * hb), (r * 0.5, zb - 0.12 * hb), (r * 0.28, zb + E), (0.0, zb + E)]
    out.append(kit.lathe(prof, 16, bell, center=(cx, cy)))
    return out


def cornice(cx, cy, half, z, trim, steps=((0.12, 0.18), (0.24, 0.16), (0.40, 0.14))):
    """Slabs (overhang, height) one on the other from z up. Returns (mesh, top)."""
    out = []
    for o, h in steps:
        out.append(kit.box(cx - half - o, cx + half + o, cy - half - o, cy + half + o, z - E, z + h, trim))
        z += h
    return merge(out, material=trim), z


def cross(cx, cy, z, h, metal):
    """A ball and a plain cross, its arms along y (seen from the west)."""
    r = 0.09 * h + 0.05
    ball = kit.lathe([(r * math.sin(math.pi * k / 8) if 0 < k < 8 else 0.0, z + r - r * math.cos(math.pi * k / 8)) for k in range(9)], 12, metal, center=(cx, cy))
    t = 0.035 * h
    return [ball, kit.box(cx - t, cx + t, cy - t, cy + t, z + 2 * r - E, z + 2 * r + h, metal),
            kit.box(cx - 0.9 * t, cx + 0.9 * t, cy - 0.3 * h, cy + 0.3 * h, z + 2 * r + 0.62 * h, z + 2 * r + 0.62 * h + 2 * t, metal)]


# --- Stations of the Cross ---

ROMAN = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV")


def _bar(x0, z0, x1, z1, w, y0, y1, metal):
    """A stroke from (x0, z0) up to (x1, z1), w wide, seen from -y."""
    return extrude([(x0 - w / 2, z0), (x0 + w / 2, z0), (x1 + w / 2, z1), (x1 - w / 2, z1)], "y", y0, y1, metal)


def numeral(n, h, metal, proud=0.012):
    """Roman numeral n (1 to 14) of height h against a wall at y = 0, facing -y, centred on x = 0, foot at z = 0."""
    text = ROMAN[n - 1]
    adv = {"I": 0.34 * h, "V": 0.74 * h, "X": 0.74 * h}
    x, w = -sum(adv[ch] for ch in text) / 2, 0.13 * h
    out = []
    for ch in text:
        m, d = x + adv[ch] / 2, 0.24 * h
        if ch == "I":
            out.append(_bar(m, 0.0, m, h, w, -proud, 0.02, metal))
        elif ch == "V":  # the second stroke of V and X stands 2 mm back, so no two faces share a plane
            out += [_bar(m, 0.0, m - d, h, w, -proud, 0.02, metal), _bar(m, 0.0, m + d, h, w, -proud + 0.002, 0.018, metal)]
        else:
            out += [_bar(m + d, 0.0, m - d, h, w, -proud, 0.02, metal), _bar(m - d, 0.0, m + d, h, w, -proud + 0.002, 0.018, metal)]
        x += adv[ch]
    return merge(out, material=metal)


def station(n, h, wood, metal, z, nz, nh, proud=0.05):
    """Station n: a plain wooden cross h tall with its foot at z (F2: the crosses, of wood, are what makes the
    Stations; pictures are not required) and its number below, nh tall from nz. Against a wall at y = 0, facing -y."""
    w = 0.13 * h
    cr = merge([kit.box(-w / 2, w / 2, -proud, E, z, z + h, wood),
                kit.box(-0.31 * h, 0.31 * h, -proud + 0.008, E - 0.01, z + 0.62 * h, z + 0.62 * h + w, wood)], material=wood)
    return cr, translate(numeral(n, nh, metal), 0.0, 0.0, nz)
