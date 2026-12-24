"""The Byzantine apse half dome: layout of its image (assets/murals/byzantine.webp, made by
tools/murals.py draw).

The half dome shows the Virgin and Child enthroned of the apse of Hagia Sophia (inaugurated 867;
research/topics/byzantine-apse-mosaic.md): a photograph of the mosaic (assets/cc0
`apse_hagia_sophia_virgin`) set on a gold ground of tesserae drawn by script. Only the figure, the
throne and the footstool come from the photograph (inside OUTLINE): round them the real conch has
patches of later plaster, which the drawn ground replaces. The drawn tesserae take their colours
from the photograph's own gold next to the figure (with less of its spread: the photograph's lost
tesserae read as dark specks), and the whole image is then scaled so that this gold matches the church's gold mosaic (textures.py `mosaic_gold`).

The image is not a tile, and it is drawn as the opening of the apse looks from the middle of the
naos: each point of the half dome is projected from VIEW onto the vertical plane of the apse chord
(`uv`; churches/byzantine.py `_dome_uv`), as the Romanesque apse painting is (romanesque.apse_paint_uv).
So from the naos the figure fills the conch in its true proportions, though it lies on the far,
curved wall; seen from under the dome it stretches. The image spans 2 RADIUS across and, up, from
Z_LO (the far springing shows below the chord's springing) to RADIUS above the springing; it is
square (the lightmap unwrap follows the image's aspect, build_church.unwrap_lightmap), so it is
drawn squeezed across.
Pure Python: tools/murals.py imports the layout, the church the material and the image.
"""
from __future__ import annotations

import hashlib
import json

MATERIAL = "mosaic_apse_virgin"
IMAGE = "assets/murals/byzantine.webp"
SIZE = (2048, 2048)
RADIUS = 4.2  # = churches/byzantine.APSE_R (test_byzantine checks)
SOURCE = "apse_hagia_sophia_virgin"  # assets/cc0 image (its colour derivative, 1444 x 2048 px)
# the point the half dome is projected from: m west of the apse chord, m below the springing (the
# naos centre CX at eye height 1.7 m; test_byzantine checks against the church)
VIEW = (11.2, 5.28)
Z_LO = -1.6  # m: the image's bottom edge on the chord plane, below the springing
# where the photograph goes on the chord plane: its centre across (m from the apse axis), its bottom
# and top edges (m above the springing). The photograph's own aspect gives its width.
PHOTO_Y = 0.0
PHOTO_Z = (-1.25, 3.70)
# what is kept of the photograph: the figure, throne and footstool, with a little of the gold round
# them, as (x, y) fractions of the photograph from its top left, clockwise from the top of the halo
OUTLINE = (
    (0.470, 0.030), (0.545, 0.040), (0.595, 0.075), (0.620, 0.135), (0.610, 0.195), (0.640, 0.225),
    (0.665, 0.285), (0.685, 0.360), (0.690, 0.405), (0.735, 0.415), (0.795, 0.440), (0.830, 0.480),
    (0.865, 0.500), (0.885, 0.580), (0.905, 0.680), (0.945, 0.780), (0.955, 0.825), (0.905, 0.835),
    (0.860, 0.900), (0.800, 0.950), (0.745, 0.990), (0.120, 0.985), (0.095, 0.960), (0.135, 0.885),
    (0.160, 0.840), (0.140, 0.830), (0.145, 0.790), (0.148, 0.600), (0.120, 0.575), (0.085, 0.530),
    (0.095, 0.470), (0.135, 0.440), (0.190, 0.425), (0.215, 0.385), (0.250, 0.300), (0.300, 0.235),
    (0.335, 0.200), (0.330, 0.135), (0.355, 0.075), (0.405, 0.042),
)
FEATHER = 0.10  # m: the photograph fades into the drawn ground over this distance outside OUTLINE
BAND = (0.01, 0.08)  # m outside OUTLINE: the photograph's gold sampled for the drawn tesserae
TESSERA = 0.016  # m, side of a drawn tessera
GROUT = 0.10  # fraction of a tessera's side taken by the joint
GROUT_SHADE = 0.72  # a joint's brightness against its tesserae
SPREAD = 0.45  # how much of the sampled gold's spread of tone the drawn tesserae keep
LOW = 0.07  # amplitude of the slow undulation of the drawn gold
FIELD = (196, 156, 72)  # sRGB: textures.py mosaic_gold's field; the sampled gold's mean becomes this
SEED = 41


def project(dx, y, z):
    """The point of the chord plane (across, up from the springing; m) where the ray from VIEW to a
    point of the half dome (dx m east of the chord, y across, z up from the springing) crosses it."""
    back, below = VIEW
    k = back / (back + max(dx, 0.0))
    return y * k, -below + (z + below) * k


def uv(dx, y, z):
    """Image uv (v up) of a point of the half dome, as project()."""
    py, pz = project(dx, y, z)
    return (py + RADIUS) / (2 * RADIUS), (pz - Z_LO) / (RADIUS - Z_LO)


def layout_hash(version, source_sha):
    """Hash of the layout, the source image and the painter's version (assets/murals/byzantine.json)."""
    blob = json.dumps({"size": SIZE, "radius": RADIUS, "source": [SOURCE, source_sha], "photo_y": PHOTO_Y,
                       "photo_z": PHOTO_Z, "view": VIEW, "z_lo": Z_LO, "outline": OUTLINE, "feather": FEATHER, "band": BAND,
                       "tessera": TESSERA, "grout": GROUT, "grout_shade": GROUT_SHADE, "spread": SPREAD, "low": LOW, "field": FIELD, "seed": SEED, "painter": version},
                      sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()
