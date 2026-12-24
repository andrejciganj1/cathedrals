"""Early Christian basilica of the Latin West, about 500 (idealised, Ravenna type), with its atrium.

Research: research/periods/01-early-christian.md ("F" ids below are its facts; "Notes for the game"
sets the representative choices). A three-aisled basilica (F5, F8) on columns (F24) carrying round
arches (F26, F27: at Ravenna arches only), aisles about half the nave's width (F10, F11), a plain
clerestory with one round-headed window over each intercolumniation (F31, F91, F104), windows in the
aisles and the apse as at Ravenna (F89, F79), no transept (F39), no galleries (F196), no tower (F62
to F68). An open timber roof on king-post trusses (F81 to F84), lean-to aisle roofs. A semicircular
apse raised by three steps (F36) with a half dome lined with mosaic (F87), polygonal outside as at
Ravenna (F33, F34), and a great arch at its opening (F37). The altar EAST, the doors west (project
rule; Ravenna's apses face east, F75). Windows are pierced stone slabs (transennae, F98, F99) with
square holes, made as geometry (kit.grille); no glass (F97, F100), so the church has no window
records and no glass panes. Exposed brick outside (F105) with pilaster strips and blind arches
framing the windows (F109, F110); plaster inside, marble revetment on the aisle walls (F111), an opus
sectile floor (F115) and abstract mosaic: a jewelled cross in a medallion on a starry blue ground in
the half dome (F122, F123, its centre plain) and a gold ground on the arch wall (F118).

In front of the church a square atrium (F48) with colonnaded walks whose roofs slope inward, a paved
court (F49) and a fountain bowl on a foot under a canopy at its centre (F51 to F53); its east walk,
against the facade, is the narthex (F43, F61), a little deeper than the others. Three doors lead
from it into the church, one per aisle (F50). The road arrives at a gate in the atrium's west wall.

Furnishings (stone ones in the `altar` stone, ruling R24): a table altar on four legs (F131, F134)
over a confessio with a grated opening (F137, F138) on the apse chord (F139, F140), under a ciborium
on four columns with a gabled roof (F142, F143); a low chancel barrier of panels about 0.95 m high
between posts (F148, F151) carved with a Greek cross in a ring (F127); one ambo with stairs on two
sides and a projecting semicircular parapet (F162, F165); a stepped clergy bench round the apse with
the bishop's chair at its centre (F167, F168, F172); hanging lamps (F177, F178). No seats in the nave
(F186), no candles on the altar (Notes for the game).

Hangings and mosaics (research/topics/early-christian-textiles-mosaics.md): a linen curtain knotted at
mid-height in every arch of both colonnades and a split pair drawn aside inside each west door
(early_christian_vela.py); over each arcade the mosaic band of Sant'Apollinare Nuovo, its processions
of virgins (north) and martyrs (south), as photographs (early_christian_mosaic.py). No curtains on the
ciborium: in Rome they are attested only from about 700 (F13 to F16 there).

Blender axes, metres; origin at the centre of the main west door threshold at floor level; the nave
runs toward +x (east), so the atrium lies at negative x. North halves are built once and mirrored.
"""
from __future__ import annotations

import math

import byzantine_mosaics as BM
import early_christian_mosaic as ECM
import early_christian_upper as ECU
import early_christian_vela as ECV
import furnish
import kit
from church import Church, extrude, half_lathe, interior_split, mirror_footprint, place, placed_wall
from geom import Mesh, bounds, box_uv, face_normal, merge, mirror_y, translate
from kit import Opening

# --- materials ---
BRICK = "brick_early_christian"
PLASTER = "plaster_early_christian"
MARBLE = "marble_column"
REVET = "marble_revetment"
SECTILE = "floor_sectile"
SLABS = "floor_marble"
RUNNER = 1.0  # the sectile strip down the nave axis, y -1..1 m: one row of discs (F115)
FLAG = "floor_flag"
TILE = "roof_tile"
TIMBER = "timber_early_christian"
MOSAIC_APSE = "mosaic_apse"
MOSAIC_GOLD = "mosaic_gold"
TRANSENNA = "transenna"
DOOR_WOOD = "wood_door"
LINEN = "cloth_linen"
SILK = "silk_purple"
STONE = furnish.STONE  # furnishings (ruling R24)

# --- plan (Classe: 56 m by 30 m, F17; twelve columns a side, F18) ---
BAY = 3.6  # column spacing, axis to axis (Ravenna's wide intercolumniations, F30)
BAYS = 13  # twelve columns a side, the arcades running on to both end walls (F37)
FACADE_T = 0.9
X0 = FACADE_T / 2  # facade inner face (the facade is centred on the door threshold)
X1 = X0 + BAYS * BAY  # east (arch) wall, west face (47.25)
EAST_T = 0.9
XA = X1 + EAST_T  # east wall east face = apse chord and centre (48.15)
SUPPORT_Y = 7.0  # column axes: the nave is 14 m between them
NAVE_WALL_T = 0.8
NAVE_HALF = SUPPORT_Y - NAVE_WALL_T / 2  # clear half-width of the nave (6.6)
Y_NW = SUPPORT_Y + NAVE_WALL_T / 2  # nave wall outer face (7.4)
AISLE_W = 6.2  # clear width; 6.6 from the column axis, about half the nave (F10, F11)
Y_AI = Y_NW + AISLE_W  # aisle wall inner face (13.6)
AISLE_WALL_T = 0.75
Y_AO = Y_AI + AISLE_WALL_T  # aisle wall outer face (14.35); the church is 28.7 m wide
AISLE_MID = (Y_NW + Y_AI) / 2  # 10.5: the aisle doors
FLOOR_TOP = 0.02  # just above the page's ground plane (same lift as the road)

# --- elevation ---
COLUMN_R, COLUMN_SHAFT = 0.3, 4.6
COLUMN_TOP = kit.column_height(COLUMN_R, COLUMN_SHAFT)  # abacus top (5.695)
IMPOST = (0.9, 0.9, 1.2, 0.9, 0.4)  # impost block (pulvino) on each capital: bottom w, d; top w, d; height
ARCADE_SPRING = COLUMN_TOP + IMPOST[4]  # 6.095
ARCADE_BAND_Z = ARCADE_SPRING - 0.2  # the arcade wall starts inside the imposts
RESPOND = IMPOST[2] / 2  # half-pilasters at both ends project as far as an impost's half top
ROOF_T = 0.3  # roof slabs: tiles on boarding (vertical thickness)
TILE_T = 0.18
BOARD_T = ROOF_T - TILE_T
TUCK = 0.15  # walls and gables reach this far up into the roof slabs
OVERHANG = 0.5
NAVE_EAVE = 16.5  # roof top surface at the nave wall outer face
NAVE_PITCH = 0.42  # rise per metre (23 degrees, a low Mediterranean pitch)
NAVE_RIDGE = NAVE_EAVE + NAVE_PITCH * Y_NW
NAVE_WALL_TOP = NAVE_EAVE - ROOF_T + TUCK  # 16.35; arcade height about 0.45 of it (F32: 0.43 to 0.52)
AISLE_ROOF_HIGH = 10.2  # lean-to top surface at the nave wall outer face
AISLE_SLOPE = 0.3
AISLE_WALL_TOP = AISLE_ROOF_HIGH - AISLE_SLOPE * (Y_AO - Y_NW) - ROOF_T + TUCK  # 7.965
# arcade band / clerestory wall joint, at the aisle roof's underside against the nave wall (the arch
# crowns are at 7.3): the band's aisle face is all inside the aisles, the clerestory's all above them
ARCADE_BAND_TOP = AISLE_ROOF_HIGH - ROOF_T

# --- windows: (width, height, sill), round-headed (F104); transennae (F98, F99) ---
CLERESTORY = (1.6, 3.4, 10.7)
AISLE_WIN = (1.3, 2.6, 3.2)
APSE_WIN = (1.0, 2.8, 4.4)
WEST_WIN = (1.3, 2.8, 9.2)
WEST_WIN_Y = (-2.4, 0.0, 2.4)
GRILLE_T, GRILLE_PITCH, GRILLE_HOLE = 0.08, 0.3, 0.2  # 20 cm square holes between 10 cm bars
DOOR_W, DOOR_H = 2.6, 4.4  # lintelled doors
SIDE_DOOR_W, SIDE_DOOR_H = 1.8, 3.4
STRIP_W, STRIP_D = 0.6, 0.12  # outside: pilaster strips at the bay lines and blind arches (F109, F110)
REVET_T, REVET_H = 0.03, 2.6  # marble dado on the aisle walls, under the window sills (F111)

# --- apse ---
APSE_R = 5.0  # clear radius (inner polygon vertices lie on it)
APSE_FACETS = 9  # inner facets (reads as semicircular, F33); the outer polygon has as many (Ravenna)
APSE_WALL_T = 0.9
APSE_WINDOW_FACETS = (2, 3, 4, 5, 6)  # five windows, as at Classe
APSE_QUIZ_Z = 2.5  # the apse wall is split here; only the part above head height is a quiz target
APSE_SPRING = 9.0
APSE_CROWN = APSE_SPRING + APSE_R
DOME_T = 0.4
APSE_R_OUT = 5.9  # outer surface radius of the apse wall (max 5.89)
APSE_EAVE = 12.8  # roof top surface at APSE_R_OUT (the roof's underside clears the dome)
APSE_PITCH = 0.42
APSE_WALL_TOP = APSE_EAVE - ROOF_T + TUCK
APSE_SETBACK = APSE_R + DOME_T + 0.02 - APSE_R * math.cos(math.pi / (2 * APSE_FACETS))
APSE_SPLIT_R = APSE_R * math.cos(math.pi / (2 * APSE_FACETS)) + APSE_WALL_T / 2 + 0.05  # inner half: plaster
MOSAIC_Z0 = 8.0  # the arch wall's gold mosaic from here (above the arcades' crowns) to the wall top
MOSAIC_T = 0.03

# --- sanctuary (raised three steps, F36) ---
STEP_H, STEP_D = 0.15, 0.3
APSE_FLOOR = 3 * STEP_H  # 0.45
PLATFORM_X = X1 - 1.6  # the raised floor reaches this far west under the arch
ALTAR = (XA - 0.5, XA + 0.5, -0.9, 0.9, APSE_FLOOR + 1.0)  # table altar on the chord (F140): x0, x1, y0, y1, top
CIBORIUM = (2.8, 2.8, 0.13, 2.5, 0.8)  # width, depth, column radius, shaft, roof rise
BARRIER_X = 43.0  # chancel barrier across the nave (front face west)
BARRIER_Y = 6.15  # its side runs, from the front to the arch wall
BARRIER_GAP = 0.8  # half width of the opening on the axis
AMBO = (36.0, 2.9, 1.6, 1.4, 1.5)  # x of its west stair foot, y of its front (facing the axis), platform, depth, height
SYNTHRONON_TIERS = ((1.0, 0.4), (0.55, 0.45))
CATHEDRA_DAIS = 0.3  # the bishop's chair stands this much above the bench seat

# --- lights (manifest `lamps`: flame-only) ---
TRUSS_W = 0.25
TIE_Z0, TIE_Z1 = NAVE_WALL_TOP - 0.45, NAVE_WALL_TOP - 0.1
LAMP_BAYS = (2, 4, 6, 8, 10)  # nave lamps hang from these trusses
LAMP_Z = 4.2

# --- atrium ---
NARTHEX_D = 5.0  # the atrium's east walk, against the facade (the narthex, F43)
WALK_D = 4.0  # the other walks, colonnade axis to the outer wall's inner face
ATRIUM_WALL_T = 0.6
Y_OUT = Y_AO  # atrium side walls' outer face, in line with the aisle walls
Y_IN = Y_OUT - ATRIUM_WALL_T  # 13.75
AY = Y_IN - WALK_D  # court colonnade axis (9.75)
X_F = -X0  # facade west face
AX_E = X_F - NARTHEX_D  # east colonnade axis (-5.45)
AX_W = AX_E - 2 * AY  # west colonnade axis (-24.95): a square court (F48)
X_WIN = AX_W - WALK_D  # west wall inner face (-28.95)
X_WOUT = X_WIN - ATRIUM_WALL_T  # west wall outer face (-29.55)
CX = (AX_E + AX_W) / 2  # court centre (-15.2)
ATRIUM_BAYS = 5  # per side (3.9 m), so the axis passes between columns
A_SPAN = 2 * AY / ATRIUM_BAYS
A_COLUMN_R, A_COLUMN_SHAFT = 0.2, 3.0
A_COLUMN_TOP = kit.column_height(A_COLUMN_R, A_COLUMN_SHAFT)
A_IMPOST = (0.6, 0.6, 0.75, 0.55, 0.2)
A_SPRING = A_COLUMN_TOP + A_IMPOST[4]
A_WALL_T = 0.5
A_WALL_Z0 = A_SPRING - 0.15  # the arcade walls start inside the impost blocks
WALK_LOW = 6.1  # walk roofs' top surface over the colonnade axes
WALK_HIGH = 7.5  # and at the outer walls' inner faces (and the facade): they slope inward (F48)
S_N = (WALK_HIGH - WALK_LOW) / WALK_D  # north, south and west walks
S_E = (WALK_HIGH - WALK_LOW) / NARTHEX_D  # east walk
EAVE_IN = 0.7  # walk roofs overhang the colonnades into the court (east walk: scaled, so the eaves meet)
EAVE_OUT = 0.3  # and the outer walls
GATE_W, GATE_SPRING = 3.4, 3.6
CANTHARUS = (0.95, 1.15)  # bowl radius, rim height (F53)
CANOPY = (3.0, 3.0, 0.15, 2.8, 0.9)  # the fountain's canopy (F52): as CIBORIUM

PANEL = (X_WOUT - 6.0, 5.0, 0.0)  # the lectern, on the road outside the atrium gate


def nave_roof_underside(ay):
    return NAVE_EAVE - ROOF_T + NAVE_PITCH * (Y_NW - ay)


def aisle_roof_top(ay):
    return AISLE_ROOF_HIGH - AISLE_SLOPE * (ay - Y_NW)


def aisle_roof_underside(ay):
    return aisle_roof_top(ay) - ROOF_T


def apse_roof_underside(r):
    return APSE_EAVE - ROOF_T + APSE_PITCH * (APSE_R_OUT - r)


def walk_planes():
    """Top planes (a, b, c), z = a x + b y + c, of the north, east and west walk roofs (south: mirror)."""
    return {"north": (0.0, S_N, WALK_HIGH - S_N * Y_IN),
            "east": (S_E, 0.0, WALK_HIGH - S_E * X_F),
            "west": (-S_N, 0.0, WALK_HIGH + S_N * X_WIN)}


def walk_outlines():
    """Plan outlines of the north, east and west walk roofs (south: mirror): rectangles clipped where
    two walks meet, along the line from the outer corner to the colonnade corner, so neighbouring
    roofs share the valley between them."""
    e_in = EAVE_IN * NARTHEX_D / WALK_D
    yo = Y_OUT + EAVE_OUT
    xo = X_WOUT - EAVE_OUT
    xf = X_F + TUCK  # the walk roofs reach into the facade
    north = [(xo, AY - EAVE_IN), (xf, AY - EAVE_IN), (xf, yo), (xo, yo)]
    north = kit.clip_convex(north, -1, -1, -X_WIN - Y_IN)  # the west walk's side of the valley
    north = kit.clip_convex(north, WALK_D, -NARTHEX_D, WALK_D * X_F - NARTHEX_D * Y_IN)  # the east walk's
    east = [(AX_E - e_in, -yo), (xf, -yo), (xf, yo), (AX_E - e_in, yo)]
    for s in (1, -1):
        east = kit.clip_convex(east, -WALK_D, s * NARTHEX_D, NARTHEX_D * Y_IN - WALK_D * X_F)
    west = [(xo, -yo), (AX_W + EAVE_IN, -yo), (AX_W + EAVE_IN, yo), (xo, yo)]
    for s in (1, -1):
        west = kit.clip_convex(west, 1, s, X_WIN + Y_IN)
    return {"north": north, "east": east, "west": west}


def _tag(m, tag):
    m.tag = tag
    return m


class _Half:
    """North-half parts, mirrored to the south by `_mirror_into`."""

    def __init__(self):
        self.meshes = []  # (mesh, collide)
        self.colliders = []

    def add(self, m, collide=True):
        self.meshes.append((m, collide))


def _mirror_into(c, half):
    for m, collide in half.meshes:
        c.add(m, collide)
    for m, collide in half.meshes:
        c.add(mirror_y(m), collide)
    c.colliders.extend(half.colliders)
    c.colliders.extend(mirror_footprint(f) for f in half.colliders)


def _split_faces(m, pred, material):
    """(faces of m where pred(centroid, normal), in `material`; the other faces) as two open meshes
    that together are the closed original."""
    pick, rest = [], []
    for i, f in enumerate(m.faces):
        p = tuple(sum(m.verts[k][a] for k in f) / len(f) for a in range(3))
        (pick if pred(p, face_normal(m, i)) else rest).append(i)
    return _subset(m, pick, material), _subset(m, rest, m.material)


def _subset(m, idx, material):
    remap, verts, faces = {}, [], []
    for i in idx:
        face = []
        for k in m.faces[i]:
            if k not in remap:
                remap[k] = len(verts)
                verts.append(m.verts[k])
            face.append(remap[k])
        faces.append(tuple(face))
    uvs = None if m.uvs is None else [list(m.uvs[i]) for i in idx]
    return Mesh(verts, faces, material, m.tag, uvs)


def _win(size, u_mid, z0):
    w, h, sill = size
    return Opening(u_mid - w / 2, w, sill - z0, sill - z0 + h - w / 2, "round")


def _grille(op, wall_t, deg, origin, tag=None):
    """The pierced slab for opening `op` of a wall placed with (deg, origin), at mid-thickness."""
    m, _ = kit.grille(op, GRILLE_T, GRILLE_PITCH, GRILLE_HOLE, TRANSENNA)
    m = place(translate(m, 0, (wall_t - GRILLE_T) / 2, 0), deg, origin)
    m.tag = tag
    return m


def _two_layer(poly, plane):
    """Walk roof over `poly`: tiles on top, the boarding (seen from below) under them."""
    a, b, c = plane
    return [kit.sloped_slab(poly, plane, TILE_T, TILE), kit.sloped_slab(poly, (a, b, c - TILE_T), BOARD_T, TIMBER)]


def _sloped_top(h, y_in, y_out, top_in, top_out, x0, x1, material=BRICK):
    """A wall along x with no openings whose top slopes across its thickness under a roof."""
    h.add(extrude([(y_in, 0.0), (y_out, 0.0), (y_out, top_out), (y_in, top_in)], "x", x0, x1, material))


# --- the church, north half ---

def _supports(h):
    """Columns (tagged), impost blocks and the half-pilaster responds at both ends."""
    for k in range(1, BAYS):
        x = X0 + k * BAY
        h.add(_tag(translate(kit.column(COLUMN_R, COLUMN_SHAFT, MARBLE), x, SUPPORT_Y, 0), "column"))
        h.add(translate(kit.tapered_block(*IMPOST, MARBLE), x, SUPPORT_Y, COLUMN_TOP), collide=False)
    for xa, xb in ((X0, X0 + RESPOND), (X1 - RESPOND, X1)):
        h.add(kit.box(xa, xb, SUPPORT_Y - IMPOST[1] / 2, SUPPORT_Y + IMPOST[1] / 2, 0, ARCADE_SPRING, BRICK))


def _nave_wall(h):
    """Arcade band (round arches on the imposts), clerestory wall with a transenna in each window,
    the sloped wall plate under the roof, and outside pilaster strips and blind arches."""
    ops = []
    for i in range(BAYS):
        left = X0 + i * BAY + (RESPOND if i == 0 else IMPOST[2] / 2)
        right = X0 + (i + 1) * BAY - (RESPOND if i == BAYS - 1 else IMPOST[2] / 2)
        ops.append(Opening(left - X0, right - left, 0, ARCADE_SPRING - ARCADE_BAND_Z, "round"))
    band, _ = placed_wall(BAYS * BAY, ARCADE_BAND_TOP - ARCADE_BAND_Z, NAVE_WALL_T, ops, BRICK, 0,
                          (X0, NAVE_HALF, ARCADE_BAND_Z))
    h.add(_tag(band, "arcade"))  # build() gives the arches' soffits mosaic (_soffits)
    z0 = ARCADE_BAND_TOP
    ops = [_win(CLERESTORY, (i + 0.5) * BAY, z0) for i in range(BAYS)]
    upper, _ = placed_wall(BAYS * BAY, NAVE_WALL_TOP - z0, NAVE_WALL_T, ops, BRICK, 0, (X0, NAVE_HALF, z0))
    h.add(_tag(upper, "clerestory"))
    for op in ops:
        h.add(_grille(op, NAVE_WALL_T, 0, (X0, NAVE_HALF, z0)), collide=False)
    plate = [(NAVE_HALF, NAVE_WALL_TOP), (Y_NW, NAVE_WALL_TOP), (NAVE_HALF, nave_roof_underside(NAVE_HALF) + TUCK)]
    h.add(extrude(plate, "x", X0, X1, BRICK))
    # outside, above the aisle roof
    zs0, zs1 = AISLE_ROOF_HIGH - 0.1, nave_roof_underside(Y_NW + STRIP_D) - 0.05
    _strips_and_arches(h, Y_NW, zs0, zs1, CLERESTORY[2] + CLERESTORY[1] + 0.2)


def _strips_and_arches(h, y, z0, z1, arch_z0):
    """Pilaster strips at the bay lines on a wall's outer face at y (facing +y), joined at the top by
    shallow blind arches over the windows (F109, F110)."""
    for k in range(BAYS + 1):
        x = X0 + k * BAY
        xa, xb = (-X0 if k == 0 else x - STRIP_W / 2), (XA if k == BAYS else x + STRIP_W / 2)
        h.add(kit.box(xa, xb, y, y + STRIP_D, z0, z1, BRICK), collide=False)
    span = BAY - STRIP_W
    height = z1 - arch_z0
    op = Opening(0.1, span - 0.2, 0, height - 0.2 - (span - 0.2) / 2, "round")
    for k in range(BAYS):
        m, _ = placed_wall(span, height, STRIP_D, [op], BRICK, 0, (X0 + k * BAY + STRIP_W / 2, y, arch_z0))
        h.add(m, collide=False)


def _aisle(h):
    """Aisle outer wall (windows with transennae, dado, wall plate, strips and blind arches outside),
    lean-to roof with rafters, the east end wall, and the aisle's part of the facade with its door."""
    ops = [_win(AISLE_WIN, (i + 0.5) * BAY, 0.0) for i in range(BAYS)]
    outer, _ = placed_wall(BAYS * BAY, AISLE_WALL_TOP, AISLE_WALL_T, ops, BRICK, 0, (X0, Y_AI, 0.0))
    h.add(outer)
    for op in ops:
        h.add(_grille(op, AISLE_WALL_T, 0, (X0, Y_AI, 0.0), "transenna"), collide=False)
    h.add(kit.box(X0, X1, Y_AI - REVET_T, Y_AI, 0, REVET_H, REVET), collide=False)
    plate = [(Y_AI, AISLE_WALL_TOP), (Y_AO, AISLE_WALL_TOP), (Y_AI, aisle_roof_underside(Y_AI) + TUCK)]
    h.add(extrude(plate, "x", X0, X1, BRICK))
    zs1 = aisle_roof_underside(Y_AO + STRIP_D) - 0.05
    _strips_and_arches(h, Y_AO, 0.0, zs1, AISLE_WIN[2] + AISLE_WIN[1] + 0.2)
    # lean-to roof: tiles on boarding, from the nave wall over the aisle wall
    ya, yb = Y_NW - 0.2, Y_AO + OVERHANG
    for top_off, t, mat in ((0.0, TILE_T, TILE), (TILE_T, BOARD_T, TIMBER)):
        za, zb = aisle_roof_top(ya) - top_off, aisle_roof_top(yb) - top_off
        h.add(extrude([(ya, za), (yb, zb), (yb, zb - t), (ya, za - t)], "x", -X0, XA + 0.3, mat), collide=False)
    for k in range(1, BAYS):  # rafters under the boarding at the bay lines
        x = X0 + k * BAY
        y0, y1 = Y_NW - 0.05, Y_AI + 0.3
        sec = [(y0, aisle_roof_underside(y0)), (y1, aisle_roof_underside(y1)),
               (y1, aisle_roof_underside(y1) - 0.22), (y0, aisle_roof_underside(y0) - 0.22)]
        h.add(extrude(sec, "x", x - 0.1, x + 0.1, TIMBER), collide=False)
    end = [(Y_NW, 0.0), (Y_AO, 0.0), (Y_AO, AISLE_WALL_TOP), (Y_NW, AISLE_ROOF_HIGH - TUCK)]
    h.add(extrude(end, "x", X1, XA, BRICK))
    # the aisle's part of the facade: its door (F50) and the slope of the roof above
    door = Opening(AISLE_MID - Y_NW - SIDE_DOOR_W / 2, SIDE_DOOR_W, 0, SIDE_DOOR_H, "rect")
    m, fps = placed_wall(Y_AO - Y_NW, AISLE_WALL_TOP, FACADE_T, [door], BRICK, 90, (X0, Y_NW, 0.0))
    h.add(m, collide=False)
    h.colliders.extend(fps)
    h.add(extrude([(Y_NW, AISLE_WALL_TOP), (Y_AO, AISLE_WALL_TOP), (Y_NW, AISLE_ROOF_HIGH - TUCK)], "x", -X0, X0, BRICK),
          collide=False)
    h.add(kit.box(-X0, X0, AISLE_MID - SIDE_DOOR_W / 2, AISLE_MID + SIDE_DOOR_W / 2, -0.3, FLOOR_TOP, SLABS),
          collide=False)  # threshold
    # door leaves swung open flat against the inside of the facade (the main door's north leaf, the
    # side door's single leaf), hinged at their north jambs
    h.add(kit.box(X0 + 0.02, X0 + 0.1, DOOR_W / 2 + 0.02, DOOR_W, FLOOR_TOP, DOOR_H - 0.02, DOOR_WOOD))
    ys = AISLE_MID + SIDE_DOOR_W / 2
    h.add(kit.box(X0 + 0.02, X0 + 0.1, ys + 0.02, ys + SIDE_DOOR_W, FLOOR_TOP, SIDE_DOOR_H - 0.02, DOOR_WOOD))


def _truss_half():
    """North principal rafter and strut of a king-post truss at x = 0 (the south ones are mirrors)."""
    d = 0.3
    ya = Y_NW - 0.2
    rafter = [(ya, nave_roof_underside(ya) - d), (ya, nave_roof_underside(ya)),
              (0.0, nave_roof_underside(0.0)), (0.0, nave_roof_underside(0.0) - d)]
    yb = 3.2
    strut = [(0.12, TIE_Z1), (yb, nave_roof_underside(yb) - d - 0.02),
             (yb, nave_roof_underside(yb) - d + 0.18), (0.12, TIE_Z1 + 0.2)]
    return [extrude(rafter, "x", -TRUSS_W / 2, TRUSS_W / 2, TIMBER), extrude(strut, "x", -0.09, 0.09, TIMBER)]


def _trusses(c):
    """Open king-post trusses at the bay lines (F84): tie beam into both walls, principal rafters
    under the boarding, king post and struts; a ridge beam. Each truss is one tagged mesh."""
    half = _truss_half()
    top = nave_roof_underside(0.12)  # king post and ridge beam: 0.24 m wide, under the boarding
    for k in range(1, BAYS):
        x = X0 + k * BAY
        parts = [kit.box(-TRUSS_W / 2, TRUSS_W / 2, -(Y_NW - 0.2), Y_NW - 0.2, TIE_Z0, TIE_Z1, TIMBER),
                 kit.box(-TRUSS_W / 2, TRUSS_W / 2, -0.12, 0.12, TIE_Z1, top, TIMBER)]
        parts += half + [mirror_y(m) for m in half]
        c.add(_tag(translate(merge(parts, material=TIMBER), x, 0, 0), "open-truss"), collide=False)
    c.add(kit.box(X0, X1, -0.12, 0.12, top - 0.26, top, TIMBER), collide=False)


# --- atrium ---

def _atrium_impost(side):
    """Impost block on an atrium column: long along the walk's arcade (x for north and south, y for
    east and west), square at the corners."""
    w0, d0, w1, d1, ht = A_IMPOST
    if side == "corner":
        return kit.tapered_block(w0, d0, w1, w1, ht, MARBLE)
    if side == "x":
        return kit.tapered_block(w0, d0, w1, d1, ht, MARBLE)
    return kit.tapered_block(d0, w0, d1, w1, ht, MARBLE)


def _atrium_column(h, x, y, side):
    h.add(translate(kit.column(A_COLUMN_R, A_COLUMN_SHAFT, MARBLE, segments=10), x, y, 0))
    h.add(translate(_atrium_impost(side), x, y, A_COLUMN_TOP), collide=False)


def _arcade_ops(start, positions):
    """Round arches between neighbouring columns (positions along the arcade), in the arcade wall's
    local u (from `start`)."""
    half = A_IMPOST[2] / 2
    spring = A_SPRING - A_WALL_Z0  # in the wall's frame
    return [Opening(a + half - start, b - a - 2 * half, 0, spring, "round") for a, b in zip(positions, positions[1:])]


def _arcade_top(slope):
    """Top of an arcade wall: tucked into the walk roof's boarding at the wall's walk-side face."""
    return WALK_LOW - ROOF_T + slope * A_WALL_T / 2 + 0.02


def _atrium_north(h):
    """North walk: columns (the corners included), arcade wall, the outer wall, the roof."""
    xs = [AX_W + i * A_SPAN for i in range(ATRIUM_BAYS + 1)]
    for i, x in enumerate(xs):
        _atrium_column(h, x, AY, "corner" if i in (0, ATRIUM_BAYS) else "x")
    for x in (AX_W, AX_E):  # the east and west walks' columns north of the axis (south: mirror)
        for j in range(ATRIUM_BAYS // 2 + 1, ATRIUM_BAYS):
            _atrium_column(h, x, -AY + j * A_SPAN, "y")
    z0 = A_WALL_Z0
    start = AX_W - 0.3
    wall, _ = placed_wall(AX_E - AX_W + 0.6, _arcade_top(S_N) - z0, A_WALL_T, _arcade_ops(start, xs), BRICK, 0,
                          (start, AY - A_WALL_T / 2, z0))
    h.add(wall)
    top_in = WALK_HIGH - ROOF_T + TUCK
    _sloped_top(h, Y_IN, Y_OUT, top_in, top_in + S_N * ATRIUM_WALL_T, X_WOUT, X_F)
    for m in _two_layer(walk_outlines()["north"], walk_planes()["north"]):
        h.add(m, collide=False)


def _atrium(c):
    """The symmetric parts: east (narthex) and west walks, the west wall with its gate, the court's
    paving and the fountain under its canopy."""
    ys = [-AY + j * A_SPAN for j in range(ATRIUM_BAYS + 1)]
    z0 = A_WALL_Z0
    for x, slope in ((AX_W, S_N), (AX_E, S_E)):
        wall, _ = placed_wall(2 * AY + 0.6, _arcade_top(slope) - z0, A_WALL_T, _arcade_ops(-AY - 0.3, ys), BRICK, 90,
                              (x + A_WALL_T / 2, -AY - 0.3, z0))
        c.add(wall)
    for side in ("east", "west"):
        for m in _two_layer(walk_outlines()[side], walk_planes()[side]):
            c.add(m, collide=False)
    top_in = WALK_HIGH - ROOF_T + TUCK
    # the west wall runs between the side walls (which run on over its thickness to the corners), so
    # no two walls overlap in a corner (coplanar overlapping faces bake black)
    gate = Opening(Y_IN - GATE_W / 2, GATE_W, 0, GATE_SPRING, "round")
    m, fps = placed_wall(2 * Y_IN, top_in, ATRIUM_WALL_T, [gate], BRICK, 90, (X_WIN, -Y_IN, 0.0))
    c.add(m, collide=False)
    c.colliders.extend(fps)
    c.add(extrude([(X_WIN, top_in), (X_WOUT, top_in), (X_WOUT, top_in + S_N * ATRIUM_WALL_T)], "y", -Y_IN, Y_IN, BRICK),
          collide=False)
    c.add(kit.box(X_WOUT, X_F, -Y_OUT, Y_OUT, -0.3, FLOOR_TOP, FLAG), collide=False)
    r, rim = CANTHARUS
    c.add(_tag(translate(furnish.cantharus(r, rim, MARBLE), CX, 0, 0), "cantharus"))
    w, d, cr, cs, rise = CANOPY
    canopy, _ = furnish.ciborium(w, d, cr, cs, rise, MARBLE)
    c.add(translate(canopy, CX, 0, 0))


# --- apse (after the Romanesque apse: facets with inner vertices on the clear radius) ---

def _apse_plan():
    """Inner polygon vertices V[0..9] (counter-clockwise from (XA, -R) to (XA, R)) and the outward
    normal of each facet (facet i runs from V[i+1] to V[i])."""
    angs = [math.radians(-90 + 180 * i / APSE_FACETS) for i in range(APSE_FACETS + 1)]
    V = [(XA + APSE_R * math.cos(a), APSE_R * math.sin(a)) for a in angs]
    V[0], V[-1] = (XA, -APSE_R), (XA, APSE_R)
    normals = []
    for i in range(APSE_FACETS):
        (ax, ay), (bx, by) = V[i + 1], V[i]
        length = math.hypot(bx - ax, by - ay)
        normals.append((-(by - ay) / length, (bx - ax) / length))
    return V, normals


def _out(p, n):
    return (p[0] + APSE_WALL_T * n[0], p[1] + APSE_WALL_T * n[1])


def apse_outlines():
    """(inner, outer) plan outlines of the apse wall, counter-clockwise, each closed along x = XA."""
    V, normals = _apse_plan()
    outer = [(XA, _out(V[0], normals[0])[1])]
    for i, n in enumerate(normals):
        outer += [_out(V[i], n), _out(V[i + 1], n)]
    outer.append((XA, _out(V[-1], normals[-1])[1]))
    return list(V), outer


def _bbox(pts):
    return (min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts))


def _apse(c):
    """Facet walls (five with windows and transennae), wedges at the joints, the mosaic half dome,
    the half-cone roof and the raised floor with its steps."""
    V, normals = _apse_plan()
    for i, nrm in enumerate(normals):
        (ax, ay), (bx, by) = V[i + 1], V[i]  # clockwise, so local +y points outward
        length = math.hypot(bx - ax, by - ay)
        deg = math.degrees(math.atan2(by - ay, bx - ax))
        ops = []
        if i in APSE_WINDOW_FACETS:
            op = _win(APSE_WIN, length / 2, APSE_QUIZ_Z)
            ops.append(op)
            c.add(_grille(op, APSE_WALL_T, deg, (ax, ay, APSE_QUIZ_Z)), collide=False)
        low, _ = placed_wall(length, APSE_QUIZ_Z, APSE_WALL_T, [], BRICK, deg, (ax, ay, 0.0))
        c.add(low, collide=False)
        mid, _ = placed_wall(length, APSE_SPRING - APSE_QUIZ_Z, APSE_WALL_T, ops, BRICK, deg, (ax, ay, APSE_QUIZ_Z))
        c.add(_tag(mid, "apse"), collide=False)
        top, _ = placed_wall(length, APSE_WALL_TOP - APSE_SPRING, APSE_WALL_T - APSE_SETBACK, [], BRICK, deg,
                             (ax + APSE_SETBACK * nrm[0], ay + APSE_SETBACK * nrm[1], APSE_SPRING))
        c.add(top, collide=False)
        for t0, t1 in ((0, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 1)):
            pts = []
            for t in (t0, t1):
                p = (ax + t * (bx - ax), ay + t * (by - ay))
                pts += [p, _out(p, nrm)]
            c.colliders.append(_bbox(pts))
    wedges = [[V[i], _out(V[i], normals[i - 1]), _out(V[i], normals[i])] for i in range(1, APSE_FACETS)]
    for v, n in ((V[0], normals[0]), (V[-1], normals[-1])):
        q = _out(v, n)
        wedges.append([v, q, (XA, q[1])])
    for tri in wedges:
        c.add(extrude(tri, "z", 0, APSE_SPRING, BRICK), collide=False)
        c.colliders.append(_bbox(tri))
    for i in range(1, APSE_FACETS):
        v, n0, n1 = V[i], normals[i - 1], normals[i]
        quad = [(v[0] + APSE_SETBACK * n1[0], v[1] + APSE_SETBACK * n1[1]), _out(v, n1), _out(v, n0),
                (v[0] + APSE_SETBACK * n0[0], v[1] + APSE_SETBACK * n0[1])]
        c.add(extrude(quad, "z", APSE_SPRING, APSE_WALL_TOP, BRICK), collide=False)
    for v, n in ((V[0], normals[0]), (V[-1], normals[-1])):
        q, s0 = _out(v, n), (v[0] + APSE_SETBACK * n[0], v[1] + APSE_SETBACK * n[1])
        c.add(extrude([(XA, s0[1]), s0, q, (XA, q[1])], "z", APSE_SPRING, APSE_WALL_TOP, BRICK), collide=False)
    dome = translate(kit.half_dome(APSE_R + DOME_T, MOSAIC_APSE, n=2 * APSE_FACETS, thickness=DOME_T), XA, 0, APSE_SPRING)
    c.add(_tag(dome, "apse"))
    top_out = APSE_R_OUT + OVERHANG
    z_out = APSE_EAVE - APSE_PITCH * OVERHANG
    apex = APSE_EAVE + APSE_PITCH * APSE_R_OUT
    roof = half_lathe([(0, apex - ROOF_T), (top_out, z_out - ROOF_T), (top_out, z_out), (0, apex)],
                      2 * APSE_FACETS, TILE, center=(XA, 0))
    c.add(roof, collide=False)
    # the raised floor: the apse and a strip under the arch, three steps up from the nave (F36)
    floor = [(PLATFORM_X, -APSE_R)] + V + [(PLATFORM_X, APSE_R)]
    c.add(extrude(floor, "z", -0.3, APSE_FLOOR - 0.02, MARBLE))
    c.add(extrude(floor, "z", APSE_FLOOR - 0.02, APSE_FLOOR, SECTILE), collide=False)  # its inlaid top
    for k in (1, 2):
        c.add(kit.box(PLATFORM_X - (3 - k) * STEP_D, PLATFORM_X, -APSE_R, APSE_R, -0.3, FLOOR_TOP + k * STEP_H - 0.02,
                      MARBLE))


# --- furnishings ---

def _confessio(c):
    """Under the altar table: a small stone chamber for the relics (F137) with a grated opening in
    its west face (fenestella, F138)."""
    x0, x1 = XA - 0.4, XA + 0.4
    z0, z1 = APSE_FLOOR - 0.01, APSE_FLOOR + 0.62
    opening = Opening(0.5, 0.4, 0.18, 0.5, "rect")
    front, _ = placed_wall(1.4, z1 - z0, 0.12, [opening], STONE, 90, (x0 + 0.12, -0.7, z0))
    parts = [front, kit.box(XA - 0.1, x1, -0.7, 0.7, z0, z1, STONE),
             kit.box(x0 + 0.12, XA - 0.1, -0.7, -0.2, z0, z1, STONE), kit.box(x0 + 0.12, XA - 0.1, 0.2, 0.7, z0, z1, STONE),
             kit.box(x0 + 0.12, XA - 0.1, -0.2, 0.2, z0, z0 + 0.18, STONE),
             kit.box(x0 + 0.12, XA - 0.1, -0.2, 0.2, z0 + 0.5, z1, STONE)]
    c.add(merge(parts, material=STONE))
    bars = [kit.box(x0 - 0.02, x0, y - 0.012, y + 0.012, z0 + 0.18, z0 + 0.5, furnish.METAL) for y in (-0.1, 0.0, 0.1)]
    bars.append(kit.box(x0 - 0.02, x0, -0.2, 0.2, z0 + 0.33, z0 + 0.35, furnish.METAL))
    c.add(merge(bars, material=furnish.METAL), collide=False)


def _barrier_north():
    """The north half of the chancel barrier: the run across the nave from the north side to the
    opening on the axis (front west) and the side run to the arch wall (front north)."""
    front = place(furnish.chancel_barrier(BARRIER_Y - BARRIER_GAP), -90, (BARRIER_X, BARRIER_Y, 0.0))
    side = place(furnish.chancel_barrier(X1 - BARRIER_X - furnish.BARRIER_POST[0]), 180, (X1, BARRIER_Y, 0.0))
    return [_tag(front, "chancel-barrier"), _tag(side, "chancel-barrier")]


def _furnish(c):
    """Altar, confessio, ciborium, chancel barrier, ambo, synthronon and cathedra, lamps."""
    x0, x1, y0, y1, top = ALTAR
    (altar,) = furnish.altar("table", x0, x1, y0, y1, top)
    c.add(_tag(altar, "altar"))
    # its cloths, white under purple silk (table altars covered by a cloth: F134); they stop above the
    # confessio's grated opening, so the relics' chamber stays in view
    for e, z, t, mat in ((0.03, APSE_FLOOR + 0.62, 0.012, LINEN), (0.045, APSE_FLOOR + 0.70, 0.024, SILK), (0.052, APSE_FLOOR + 0.696, None, furnish.METAL)):
        c.add(kit.box(x0 - e, x1 + e, y0 - e, y1 + e, z, top + t if t else z + 0.04, mat), collide=False)
    _confessio(c)
    w, d, cr, cs, rise = CIBORIUM
    # the columns and the canopy apart, so the floor round the altar under it is walkable (R9)
    cols, canopy, zc = furnish.ciborium_parts(w, d, cr, cs, rise)
    for m in cols + [canopy]:
        c.add(_tag(translate(m, XA, 0, APSE_FLOOR), "ciborium"))
    for m in _barrier_north():
        c.add(m)
        c.add(mirror_y(m))
    ax, ay, pl, dp, ht = AMBO
    for m in furnish.ambo_parts(pl, dp, ht):  # piece by piece, so its stairs can be climbed
        c.add(_tag(place(m, 0, (ax, ay, 0.0)), "ambo"))
    for m in furnish.synthronon_sectors(APSE_R + 0.02, SYNTHRONON_TIERS, sectors=APSE_FACETS):
        c.add(_tag(place(m, 0, (XA, 0, APSE_FLOOR)), "synthronon"))
    seat = APSE_FLOOR + sum(h for _, h in SYNTHRONON_TIERS)
    face = XA + APSE_R * math.cos(math.pi / (2 * APSE_FACETS))  # the east facet's inner face
    c.add(kit.box(face - 1.25, face + 0.03, -0.5, 0.5, APSE_FLOOR, seat + CATHEDRA_DAIS, STONE))
    chair = furnish.cathedra()
    c.add(_tag(place(chair, -90, (face - 0.325, 0.0, seat + CATHEDRA_DAIS)), "cathedra"))
    c.lamps = []
    for k in LAMP_BAYS:
        m, p = furnish.placed(furnish.hanging_lamp(LAMP_Z, TIE_Z0), 0, (X0 + k * BAY, 0.0, 0.0))
        c.add(m, collide=False)
        c.lamps.append(p)
    m, p = furnish.placed(furnish.hanging_lamp(APSE_FLOOR + 2.1, APSE_FLOOR + zc), 0, (XA, 0.0, 0.0))
    c.add(m, collide=False)
    c.lamps.append(p)


# --- composition ---

def _vela(h):
    """A curtain in every arch of the north colonnade, on a rod from column axis to column axis
    (inside their capitals; in the end bays, from inside the respond), and the north side door's pair."""
    for i in range(BAYS):
        xa = X0 + i * BAY if i else X0 + RESPOND - ECV.EMBED
        xb = X0 + (i + 1) * BAY if i < BAYS - 1 else X1 - RESPOND + ECV.EMBED
        # the cloth clears the capitals' bells (0.37 from a column's axis) or the respond's face
        ca = X0 + i * BAY + 0.40 if i else X0 + RESPOND + 0.03
        cb = X0 + (i + 1) * BAY - 0.40 if i < BAYS - 1 else X1 - RESPOND - 0.03
        mid = (ca + cb) / 2
        if 0 < i < BAYS - 1:
            parts = ECV.nave_curtain(FLOOR_TOP, (cb - ca) / 2)
        else:  # the responds narrow the end bays: one panel, drawn to the respond and tied there
            parts = ECV.end_curtain(FLOOR_TOP, (cb if i == 0 else ca) - mid, (ca if i == 0 else cb) - mid)
        for m, collide in parts:
            h.add(_tag(translate(m, mid, SUPPORT_Y, 0.0), "vela"), collide)
        h.add(ECV.rod(xa, xb, SUPPORT_Y, FLOOR_TOP + ECV.NAVE_ROD, furnish.METAL), collide=False)
    for m, collide in ECV.door_curtains(SIDE_DOOR_W / 2, SIDE_DOOR_H, FLOOR_TOP):
        h.add(_tag(translate(m, X0, AISLE_MID, 0.0), "vela"), collide)
    for m in ECV.door_rod(SIDE_DOOR_W / 2, SIDE_DOOR_H, FLOOR_TOP, furnish.METAL):
        h.add(translate(m, X0, AISLE_MID, 0.0), collide=False)


def compose():
    """The church with closed meshes (before uvs and the plaster split)."""
    c = Church(id="early_christian", era=1)
    c.door = (0.0, 0.0, DOOR_W)
    c.side_doors = [(0.0, y, SIDE_DOOR_W, (1.0, 0.0)) for y in (AISLE_MID, -AISLE_MID)]
    c.panel = PANEL
    half = _Half()
    _supports(half)
    _nave_wall(half)
    _aisle(half)
    _atrium_north(half)
    _vela(half)
    _mirror_into(c, half)
    for m, collide in ECV.door_curtains(DOOR_W / 2, DOOR_H, FLOOR_TOP):
        c.add(_tag(translate(m, X0, 0.0, 0.0), "vela"), collide)
    for m in ECV.door_rod(DOOR_W / 2, DOOR_H, FLOOR_TOP, furnish.METAL):
        c.add(translate(m, X0, 0.0, 0.0), collide=False)
    # the processions over the arcades (photographs: Church.artwork)
    c.add(_tag(ECM.band("north", X0, X1, NAVE_HALF), "procession"), collide=False)
    c.add(_tag(ECM.band("south", X0, X1, -NAVE_HALF), "procession"), collide=False)
    c.artwork = {ECM.MATERIAL: ECM.IMAGE, ECV.MATERIAL: ECV.IMAGE, ECU.UPPER.material: ECU.UPPER.image,
                 BM.MARBLE.material: BM.MARBLE.image}

    # facade (main door and three windows, transennae), east wall with the apse arch and its gold
    # mosaic, gables, the nave roof (tiles on boarding) and its trusses
    door = Opening(Y_NW - DOOR_W / 2, DOOR_W, 0, DOOR_H, "rect")
    ops = [door] + [_win(WEST_WIN, Y_NW + y, 0.0) for y in WEST_WIN_Y]
    m, fps = placed_wall(2 * Y_NW, NAVE_WALL_TOP, FACADE_T, ops, BRICK, 90, (X0, -Y_NW, 0.0))
    c.add(m, collide=False)
    c.colliders.extend(fps)
    for op in ops[1:]:
        c.add(_grille(op, FACADE_T, 90, (X0, -Y_NW, 0.0)), collide=False)
    c.add(kit.box(-X0, X0, -DOOR_W / 2, DOOR_W / 2, -0.3, FLOOR_TOP, SLABS), collide=False)  # threshold
    arch = Opening(Y_NW - APSE_R, 2 * APSE_R, 0, APSE_SPRING, "round")
    m, fps = placed_wall(2 * Y_NW, NAVE_WALL_TOP, EAST_T, [arch], BRICK, 90, (XA, -Y_NW, 0.0), n=2 * APSE_FACETS)
    c.add(m, collide=False)
    c.colliders.extend(fps)
    skin_arch = Opening(NAVE_HALF - APSE_R, 2 * APSE_R, 0, APSE_SPRING - MOSAIC_Z0, "round")
    skin, _ = placed_wall(2 * NAVE_HALF, NAVE_WALL_TOP - MOSAIC_Z0, MOSAIC_T, [skin_arch], MOSAIC_GOLD, 90,
                          (X1, -NAVE_HALF, MOSAIC_Z0), n=2 * APSE_FACETS)
    c.add(_tag(skin, "triumphal-arch"), collide=False)
    gable = [(-Y_NW, NAVE_WALL_TOP), (Y_NW, NAVE_WALL_TOP), (0.0, NAVE_RIDGE - ROOF_T + TUCK)]
    c.add(extrude(gable, "x", -X0, X0, BRICK), collide=False)
    c.add(extrude(gable, "x", X1, XA, BRICK), collide=False)
    c.add(kit.gable_roof(-X0, XA, -Y_NW, Y_NW, NAVE_EAVE, NAVE_RIDGE, OVERHANG, TILE, thickness=TILE_T), collide=False)
    c.add(kit.gable_roof(-X0, XA, -Y_NW, Y_NW, NAVE_EAVE - TILE_T, NAVE_RIDGE - TILE_T, OVERHANG, TIMBER,
                         thickness=BOARD_T), collide=False)
    _trusses(c)

    # white marble slabs, with an inlaid runner of porphyry discs down the axis (F115)
    c.add(kit.box(X0, X1, -RUNNER, RUNNER, -0.3, FLOOR_TOP, SECTILE), collide=False)
    for y0, y1 in ((-Y_AI, -RUNNER), (RUNNER, Y_AI)):
        c.add(kit.box(X0, X1, y0, y1, -0.3, FLOOR_TOP, SLABS), collide=False)
    _apse(c)
    _furnish(c)
    _atrium(c)

    c.interiors = [
        ((X0, -Y_AI, 0.0), (X1, Y_AI, aisle_roof_underside(Y_NW))),  # nave and aisles up to the aisle roofs
        ((X0, -NAVE_HALF, 0.0), (X1, NAVE_HALF, nave_roof_underside(0.0))),  # nave up to the ridge
        # apse arch and apse; kept 0.1 m off the plane x = XA so the east wall's exterior face above
        # the apse roof stays brick; the apse boxes stay well inside the apse wall (outer faces at
        # radius 5.82 and more)
        ((X1, -NAVE_HALF, 0.0), (XA - 0.1, NAVE_HALF, APSE_CROWN)),
        ((XA + 0.1, -2.0, 0.0), (XA + 4.85, 2.0, APSE_CROWN)),
        ((XA + 0.1, -3.4, 0.0), (XA + 4.2, 3.4, APSE_CROWN)),
        ((XA + 0.1, -4.8, 0.0), (XA + 3.0, 4.8, APSE_CROWN)),
    ]
    return c


def split_boxes(c):
    """The boxes whose faces turn plaster: the interiors, with the nave and aisle boxes reaching to
    the middle of the walls round them, so the inner half of each window and door reveal (a single
    face across the wall, its centre at mid-thickness, the transenna standing there) is plaster too."""
    (n0, n1), (a0, a1) = c.interiors[1], c.interiors[0]
    nave = ((0.0, -SUPPORT_Y, n0[2]), (n1[0], SUPPORT_Y, n1[2]))
    aisles = ((0.0, -(Y_AI + AISLE_WALL_T / 2), a0[2]), (a1[0], Y_AI + AISLE_WALL_T / 2, a1[2]))
    return [aisles, nave] + c.interiors[2:]


def dome_uv(m):
    """Per-corner uvs for the apse half dome: its inner surface projected onto a vertical plane
    across the apse, as seen from the nave (textures.apse_mosaic)."""
    uvs = [[((m.verts[k][1] + APSE_R) / (2 * APSE_R), (m.verts[k][2] - APSE_SPRING) / APSE_R) for k in f]
           for f in m.faces]
    return Mesh(list(m.verts), list(m.faces), m.material, m.tag, uvs)


def _apse_split(m):
    """Apse wall meshes (brick, wholly east of the chord): faces in the inner half of the wall's
    thickness (inner faces and window reveals) become plaster. The polygonal wall does not fit
    axis-aligned interior boxes, which the other walls use (church.interior_split)."""
    (x0, _, _), _ = bounds(m)
    if m.material != BRICK or x0 < XA - 1e-6:
        return [m]
    inner, outer = _split_faces(m, lambda p, n: math.hypot(p[0] - XA, p[1]) < APSE_SPLIT_R, PLASTER)
    return [p for p in (outer, inner) if p.faces]


def _soffits(m):
    """The arcade band: the soffits of its arches (reveal faces above the springing) carry mosaic
    (F117), the rest stays as it is."""
    if m.tag != "arcade" or m.material != BRICK:
        return [m]
    soffit, rest = _split_faces(m, lambda p, n: abs(n[1]) < 0.5 and p[2] > ARCADE_SPRING + 0.01, MOSAIC_GOLD)
    return [p for p in (rest, soffit) if p.faces]


APSE_MARBLE_TOP = APSE_WIN[2] - 0.1  # under the apse windows' sills


def _upper_walls():
    """{side: wallpaint.Wall} of the nave walls over the procession, u as seen from the nave: robed men between
    the windows under shell niches, scenes of Christ over the windows (ECU)."""
    W = {}
    for j, (side, sgn) in enumerate((("north", 1), ("south", -1))):
        w = W[side] = ECU.UPPER.wall("gold")
        for z in ECU.BORDERS:
            w.strip("border", z)
        for k in range(1, BAYS):
            w.picture(ECU.SAINTS[(k + 3 * j) % len(ECU.SAINTS)], sgn * (X0 + k * BAY), ECU.SAINT_Z, ECU.SAINT_H)
            w.picture("shell", sgn * (X0 + k * BAY), ECU.SCENE_Z, ECU.SCENE_H)
        for k in range(BAYS):
            w.picture(ECU.SCENES[(k + 2 * j) % len(ECU.SCENES)], sgn * (X0 + (k + 0.5) * BAY), ECU.SCENE_Z, ECU.SCENE_H)
    return W


def _facings(meshes):
    """Mosaic on the nave's upper walls and the arches' soffits, marble slabs on the lower apse wall (F113)."""
    walls = _upper_walls()
    soffit = ECU.UPPER.wall("gold").strip("soffit", 0.0)
    marble = BM.marble(ECU.UPPER.wall("gold"), APSE_MARBLE_TOP, z0=APSE_FLOOR).strip("border", APSE_MARBLE_TOP).strip("border", APSE_SPRING - 0.2)
    side = math.pi / APSE_FACETS
    ln = 2 * APSE_R * math.sin(side / 2)

    def inside(c, n):
        x, y, z = c
        if x > XA + 0.02:
            k = min(APSE_FACETS - 1, max(0, int((math.atan2(y, x - XA) + math.pi / 2) / side)))
            a = -math.pi / 2 + (k + 0.5) * side
            if z > APSE_SPRING or n[0] * math.cos(a) + n[1] * math.sin(a) > -0.99:
                return None
            return ("apse", marble, lambda p: (-(k + 0.5) * ln + (p[0] - XA) * math.sin(a) - p[1] * math.cos(a), p[2]))
        if abs(abs(y) - NAVE_HALF) < 0.02 and n[1] * y < -0.99 * NAVE_HALF and z > ARCADE_BAND_TOP and X0 < x < X1:
            return ("upper_n", walls["north"], lambda p: (p[0], p[2])) if y > 0 else ("upper_s", walls["south"], lambda p: (-p[0], p[2]))
        return None

    def under(c, n):
        x, y, z = c
        if abs(n[1]) > 0.5 or not NAVE_HALF < abs(y) < Y_NW or z > ARCADE_BAND_TOP:
            return None
        xm = X0 + (math.floor((x - X0) / BAY) + 0.5) * BAY
        radius = (BAY - IMPOST[2]) / 2
        return (f"soffit{y > 0}", soffit, lambda p: (xm + radius * math.atan2(p[2] - ARCADE_SPRING, xm - p[0]), abs(p[1]) - NAVE_HALF))
    meshes = ECU.UPPER.paint(meshes, PLASTER, inside)
    return ECU.UPPER.paint(meshes, MOSAIC_GOLD, under)


# night: lanterns by the atrium's gate (on its west wall) and by the church door under the narthex
# (wall face x, y off the axis, flame height)
NIGHT_LANTERNS = ((X_WOUT, 3.0, 2.8), (-X0, 2.5, 2.8))


def build():
    c = compose()
    c.night_lanterns(*NIGHT_LANTERNS)
    # meshes with their own uvs (the mosaic bands' atlas, the curtains' cloth) keep them
    meshes = [m if m.uvs is not None else dome_uv(m) if m.material == MOSAIC_APSE else box_uv(m, 2.0)
              for m in c.meshes]
    meshes = [p for m in meshes for p in _soffits(m)]
    meshes = interior_split(meshes, split_boxes(c), {BRICK: PLASTER})
    c.meshes = _facings([p for m in meshes for p in _apse_split(m)])
    return c
