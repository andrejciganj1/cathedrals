"""The mosaic bands over the Early Christian nave arcades: their boxes and the layout of their image
(assets/murals/early_christian.webp, made by tools/murals.py draw early_christian).

Facts: research/topics/early-christian-textiles-mosaics.md (period file: research/periods/
01-early-christian.md). Each nave wall carries, over its arcade, the band of Sant'Apollinare Nuovo in
Ravenna (period file F129; F30 to F32, F48): on the north wall the virgins led from the port of Classe
by the Magi to the Virgin and Child among angels, on the south the martyrs led from Theodoric's
palace to Christ enthroned among angels, both heading east. The photographs are panoramas of the real
walls (assets/cc0 `SOURCES`, CC BY-SA 4.0, Chester M. Wood), cut to the band, straightened (the
stitched panoramas wander a little: EDGES) and laid at their own aspect from the east wall westward;
the real nave is shorter for its band than the game's, so the westernmost bays carry the band's gold
ground and borders only. The borders are drawn: a meander between red stripes above, a dark moulding
below, as at Sant'Apollinare Nuovo. The processions are of the mid-6th century (F30, F48), half a
century after the church's date of about 500; the label says so.

Each band is a box BAND_Z high, PROUD in front of the nave wall's inner face and EMBED into it, from
EMBED inside the facade to EMBED inside the east wall. The image is an atlas: each wall's band is cut
into TILES segments along its length, each drawn into one cell of a GRID x GRID atlas with a GUTTER of
its neighbours' pixels round it (so mipmaps do not bleed across the joints); the atlas is square
because the lightmap unwrap follows the image's aspect (build_church.unwrap_lightmap).
Pure Python: tools/murals.py imports the layout, the church the material, the image and `band`.
"""
from __future__ import annotations

import hashlib
import json

from geom import Mesh

MATERIAL = "mosaic_procession"
IMAGE = "assets/murals/early_christian.webp"
GRID, TILES, CELL, GUTTER = 6, 16, 684, 6  # 6 x 6 cells of 684 px, 16 segments a wall, 6 px gutters
SIZE = (GRID * CELL, GRID * CELL)
LENGTH = 46.8      # m: the nave wall between the facade's and the east wall's inner faces (early_christian X1 - X0)
BAND_Z = (7.45, 10.55)  # m: over the arches' crowns (7.3) to under the clerestory sills (10.7)
TOP_BORDER, BOTTOM_BORDER = 0.26, 0.10  # m of drawn border above and below the photograph
PROUD, EMBED = 0.03, 0.05
SOURCES = {"north": "mosaic_san_apollinare_north", "south": "mosaic_san_apollinare_south"}
# the band in each panorama, as fractions of the original's width (x) and height (y, down): the photo's
# x range kept, and the band's top (where its gold begins under the border) and bottom (where its
# ground ends) measured at these x; linear between them. North: the image's foot cuts the band's
# moulding, so its bottom is the ground's lower edge.
EDGES = {
    "north": {"x": (0.0, 1.0),
              "top": [(0.0, 0.611), (0.2, 0.611), (0.4, 0.622), (0.5, 0.623), (0.6, 0.624), (0.8, 0.627),
                      (0.93, 0.620), (1.0, 0.620)],
              "bottom": [(0.0, 0.977), (0.2, 0.982), (0.4, 0.987), (0.5, 0.985), (0.6, 0.987), (0.8, 0.990),
                         (1.0, 0.990)]},
    "south": {"x": (0.0, 0.95),
              "top": [(0.0, 0.611), (0.2, 0.610), (0.4, 0.634), (0.5, 0.632), (0.6, 0.633), (0.8, 0.619),
                      (0.93, 0.627), (0.95, 0.627)],
              "bottom": [(0.0, 0.951), (0.2, 0.954), (0.4, 0.958), (0.5, 0.957), (0.6, 0.958), (0.8, 0.954),
                         (0.95, 0.957)]},
}
# east is to the right of the north band as seen from the nave, to the left of the south band
EAST_RIGHT = {"north": True, "south": False}
LEVEL = 0.7        # how far the photographs' light is evened along their length (0: not at all)
LEVEL_SPAN = 2.0   # m: over this length
# drawn borders (sRGB) and the gold ground of the bays without photograph
RED = (128, 42, 40)
WHITE = (222, 214, 196)
BLUE = (40, 52, 92)
MEANDER = (66, 58, 60)
MEANDER_GROUND = (196, 180, 150)
MOULDING = (70, 56, 44)
TESSERA = 0.012    # m: the drawn gold's tesserae
GLINT = (0.06, 1.35)  # share of the drawn tesserae that catch the light, and how much brighter they are
SEED = 556


def photo_height():
    """m of band the photograph fills (between the drawn borders)."""
    return BAND_Z[1] - BAND_Z[0] - TOP_BORDER - BOTTOM_BORDER


def px_per_m():
    """(along, up) atlas pixels per metre of band."""
    content = CELL - 2 * GUTTER
    return content / (LENGTH / TILES), content / (BAND_Z[1] - BAND_Z[0])


def cell(side, k):
    """Atlas cell (column, row) of segment k (0 at the band's left as seen) of a side's band."""
    n = k + (0 if side == "north" else TILES)
    return n % GRID, n // GRID


def tile_uv(side, k, f, g):
    """uv in the atlas of the point at fraction f along segment k (left to right as seen) and g up the
    band (0 at its foot); v up, as Blender's."""
    c, r = cell(side, k)
    content = CELL - 2 * GUTTER
    x = c * CELL + GUTTER + f * content
    y = r * CELL + GUTTER + (1.0 - g) * content  # pixels from the top
    return x / SIZE[0], 1.0 - y / SIZE[1]


def band(side, x0, x1, y_face):
    """The band of `side` on the nave wall whose inner face is the plane y = y_face, from x0 (the
    facade's inner face) to x1 (the east wall's), its front face PROUD off the wall toward the axis.
    Its front face is cut into TILES quads, each mapped onto its atlas cell; every other face maps one
    texel of the meander's ground (they are 3 to 8 cm deep)."""
    north = side == "north"
    s = -1.0 if north else 1.0  # toward the nave axis
    yf = y_face + s * PROUD
    yb = y_face - s * EMBED
    za, zb = BAND_Z
    seg = LENGTH / TILES
    # the segments' ends along x, west to east (the first and last 5 cm inside the end walls)
    xs = [x0 - EMBED] + [x0 + k * seg for k in range(1, TILES)] + [x1 + EMBED]
    verts = []
    for x in xs:  # per x: front foot, front top, back foot, back top
        verts += [(x, yf, za), (x, yf, zb), (x, yb, za), (x, yb, zb)]
    edge = tile_uv(side, 0, 0.5, 1.0 - 0.5 * TOP_BORDER / (zb - za))
    faces, uvs = [], []

    def add(f, uv):
        # wound so that, with x rising, the front faces -y; mirrored for the south band
        if not north:
            f, uv = f[::-1], uv[::-1]
        faces.append(f)
        uvs.append(uv)

    for j in range(TILES):
        a, b = 4 * j, 4 * (j + 1)
        # segment j from the west; from the left as seen it is j (north) or TILES - 1 - j (south)
        k = j if north else TILES - 1 - j
        xa, xb = xs[j], xs[j + 1]
        x_lo = x0 + j * seg
        fa = min(max((xa - x_lo) / seg, 0.0), 1.0)
        fb = min(max((xb - x_lo) / seg, 0.0), 1.0)
        if not north:
            fa, fb = 1.0 - fa, 1.0 - fb
        add((a, b, b + 1, a + 1), [tile_uv(side, k, f, g) for f, g in ((fa, 0), (fb, 0), (fb, 1), (fa, 1))])
        add((a + 2, a + 3, b + 3, b + 2), [edge] * 4)  # back
        add((a + 1, b + 1, b + 3, a + 3), [edge] * 4)  # top
        add((a, a + 2, b + 2, b), [edge] * 4)  # bottom
    n = 4 * TILES
    add((0, 1, 3, 2), [edge] * 4)  # west end
    add((n, n + 2, n + 3, n + 1), [edge] * 4)  # east end
    return Mesh(verts, faces, MATERIAL, None, uvs)


def layout_hash(version, source_shas):
    """sha256 of everything the drawn image depends on (tools/murals.py records it)."""
    blob = json.dumps({"grid": GRID, "tiles": TILES, "cell": CELL, "gutter": GUTTER, "length": LENGTH,
                       "band_z": list(BAND_Z), "borders": [TOP_BORDER, BOTTOM_BORDER], "sources": SOURCES,
                       "source_shas": source_shas, "edges": EDGES, "east_right": EAST_RIGHT, "level": LEVEL,
                       "level_span": LEVEL_SPAN, "colours": [RED, WHITE, BLUE, MEANDER, MEANDER_GROUND, MOULDING],
                       "tessera": TESSERA, "glint": list(GLINT), "seed": SEED, "painter": version}, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()
