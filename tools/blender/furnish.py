"""Church furnishings (pure Python, stdlib only): stalls, altars, lights, font, sedilia, screen, rood,
wall benches; and for the Early Christian basilica a ciborium, chancel barrier, ambo, clergy bench
(synthronon), bishop's chair (cathedra) and fountain bowl (cantharus).

Builders work in a local frame in Blender axes (metres): a row (stall row, bench, wall bench, sedilia,
piscina, screen, rood beam, panel) runs along +x from x = 0 with its front facing -y; a single object
(candlestick, cross, chest, font, stool, lamp, rood) stands centred on the origin. The floor is
z = 0. Place the result with `church.place`. `altar` alone takes church coordinates (its box), since
the altars already sit on fixed footprints.

Every returned mesh is closed and outward. A mesh made of several pieces (geom.merge, no welding)
is closed piece by piece; pieces may touch or overlap, and the bake's hidden-face test gives the
covered faces no texels. Materials are passed by name (each has a textures.RECIPES entry).

Points. Candle and flame points (candlestick, lamp_cup, hanging_lamp, rood_beam) are in the same
local frame as the mesh; `church.place` moves meshes only. Move a point with the same rotation and
origin through `place_point` (church.place_point), or use `placed` for a (mesh, point) pair.

Colliders. `Church.add(mesh)` turns the footprint of every mesh starting below 2 m into a
collider unless `collide=False`. Add with collide=True: stall_row, the altar stone, font stone,
sedilia, screen lower blocks, bench, wall_bench, stool, a floor-standing candlestick. Add with collide=False:
the altar frontal and the font lid (inside the stone's footprint), anything standing on an altar
(relic_chest, an altar candlestick, altar_cross), piscina and panel (on a wall, above the floor).
Screen upper wall, loft and parapet, the rood beam and its pieces, veiled_rood on a loft and
hanging_lamp start above 2 m and so never collide. The altar stone's footprint includes the
mensa overhang (MENSA_OVER, 8 cm) on every side; for an altar against a wall pass `against` (the
wall side) so the mensa is flush there and the collider does not reach into the wall.

Thin parts (stall arms 5 cm, candlestick stems, lamp stays, the hanging-lamp rod, frontal and
panel slabs 2 to 3 cm) make small lightmap islands; they are kept few and low in segments.
"""
from __future__ import annotations

import math

import kit
from church import _fix_orientation, extrude, half_lathe, place, place_point
from geom import Mesh, merge, translate
from kit import Opening, box

WOOD = "wood_furniture"
STONE = "altar"
METAL = "metal_brass"
CLOTH = "cloth_linen"

# Materials used only by furnishings. build_church.py leaves their faces out of interiorAmbient
# (ruling R24): shaded furniture faces would pull the median down and so brighten the architecture.
FURNISHING_MATERIALS = frozenset({STONE, WOOD, METAL, CLOTH, "frontal_romanesque", "frontal_gothic",
                                  "frontal_renaissance", "icons", "altarpieces", "rood_panel"})


def measures_ambient(material):
    """True if faces of `material` count toward interiorAmbient (ruling R24: furniture does not)."""
    return material not in FURNISHING_MATERIALS


def triangles(m):
    """Triangle count of a mesh once its convex faces are fanned."""
    return sum(len(f) - 2 for f in m.faces)


# --- choir stalls ---

STALL_END_T = 0.06  # end panels
STALL_BACK_T = 0.06
STALL_ARM_T = 0.05  # divisions between seats
STALL_ARM_H = 0.30  # arm rest above the seat
STALL_SEAT_T = 0.05
STALL_SEAT_D = 0.45  # seat depth (front to back panel)
STALL_DESK_D = 0.30  # desk depth when desk=True
STALL_DESK_H = 1.00  # desk top at its front edge
STALL_DESK_SLOPE = 0.08  # the desk top falls this much toward the seat
STALL_DESK_T = 0.05
STALL_POST = 0.05  # canopy posts, square (as wide as the arms)
LEDGE_W = 0.24  # misericord ledge: width, projection, height
LEDGE_D = 0.10
LEDGE_H = 0.07


def stall_row(length, seats, depth, seat_h=0.45, back_h=2.0, desk=False, canopy=None, tipped=(),
              wood=WOOD, posts_every=3):
    """One row of choir stalls as one mesh: x 0..length, y 0..depth (front at y = 0), floor z = 0.

    `desk` True (or a depth in metres) puts a book desk with a sloping top along the front, from
    y = 0; the seats fill the rest. Seats (`seats` equal bays between two end panels) are slabs
    STALL_SEAT_D deep against a back panel `back_h` high, on a plinth, with arm divisions between
    them. Seats whose index is in `tipped` are shown tipped up against the back with a plain
    misericord ledge on their underside (now facing the front). `canopy` = (z0, z1) adds a flat
    canopy over the seats, carried by the end panels (raised to z1) and by posts at every
    `posts_every`-th division. End panels without a canopy rise from the front height (desk or arm
    rest) to `back_h` at the back."""
    dd = STALL_DESK_D if desk is True else float(desk or 0)
    yb = depth - STALL_BACK_T  # front face of the back panel
    ys = yb - STALL_SEAT_D  # front edge of the seats
    arm_top = seat_h + STALL_ARM_H
    if seats < 1:
        raise ValueError("stall_row needs at least one seat")
    if ys < dd - 1e-9:
        raise ValueError(f"stall_row: depth {depth} leaves no room for desk {dd} and seats")
    if back_h <= arm_top:
        raise ValueError(f"stall_row: back_h {back_h} must exceed the arm rests ({arm_top})")
    if canopy is not None and not back_h <= canopy[0] < canopy[1]:
        raise ValueError(f"stall_row: canopy {canopy} must lie above the back ({back_h})")
    if any(not 0 <= i < seats for i in tipped):
        raise ValueError(f"stall_row: tipped seats {tipped} out of range")
    x0, x1 = STALL_END_T, length - STALL_END_T
    parts = []
    # end panels: a trapezoid in (y, z) from the front height to the back height
    front_h = STALL_DESK_H if dd else arm_top
    top = back_h
    if canopy is not None:
        front_h = top = canopy[1]
    end = [(0.0, 0.0), (depth, 0.0), (depth, top), (0.0, front_h)]
    parts.append(extrude(end, "x", 0.0, x0, wood))
    parts.append(extrude(end, "x", x1, length, wood))
    parts.append(box(x0, x1, yb, depth, 0, back_h, wood))
    parts.append(box(x0, x1, ys + 0.04, yb, 0, seat_h - STALL_SEAT_T, wood))  # plinth under the seats
    w = (x1 - x0) / seats
    for i in range(seats):
        a0 = x0 + i * w + (STALL_ARM_T / 2 if i > 0 else 0)
        a1 = x0 + (i + 1) * w - (STALL_ARM_T / 2 if i < seats - 1 else 0)
        if i in tipped:
            z0 = seat_h - STALL_SEAT_T
            zt = z0 + STALL_SEAT_D
            parts.append(box(a0, a1, yb - STALL_SEAT_T, yb, z0, zt, wood))
            xm = (a0 + a1) / 2
            parts.append(box(xm - LEDGE_W / 2, xm + LEDGE_W / 2, yb - STALL_SEAT_T - LEDGE_D,
                             yb - STALL_SEAT_T, zt - 0.03 - LEDGE_H, zt - 0.03, wood))
        else:
            parts.append(box(a0, a1, ys, yb, seat_h - STALL_SEAT_T, seat_h, wood))
        if i > 0:
            xd = x0 + i * w
            parts.append(box(xd - STALL_ARM_T / 2, xd + STALL_ARM_T / 2, ys, yb, seat_h - STALL_SEAT_T,
                             arm_top, wood))
            if canopy is not None and i % posts_every == 0:
                parts.append(box(xd - STALL_POST / 2, xd + STALL_POST / 2, ys, ys + STALL_POST, arm_top,
                                 canopy[0], wood))
    if dd:
        parts.append(box(x0, x1, 0.0, 0.04, 0, STALL_DESK_H - STALL_DESK_T, wood))
        hb = STALL_DESK_H - STALL_DESK_SLOPE
        parts.append(extrude([(0.0, STALL_DESK_H - STALL_DESK_T), (dd, hb - STALL_DESK_T), (dd, hb),
                              (0.0, STALL_DESK_H)], "x", x0, x1, wood))
    if canopy is not None:
        parts.append(box(x0, x1, ys, depth, canopy[0], canopy[1], wood))
    return merge(parts, material=wood)


# --- altars and what stands on them ---

MENSA_T = 0.12  # mensa (altar slab) thickness
MENSA_OVER = 0.08  # mensa overhang beyond the support
FRONTAL_T = 0.02
ALTAR_LEG = 0.14  # table altar: square legs
CHEST_PLINTH = (0.05, 0.15)  # chest altar: plinth projection and height


SIDES = ("x0", "x1", "y0", "y1")


def altar(kind, x0, x1, y0, y1, top, stone=STONE, frontal=None, against=()):
    """Altar on the support footprint x0..x1, y0..y1 (church coordinates), mensa top at `top`;
    the mensa overhangs the support by MENSA_OVER on every side and the front is the west (x0) face.
    kind "block": solid support; "chest": solid support on a projecting plinth; "table": mensa on
    four legs (F49). With `frontal` (a material name) a FRONTAL_T thick panel covers the west face:
    against the support from z 0.05 (block; the plinth top for chest) to 0.03 below the mensa, or
    hanging from the mensa over the legs (table). `against` names the sides ("x0", "x1", "y0", "y1")
    that stand against a wall: the mensa is flush with the support there, so the stone's footprint
    (its collider) stays out of the wall. Returns [stone mesh] or [stone mesh, frontal mesh]."""
    if isinstance(against, str):
        against = (against,)
    if any(a not in SIDES for a in against):
        raise ValueError(f"altar: against must name sides from {SIDES}, not {against!r}")
    if "x0" in against and frontal is not None:
        raise ValueError("altar: the frontal is on the x0 face, which cannot stand against a wall")
    o = {side: 0.0 if side in against else MENSA_OVER for side in SIDES}
    zm = top - MENSA_T
    parts = [box(x0 - o["x0"], x1 + o["x1"], y0 - o["y0"], y1 + o["y1"], zm, top, stone)]
    if kind == "block":
        parts.append(box(x0, x1, y0, y1, 0, zm, stone))
    elif kind == "chest":
        p, h = CHEST_PLINTH
        parts.append(box(x0 - p, x1 + p, y0 - p, y1 + p, 0, h, stone))
        parts.append(box(x0, x1, y0, y1, h, zm, stone))
    elif kind == "table":
        k = ALTAR_LEG
        for lx in (x0, x1 - k):
            for ly in (y0, y1 - k):
                parts.append(box(lx, lx + k, ly, ly + k, 0, zm, stone))
    else:
        raise ValueError(f"unknown altar kind {kind!r}")
    out = [merge(parts, material=stone)]
    if frontal is not None:
        if kind == "table":
            out.append(box(x0 - FRONTAL_T, x0, y0, y1, 0.05, zm, frontal))
        else:
            z0 = CHEST_PLINTH[1] if kind == "chest" else 0.05
            out.append(box(x0 - FRONTAL_T, x0, y0 + 0.05, y1 - 0.05, z0, zm - 0.03, frontal))
    return out


def relic_chest(w, d, h, wood=WOOD):
    """Small chest with a gabled lid, centred on the origin, base at z 0, ridge along x at `h`.
    The body is 0.6 h high; the lid overhangs it by 2 cm."""
    hb = 0.6 * h
    e = 0.02
    body = box(-w / 2, w / 2, -d / 2, d / 2, 0, hb, wood)
    lid = extrude([(-d / 2 - e, hb), (d / 2 + e, hb), (0.0, h)], "x", -w / 2 - e, w / 2 + e, wood)
    return merge([body, lid], material=wood)


def candlestick(height, metal=METAL, segments=12, stem_segments=8):
    """Turned candlestick centred on the origin, `height` to the top of the pan: a conical foot and a
    drip pan (`segments` around) on a thin stem (`stem_segments`, fewer, since it is narrow).
    Returns (mesh, candle point): the point is the centre of the pan top, where the page stands the
    wax candle (manifest `candles`)."""
    h = float(height)
    rb = max(0.06, 0.13 * h)  # foot
    rs = max(0.012, 0.025 * h)  # stem
    rp = max(0.04, 0.06 * h)  # drip pan
    tp = max(0.012, 0.015 * h)  # pan thickness
    zs, zp = 0.2 * h, h - tp - 0.02 * h  # stem from the foot's top to the pan's underside
    foot = kit.lathe([(0, 0), (rb, 0), (rs * 1.8, 0.16 * h), (0, zs)], segments, metal)
    stem = kit.lathe([(0, 0.15 * h), (rs, 0.15 * h), (rs, zp + 0.01 * h), (0, zp + 0.01 * h)], stem_segments, metal)
    pan = kit.lathe([(0, zp), (rp, h - tp), (rp, h), (0, h)], segments, metal)
    return merge([foot, stem, pan], material=metal), (0.0, 0.0, h)


def altar_cross(height, metal=METAL):
    """Plain standing cross (no figure) on a stepped foot, centred on the origin, broad face toward
    -y: foot 0.1 h high, arms 0.5 h wide centred at 0.7 h."""
    h = float(height)
    t = max(0.025, 0.05 * h)
    foot = box(-0.14 * h, 0.14 * h, -0.08 * h, 0.08 * h, 0, 0.1 * h, metal)
    upright = box(-t / 2, t / 2, -t / 2, t / 2, 0.1 * h, h, metal)
    arms = box(-0.25 * h, 0.25 * h, -t / 2, t / 2, 0.7 * h - t / 2, 0.7 * h + t / 2, metal)
    return merge([foot, upright, arms], material=metal)


# --- font ---

FONT_LID_T = 0.05
FONT_KNOB = (0.05, 0.08)  # lid handle radius and height


def _lid(radius, z, wood, segments):
    r, kh = FONT_KNOB
    prof = [(0, z), (radius, z), (radius, z + FONT_LID_T), (r, z + FONT_LID_T), (r, z + FONT_LID_T + kh),
            (0, z + FONT_LID_T + kh)]
    return kit.lathe(prof, segments, wood)


def font(kind, radius, height, stone=STONE, lid_wood=WOOD, segments=16):
    """Baptismal font centred on the origin: the stone stays within `radius` and its rim is at
    `height`; a flat wooden lid with a knob sits on the rim (its top FONT_LID_T + knob above).
    kind "tub": a plinth and a slightly flaring drum with a rim band.
    kind "pedestal": a bowl on a shaft ringed by four colonettes, on a round plinth.
    Returns [stone, lid]."""
    r, h = float(radius), float(height)
    if kind == "tub":
        prof = [(0, 0), (r, 0), (r, 0.12), (0.86 * r, 0.12), (0.92 * r, h - 0.1), (r - 0.02, h - 0.1),
                (r - 0.02, h), (0, h)]
        stone_m = kit.lathe(prof, segments, stone)
    elif kind == "pedestal":
        rp, rs, hs = 0.7 * r, 0.22 * r, 0.55 * h  # plinth, shaft, bowl underside
        rc = 0.06 * r / 0.5  # colonettes
        prof = [(0, 0), (rp, 0), (rp, 0.12), (rs, 0.12), (rs, hs), (0.55 * r, hs), (r, h - 0.1), (r, h),
                (0, h)]
        parts = [kit.lathe(prof, segments, stone)]
        cr = rs + 0.8 * rc  # sunk a little into the shaft, not tangent
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            parts.append(kit.lathe([(0, 0.12), (rc, 0.12), (rc, hs), (0, hs)], 8, stone,
                                   center=(cr * math.cos(a), cr * math.sin(a))))
        stone_m = merge(parts, material=stone)
    else:
        raise ValueError(f"unknown font kind {kind!r}")
    return [stone_m, _lid(r, h, lid_wood, segments)]


# --- sedilia and piscina ---

SEDILIA_BACK = 0.15  # back slab behind the recesses
SEDILIA_PIER = 0.16  # stone between recesses
SEDILIA_SEAT_H = 0.45
SEDILIA_SEAT_SET = 0.08  # seat front set back from the arcade face


def sedilia(seats, seat_w, depth, height, kind="pointed", stone=STONE, n=8):
    """Row of `seats` stone seats in arched recesses: x 0..seats*seat_w, y 0..depth (front y = 0),
    z 0..height. The arcade front is a kit.wall with door-like openings (open to the floor) and a
    back slab closes the recesses; a seat block stands in each recess."""
    L = seats * seat_w
    t = depth - SEDILIA_BACK
    ow = seat_w - SEDILIA_PIER
    rise = kit.default_rise(kind, ow)
    spring = min(0.62 * height, height - rise - 0.3)
    if spring < SEDILIA_SEAT_H + 0.6:
        raise ValueError(f"sedilia: height {height} too low for {kind} arches {ow:.2f} wide")
    ops = [Opening(i * seat_w + SEDILIA_PIER / 2, ow, 0, spring, kind) for i in range(seats)]
    parts = [kit.wall(L, height, t, ops, stone, n=n), box(0, L, t, depth, 0, height, stone)]
    for op in ops:
        parts.append(box(op.u0, op.u0 + ow, SEDILIA_SEAT_SET, t, 0, SEDILIA_SEAT_H, stone))
    return merge(parts, material=stone)


def piscina(width, height, stone=STONE, sill=0.8, depth=0.25):
    """Wall basin (piscina) projecting `depth` from a wall at y = depth: x 0..width, z sill..sill+height.
    A basin shelf, two jambs, a gabled head and a back slab frame the niche."""
    j = 0.1  # jamb width
    shelf = 0.12
    top = sill + height
    zt = sill + 0.62 * height  # niche head
    hz = zt + 0.4 * (top - zt)  # eaves of the gabled head
    back = box(0, width, depth - 0.05, depth, sill, hz, stone)  # up to the eaves, hidden by the gable
    base = box(0, width, 0, depth, sill, sill + shelf, stone)
    jl = box(0, j, 0, depth - 0.05, sill + shelf, zt, stone)
    jr = box(width - j, width, 0, depth - 0.05, sill + shelf, zt, stone)
    head = extrude([(0, zt), (width, zt), (width, hz), (width / 2, top), (0, hz)], "y", 0, depth, stone)
    return merge([back, base, jl, jr, head], material=stone)


# --- screen and rood ---

SCREEN_SPLIT = 2.5  # lower blocks / upper wall (as the Romanesque apse wall is split)
LOFT_T = 0.2  # loft floor slab
LOFT_OVER = 0.15  # the loft slab overhangs the wall front and back
PARAPET_T = 0.25
PARAPET_SILL = 0.3
PARAPET_CAP = 0.15  # solid band above the arcade


def screen(span, depth, door_w, door_spring, loft_z, parapet_h, kind="pointed", stone=STONE,
           split=SCREEN_SPLIT, bays=None, n=8, parapet_n=4, entry=None, parapet_parts=False):
    """Choir screen (pulpitum) with a central door and a loft: x 0..span, y 0..depth (front, the nave
    side, at y = 0), floor z = 0. Returns (lower, upper, loft, parapet):
    lower   [left block, right block], solid z 0..split outside the door (colliders);
    upper   a kit.wall z split..loft_z - LOFT_T through the full depth, carrying the door's head
            (an arch of `kind`, door_w wide, springing at door_spring) as a short tunnel;
    loft    the loft floor slab, z loft_z - LOFT_T..loft_z, overhanging LOFT_OVER front and back;
    parapet one mesh: an open arcade of `bays` arches (default about one per metre) along the front
            edge and a plain low wall along the back edge, z loft_z..loft_z + parapet_h.
    entry   optional (u0, u1) gap along the front parapet where a stair lands on the loft.
    With `parapet_parts` the parapet is a list of its pieces (front runs, back wall), so a quiz box
    per piece stays clear of the loft floor between them."""
    mid = span / 2
    if door_spring < split:
        raise ValueError(f"screen: the door must spring ({door_spring}) at or above the split ({split})")
    lower = [box(0, mid - door_w / 2, 0, depth, 0, split, stone), box(mid + door_w / 2, span, 0, depth, 0, split, stone)]
    wall_h = loft_z - LOFT_T - split
    door = Opening(mid - door_w / 2, door_w, 0, door_spring - split, kind)
    upper = translate(kit.wall(span, wall_h, depth, [door], stone, n=n), 0, 0, split)
    loft = box(0, span, -LOFT_OVER, depth + LOFT_OVER, loft_z - LOFT_T, loft_z, stone)

    def _arcade_seg(u0, u1):
        seg_len = u1 - u0
        nb = max(1, round(seg_len)) if entry is not None else (bays or max(1, round(seg_len)))
        bw = seg_len / nb
        ow = 0.62 * bw
        spring = parapet_h - PARAPET_CAP - kit.default_rise(kind, ow)
        if spring <= PARAPET_SILL + 0.05:
            raise ValueError(f"screen: parapet {parapet_h} too low for {kind} arches {ow:.2f} wide")
        ops = [Opening(i * bw + (bw - ow) / 2, ow, PARAPET_SILL, spring, kind) for i in range(nb)]
        return translate(kit.wall(seg_len, parapet_h, PARAPET_T, ops, stone, n=parapet_n), u0, -LOFT_OVER, loft_z)

    fronts = []
    if entry is None:
        fronts.append(_arcade_seg(0.0, span))
    else:
        e0, e1 = entry
        if e0 > 0.4:
            fronts.append(_arcade_seg(0.0, e0))
        if span - e1 > 0.4:
            fronts.append(_arcade_seg(e1, span))
    back = box(0, span, depth + LOFT_OVER - PARAPET_T, depth + LOFT_OVER, loft_z, loft_z + parapet_h, stone)
    if parapet_parts:
        return lower, upper, loft, fronts + [back]
    return lower, upper, loft, merge(fronts + [back], material=stone)


CROSS_T = 0.09  # a painted cross's thickness
CROSS_RELIEF = 0.015  # how far its haloes and roundels stand out


def painted_cross(layout, slot, depth=CROSS_T):
    """A painted cross (altarpiece_layout: `layout`'s painting, size and Cut): a board cut to the
    painting's outline, centred on x = 0, its lowest edge at z = 0, y -depth/2..depth/2 with the
    painted front facing -y; haloes and roundels stand CROSS_RELIEF proud of it. The front maps the
    atlas, every other face one texel of the board's colour (the image's top left corner)."""
    (name, _), cut = layout.SLOTS[slot], layout.CUTS[layout.SLOTS[slot][0]]
    cw, ch = layout.canvas(slot)
    u0, v0, u1, v1 = layout.uv_rect(slot)
    low = max(r[3] for r in cut.rects)
    fxs = sorted({r[k] for r in cut.rects for k in (0, 2)})
    fys = sorted({r[k] for r in cut.rects for k in (1, 3)})
    mid = (min(fxs) + max(fxs)) / 2
    yf, yb = -depth / 2, depth / 2

    def point(fx, fy, y):
        return ((fx - mid) * cw, y, (low - fy) * ch)

    def filled(i, j):
        if not (0 <= i < len(fxs) - 1 and 0 <= j < len(fys) - 1):
            return False
        x, y = (fxs[i] + fxs[i + 1]) / 2, (fys[j] + fys[j + 1]) / 2
        return any(r[0] < x < r[2] and r[1] < y < r[3] for r in cut.rects)

    b = kit.Builder()
    for i in range(len(fxs) - 1):
        for j in range(len(fys) - 1):
            if not filled(i, j):
                continue
            ring = [(fxs[i], fys[j + 1]), (fxs[i + 1], fys[j + 1]), (fxs[i + 1], fys[j]), (fxs[i], fys[j])]
            b.face([point(*p, yf) for p in ring])
            b.face([point(*p, yb) for p in reversed(ring)])
            for k, (di, dj) in enumerate(((0, 1), (1, 0), (0, -1), (-1, 0))):
                if not filled(i + di, j + dj):
                    p, q = ring[k], ring[(k + 1) % 4]
                    b.face([point(*q, yf), point(*p, yf), point(*p, yb), point(*q, yb)])
    parts = [_fix_orientation(b, layout.MATERIAL)]
    for cx, cy, rx, ry in cut.discs:
        pts = [point(cx + rx * math.cos(math.pi * k / 12), cy + ry * math.sin(math.pi * k / 12), 0.0) for k in range(24)]
        parts.append(extrude([(p[0], p[2]) for p in reversed(pts)], "y", yf - CROSS_RELIEF, yb - 0.02, layout.MATERIAL))
    out = []
    for m in parts:
        front = min(v[1] for v in m.verts)
        uvs = []
        for f in m.faces:
            ps = [m.verts[k] for k in f]
            if all(abs(p[1] - front) < 1e-9 for p in ps):
                uvs.append([(u0 + (u1 - u0) * (p[0] / cw + mid), v1 - (v1 - v0) * (low - p[2] / ch)) for p in ps])
            else:
                uvs.append([(u0 + 0.01 * (u1 - u0), v1 - 0.01 * (v1 - v0))] * len(ps))
        out.append(Mesh(m.verts, m.faces, layout.MATERIAL, None, uvs))
    return merge(out, material=layout.MATERIAL)


LAMP_CUP_R = 0.045


def lamp_cup(radius=LAMP_CUP_R, height=0.07, metal=METAL, segments=8):
    """Small open oil-lamp cup, centred on the origin, base at z 0. Returns (mesh, flame point at the
    centre of its top)."""
    prof = [(0, 0), (0.5 * radius, 0), (radius, height), (0, height)]
    return kit.lathe(prof, segments, metal), (0.0, 0.0, float(height))


ROOD_CUP_GAP = 0.04  # clearance between the front lamp cup and the rood's foot


def rood_beam(span, z, rood, width=0.3, depth=0.35, lights=3, wood=WOOD, metal=METAL, embed=0.1):
    """Rood (choir) beam spanning x 0..span between its supports, with its top at `z`, `width`
    across (y centred on 0) and `depth` deep; it runs `embed` further at each end into the
    supports (x -embed..span + embed). It carries `rood` (a cross centred on x = 0 with its foot at
    z 0, set 5 cm into the beam) at the centre of the span and `lights` lamp cups on its top (F135,
    F137): with an odd count one stands at the front edge in front of the rood, which then stands
    flush with the back edge and must leave ROOD_CUP_GAP; the others stand in pairs at
    span/2 +- span/2 * k/(pairs + 1). Returns (beam, rood, cups or None, flame points)."""
    beam = box(-embed, span + embed, -width / 2, width / 2, z - depth, z, wood)
    y0, y1 = min(v[1] for v in rood.verts), max(v[1] for v in rood.verts)
    ry = 0.0
    if lights % 2:
        ry = width / 2 - 0.01 - y1
        if y1 - y0 > width - 0.01 - 2 * LAMP_CUP_R - ROOD_CUP_GAP + 1e-9:
            raise ValueError(f"rood_beam: width {width} too narrow for a lamp cup in front of the rood")
    rood = translate(rood, span / 2, ry, z - 0.05)
    cups, flames = [], []
    xs = [(span / 2, -width / 2 + LAMP_CUP_R)] if lights % 2 else []
    pairs = lights // 2
    for k in range(1, pairs + 1):
        off = span / 2 * k / (pairs + 1)
        xs += [(span / 2 - off, 0.0), (span / 2 + off, 0.0)]
    for x, y in sorted(xs):
        m, (fx, fy, fz) = lamp_cup(metal=metal)
        cups.append(translate(m, x, y, z))
        flames.append((x + fx, y + fy, z + fz))
    return beam, rood, (merge(cups, material=metal) if cups else None), flames


# --- stone wall bench ---

WALL_BENCH_STEP_H = 0.15  # the step (a foot rest off the floor)
WALL_BENCH_STEP_D = 0.30  # its tread in front of the seat
WALL_BENCH_SEAT_H = 0.45  # seat top above the step (0.60 above the floor), the height of a chair seat
WALL_BENCH_SEAT_D = 0.40
WALL_BENCH_SLAB = (0.08, 0.03)  # seat slab: thickness, projection over the block's face


def wall_bench(length, seat_h=WALL_BENCH_SEAT_H, seat_d=WALL_BENCH_SEAT_D, step_h=WALL_BENCH_STEP_H,
               step_d=WALL_BENCH_STEP_D, stone=STONE):
    """Fixed stone bench on a low step along a wall (F156): x 0..length, the step's front at y = 0, the
    back against the wall at y = step_d + seat_d, floor z = 0. The step runs the full depth, `step_h`
    high; on its back `seat_d` a solid block carries a seat slab whose top is `seat_h` above the step
    and whose front edge overhangs the block a little, so a shadow line marks the seat."""
    t, over = WALL_BENCH_SLAB
    depth = step_d + seat_d
    top = step_h + seat_h
    if length <= 0 or seat_d <= over or seat_h <= t:
        raise ValueError(f"wall_bench: length {length}, seat {seat_h} x {seat_d} too small")
    step = box(0, length, 0, depth, 0, step_h, stone)
    block = box(0, length, step_d + over, depth, step_h, top - t, stone)
    slab = box(0, length, step_d, depth, top - t, top, stone)
    return merge([step, block, slab], material=stone)


def wall_bench_depth(seat_d=WALL_BENCH_SEAT_D, step_d=WALL_BENCH_STEP_D):
    """How far a wall_bench reaches out from its wall."""
    return step_d + seat_d


# --- loose seating, hanging lamp, painted panel ---

def bench(length, height=0.45, depth=0.3, wood=WOOD):
    """Plain bench: x 0..length, y 0..depth, seat top at `height`, on two slab legs."""
    t = 0.05
    seat = box(0, length, 0, depth, height - t, height, wood)
    legs = [box(x, x + 0.05, 0.03, depth - 0.03, 0, height - t, wood) for x in (0.15, length - 0.2)]
    return merge([seat] + legs, material=wood)


def stool(width=0.35, height=0.45, wood=WOOD):
    """Square stool centred on the origin, seat top at `height`, on two slab legs."""
    t, s = 0.05, width / 2
    seat = box(-s, s, -s, s, height - t, height, wood)
    legs = [box(x, x + 0.04, -s + 0.03, s - 0.03, 0, height - t, wood) for x in (-s + 0.04, s - 0.08)]
    return merge([seat] + legs, material=wood)


LAMP_HUB_BELOW = 0.25  # hanging_lamp: the stays meet this far below z_top
LAMP_STAY = 0.012  # stay thickness


def hanging_lamp(z_bottom, z_top, metal=METAL, radius=0.15, segments=10, stays=3):
    """Sanctuary lamp centred on the origin: a bowl from z_bottom, hung by `stays` thin straight stays
    from its rim that meet on the axis LAMP_HUB_BELOW under z_top, and a short rod from there to
    z_top. The axis above the flame stays clear up to the hub.
    Returns (mesh, flame point at the centre of the bowl top)."""
    zb = float(z_bottom)
    zr = zb + 0.13  # bowl rim
    zh = z_top - LAMP_HUB_BELOW
    if zh < zr + 0.3:
        raise ValueError(f"hanging_lamp: z_top {z_top} too close to the bowl")
    bowl = kit.lathe([(0, zb), (0.35 * radius, zb), (radius, zb + 0.1), (radius, zr), (0, zr)], segments, metal)
    parts = [bowl]
    for k in range(stays):
        a = 2 * math.pi * k / stays
        rim = (0.9 * radius * math.cos(a), 0.9 * radius * math.sin(a), zr)
        parts.append(kit.arc_beam(rim, (0.0, 0.0, zh), 0.0, LAMP_STAY, LAMP_STAY, metal, n=1))
    parts.append(box(-0.01, 0.01, -0.01, 0.01, zh - 0.02, z_top, metal))
    return merge(parts, material=metal), (0.0, 0.0, zr)


PANEL_T = 0.03


def panel(w, h, paint):
    """Thin painted backdrop: x 0..w, y 0..PANEL_T (painted front at y = 0), z 0..h."""
    return box(0, w, 0, PANEL_T, 0, h, paint)


# --- placement ---

def placed(mesh_and_point, deg, origin):
    """Place a (mesh, point) pair from candlestick, lamp_cup or hanging_lamp with church.place:
    returns (placed mesh, placed point)."""
    m, p = mesh_and_point
    return place(m, deg, origin), place_point(p, deg, origin)


# --- Early Christian furnishings (research/periods/01-early-christian.md) ---

CIBORIUM_BEAM = (0.26, 0.22)  # architrave on the columns: height, width
CIBORIUM_ROOF_T = 0.1
CIBORIUM_EAVE = 0.12  # the roof overhangs the architrave by this much


def ciborium(width, depth, shaft_r, shaft_h, rise, stone=STONE, segments=10):
    """Canopy on four columns (F142) centred on the origin: column axes at (+-width/2, +-depth/2), an
    architrave frame on the capitals and a gabled roof (the western form, F143) whose ridge runs
    along x, so the gables face -x and +x; each gable end is closed by a triangular pediment.
    Returns (mesh, z of the architrave's underside), for a lamp hung inside it."""
    cols, canopy, zc = ciborium_parts(width, depth, shaft_r, shaft_h, rise, stone, segments)
    return merge(cols + [canopy], material=stone), zc


def ciborium_parts(width, depth, shaft_r, shaft_h, rise, stone=STONE, segments=10):
    """The ciborium as separate pieces, so the space under the canopy stays walkable: returns
    ([four column meshes], canopy mesh (architrave frame, roof, pediments), z of the architrave's
    underside)."""
    if width <= 0 or depth <= 0 or rise <= 0:
        raise ValueError("ciborium: sizes must be positive")
    col = kit.column(shaft_r, shaft_h, stone, segments=segments)
    zc = kit.column_height(shaft_r, shaft_h)
    cols = [translate(col, sx * width / 2, sy * depth / 2, 0) for sx in (-1, 1) for sy in (-1, 1)]
    parts = []
    bh, bw = CIBORIUM_BEAM
    hx, hy = width / 2 + bw / 2, depth / 2 + bw / 2
    za = zc + bh
    parts += [box(-hx, hx, sy * depth / 2 - bw / 2, sy * depth / 2 + bw / 2, zc, za, stone) for sy in (-1, 1)]
    parts += [box(sx * width / 2 - bw / 2, sx * width / 2 + bw / 2, -depth / 2 + bw / 2, depth / 2 - bw / 2, zc, za, stone)
              for sx in (-1, 1)]
    parts.append(kit.gable_roof(-hx, hx, -hy, hy, za + CIBORIUM_ROOF_T, za + CIBORIUM_ROOF_T + rise, CIBORIUM_EAVE,
                                stone, thickness=CIBORIUM_ROOF_T))
    tri = [(-hy, za), (hy, za), (0.0, za + rise)]
    for x0, x1 in ((-hx, -hx + bw), (hx - bw, hx)):
        parts.append(extrude(tri, "x", x0, x1, stone))
    return cols, merge(parts, material=stone), zc


BARRIER_POST = (0.2, 1.05)  # chancel posts: side, height
BARRIER_PANEL_T = 0.11  # F151: 10.5 cm
BARRIER_RELIEF = 0.015  # the carved frame, ring and cross stand this far proud of the panel face
BARRIER_PANEL_MAX = 1.5  # panels are at most this long between posts


def chancel_barrier(length, height=0.95, post=BARRIER_POST, panel_t=BARRIER_PANEL_T, relief=True, stone=STONE):
    """Low chancel barrier (cancelli, F148): panels (plutei) about `height` high (F151: 0.89 and 0.96 m)
    slotted between square posts, along +x from x = 0 to `length`, front facing -y, posts from y = 0
    to the post side, panels centred in them. With `relief`, each panel's front carries a raised
    frame and a Greek cross in a ring (F127; geometric only). Returns one mesh."""
    ps, ph = post
    if length <= 2 * ps or height >= ph:
        raise ValueError(f"chancel_barrier: length {length} or height {height} does not fit the posts {post}")
    n = max(1, math.ceil((length - ps) / (BARRIER_PANEL_MAX + ps)))
    step = (length - ps) / n
    y0, y1 = (ps - panel_t) / 2, (ps + panel_t) / 2
    parts = []
    for i in range(n + 1):
        x = i * step
        parts.append(box(x, x + ps, 0, ps, 0, ph, stone))
    for i in range(n):
        xa, xb = i * step + ps, (i + 1) * step
        parts.append(box(xa, xb, y0, y1, 0, height, stone))
        if not relief:
            continue
        f0, d = y0 - BARRIER_RELIEF, y0
        b, inset = 0.06, 0.05
        za, zb = 0.12, height - inset
        ua, ub = xa + inset, xb - inset
        parts += [box(ua, ub, f0, d, za, za + b, stone), box(ua, ub, f0, d, zb - b, zb, stone),
                  box(ua, ua + b, f0, d, za + b, zb - b, stone), box(ub - b, ub, f0, d, za + b, zb - b, stone)]
        cx, cz = (xa + xb) / 2, (za + zb) / 2
        r_out = min((ub - ua) / 2 - b - 0.05, (zb - za) / 2 - b - 0.04)
        r_in = r_out - 0.06
        k = 8
        for j in range(k):
            a0, a1 = 2 * math.pi * j / k, 2 * math.pi * (j + 1) / k
            quad = [(cx + r * math.cos(a), cz + r * math.sin(a)) for r, a in ((r_in, a0), (r_out, a0), (r_out, a1), (r_in, a1))]
            parts.append(extrude(quad, "y", f0, d, stone))
        arm = 0.05
        cr = r_in * math.cos(math.pi / k) - 0.005
        parts.append(box(cx - arm / 2, cx + arm / 2, f0, d, cz - cr, cz + cr, stone))
        parts.append(box(cx - cr, cx - arm / 2, f0, d, cz - arm / 2, cz + arm / 2, stone))
        parts.append(box(cx + arm / 2, cx + cr, f0, d, cz - arm / 2, cz + arm / 2, stone))
    return merge(parts, material=stone)


AMBO_STEP = (0.25, 0.28)  # rise, tread
AMBO_PARAPET = (0.95, 0.12)  # height above the platform, thickness


def ambo(platform_l, depth, height, bulge_r=0.6, stone=STONE, segments=12):
    """Ambo (F161, F162, F165): a raised platform with a flight of steps up to it on each side (one
    ambo with stairs on two sides), a parapet round its top and a semicircular parapet projecting
    from its front, the Ravenna form. Local frame: along +x from x = 0 (west stair foot) to
    2 * run + platform_l, the front at y = 0 facing -y (the bulge projects to y = -bulge_r), floor z = 0.
    Returns one mesh."""
    return merge(ambo_parts(platform_l, depth, height, bulge_r, stone, segments), material=stone)


def ambo_parts(platform_l, depth, height, bulge_r=0.6, stone=STONE, segments=12):
    """The ambo as separate pieces, so it can be climbed: each step of both flights (a slab one rise
    thick lying on the step below it and running under the steps above to the platform), the
    platform, the front parapet with its projecting drum, and the back parapet. Same frame as `ambo`.
    The steps are stacked slabs, not blocks from the floor: nested blocks had two to four side faces
    in one plane on top of each other, which flickered and baked black (owner, 2026-12-13)."""
    rise, tread = AMBO_STEP
    n = max(1, round(height / rise))
    rise = height / n
    run = n * tread
    ph, pt = AMBO_PARAPET
    xa, xb = run, run + platform_l
    total = 2 * run + platform_l
    if bulge_r * 2 > platform_l - 2 * pt:
        raise ValueError("ambo: the projecting parapet is wider than the platform")
    parts = [box(xa, xb, 0, depth, 0, height, stone)]
    for k in range(1, n):
        z = k * rise
        parts.append(box((k - 1) * tread, xa, 0, depth, z - rise, z, stone))  # west flight, rising east
        parts.append(box(xb, total - (k - 1) * tread, 0, depth, z - rise, z, stone))  # east flight, rising west
    top = height + ph
    parts.append(box(xa, xb, 0, pt, height, top, stone))  # front parapet
    parts.append(box(xa, xb, depth - pt, depth, height, top, stone))  # back parapet
    cx = (xa + xb) / 2
    drum = half_lathe([(0, height - 0.45), (bulge_r, height - 0.15), (bulge_r, top), (0, top)], segments, stone,
                      center=(0, 0))
    parts.append(place(drum, -90, (cx, 0.0, 0.0)))
    front = merge([parts[-3], parts[-1]], material=stone)
    return parts[:-3] + [front, parts[-2]]


def synthronon(radius, tiers=((1.0, 0.4), (0.55, 0.45)), stone=STONE, segments=18):
    """Stepped stone clergy bench round an apse (F167, F168, F172): half rings about the origin over
    the half turn facing +x (closed in the plane x = 0, the apse chord), each tier (depth from the
    wall, height) stacked on the last; the outer radius is `radius` (set it a little beyond the apse
    wall's inner face so the bench meets the wall). Floor z = 0. Returns one mesh."""
    return merge(synthronon_sectors(radius, tiers, stone, segments, 1), material=stone)


def synthronon_sectors(radius, tiers=((1.0, 0.4), (0.55, 0.45)), stone=STONE, segments=18, sectors=9):
    """The synthronon in `sectors` equal pieces round the half turn (each all its tiers, `segments`
    / `sectors` facets), so each piece's footprint hugs the wall and the floor inside the ring stays
    walkable. Returns the list of meshes, from -y round to +y."""
    if segments % sectors:
        raise ValueError(f"synthronon: {segments} segments do not split into {sectors} sectors")
    for d, h in tiers:
        if d <= 0 or h <= 0 or d >= radius:
            raise ValueError(f"synthronon: bad tier {(d, h)} for radius {radius}")
    out = []
    for k in range(sectors):
        span = (-math.pi / 2 + math.pi * k / sectors, -math.pi / 2 + math.pi * (k + 1) / sectors)
        parts, z = [], 0.0
        for d, h in tiers:
            parts.append(half_lathe([(radius - d, z), (radius, z), (radius, z + h), (radius - d, z + h)],
                                    segments // sectors, stone, span=span))
            z += h
        out.append(merge(parts, material=stone))
    return out


def cathedra(width=0.75, depth=0.65, seat_h=0.45, back_h=1.5, stone=STONE):
    """Bishop's chair of stone (F170, F171): a solid seat block with low arms and a high back slab,
    centred on the origin, front facing -y, floor z = 0, the back's rear face at y = depth / 2."""
    t, arm_h, arm_w = 0.12, 0.25, 0.1
    w, d = width / 2, depth / 2
    return merge([box(-w, w, -d, d, 0, seat_h, stone),
                  box(-w, w, d - t, d, seat_h, back_h, stone),
                  box(-w, -w + arm_w, -d + 0.05, d - t, seat_h, seat_h + arm_h, stone),
                  box(w - arm_w, w, -d + 0.05, d - t, seat_h, seat_h + arm_h, stone)], material=stone)


def cantharus(bowl_r, height, stone=STONE, segments=16):
    """Fountain bowl of an atrium (F51, F53: a bowl on a column-like foot) centred on the origin: a
    low round step, a foot and a dished bowl whose rim is at `height`. Returns one mesh."""
    step_r, step_h = bowl_r + 0.35, 0.2
    foot_r = 0.25 * bowl_r
    zb = height - 0.35
    parts = [kit.lathe([(0, 0), (step_r, 0), (step_r, step_h), (0, step_h)], segments, stone),
             kit.lathe([(0, step_h), (foot_r * 1.4, step_h), (foot_r, step_h + 0.15), (foot_r, zb), (0, zb)], segments, stone),
             kit.lathe([(0, zb), (foot_r * 1.2, zb), (bowl_r, height - 0.08), (bowl_r, height),
                        (bowl_r - 0.08, height), (bowl_r - 0.12, height - 0.12), (0, height - 0.16)], segments, stone)]
    return merge(parts, material=stone)


# --- walkable loft stair and nave pulpit ---

def loft_stair(x0, x1, y0, y1, height, steps=25, underpass_from=13, rail_t=0.18, rail_h=1.1, stone=STONE):
    """Stone staircase rising in +x from (x0, z=0) to (x1, z=height) across y0..y1, with a stepped
    stone balustrade on both sides (y0..y0+rail_t and y1-rail_t..y1), `rail_h` above each tread (out
    of jump reach), and an open underpass beneath the upper steps (k >= underpass_from) so players
    can walk freely underneath between nave and aisle.
    Returns (mesh, colliders) in church coordinates."""
    tread = (x1 - x0) / steps
    rise = height / steps
    slab_t = 0.42
    ry0, ry1 = y0 + rail_t, y1 - rail_t
    parts = []
    colliders = []
    for k in range(steps):
        sx0 = x0 + k * tread
        sx1 = sx0 + tread
        top = (k + 1) * rise
        bot = 0.0 if k < underpass_from else max(0.0, top - slab_t)
        parts.append(box(sx0, sx1, ry0, ry1, bot, top, stone))
        for a, b in ((y0, ry0), (ry1, y1)):
            parts.append(box(sx0, sx1, a, b, bot, top + rail_h, stone))
        if bot == 0.0:
            colliders.append((sx0, sx1, ry0, ry1, top))
            colliders.extend((sx0, sx1, a, b, top + rail_h) for a, b in ((y0, ry0), (ry1, y1)))
        else:
            colliders.append((sx0, sx1, ry0, ry1, top, bot))
            colliders.extend((sx0, sx1, a, b, top + rail_h, bot) for a, b in ((y0, ry0), (ry1, y1)))
    return merge(parts, material=stone), colliders


def pulpit(cx, cy, height=1.60, radius=1.10, parapet_h=1.05, steps=8, tread=0.26, stone=STONE, wood=WOOD):
    """Gothic nave pulpit centred at (cx, cy), facing +y (into the nave), with stone steps arriving
    from +x (east) so the player can climb up into the pulpit. Includes a moulded octagonal stone
    pedestal, 7-sided stone parapet tub (open on +x for entry), angled oak reading desk, wooden
    backboard and octagonal sounding board (tester canopy) overhead.
    Returns (stone_mesh, wood_mesh, colliders) in church coordinates."""
    r = float(radius)
    wall_t = 0.12
    r_in = r - wall_t
    h = float(height)
    ptop = h + parapet_h

    # 1. Moulded octagonal stone pedestal (z = 0..h)
    prof = [
        (0.0, 0.0), (0.68 * r, 0.0), (0.68 * r, 0.14),
        (0.42 * r, 0.24), (0.42 * r, h - 0.34),
        (0.95 * r, h - 0.10), (r, h - 0.06), (r, h), (0.0, h),
    ]
    stone_parts = [kit.lathe(prof, 8, stone, center=(cx, cy))]

    # 2. Octagonal stone parapet tub: 7 closed sides (skip side 0 facing +x for stair entry)
    # Vertex k at angle (k - 0.5) * pi/4 so side 0 is the vertical east face (angles -22.5..+22.5 deg)
    def oct_pt(rad, k):
        a = (k - 0.5) * math.pi / 4
        return (cx + rad * math.cos(a), cy + rad * math.sin(a))

    for k in range(1, 8):
        p0, p1 = oct_pt(r, k), oct_pt(r, k + 1)
        q0, q1 = oct_pt(r_in, k), oct_pt(r_in, k + 1)
        stone_parts.append(extrude([p0, p1, q1, q0], "z", h, ptop, stone))
        # Subtle projecting top cornice lip on each side
        c0, c1 = oct_pt(r + 0.04, k), oct_pt(r + 0.04, k + 1)
        stone_parts.append(extrude([c0, c1, p1, p0], "z", ptop - 0.09, ptop, stone))

    # 3. Steps rising from east (+x) westward to the open east face of the tub (flush with outer pedestal rim so zero coplanar overlap at z = h)
    sx_top = cx + r * math.cos(math.pi / 8)
    step_w = 0.72
    sy0 = cy - step_w / 2
    sy1 = cy + step_w / 2
    rail_t = 0.12
    rise = h / steps
    c_off = r_in * math.sin(math.pi / 8)  # ~0.375 m: matches octagonal NE/SE inner vertices
    colliders = [
        # Solid pedestal + walkable pulpit platform at z = h
        (cx - r_in, cx + r_in, cy - r_in, cy + r_in, h),
        # Elevated parapet colliders on north, west, south and 4 octagonal corners (east stays open)
        (cx - r, cx + r, cy + r_in - 0.08, cy + r, ptop, h),
        (cx - r, cx - r_in + 0.08, cy - r, cy + r, ptop, h),
        (cx - r, cx + r, cy - r, cy - r_in + 0.08, ptop, h),
        (cx + c_off, cx + r, cy + c_off, cy + r, ptop, h),
        (cx + c_off, cx + r, cy - r, cy - c_off, ptop, h),
        (cx - r, cx - c_off, cy + c_off, cy + r, ptop, h),
        (cx - r, cx - c_off, cy - r, cy - c_off, ptop, h),
    ]
    for k in range(steps):
        # k = 0 is the lowest (easternmost) step; k = steps - 1 meets the pulpit floor
        bx1 = sx_top + (steps - k) * tread
        bx0 = bx1 - tread
        top = (k + 1) * rise
        stone_parts.append(box(bx0, bx1, sy0, sy1, 0.0, top, stone))
        stone_parts.append(box(bx0, bx1, sy1, sy1 + rail_t, 0.0, top + 0.85, stone))
        stone_parts.append(box(bx0, bx1, sy0 - rail_t, sy0, 0.0, top + 0.85, stone))
        colliders.append((bx0, bx1, sy0, sy1, top))
        colliders.append((bx0, bx1, sy1, sy1 + rail_t, top + 0.85))
        colliders.append((bx0, bx1, sy0 - rail_t, sy0, top + 0.85))

    # 4. Woodwork: reading desk on the north (+y) rim, backboard on south (-y), octagonal tester canopy
    desk_y = cy + r_in * 0.92
    desk = extrude([
        (desk_y - 0.14, ptop), (desk_y + 0.16, ptop),
        (desk_y + 0.16, ptop + 0.12), (desk_y - 0.14, ptop + 0.24),
    ], "x", cx - 0.28, cx + 0.28, wood)
    canopy_z0 = h + 2.55
    canopy_z1 = canopy_z0 + 0.26
    backboard = box(cx - 0.42, cx + 0.42, cy - r, cy - r_in, ptop, canopy_z0, wood)
    cr = r * 1.15
    canopy_prof = [
        (0.0, canopy_z0), (cr, canopy_z0), (cr + 0.04, canopy_z1 - 0.06),
        (cr, canopy_z1), (0.35 * cr, canopy_z1 + 0.18), (0.0, canopy_z1 + 0.58),
    ]
    canopy = kit.lathe(canopy_prof, 8, wood, center=(cx, cy))
    wood_mesh = merge([desk, backboard, canopy], material=wood)
    return merge(stone_parts, material=stone), wood_mesh, colliders


def altar_canvas(layout, slot, z_mid, y_front=-0.33, y_back=-0.29):
    """The canvas of an altarpiece slot (altarpiece_layout: `layout`'s painting and size) in a retable's
    local frame: a thin box centred on x = 0 at height z_mid, its front face at y = y_front facing -y,
    mapping the painting's atlas rectangle (left to right as seen from in front, which is +x); every
    other face maps that rectangle's bottom left corner, so no texel of the painting shows on its sides."""
    cw, chh = layout.canvas(slot)
    hw, z0, z1 = cw / 2, z_mid - chh / 2, z_mid + chh / 2
    m = box(-hw, hw, y_front, y_back, z0, z1, layout.MATERIAL)
    u0, v0, u1, v1 = layout.uv_rect(slot)
    uvs = []
    for f in m.faces:
        pts = [m.verts[k] for k in f]
        if all(abs(p[1] - y_front) < 1e-9 for p in pts):
            uvs.append([(u0 + (u1 - u0) * (p[0] + hw) / (2 * hw), v0 + (v1 - v0) * (p[2] - z0) / (z1 - z0))
                        for p in pts])
        else:
            uvs.append([(u0, v0)] * len(pts))
    return Mesh(m.verts, m.faces, layout.MATERIAL, None, uvs)


def retable(layout, slot, profile=((0.0, 0.0), (1.0, 0.0)), y_front=0.0, depth=0.06, embed=0.05,
            back=(0.5, 0.99)):
    """A low panel retable standing on an altar (altarpiece_layout: `layout`'s painting and size), cut
    to its painting's outline, in a local frame with the altar top at z = 0: the panel runs from
    z = -embed (buried in the mensa, never flush) up to its top edge, centred on x = 0, its front face
    at y = y_front facing -y and its back at y_front + depth.

    profile: the top edge as (fx, fy) points of the painting image (fractions, fx from 0 at the left to
    1 at the right, fy down from the image top), sorted by fx; the default is a rectangle. The front
    above z = 0 maps the painting's atlas rectangle (left to right as seen from in front, which is +x),
    so whatever of the photograph lies above the outline is never shown; every other face (back, top,
    sides, the buried strip) maps one texel of the painting at `back` (image fractions, the same
    convention), a spot of its frame, so the panel reads as one painted board."""
    assert profile[0][0] == 0.0 and profile[-1][0] == 1.0, profile
    assert all(a[0] < b[0] for a, b in zip(profile, profile[1:])), profile
    cw, ch = layout.canvas(slot)
    xs = [-cw / 2 + fx * cw for fx, _ in profile]
    ts = [(1 - fy) * ch for _, fy in profile]
    yf, yb, zb = y_front, y_front + depth, -embed
    b = kit.Builder()
    for i in range(len(xs) - 1):
        x0, x1, t0, t1 = xs[i], xs[i + 1], ts[i], ts[i + 1]
        b.face([(x0, yf, 0.0), (x1, yf, 0.0), (x1, yf, t1), (x0, yf, t0)])  # painted front
        b.face([(x0, yf, zb), (x1, yf, zb), (x1, yf, 0.0), (x0, yf, 0.0)])  # buried strip
        b.face([(x1, yb, zb), (x0, yb, zb), (x0, yb, t0), (x1, yb, t1)])  # back
        b.face([(x0, yf, t0), (x1, yf, t1), (x1, yb, t1), (x0, yb, t0)])  # top edge
        b.face([(x1, yf, zb), (x0, yf, zb), (x0, yb, zb), (x1, yb, zb)])  # bottom
    xl, xr, tl, tr = xs[0], xs[-1], ts[0], ts[-1]
    b.face([(xl, yf, zb), (xl, yf, 0.0), (xl, yf, tl), (xl, yb, tl), (xl, yb, zb)])  # left side
    b.face([(xr, yf, tr), (xr, yf, 0.0), (xr, yf, zb), (xr, yb, zb), (xr, yb, tr)])  # right side
    m = _fix_orientation(b, layout.MATERIAL)
    u0, v0, u1, v1 = layout.uv_rect(slot)
    corner = (u0 + (u1 - u0) * back[0], v1 - (v1 - v0) * back[1])
    uvs = []
    for f in m.faces:
        pts = [m.verts[k] for k in f]
        if all(abs(p[1] - yf) < 1e-9 for p in pts) and min(p[2] for p in pts) > -1e-9:
            uvs.append([(u0 + (u1 - u0) * (p[0] + cw / 2) / cw, v0 + (v1 - v0) * p[2] / ch) for p in pts])
        else:
            uvs.append([corner] * len(pts))
    return Mesh(m.verts, m.faces, layout.MATERIAL, None, uvs)
