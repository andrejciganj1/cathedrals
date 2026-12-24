"""The Renaissance side altars' frontal (paliotto): its box and the layout of its image
(assets/murals/renaissance.webp, made by tools/murals.py draw renaissance).

Facts: research/topics/renaissance-altar-furnishings.md. Each of the six side altars
(churches/renaissance.SIDE_ALTARS) carries the same frontal on the front of its stone support: a field
of crimson silk velvet on a gold ground with a large pomegranate pattern, from a photograph of a real
15th-century Italian velvet (assets/cc0 `SOURCE`, CC0; F11), edged all round with a gold galloon, as the
two paliotti of the Ridolfi chapel in Santo Spirito, Florence, are (F7). The photograph is a fragment
one loom width wide, so its repeat is laid side by side across the frontal, as loom widths sewn
together, the seams showing. One frontal for all six altars (a single colour: a simplification).

The image is the frontal's front face (x across, z up, both in the altar's local frame), drawn squeezed
across: it is square because the lightmap unwrap follows the image's aspect
(build_church.unwrap_lightmap). The face runs from Z0 (5 cm into the marble step) to Z1 (into the
mensa); only VISIBLE of it shows, and the drawn border lies inside that. The velvet is laid at its real
scale: one pattern repeat is REPEAT[0] m across and REPEAT[1] m up.
Pure Python: tools/murals.py imports the layout, the church the material, the image and `frontal`.
"""
from __future__ import annotations

import hashlib
import json

from geom import Mesh
from kit import box

MATERIAL = "frontal_renaissance"
IMAGE = "assets/murals/renaissance.webp"
SIZE = (2048, 2048)
HALF_W = 1.12      # m: the frontal reaches 2 cm past the support's sides (never flush with them)
Z0, Z1 = 0.09, 0.95  # m: the front face, 5 cm into the step (top 0.14) and 3 cm into the mensa (0.92)
VISIBLE = (0.14, 0.92)
PROUD, EMBED = 0.03, 0.05  # m in front of and into the support's front face
SOURCE = "velvet_pomegranate_cleveland"  # Cleveland Museum of Art 1940.596 (2048 x 1011 px, warp across)
TURN = 270         # degrees (PIL transpose ROTATE_270): the photograph turned so the pomegranates stand up
# one pattern repeat in the turned photograph (fractions x0, y0, x1, y1; y down): across, the loom width
# between the selvedges; up, the repeat found by autocorrelation (1348 of 2048 px)
TILE = (42 / 1011, 250 / 2048, 975 / 1011, 1598 / 2048)
BLEND = (0.0, 0.12)  # the repeat's edges cross-faded over this share of it (across: none, a seam)
# m: the repeat at the fabric's real scale (118.7 x 60.6 cm over 1940 x 988 px of the turned photograph)
REPEAT = (933 / 16.33 / 100, 1348 / 16.33 / 100)
PHASE = 0.295      # m: the tile shifted down so the large pomegranate stands in the middle of the field
GOLD = (196, 150, 72)  # sRGB of the galloon and the gold strands (near metal_brass, a little lighter)
GALLOON = 0.05     # m: gold braid round the field
RIB = 0.012        # m: the braid's woven rib


def frontal(y_face):
    """The frontal in a side altar's local frame (front facing -y, centred on x = 0): a box from
    PROUD in front of the support's front face at `y_face` to EMBED into it, Z0 to Z1 high. Its front
    face maps the whole image (left to right as seen from in front, which is +x); every other face maps
    one texel of the galloon, so the sides read as the braid."""
    yf = y_face - PROUD
    m = box(-HALF_W, HALF_W, yf, y_face + EMBED, Z0, Z1, MATERIAL)
    edge = (0.5, (VISIBLE[0] + GALLOON / 2 - Z0) / (Z1 - Z0))
    uvs = []
    for f in m.faces:
        pts = [m.verts[k] for k in f]
        if all(abs(p[1] - yf) < 1e-9 for p in pts):
            uvs.append([((p[0] + HALF_W) / (2 * HALF_W), (p[2] - Z0) / (Z1 - Z0)) for p in pts])
        else:
            uvs.append([edge] * len(pts))
    return Mesh(m.verts, m.faces, MATERIAL, None, uvs)


def px_per_m():
    """(across, up) image pixels per metre of the front face."""
    return SIZE[0] / (2 * HALF_W), SIZE[1] / (Z1 - Z0)


def layout_hash(version, source_sha):
    """sha256 of everything the drawn image depends on (tools/murals.py records it)."""
    blob = json.dumps({"size": SIZE, "half_w": HALF_W, "z": [Z0, Z1], "visible": list(VISIBLE),
                       "source": SOURCE, "source_sha": source_sha, "tile": list(TILE), "blend": list(BLEND),
                       "repeat": list(REPEAT), "turn": TURN, "phase": PHASE, "gold": list(GOLD),
                       "galloon": GALLOON, "rib": RIB, "painter": version}, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()
