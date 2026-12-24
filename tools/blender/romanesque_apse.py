"""The apostle band of the Romanesque apse: layout of its image (assets/murals/romanesque_apse.webp,
made by tools/murals.py draw romanesque_apse) and the panels that carry it.

The apse wall below the half dome shows the register under the Christ in Majesty of Sant Climent de
Taull (about 1123, MNAC Barcelona; research/topics/furnishings.md F193): Mary and the apostles
standing under arches, their names written in a band above them. The source is a second crop of the
photograph the half dome shows (assets/cc0 `apse_taull_apostles`, the same Commons file as
`apse_taull_majesty`), and the band is thrown onto the wall from the same viewpoint as the half
dome (churches/romanesque.apse_paint_uv; CAMERA here, in px of the original photograph), so where the
wall and the dome meet at the springing the painting runs on.

The real apse has one window, on the axis; this church has three (churches/romanesque
APSE_WINDOW_FACETS, on facets 1, 4 and 7). Between the axial window and the side windows the wall
shows the photograph where it was taken (John, the axial window, Mary and Bartholomew, from 47 degrees
south of the axis to 49 north: SEGMENTS with shift 0). Round the side windows the painting is shown
as lost (plaster, as the museum fills its losses), and beyond them stand the two figures of the
photograph that the side windows would have cut: James in the south (his bay of the photograph,
turned 25 degrees south) and Thomas, of whom the photograph shows only a part, in the north (turned
18.5 degrees north). The order of the figures and the names above them stay as painted.

The image is the band unrolled along the inner faces of the apse wall's nine facets, in two halves:
the upper half holds facets 8 to 4 (north to the axis, left to right as seen from the nave), the
lower half facets 3 to 0. A pixel's column is its distance along its half's facets, its row its
height on the wall (Z, bottom to top). It is square (the lightmap unwrap follows the image's aspect,
build_church.unwrap_lightmap).
Pure Python: tools/murals.py imports the layout, the church the material, the image and the panels.
"""
from __future__ import annotations

import hashlib
import json
import math

import kit
from geom import Mesh, rotate_z, translate

MATERIAL = "apse_band"
IMAGE = "assets/murals/romanesque_apse.webp"
SIZE = (2048, 2048)
GUTTER = 8  # px of repeated edge rows above and below each half
SOURCE = "apse_taull_apostles"  # assets/cc0 image: crop [0, 0.43, 1, 0.88] of the 3000 x 4000 photograph
SOURCE_ORIGIN = (0.0, 1720.0)  # px of the original photograph at the derivative's top left (3000 x 1800 px)
# the apse (= churches/romanesque APSE_R, APSE_FACETS, APSE_SPRING; test_romanesque checks)
RADIUS = 5.0
FACETS = 9
SPRING = 9.0
Z = (3.05, 8.99)  # m: the band's bottom (under the figures' feet) and top (1 cm under the springing)
HALVES = ((8, 7, 6, 5, 4), (3, 2, 1, 0))  # facets of the image's upper and lower half, left to right
# The viewpoint of churches/romanesque.apse_paint_uv, in px of the original photograph: the half
# dome's image (apse_taull_majesty) is its crop from row 200, 1024 px for 3000. CAMERA_BACK radii west
# of the apse chord, CAMERA_BELOW radii under the springing; CAMERA_PX the x of the axis, the y of the
# horizon and the focal length in px per (radius / radius).
CAMERA_BACK = 5.0
CAMERA_BELOW = 1.53
_DOME_SCALE, _DOME_TOP = 1024 / 3000, 200.0
CAMERA_PX = (515.0 / _DOME_SCALE, _DOME_TOP + 1250.0 / _DOME_SCALE, 2350.0 / _DOME_SCALE)
# Where on the wall the photograph shows what: (from, to, shift) in degrees of the apse (0 east, + north),
# the photograph seen at angle + shift; shift None: lost, plaster.
SEGMENTS = (
    (-90.0, -71.0, 25.0),  # James: his bay of the photograph (-65 to -46), beyond the south window
    (-71.0, -47.0, None),  # round the south window
    (-47.0, 49.0, 0.0),  # John, the axial window, Mary, Bartholomew
    (49.0, 71.0, None),  # round the north window
    (71.0, 90.0, -18.5),  # Thomas (52.5 to 71.5), beyond the north window
)
# more losses, (from, to) degrees and (bottom, top) m: below the axial window's sill, where the
# photograph shows the foot of the museum's window niche (which this church's opening does not cut away)
LOSSES = (((-9.6, 9.6), (Z[0], 4.3)),)
EDGE = 1.2  # degrees: how far a loss's edge wanders either side of its segment boundary
EDGE_WAVES = 9  # its wander: that many sines, from 2 m down to 5 cm long
FEATHER = 0.025  # m: the painting fades into the plaster over this distance
# The plaster of the losses: the photograph's own bare plaster (a loss below Bartholomew and Mary,
# px of the original photograph: x0, x1, y0, y1), its tone row by row (the museum's light falls off
# downward), taken at the height it would have at PLASTER_DEG on the wall
PLASTER_PATCH = (700, 1250, 2950, 3300)
PLASTER_DEG = 35.0
PLASTER_PX = 220.0  # px of the photograph per m of wall (a halo, about 1 m across here, is 220 px)
PLASTER_LOW = 0.035
SEED = 1123
# the panels: thin shells like romanesque_paint's (no back), EMBED into the wall and PROUD of it
EMBED = 0.05
PROUD = 0.02
WINDOW_GAP = 0.03  # m: the painted plaster stops this far from a window's (splayed) opening


def facet_length():
    return 2 * RADIUS * math.sin(math.pi / (2 * FACETS))


def facet_ends(i):
    """Plan points (apse centre at the origin) of facet i's inner face: its start V[i+1] and end V[i]
    (churches/romanesque._apse_plan; the facet runs clockwise, from north to south)."""
    def v(k):
        a = math.radians(-90 + 180 * k / FACETS)
        return (RADIUS * math.cos(a), RADIUS * math.sin(a))
    return v(i + 1), v(i)


def wall_point(i, x):
    """Plan point x m along facet i's inner face from its start."""
    (ax, ay), (bx, by) = facet_ends(i)
    t = x / facet_length()
    return (ax + t * (bx - ax), ay + t * (by - ay))


def half_of(i):
    for h, facets in enumerate(HALVES):
        if i in facets:
            return h, facets.index(i), len(facets)
    raise ValueError(f"facet {i} is in no half")


def uv(i, x, z):
    """Image uv (v up) of the point x m along facet i's inner face, z m above the floor."""
    h, k, n = half_of(i)
    col = (k + x / facet_length()) / n
    body = SIZE[1] / 2 - 2 * GUTTER
    row = h * SIZE[1] / 2 + GUTTER + (Z[1] - z) / (Z[1] - Z[0]) * body
    return (col, 1.0 - row / SIZE[1])


def photo_px(p, z):
    """px of the original photograph that shows the point p (plan, apse centre at the origin) at
    z m above the floor, seen from the viewpoint (as apse_paint_uv)."""
    cx, horizon, focal = CAMERA_PX
    d = (p[0] + abs(p[0])) / 2 / RADIUS + CAMERA_BACK  # max(p[0], 0), for numbers and numpy arrays alike
    return (cx - focal * (p[1] / RADIUS) / d, horizon - focal * ((z - SPRING) / RADIUS + CAMERA_BELOW) / d)


def segment(deg):
    """(index, shift) of the segment that holds the angle `deg`."""
    for k, (a, b, shift) in enumerate(SEGMENTS):
        if a <= deg <= b:
            return k, shift
    raise ValueError(f"{deg} degrees lies in no segment")


def panel(i, deg, origin, openings=(), mitre=(10.0, 10.0)):
    """The painted plaster on facet i: a shell from Z[0] to Z[1], PROUD of the wall's inner face and
    EMBED into it, with `openings` (kit.Opening; left measured from the facet's start, sill and
    spring from Z[0]). Its ends are mitred (degrees at the start and the end: half the turn to the
    next face) so it meets its neighbours without running on inside them. `deg` and `origin` place
    the facet as churches/romanesque._apse places its wall (origin: the facet's start on the inner
    face, z 0). Uvs from position (uv); no back face."""
    L, t = facet_length(), PROUD + EMBED
    m = kit.wall(L, Z[1] - Z[0], t, list(openings), MATERIAL, n=12)
    ta, tb = (math.tan(math.radians(a)) for a in mitre)
    verts = []
    for x, y, z in m.verts:
        off = PROUD - y  # + in front of the wall face
        if abs(x) < 1e-9:
            x += off * ta
        elif abs(x - L) < 1e-9:
            x -= off * tb
        verts.append((x, y, z))
    uvs = [[uv(i, verts[k][0], verts[k][2] + Z[0]) for k in f] for f in m.faces]
    keep = [j for j, f in enumerate(m.faces) if not all(verts[k][1] > PROUD + 1e-9 for k in f)]
    local = Mesh(verts, [m.faces[j] for j in keep], MATERIAL, None, [uvs[j] for j in keep])
    a = math.radians(deg)
    shift = (origin[0] + PROUD * math.sin(a), origin[1] - PROUD * math.cos(a), origin[2] + Z[0])
    return translate(rotate_z(local, deg), *shift)


def layout_hash(version, source_sha):
    """Hash of the layout, the source image and the painter's version (assets/murals/romanesque_apse.json)."""
    blob = json.dumps({"size": SIZE, "gutter": GUTTER, "source": [SOURCE, source_sha], "origin": SOURCE_ORIGIN,
                       "radius": RADIUS, "facets": FACETS, "spring": SPRING, "z": Z, "halves": HALVES,
                       "camera": [CAMERA_BACK, CAMERA_BELOW, CAMERA_PX], "segments": SEGMENTS, "edge": EDGE,
                       "feather": FEATHER, "losses": LOSSES, "edge_waves": EDGE_WAVES,
                       "plaster": [PLASTER_PATCH, PLASTER_DEG, PLASTER_PX, PLASTER_LOW], "seed": SEED,
                       "painter": version}, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()
