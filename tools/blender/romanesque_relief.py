"""Romanesque west front relief: stepped semicircular portal, blind arcades, Lombard bands,
pilaster strips (lesenes), moulded string courses, window frame and belfry trim (pure Python).

Historically grounded in 11th-12th century Romanesque architecture (research/periods/03-romanesque.md
F2, F14, F17): semicircular arches, blind arcading, Lombard corbel-table bands under rooflines and
string courses, flat pilaster strips, and stepped recessed portal orders with jamb colonnettes.
Geometric ornament only, no figures.

Every piece is a closed mesh (or several closed pieces merged, not welded), reaching EMBED (5 cm)
into its wall face, never flush; perpendicular bands meeting at a corner are offset by 1 cm in height
so coplanar overlapping faces never bake black.
"""
from __future__ import annotations

import math

import gothic_relief as gr
import kit
from church import extrude
from geom import merge, rotate_z, translate

EMBED = gr.EMBED  # 0.05 m


def _wall_prisms(polys, dy, dz, x_face, proud, material):
    return gr._wall_prisms(polys, dy, dz, x_face, proud, material)


def _around_center(mesh, cx, cy, deg):
    """Rotate a mesh built for the -x face about vertical axis (cx, cy) by `deg` degrees."""
    if deg == 0:
        return mesh
    m = translate(mesh, -cx, -cy, 0.0)
    m = rotate_z(m, deg)
    return translate(m, cx, cy, 0.0)


def _stepped_jamb(s, half, orders, x_face, z1, material):
    """One jamb of the portal on side s (+1 or -1) as a single stepped block from the ground to z1:
    each order steps out by its gap and stands proud by its depth. One block, so every visible face
    is a face of its own: as three boxes side by side, each reveal was one long face of which only
    the front 28 cm showed, the rest lying in a 2 cm slit against the next box, and the never-visible
    test (build_church.hidden_faces, rays starting 2 cm off the face) took the whole reveal for
    hidden and it baked black (2026-12-07). The caps are rectangles (faces must be convex)."""
    xe = x_face + EMBED
    ys = [half + gap for gap, _, _ in orders] + [half + orders[-1][0] + orders[-1][1]]
    xs = [x_face - proud for _, _, proud in orders]
    b = kit.Builder()

    def quad(p, q, normal):
        # vertical rectangle over the plan segment p-q, wound so that it faces `normal`
        (x0, y0), (x1, y1) = p, q
        pts = [(x0, s * y0, 0.0), (x1, s * y1, 0.0), (x1, s * y1, z1), (x0, s * y0, z1)]
        ex, ey = x1 - x0, s * (y1 - y0)
        nx, ny = ey * z1, -ex * z1  # (edge) x (up)
        b.face(pts if nx * normal[0] + ny * normal[1] > 0 else pts[::-1])

    for k, x in enumerate(xs):
        back = xe if k == 0 else xs[k - 1]
        quad((x, ys[k]), (back, ys[k]), (0, -s))  # reveal facing the door axis
        quad((x, ys[k]), (x, ys[k + 1]), (-1, 0))  # front of this order
    # the outer side, the back and the caps are cut at every step, so that each edge is shared by
    # exactly two faces (test_raw_meshes_closed)
    cuts = xs[::-1] + [xe]  # front to back
    for xa, xb in zip(cuts, cuts[1:]):
        quad((xa, ys[-1]), (xb, ys[-1]), (0, s))  # outer side
    for k, x in enumerate(xs):
        quad((xe, ys[k]), (xe, ys[k + 1]), (1, 0))  # back, inside the wall
        ya, yb = sorted((s * ys[k], s * ys[k + 1]))
        for xa, xb in zip(cuts, cuts[1:]):
            if xa >= x:
                b.face([(xa, ya, z1), (xb, ya, z1), (xb, yb, z1), (xa, yb, z1)])  # top, faces up
                b.face([(xa, ya, 0.0), (xa, yb, 0.0), (xb, yb, 0.0), (xb, ya, 0.0)])  # bottom, faces down
    return b.mesh(material)


def _arch_roll(xc, radius, spring, r, foot, material, segments=24, sides=8):
    """A round moulding (roll) of radius r on a semicircle of `radius` about the door axis, in the
    plane x = xc, springing at z = spring; both ends run `foot` straight down, into what they stand
    on. One closed tube: every face is a planar quad, the two ends are capped."""
    rings = []

    def ring(yc, zc, ey, ez):
        # section in the plane through (xc, yc, zc) spanned by x and the radial direction (ey, ez)
        return [(xc + r * math.cos(2 * math.pi * k / sides), yc + r * math.sin(2 * math.pi * k / sides) * ey,
                 zc + r * math.sin(2 * math.pi * k / sides) * ez) for k in range(sides)]

    rings.append(ring(radius, spring - foot, 1.0, 0.0))
    for j in range(segments + 1):
        a = math.pi * j / segments
        ey, ez = math.cos(a), math.sin(a)
        if j == segments:
            ey, ez = -1.0, 0.0  # exactly horizontal, so the foot below it is a true rectangle
        elif j == 0:
            ey, ez = 1.0, 0.0
        rings.append(ring(radius * ey, spring + radius * ez, ey, ez))
    rings.append(ring(-radius, spring - foot, -1.0, 0.0))
    b = kit.Builder()
    for ra, rb in zip(rings, rings[1:]):
        ca = [sum(p[d] for p in ra) / sides for d in range(3)]
        cb = [sum(p[d] for p in rb) / sides for d in range(3)]
        mid = [(ca[d] + cb[d]) / 2 for d in range(3)]
        for k in range(sides):
            quad = [ra[k], ra[(k + 1) % sides], rb[(k + 1) % sides], rb[k]]
            b.face(_facing(quad, [sum(p[d] for p in quad) / 4 - mid[d] for d in range(3)]))
    b.face(_facing(rings[0], (0.0, 0.0, -1.0)))
    b.face(_facing(rings[-1], (0.0, 0.0, -1.0)))
    return b.mesh(material)


def _facing(pts, out):
    """`pts` (a planar polygon) wound so that its normal points along `out`."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = pts[0], pts[1], pts[2]
    ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - bx, cy - by, cz - bz
    n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
    return list(pts) if n[0] * out[0] + n[1] * out[1] + n[2] * out[2] > 0 else list(pts)[::-1]


def portal(door_w, door_h, x_face, material):
    """Stepped Romanesque west portal with three recessed semicircular orders, a detached shaft in
    each angle of the jambs carrying a roll moulding in the same angle of the arch, impost bands and
    an outer round hood mould. Projects toward -x from `x_face`,
    leaving the doorway (|y| <= door_w/2, z <= door_h) completely open.
    Returns (meshes, colliders) where colliders stop at `x_face`."""
    spring = door_h - door_w / 2
    half = door_w / 2
    # Three stepped orders: (gap outside door_w/2, band width, proud depth from x_face)
    orders = (
        (0.06, 0.28, 0.28),
        (0.36, 0.28, 0.56),
        (0.66, 0.30, 0.84),
    )
    parts = []
    xe = x_face + EMBED
    for s in (-1, 1):
        parts.append(_stepped_jamb(s, half, orders, x_face, spring - 0.14, material))
    for i, (gap, t, proud) in enumerate(orders):
        # Semicircular archivolt band above springing
        parts.append(_wall_prisms(gr.arch_band("round", door_w, gap, t, 20), 0.0, spring, x_face, proud, material))
        # A detached shaft (nook shaft) in the angle between this order's front and the next order's
        # reveal (research/periods/03-romanesque.md F42): it stands clear of both faces by 3 to 4 cm,
        # so nothing is flush and no face runs on inside the jamb. It carries an impost block of its
        # own, set in the angle between the two orders' imposts (staggered in height between them),
        # and above that a roll moulding in the same angle of the arch.
        if i + 1 < len(orders):
            r = 0.065
            nook_z0 = spring - 0.16 - (i + 0.5) * 0.005
            xc = x_face - proud - 0.14
            y_reveal = half + orders[i + 1][0]
            for s in (-1, 1):
                yc = s * (y_reveal - 0.15)
                parts.append(translate(gr.colonnette(r, 0.0, nook_z0 + 0.02, material, segments=10), xc, yc, 0.0))
                ya, yb = sorted((s * (y_reveal - 0.27), s * (y_reveal + EMBED)))
                parts.append(kit.box(x_face - proud - 0.26, x_face - proud + EMBED, ya, yb, nook_z0, nook_z0 + 0.18,
                                     material))
            parts.append(_arch_roll(xc, y_reveal - 0.15, spring, r, 0.03, material))
        # Impost moulding across the top of each jamb order (staggered 1 cm per order to avoid coplanar overlap)
        impost_z0 = spring - 0.16 - i * 0.005
        impost_z1 = spring + 0.02 - i * 0.005
        for s in (-1, 1):
            ya, yb = sorted((s * (half + gap - 0.03), s * (half + gap + t + 0.04)))
            parts.append(kit.box(x_face - proud - 0.05, xe, ya, yb, impost_z0, impost_z1, material))

    # Outer round hood mould (label) with horizontal returns at springing
    parts.append(gr.hood(door_w, spring, 0.0, x_face, material, gap=0.98, t=0.14, proud=0.94, stop=0.18,
                         kind="round", n=24))

    # Shallow moulded weather-hood / cornice capping the portal above the outer archivolt crown
    crown = spring + half + 0.98 + 0.14
    outer_y = half + 0.98 + 0.14 + 0.24
    parts.append(gr.string_course(-outer_y, outer_y, crown + 0.06, x_face, material, proud=0.98, height=0.22))

    # Colliders for the two flanking jamb blocks (stop cleanly at x_face, outside |y| <= door_w/2)
    max_proud = orders[-1][2]
    max_y = half + orders[-1][0] + orders[-1][1]
    min_y = half + orders[0][0]
    colliders = [
        (x_face - max_proud, x_face, min_y, max_y, spring),
        (x_face - max_proud, x_face, -max_y, -min_y, spring),
    ]
    return [merge(parts, material)], colliders


def round_blind_arcade(y0, y1, arches, z_foot, spring, x_face, material, r=0.095, t=0.15, proud=0.16):
    """Row of `arches` semicircular blind arches in relief between y0 and y1 on a -x wall face:
    colonnettes from z_foot to spring (shared between neighbours) and semicircular arch bands."""
    pitch = (y1 - y0) / arches
    parts = []
    xc = x_face - r - 0.02
    for j in range(arches + 1):
        y = y0 + j * pitch
        parts.append(translate(gr.colonnette(r, z_foot, spring, material, segments=8), xc, y, 0.0))
    for j in range(arches):
        yc = y0 + (j + 0.5) * pitch
        parts.append(_wall_prisms(gr.arch_band("round", pitch, 0.0, t, 14), yc, spring, x_face, proud, material))
    return merge(parts, material)


def relief_arcade(y0, y1, arches, z0, z_sill, spring, z_top, x_face, material, opening=0.7, proud=0.14, n=10):
    """Blind arcade as one relief panel on a -x wall face between y0 and y1: a sill band (z0 to
    z_sill), `arches` round-headed niches of width `opening` standing on it and springing at `spring`,
    flat strips between them and a band above up to z_top. Every edge is splayed at 45 degrees (the
    niches narrow toward the wall, the rim widens into it), so the sides lean less than
    smart_project's 66 degrees from the front and the whole panel unwraps as ONE lightmap island:
    the same arcade built of colonnettes and arch prisms made about 1,000 islands a run, which
    squeezed the map of whatever material it was in to points (black piers, 2026-12-07). The back
    lies EMBED inside the wall."""
    d = proud + EMBED
    xf, xb = x_face - proud, x_face + EMBED
    pitch = (y1 - y0) / arches
    h = opening / 2
    hb = h - d
    if hb <= 0.02 or pitch - opening < 0.1:
        raise ValueError("relief_arcade: niches too narrow or too close for the splay")
    back = {}  # front (y, z) -> back (y, z)

    def rim(y, z):
        return (y - d if y == y0 else y + d if y == y1 else y, z - d if z == z0 else z + d if z == z_top else z)

    polys = []  # front faces, counter-clockwise in (y, z)
    for i in range(arches):
        ya, yb, yc = y0 + i * pitch, y0 + (i + 1) * pitch, y0 + (i + 0.5) * pitch
        if i == arches - 1:
            yb = y1
        la, lb = yc - h, yc + h
        arc = [(yc + h * math.cos(math.pi * k / n), spring + h * math.sin(math.pi * k / n)) for k in range(n + 1)]
        arc[0], arc[n] = (lb, spring), (la, spring)
        top = [(y, z_top) for y, _ in arc]
        for q in (((ya, z0), (la, z0), (la, z_sill), (ya, z_sill)), ((la, z0), (lb, z0), (lb, z_sill), (la, z_sill)),
                  ((lb, z0), (yb, z0), (yb, z_sill), (lb, z_sill)),
                  ((ya, z_sill), (la, z_sill), (la, spring), (ya, spring)),
                  ((lb, z_sill), (yb, z_sill), (yb, spring), (lb, spring)),
                  ((ya, spring), (la, spring), (la, z_top), (ya, z_top)),
                  ((lb, spring), (yb, spring), (yb, z_top), (lb, z_top))):
            polys.append(q)
        for k in range(n):
            polys.append((arc[k + 1], arc[k], top[k], top[k + 1]))
        # the niche's edge moves toward its middle on the way into the wall
        back[(la, z_sill)], back[(lb, z_sill)] = (yc - hb, z_sill + d), (yc + hb, z_sill + d)
        for k in range(n + 1):
            back[arc[k]] = (yc + hb * math.cos(math.pi * k / n), spring + hb * math.sin(math.pi * k / n))
        back[arc[0]], back[arc[n]] = (yc + hb, spring), (yc - hb, spring)

    def bk(p):
        return back.get(p) or rim(*p)

    b = kit._Builder()
    used = {}
    for q in polys:
        for a, c in zip(q, q[1:] + q[:1]):
            used[(a, c)] = used.get((a, c), 0) + 1
    for q in polys:
        b.face([(xf, y, z) for y, z in reversed(q)])  # seen from -x
        b.face([(xb, *bk(p)) for p in q])
        for a, c in zip(q, q[1:] + q[:1]):
            if (c, a) not in used:  # an outline edge: the splayed side down to the back
                b.face(((xf, *a), (xf, *c), (xb, *bk(c)), (xb, *bk(a))))
    return b.mesh(material)


def lombard_band(y0, y1, arches, z_top, x_face, material, band_h=0.14, arch_t=0.11, proud=0.15):
    """Lombard band (corbel table): a frieze course with top at z_top and a row of `arches` small
    semicircular blind arches on small corbel brackets underneath."""
    pitch = (y1 - y0) / arches
    span = pitch - 0.04
    z_frieze_bot = z_top - band_h
    spring = z_frieze_bot - span / 2 - arch_t * 0.45
    xe = x_face + EMBED
    parts = [kit.box(x_face - proud, xe, y0, y1, z_frieze_bot, z_top, material)]
    for j in range(arches):
        yc = y0 + (j + 0.5) * pitch
        parts.append(_wall_prisms(gr.arch_band("round", span, 0.0, arch_t, 10), yc, spring,
                                  x_face, proud * 0.92, material))
    # Small corbel brackets under each arch junction
    cw, ch = 0.09, 0.16
    for j in range(arches + 1):
        y = y0 + j * pitch
        parts.append(kit.box(x_face - proud * 0.88, xe, y - cw / 2, y + cw / 2, spring - ch, spring + 0.02, material))
    return merge(parts, material)


def gable_lombard_band(half_w, base_z, pitch_slope, steps_per_side, x_face, material, proud=0.16):
    """Stepped Lombard blind arches climbing both rakes of a gable of slope `pitch_slope` from
    y = +/-half_w at base_z toward the centre, plus a moulded round oculus in the gable peak."""
    parts = []
    xe = x_face + EMBED
    step_w = (half_w - 0.65) / steps_per_side
    arch_span = step_w - 0.06
    arch_t = 0.12
    for s in (-1, 1):
        for j in range(steps_per_side):
            ya = s * (half_w - j * step_w)
            yb = s * (half_w - (j + 1) * step_w)
            yc = (ya + yb) / 2
            # Rake height at the outer edge of this step
            z_rake = base_z + pitch_slope * (half_w - abs(yc) - step_w * 0.25)
            spring = z_rake - arch_span / 2 - 0.22
            z_foot = spring - 0.55
            parts.append(_wall_prisms(gr.arch_band("round", arch_span, 0.0, arch_t, 10), yc, spring,
                                      x_face, proud, material))
            # Short pilaster/corbel strip under each step edge
            for y_edge in (ya, yb):
                parts.append(kit.box(x_face - proud * 0.85, xe, y_edge - 0.06, y_edge + 0.06,
                                     z_foot, spring + 0.02, material))
    # Central moulded oculus ring in the gable peak
    zc = base_z + pitch_slope * half_w * 0.42
    parts.append(gr.ring(0.55, 0.78, 0.0, zc, x_face, material, proud=0.18, n=32))
    return merge(parts, material)


def pilaster_strip(y0, y1, z0, z1, x_face, material, proud=0.16):
    """Flat shallow Romanesque pilaster strip (lesene) on a -x wall face."""
    return kit.box(x_face - proud, x_face + EMBED, y0, y1, z0, z1, material)


def window_frame(w, h, sill, y_mid, x_face, material, proud=0.16):
    """Romanesque window frame on a -x wall face: projecting sill, engaged jamb colonnettes,
    and a semicircular hood mould."""
    spring = sill + h - w / 2
    xe = x_face + EMBED
    parts = [
        # Projecting sloped sill course
        gr.string_course(y_mid - w / 2 - 0.28, y_mid + w / 2 + 0.28, sill - 0.22, x_face, material,
                         proud=proud + 0.08, height=0.24),
        # Semicircular hood mould with label stops
        gr.hood(w, spring, y_mid, x_face, material, gap=0.08, t=0.15, proud=proud, stop=0.14,
                kind="round", n=16),
    ]
    r = 0.075
    xc = x_face - r - 0.02
    for s in (-1, 1):
        parts.append(translate(gr.colonnette(r, sill, spring, material, segments=8), xc, y_mid + s * (w / 2 + 0.14), 0.0))
    return merge(parts, material)


def belfry_face_trim(y_mid, z0, x_face, material, proud=0.15):
    """Trim for a paired Romanesque belfry opening (two 0.9 m openings at +/-0.8 m from y_mid,
    sill z0 + 1.2, springing z0 + 3.0): central bifora colonnette, sill, and paired round hoods."""
    sill = z0 + 1.2
    spring = z0 + 3.0
    parts = [
        # Shared projecting sill under both openings
        gr.string_course(y_mid - 1.45, y_mid + 1.45, sill - 0.20, x_face, material, proud=proud + 0.05, height=0.20),
        # Central colonnette between the paired arches (bifora)
        translate(gr.colonnette(0.11, sill, spring, material, segments=10), x_face - 0.14, y_mid, 0.0),
    ]
    for d in (-0.8, 0.8):
        parts.append(gr.hood(0.9, spring, y_mid + d, x_face, material, gap=0.05, t=0.13, proud=proud,
                             stop=0.06, kind="round", n=14))
    return merge(parts, material)


def tower_relief(tx0, tx1, ty0, ty1, z_solid, z_top, material):
    """All Romanesque relief for one north square tower (tx0..tx1, ty0..ty1), mirrored to the south
    by romanesque.py: base plinth, corner pilaster strips, moulded string courses, mid-storey blind
    arcades, Lombard bands under string courses and eaves, and paired belfry bifora trim.
    Perpendicular faces are offset by 1 cm in z at corners so bands never overlap coplanarly."""
    cx, cy = (tx0 + tx1) / 2, (ty0 + ty1) / 2
    side = tx1 - tx0
    half = side / 2
    # Build on the -x face (x_face = tx0, y in [ty0, ty1]), then rotate to each cardinal face.
    # East face (deg=180) meets the aisle roof/nave wall below z_solid, so only belfry trim + eaves go there.
    meshes = []
    # Vertical z-offset for perpendicular faces (90, 270) so horizontal courses never overlap coplanarly.
    for deg in (0, 90, 270, 180):
        dz = 0.01 if deg in (90, 270) else 0.0
        face_parts = []
        # Belfry stage (all 4 faces): eaves Lombard band, corner pilasters, bifora trim
        face_parts.append(lombard_band(ty0 + 0.25, ty1 - 0.25, 7, z_top - 0.06 + dz, tx0, material,
                                       band_h=0.14, arch_t=0.11, proud=0.16))
        face_parts.append(belfry_face_trim(cy, z_solid, tx0, material, proud=0.15))
        for ya, yb in ((ty0 + 0.05, ty0 + 0.55), (ty1 - 0.55, ty1 - 0.05)):
            face_parts.append(pilaster_strip(ya, yb, z_solid + 0.05, z_top - 0.20, tx0, material, proud=0.14))

        # Belfry base string course (all 4 faces)
        face_parts.append(gr.string_course(ty0 - 0.05, ty1 + 0.05, z_solid - 0.42 + dz, tx0, material,
                                           proud=0.22, height=0.34))

        if deg != 180:
            # Lombard band just below belfry string course
            face_parts.append(lombard_band(ty0 + 0.55, ty1 - 0.55, 6, z_solid - 0.44 + dz, tx0, material,
                                           band_h=0.13, arch_t=0.10, proud=0.14))
            # Mid-storey (9.35 .. 17.5): corner pilaster strips + 3-bay semicircular blind arcade
            for ya, yb in ((ty0 + 0.05, ty0 + 0.60), (ty1 - 0.60, ty1 - 0.05)):
                face_parts.append(pilaster_strip(ya, yb, 9.36, z_solid - 0.42, tx0, material, proud=0.16))
            face_parts.append(round_blind_arcade(ty0 + 0.85, ty1 - 0.85, 3, 9.55, 13.0, tx0, material,
                                                 r=0.11, t=0.16, proud=0.16))
            # Mid-tower moulded string course + Lombard band beneath it
            face_parts.append(gr.string_course(ty0 - 0.05, ty1 + 0.05, 8.95 + dz, tx0, material,
                                               proud=0.22, height=0.36))
            face_parts.append(lombard_band(ty0 + 0.55, ty1 - 0.55, 6, 8.93 + dz, tx0, material,
                                           band_h=0.13, arch_t=0.10, proud=0.14))
            # Lower storey (0.65 .. 8.95): corner pilaster strips + central pilaster on west face
            for ya, yb in ((ty0 + 0.05, ty0 + 0.65), (ty1 - 0.65, ty1 - 0.05)):
                face_parts.append(pilaster_strip(ya, yb, 0.64, 8.95, tx0, material, proud=0.18))
            if deg == 0:
                face_parts.append(pilaster_strip(cy - 0.30, cy + 0.30, 0.64, 8.35, tx0, material, proud=0.16))
            # Chamfered base plinth
            face_parts.append(gr.plinth(ty0 - 0.05, ty1 + 0.05, tx0, material, proud=0.24, height=0.62 + dz))

        meshes.append(_around_center(merge(face_parts, material), cx, cy, deg))
    return meshes


def west_front_relief(x_face, y_clear, door_w, door_h, west_win, wall_top, nave_pitch, material):
    """Central Romanesque west facade relief between the towers (|y| <= y_clear) at `x_face`:
    stepped portal, base plinth flanking the portal, string courses, 7-bay blind arcade, west window
    frame, cornice Lombard band, and stepped gable Lombard band with oculus.
    Returns (meshes, colliders)."""
    meshes, colliders = portal(door_w, door_h, x_face, material)
    parts = []
    # Base plinth flanking the portal, stopping EMBED inside the tower inner faces
    portal_outer_y = door_w / 2 + 0.96
    for s in (-1, 1):
        ya, yb = sorted((s * (portal_outer_y - EMBED), s * (y_clear + EMBED)))
        parts.append(gr.plinth(ya, yb, x_face, material, proud=0.24, height=0.62))
    # Horizontal string courses dividing the facade into clear Romanesque storeys
    for z in (6.45, 9.45, 15.05):
        parts.append(gr.string_course(-(y_clear + EMBED), y_clear + EMBED, z, x_face, material,
                                      proud=0.22, height=0.30))
    # 7-bay semicircular blind arcade between the portal and the west window
    parts.append(round_blind_arcade(-5.6, 5.6, 7, 6.75, 8.30, x_face, material, r=0.095, t=0.15, proud=0.16))
    # West nave window frame
    w, h, sill = west_win
    parts.append(window_frame(w, h, sill, 0.0, x_face, material, proud=0.16))
    # Lombard band under the gable string course
    parts.append(lombard_band(-5.8, 5.8, 11, 15.03, x_face, material, band_h=0.14, arch_t=0.11, proud=0.15))
    # Stepped Lombard band climbing the gable rakes + round oculus
    parts.append(gable_lombard_band(y_clear, wall_top, nave_pitch, 5, x_face, material, proud=0.16))
    meshes.append(merge(parts, material))
    return meshes, colliders
