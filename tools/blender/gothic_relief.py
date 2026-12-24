"""Gothic relief: the carved and moulded parts that stand proud of a wall or crown a spire (pure Python).

Every piece is a closed mesh (or several closed pieces merged, not welded). Pieces that lie against a
wall face reach 5 cm into it, and pieces meet each other by interpenetrating, never flush: coplanar
overlapping faces bake black (AGENTS.md, Known limitations).

Wall pieces are for a wall face at x = `x_face` facing -x (the west front): their 2D outlines are
(y, z), and they stand out toward -x. Geometric ornament only, no figures.
"""
from __future__ import annotations

import math

import kit
from church import extrude
from geom import merge, rotate_z, translate

EMBED = 0.05  # how far a piece reaches into the wall or the piece it stands on


def _x_range(x_face, proud):
    return x_face - proud, x_face + EMBED


def arch_band(kind, span, gap, t, n=16):
    """Convex quads (y, z) of a band following an arch of `span` (springing at z = 0, centred on
    y = 0), from `gap` to `gap + t` outside its intrados."""
    inner = kit._offset_arch(kind, span, gap, n)
    outer = kit._offset_arch(kind, span, gap + t, n)
    return [(inner[i], outer[i], outer[i + 1], inner[i + 1]) for i in range(len(inner) - 1)]


def ring_band(r0, r1, n):
    """Convex quads (y, z) of a ring from radius r0 to r1 about the origin, in n segments."""
    out = []
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        out.append(((r0 * math.cos(a0), r0 * math.sin(a0)), (r1 * math.cos(a0), r1 * math.sin(a0)),
                    (r1 * math.cos(a1), r1 * math.sin(a1)), (r0 * math.cos(a1), r0 * math.sin(a1))))
    return out


def _wall_prisms(polys, dy, dz, x_face, proud, material):
    x0, x1 = _x_range(x_face, proud)
    return merge([extrude([(y + dy, z + dz) for y, z in p], "x", x0, x1, material) for p in polys], material)


def hood(span, spring, y_mid, x_face, material, gap=0.06, t=0.16, proud=0.14, stop=0.12, kind="pointed", n=16):
    """Hood mould (label) over a pointed opening of `span` springing at `spring`: an arch band with a
    short horizontal return (label stop) at each foot."""
    parts = [_wall_prisms(arch_band(kind, span, gap, t, n), y_mid, spring, x_face, proud, material)]
    x0, x1 = _x_range(x_face, proud)
    h = span / 2
    for s in (-1, 1):
        a, b = h + gap, h + gap + t + stop
        ys = sorted((y_mid + s * a, y_mid + s * b))
        parts.append(kit.box(x0, x1, ys[0], ys[1], spring - t, spring + 0.02, material))
    return merge(parts, material)


def ring(r0, r1, yc, zc, x_face, material, proud=0.2, n=48):
    """Moulded ring on the wall round a circle (a rose frame, an oculus in a gable)."""
    return _wall_prisms(ring_band(r0, r1, n), yc, zc, x_face, proud, material)


def string_course(y0, y1, z, x_face, material, proud=0.3, height=0.45):
    """Horizontal moulding along the wall from y0 to y1, its foot at z: a sloped drip below, a fillet
    and a sloped top (a convex profile)."""
    xe = x_face + EMBED
    xf = x_face - proud
    prof = [(xe, z), (x_face - 0.4 * proud, z), (xf, z + 0.3 * height), (xf, z + 0.65 * height), (xe, z + height)]
    return extrude(prof, "y", y0, y1, material)


PLINTH = (0.35, 0.65)  # base course: how far it stands out, height


def plinth(y0, y1, x_face, material, proud=PLINTH[0], height=PLINTH[1]):
    """Projecting base course at the foot of the wall, its top chamfered back to the wall."""
    xe = x_face + EMBED
    xf = x_face - proud
    prof = [(xe, 0.0), (xf, 0.0), (xf, 0.7 * height), (x_face - 0.15 * proud, height), (xe, height)]
    return extrude(prof, "y", y0, y1, material)


def buttress(y0, y1, stages, x_face, material, cap=1.2):
    """Buttress against the wall from y0 to y1: `stages` are (z0, z1, depth) from the bottom, each
    narrower than the one below (a stage's own z0 is ignored after the first: it starts on the top of
    the set-off below); each set-off is a 45-degree weathering slope, and the top stage ends
    in a slope (rise `cap` per metre of depth) back to the wall. Returns (meshes, footprint of the
    lowest stage in front of the wall face as (x0, x1, y0, y1))."""
    xe = x_face + EMBED
    meshes = []
    z0 = stages[0][0]
    for i, (_, z1, d) in enumerate(stages):
        xf = x_face - d
        if i + 1 < len(stages):
            xn = x_face - stages[i + 1][2]
            top = z1 + (xn - xf)
            prof = [(xf, z0), (xe, z0), (xe, top), (xn, top), (xf, z1)]
            z0 = top  # the next stage stands on this one's top (faces back to back, sides not overlapping)
        else:
            prof = [(xf, z0), (xe, z0), (xe, z1 + cap * (xe - xf)), (xf, z1)]
        meshes.append(extrude(prof, "y", y0, y1, material))
    d0 = stages[0][2]
    return meshes, (x_face - d0, x_face, y0, y1)


def colonnette(r, z0, z1, material, segments=8, rings=0):
    """A slender shaft with a moulded base and a capital, standing at the origin from z0 to z1 (the
    abacus top), with `rings` annulets evenly up the shaft. Its plan is within 1.7 r of the axis."""
    ps, ph = 3.0 * r, min(0.5, 0.3 * (z1 - z0))
    bh, ch, ah = 0.7 * r, 2.0 * r, 0.5 * r
    sh = (z1 - z0) - ph - bh - ch - ah
    if sh <= 0:
        raise ValueError(f"colonnette: {z1 - z0:.2f} m is too short for its base and capital")
    m = kit.column(r, sh, material, segments=segments, taper=1.0, plinth=(ps, ph), base_h=bh, capital_h=ch,
                   abacus=(3.4 * r, ah))
    parts = [m]
    s0 = ph + bh
    for k in range(1, rings + 1):
        z = s0 + sh * k / (rings + 1)
        parts.append(kit.lathe([(0, z - 0.5 * r), (1.4 * r, z - 0.5 * r), (1.4 * r, z + 0.5 * r), (0, z + 0.5 * r)],
                               segments, material))
    return translate(merge(parts, material), 0.0, 0.0, z0)


def crocket(p, angle, size, material):
    """A small carved knob (crocket) at point p, turned by `angle` radians about the vertical."""
    m = kit.box(-0.55 * size, 0.55 * size, -0.5 * size, 0.5 * size, -0.45 * size, 0.45 * size, material)
    m = rotate_z(m, math.degrees(angle))
    return translate(m, *p)


def finial(x, y, z, size, material, segments=8):
    """Finial on an apex at (x, y, z): a short square post (its foot 0.6 size down, in the apex) and
    a turned bud on it, about 1.5 size tall above the apex."""
    s = size
    post = kit.box(x - 0.16 * s, x + 0.16 * s, y - 0.16 * s, y + 0.16 * s, z - 0.6 * s, z + 0.35 * s, material)
    z0 = z + 0.3 * s
    bud = kit.lathe([(0, z0), (0.2 * s, z0), (0.34 * s, z0 + 0.3 * s), (0.3 * s, z0 + 0.6 * s), (0.12 * s, z0 + 0.95 * s),
                     (0, z0 + 1.2 * s)], segments, material, center=(x, y))
    return merge([post, bud], material)


def spire_detail(cx, cy, z0, half_width, height, material, sides=8, rib=0.3, proud=0.16, step=2.4,
                 crocket_size=0.34, finial_size=1.2):
    """Ribs on the arrises of a `kit.spire(half_width, height, sides=sides)` standing at (cx, cy, z0),
    crockets climbing each rib every `step` metres, and a finial on the apex."""
    rad = half_width / math.cos(math.pi / sides)
    apex = (cx, cy, z0 + height)
    parts = []
    for k in range(sides):
        a = math.pi / sides + 2 * math.pi * k / sides
        v = (cx + rad * math.cos(a), cy + rad * math.sin(a), z0)
        nrm = (height * math.cos(a), height * math.sin(a), rad)
        ln = math.sqrt(sum(c * c for c in nrm))
        nrm = tuple(c / ln for c in nrm)
        edge = math.hypot(rad, height)
        stop = 0.6 * finial_size / edge  # the ribs stop under the finial

        def on(t, off):
            return tuple(v[i] + t * (apex[i] - v[i]) + off * nrm[i] for i in range(3))

        parts.append(kit.arc_beam(on(0.0, proud), on(1.0 - stop, proud), 0.0, rib, proud + 0.15, material, n=1))
        n_c = int((edge * (1.0 - stop) - 1.5) // step)
        for j in range(1, n_c + 1):
            t = j * step / edge
            parts.append(crocket(on(t, proud + 0.1), a, crocket_size, material))
    parts.append(finial(apex[0], apex[1], apex[2], finial_size, material))
    return merge(parts, material)


def pyramid_trim(cx, cy, z0, hw, height, material, crockets=2):
    """Crockets on the four arrises and a finial for a `kit.spire(hw, height, sides=4)` standing at
    (cx, cy, z0) (a pinnacle's spire)."""
    parts = []
    rad = hw * math.sqrt(2)
    size = max(0.12, 0.4 * hw)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        for j in range(1, crockets + 1):
            t = j / (crockets + 1.5)
            r = rad * (1 - t) + 0.25 * size
            parts.append(crocket((cx + r * math.cos(a), cy + r * math.sin(a), z0 + t * height), a, size, material))
    parts.append(finial(cx, cy, z0 + height, max(0.35, 1.05 * hw), material))
    return merge(parts, material)


def pinnacle(cx, cy, z0, half_w, shaft_h, spire_h, material, crockets=2):
    """Pinnacle standing at (cx, cy, z0): a square shaft, a four-sided spire a little wider than the
    shaft, crockets on its four arrises and a finial."""
    parts = [kit.box(cx - half_w, cx + half_w, cy - half_w, cy + half_w, z0, z0 + shaft_h, material)]
    zs = z0 + shaft_h
    hw = 1.15 * half_w
    parts.append(translate(kit.spire(hw, spire_h, material, sides=4), cx, cy, zs))
    parts.append(pyramid_trim(cx, cy, zs, hw, spire_h, material, crockets))
    return merge(parts, material)


def gable_trim(y_mid, length, base_z, apex_z, x_front, material, crockets=True, finial_size=0.0,
               crocket_clear=0.0, coping=0.16, proud=0.12, step=0.7, size=0.3):
    """Raised coping along the two sloping edges of a gable (wimperg) whose front face is at x_front
    (base from y_mid -/+ length/2 at base_z to the apex at (y_mid, apex_z)), crockets along the
    copings (none within `crocket_clear` metres of the apex height), and an optional finial."""
    parts = []
    x0, x1 = x_front - proud, x_front + EMBED
    half = length / 2
    slope_len = math.hypot(half, apex_z - base_z)
    for s in (-1, 1):
        p0 = (y_mid + s * half, base_z)
        p1 = (y_mid, apex_z)
        d = ((p1[0] - p0[0]) / slope_len, (p1[1] - p0[1]) / slope_len)
        nrm = (-d[1], d[0])
        if nrm[1] < 0:  # outward and upward from the gable
            nrm = (d[1], -d[0])
        a = (p0[0] - nrm[0] * coping * 0.4, p0[1] - nrm[1] * coping * 0.4)
        b = (p1[0] - nrm[0] * coping * 0.4, p1[1] - nrm[1] * coping * 0.4)
        poly = [a, b, (b[0] + nrm[0] * coping, b[1] + nrm[1] * coping), (a[0] + nrm[0] * coping, a[1] + nrm[1] * coping)]
        parts.append(extrude(poly, "x", x0, x1, material))
        if crockets:
            n_c = int(slope_len // step)
            for j in range(1, n_c):
                t = j * step / slope_len
                y, z = p0[0] + t * (p1[0] - p0[0]), p0[1] + t * (p1[1] - p0[1])
                y, z = y + nrm[0] * 0.5 * coping, z + nrm[1] * 0.5 * coping  # on the coping
                tip = (y + d[0] * 0.45 * size + nrm[0] * size, z + d[1] * 0.45 * size + nrm[1] * size)
                if tip[1] > apex_z - crocket_clear:
                    continue
                # a leaf that sprouts from the coping and curls toward the apex
                leaf = [(y - d[0] * 0.5 * size, z - d[1] * 0.5 * size), (y + d[0] * 0.5 * size, z + d[1] * 0.5 * size), tip]
                parts.append(extrude(leaf, "x", x0 - 0.02, x0 + 0.6 * size, material))
    if finial_size > 0:
        parts.append(finial((x0 + x1) / 2, y_mid, apex_z + 0.2 * finial_size, finial_size, material))
    return merge(parts, material)


def gable_inradius(length, rise):
    """Inradius of an isosceles gable `length` wide and `rise` high (its incentre stands that high
    above the base, on the axis)."""
    side = math.hypot(length / 2, rise)
    return (length * rise / 2) / ((length + 2 * side) / 2)


def blind_arcade(y0, y1, arches, z_foot, spring, x_face, material, r=0.09, t=0.14, proud=0.14):
    """A row of `arches` pointed arches in relief between y0 and y1: colonnettes from z_foot to the
    springing (shared between neighbours) and arch bands over them."""
    pitch = (y1 - y0) / arches
    parts = []
    xc = x_face - r - 0.02
    for j in range(arches + 1):
        y = y0 + j * pitch
        parts.append(translate(colonnette(r, z_foot, spring, material), xc, y, 0.0))
    for j in range(arches):
        yc = y0 + (j + 0.5) * pitch
        parts.append(_wall_prisms(arch_band("pointed", pitch, 0.0, t, 12), yc, spring, x_face, proud, material))
    return merge(parts, material)


def gargoyle(x_face, y, z, material, length=1.5, width=0.34):
    """A gargoyle: a carved water spout in the shape of a crouching beast, thrown `length` out from
    the wall face at (x_face, y) toward -x, its throat at z. Convex pieces that reach into each other:
    the body, the skull and the lower jaw with the open mouth between them, two ears, two folded
    wings and two forepaws gripping the wall."""
    e, L, w = EMBED, length, width / 2

    def xz(pts):
        return [(x_face - d, z + h) for d, h in pts]

    def piece(pts, y0, y1):
        return extrude(xz(pts), "y", y + y0, y + y1, material)

    parts = [
        piece([(-e, -0.26), (0.72 * L, -0.15), (0.72 * L, 0.17), (-e, 0.24)], -w, w),              # body and neck
        piece([(0.66 * L, 0.02), (L, 0.07), (0.97 * L, 0.2), (0.8 * L, 0.3), (0.66 * L, 0.2)], -0.8 * w, 0.8 * w),   # skull
        piece([(0.66 * L, -0.17), (0.93 * L, -0.15), (0.95 * L, -0.07), (0.66 * L, -0.03)], -0.7 * w, 0.7 * w),      # jaw
    ]
    for s in (-1, 1):
        a, b = sorted((s * 0.3 * w, s * 0.85 * w))
        parts.append(piece([(0.7 * L, 0.2), (0.8 * L, 0.26), (0.68 * L, 0.46)], a, b))                # ear
        a, b = sorted((s * (w - e), s * (w + 0.07)))
        parts.append(piece([(0.02, 0.0), (0.5 * L, 0.02), (0.3 * L, 0.5), (0.02, 0.36)], a, b))       # wing
        a, b = sorted((s * 0.45 * w, s * 1.25 * w))
        parts.append(piece([(-e, -0.52), (0.16, -0.5), (0.3, -0.2), (-e, -0.2)], a, b))               # forepaw
    return merge(parts)
