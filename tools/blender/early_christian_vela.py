"""Curtains (vela) of the Early Christian basilica: their cloth and the layout of its image
(assets/murals/early_christian_vela.webp, made by tools/murals.py draw early_christian).

Facts: research/topics/early-christian-textiles-mosaics.md (F ids below are its facts; "period file"
facts are research/periods/01-early-christian.md's). Curtains hung in the arches of a basilica and
over its doors (F2 to F7, period file F174); the inventory of 471 lists them mostly in pairs, of silk
and linen, white and coloured, with bands, borders, clavi and rosettes (F5 to F7). The game hangs one
in every arch of both colonnades, as the palace mosaic of Sant'Apollinare Nuovo draws them (Image
candidates there): white linen strewn with small red rosettes, a purple band over a fringed hem,
hung from a rod between the capitals and knotted at about mid-height, so the aisles stay in view; and
a split pair inside each of the three west doors, drawn aside and tied back (F7, F22, F23). The
fixing (a rod, rings) is the game's choice (F19, F20: rods and rings are later), as are the colours.

The cloth's image: x across the flat cloth (it repeats every U_M metres), y up from the hem (one image
for V_M metres of cloth, the hem at its foot). It is square because the lightmap unwrap follows the
image's aspect (build_church.unwrap_lightmap), so it is drawn squeezed up.
Pure Python: tools/murals.py imports the layout, the church the material, the image and the curtains.
"""
from __future__ import annotations

import hashlib
import json
import math

from geom import Mesh

MATERIAL = "vela_linen"
IMAGE = "assets/murals/early_christian_vela.webp"
SIZE = (1024, 1024)
U_M, V_M = 1.0, 6.0  # m of flat cloth across one image width (repeating) and up one image height
THICK = 0.012        # m: the cloth's two faces this far apart
PLEAT_SLOPE = 1.1    # the folds' steepest slope (so each face of the cloth unwraps as one island)

# the drawn cloth (m on the flat cloth; up from the hem)
LINEN = (226, 218, 198)      # sRGB: undyed linen, a little warm
ROSETTE = (150, 52, 44)      # madder red
ROSETTE_EYE = (196, 150, 72)  # gold thread
BAND = (92, 48, 70)          # purple (a murex-like shade drawn in earth colours)
ROSETTE_R = 0.055            # m: radius of a rosette
ROSETTE_PITCH = (0.30, 0.34)  # m across and up, every other row shifted by half
FRINGE = 0.10                # m: the fringe at the hem
HEM_BAND = (0.16, 0.30)      # m above the hem: the purple band, gold lines at its edges
GOLD_LINE = 0.012
SEED = 471

# nave curtains, in the arcade's frame: x along it (centred between two columns), y across it, z up
NAVE_TOP = 5.43    # m: the cloth's top, 2 cm under the rod (in the capitals' bells)
NAVE_ROD = 5.45
NAVE_HALF = 1.40   # m: half the cloth's width at the top (the capitals' bells reach 0.37 from the axis)
NAVE_KNOT = 2.35   # m: the knot's middle; its underside is above head height
NAVE_KNOT_HALF = 0.10
NAVE_TAIL_HALF = 0.25  # at the hem (so 1.10 m stays clear on each side of the tail)
NAVE_HEM = 0.30
NAVE_CLOTH = 3.5   # m of flat cloth across (1.25 times the opening)
NAVE_PLEATS = 6
KNOT = (0.16, 0.14)  # m: the knot's radius and half height
ROD_R = 0.016

# door curtains, in the facade's frame: x out from the wall's inner face (into the church), y along it
DOOR_OFF = 0.22    # m: the rod's axis from the wall face
DOOR_REACH = 0.8   # m: the rod runs this far past each jamb
DOOR_RISE = 0.30   # m: the rod above the lintel
DOOR_TIE = 2.05    # m: the tie-backs' height (the cloth above starts over 2 m, so only the tails collide)
DOOR_TIE_W = 0.30  # m: a panel gathered at its tie
DOOR_HEM = 0.25
DOOR_PLEATS = 4
BRACKET = 0.03     # m: square section of the rod's wall brackets
EMBED = 0.05


def _sheet(xs, z_top, z_bot, n_s, n_z, cloth, pleats, z_hem, y0=0.0):
    """A closed hanging cloth: for each height z (top to bottom, n_z steps) the cloth runs across from
    xs(z)[0] to xs(z)[1], its folds as deep as its width gathered from `cloth` metres allows (the
    steepest slope PLEAT_SLOPE), its two faces THICK apart round y0. Per-corner uvs: across, the flat
    cloth (U_M per image); up, metres above the hem z_hem (V_M per image)."""
    rows = []
    for j in range(n_z + 1):
        z = z_top + (z_bot - z_top) * j / n_z
        xl, xr = xs(z)
        w = max(xr - xl, 1e-3)
        lam = w / pleats
        r = cloth / w
        a = min(math.sqrt(max(r * r - 1.0, 0.0)), PLEAT_SLOPE) * lam / (2 * math.pi)
        row = []
        for i in range(n_s + 1):
            f = i / n_s
            row.append((xl + f * w, y0 + a * math.sin(2 * math.pi * pleats * f), z, f * cloth / U_M,
                        (z - z_hem) / V_M))
        rows.append(row)
    verts, uvp, faces, uvs = [], [], [], []
    idx = {}
    for side, dy in ((0, -THICK / 2), (1, THICK / 2)):
        for j, row in enumerate(rows):
            for i, (x, y, z, u, v) in enumerate(row):
                idx[side, j, i] = len(verts)
                verts.append((x, y + dy, z))
                uvp.append((u, v))

    def quad(a, b, c, d, split=False):
        # wound outward; the folded faces are not planar, so they are two triangles
        for f in ((d, c, b), (d, b, a)) if split else ((d, c, b, a),):
            faces.append(f)
            uvs.append([uvp[k] for k in f])

    for j in range(n_z):
        for i in range(n_s):
            # front (-y) and back (+y) faces
            quad(idx[0, j, i], idx[0, j, i + 1], idx[0, j + 1, i + 1], idx[0, j + 1, i], True)
            quad(idx[1, j, i + 1], idx[1, j, i], idx[1, j + 1, i], idx[1, j + 1, i + 1], True)
    for j in range(n_z):  # the two side edges
        quad(idx[1, j, 0], idx[0, j, 0], idx[0, j + 1, 0], idx[1, j + 1, 0])
        quad(idx[0, j, n_s], idx[1, j, n_s], idx[1, j + 1, n_s], idx[0, j + 1, n_s])
    for i in range(n_s):  # top and bottom edges
        quad(idx[0, 0, i], idx[1, 0, i], idx[1, 0, i + 1], idx[0, 0, i + 1])
        quad(idx[0, n_z, i + 1], idx[1, n_z, i + 1], idx[1, n_z, i], idx[0, n_z, i])
    return Mesh(verts, faces, MATERIAL, None, uvs)


def _knot(cx, cz, z_hem):
    """The knot: a squat round lump (16 sides, 8 rings) at (cx, 0, cz)."""
    r, hh = KNOT
    n, m = 12, 6
    verts = [(cx, 0.0, cz - hh)]
    for k in range(1, m):
        t = math.pi * k / m
        for i in range(n):
            a = 2 * math.pi * i / n
            verts.append((cx + r * math.sin(t) * math.cos(a), r * math.sin(t) * math.sin(a) * 0.8,
                          cz - hh * math.cos(t)))
    verts.append((cx, 0.0, cz + hh))
    top = len(verts) - 1
    faces = []
    for i in range(n):
        faces.append((0, 1 + (i + 1) % n, 1 + i))
    for k in range(m - 2):
        for i in range(n):
            a, b = 1 + k * n + i, 1 + k * n + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    base = 1 + (m - 2) * n
    for i in range(n):
        faces.append((base + i, base + (i + 1) % n, top))
    uvs = [[((math.atan2(verts[k][1], verts[k][0] - cx) % (2 * math.pi)) * r / U_M,
             (verts[k][2] - z_hem) / V_M) for k in f] for f in faces]
    return Mesh(verts, faces, MATERIAL, None, uvs)


def rod(x0, x1, y, z, material):
    """An 8-sided rod along x from x0 to x1 (its ends buried in what it meets)."""
    n = 8
    ring = [(ROD_R * math.cos(2 * math.pi * k / n + math.pi / 8), ROD_R * math.sin(2 * math.pi * k / n + math.pi / 8))
            for k in range(n)]
    verts = [(x0, y + a, z + b) for a, b in ring] + [(x1, y + a, z + b) for a, b in ring]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    faces += [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    return Mesh(verts, faces, material)


def _nave_profile(z, half):
    if z >= NAVE_KNOT:
        u = (z - NAVE_KNOT) / (NAVE_TOP - NAVE_KNOT)
        h = NAVE_KNOT_HALF + (half - NAVE_KNOT_HALF) * u ** 0.55
    else:
        u = (NAVE_KNOT - z) / (NAVE_KNOT - NAVE_HEM)
        h = NAVE_KNOT_HALF + (NAVE_TAIL_HALF - NAVE_KNOT_HALF) * u ** 1.6  # flares toward the hem
    return -h, h


def nave_curtain(z0, half=NAVE_HALF):
    """One arch's curtain, `half` wide each side at the top (its cloth in proportion), centred on
    x = 0 in the arcade's plane (y = 0), the floor at z0:
    [(mesh, collide)]: the cloth above the knot, the knot and the tail below it, which collides (the
    two parts of the cloth overlap 3 cm inside the knot). The rod is `rod`'s."""
    hem = z0 + NAVE_HEM

    cloth = NAVE_CLOTH * half / NAVE_HALF

    def prof(z):
        return _nave_profile(z - z0, half)

    upper = _sheet(prof, z0 + NAVE_TOP, z0 + NAVE_KNOT, 4 * NAVE_PLEATS, 12, cloth, NAVE_PLEATS, hem)
    tail = _sheet(prof, z0 + NAVE_KNOT - 0.03, hem, 12, 10, cloth, NAVE_PLEATS, hem)
    knot = _knot(0.0, z0 + NAVE_KNOT, hem)
    return [(upper, False), (tail, True), (knot, False)]


def _tied(free_top, fixed, tie_free, tie_w, z_top, tie, hem, cloth, pleats):
    """A panel hung from z_top whose edge at x = `fixed` stays put while its free edge sweeps from
    free_top (at the top) to tie_free (at the tie), where it is gathered tie_w wide toward `fixed`
    and tied; below, it hangs to the hem. [(mesh, collide)] in the sheet frame (x along, y across)."""
    s = 1.0 if fixed > free_top else -1.0

    def prof(z):
        if z >= tie:
            u = (z - tie) / (z_top - tie)
            free = tie_free + (free_top - tie_free) * u
            far = fixed - (fixed - (tie_free + s * tie_w)) * (1.0 - u) ** 0.7
        else:
            u = (tie - z) / (tie - hem)
            free = tie_free - s * 0.05 * u
            far = tie_free + s * (tie_w + 0.08 * u)
        return (free, far) if s > 0 else (far, free)

    upper = _sheet(prof, z_top, tie, 4 * pleats, 10, cloth, pleats, hem)
    lower = _sheet(prof, tie + 0.03, hem, 8, 8, cloth, pleats, hem)
    knot = _knot(tie_free + s * tie_w / 2, tie, hem)  # the tie, hiding the join
    return [(upper, False), (lower, True), (knot, tie - KNOT[1] < 2.0)]


def end_curtain(z0, x_free, x_fixed):
    """The curtain of an end bay, narrowed by the respond: one panel from the capital at x_free to the
    respond at x_fixed, drawn to the respond and tied there (centred frame as nave_curtain's)."""
    s = 1.0 if x_fixed > x_free else -1.0
    width = abs(x_fixed - x_free)
    tie_free = x_fixed - s * (DOOR_TIE_W + 0.03)
    return _tied(x_free, x_fixed, tie_free, DOOR_TIE_W, z0 + NAVE_TOP, z0 + DOOR_TIE, z0 + NAVE_HEM,
                 1.25 * width, NAVE_PLEATS)


def door_curtains(half_w, door_h, z0):
    """The split pair inside a door of half width `half_w` and height `door_h`, in the facade's frame
    (x from the wall's inner face into the church, y along the wall, centred on the door), on the
    floor at z0: [(mesh, collide)]: each panel drawn aside to its jamb and tied back (the part below
    the tie collides; it stands beside the opening, not in it). The rod is `door_rod`'s."""
    out = []
    z_top = z0 + door_h + DOOR_RISE - 0.02
    y_end = half_w + DOOR_REACH - 0.05
    tie = z0 + DOOR_TIE
    hem = z0 + DOOR_HEM
    cloth = 1.25 * y_end
    for s in (1.0, -1.0):
        for m, coll in _tied(0.0, s * y_end, s * (half_w + 0.12), DOOR_TIE_W, z_top, tie, hem, cloth, DOOR_PLEATS):
            # the sheet hangs across y in the facade's frame: turn (x, y) -> (y_off, x)
            verts = [(DOOR_OFF + y, x, z) for x, y, z in m.verts]
            faces = [tuple(reversed(f)) for f in m.faces]
            uvs = [list(reversed(u)) for u in m.uvs]
            out.append((Mesh(verts, faces, MATERIAL, None, uvs), coll))
    return out


def door_rod(half_w, door_h, z0, metal):
    """The door curtains' rod and its two brackets into the wall, in the facade's frame."""
    from kit import box
    z = z0 + door_h + DOOR_RISE
    y = half_w + DOOR_REACH
    r = rod(-y, y, 0.0, 0.0, metal)
    r = Mesh([(DOOR_OFF + b, a, z + c) for a, b, c in r.verts], [tuple(reversed(f)) for f in r.faces], metal)
    b = BRACKET / 2
    brackets = [box(-EMBED, DOOR_OFF + b, yy - b, yy + b, z - b, z + b, metal) for yy in (-y + 0.03, y - 0.03)]
    return [r] + brackets


def layout_hash(version):
    """sha256 of everything the drawn cloth depends on (tools/murals.py records it)."""
    blob = json.dumps({"size": SIZE, "u_m": U_M, "v_m": V_M, "linen": LINEN, "rosette": ROSETTE,
                       "eye": ROSETTE_EYE, "band": BAND, "rosette_r": ROSETTE_R, "pitch": ROSETTE_PITCH,
                       "fringe": FRINGE, "hem_band": HEM_BAND, "gold_line": GOLD_LINE, "seed": SEED,
                       "painter": version}, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()
