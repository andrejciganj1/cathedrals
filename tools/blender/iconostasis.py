"""The Rus' and Muscovy iconostasis: which icon goes where, panel sizes, and the icon atlas layout
(pure Python, stdlib only; shared by churches/russian_orthodox.py, tools/icons.py and the tests).

Tiers from the floor up (research/periods/russian-orthodox.md F29-F32): the local row with the Royal
Doors and the deacon doors, the Deesis, the Festivals, the Prophets and the Forefathers. Every image
is a public-domain icon recorded in assets/icons/LOCK.json; one atlas image (assets/icons/atlas.webp,
built by tools/icons.py) holds them all, and every icon panel's front face maps one
rectangle of it (ATLAS_W x ATLAS_H px, image row 0 at the top).

Panel coordinates: y (north positive) and z (metres) on the iconostasis' nave face. Seen from the
nave, north is on the left: the Theotokos stands left (north) of the Royal Doors and Christ right
(south), as in the usual arrangement (Kondakov, F30).
"""
from __future__ import annotations

import hashlib
import json

ATLAS_W, ATLAS_H = 4096, 2048
PAD = 8  # px of bled edge round every icon (mipmaps never mix neighbours)

# Elevation of the tiers (floor of the solea at Z0)
Z0 = 0.36
PLINTH = (Z0, 0.80)  # wooden base under the local row
LOCAL = (0.80, 2.95)
DOORS_TOP = 3.31  # Royal Doors leaves 1.7 m wide, Z0 .. DOORS_TOP
DOORS_HALF = 0.85
DEACON_Y, DEACON_HALF, DEACON_TOP = 6.7, 0.42, Z0 + 2.4  # north and south deacon doors (|y| = DEACON_Y)
BEAMS = [(3.35, 3.50), (6.10, 6.25), (7.60, 7.75), (8.90, 9.05)]  # the tiers' shelves (tyabla)
DEESIS = (3.55, 6.05)
FEASTS = (6.30, 7.55)
PROPHETS = (7.80, 8.85)
FOREFATHERS = (9.10, 10.70)
FOREFATHERS_HALF = 3.0  # the top tier stands over the central bay only
TOP_FULL = 9.15  # top of the full-width screen
TOP_CENTRE = 10.85  # top of the forefathers tier
HALF = 9.45  # the screen runs 5 cm into the north and south walls (inner faces at |y| = 9.4)
GAP = 0.10  # between neighbouring icons

# (name, panel width m) per tier, listed north to south; heights are the tier's
# The Virgin north and the Saviour, then the dedication icon, south of the Royal Doors; a saint with scenes of
# his life further out (research/topics/russian-furnishings-painting.md F39 to F41); beyond the deacon doors
# another Virgin and another saint, our choice
_LOCAL_N = [("local_04_nicholas_life", 1.72), ("local_03_theotokos_vladimir", 1.45)]
_LOCAL_S = [("local_02_saviour_zvenigorod", 1.30), ("local_01_trinity", 1.70)]
_LOCAL_OUTER = [("local_05_hodegetria", 9.10, 7.51), ("deesis_08_john_chrysostom", -7.75, -8.80)]  # y north, y south
_DEESIS = [("deesis_09_george", 1.20), ("deesis_06_apostle_peter", 1.20), ("deesis_04_archangel_michael", 1.30),
           ("deesis_02_theotokos", 1.30), ("deesis_01_christ_in_majesty", 1.70), ("deesis_03_john_baptist", 1.30),
           ("deesis_05_archangel_gabriel", 1.30), ("deesis_07_apostle_paul", 1.20), ("deesis_10_demetrius", 1.20)]
_FEASTS = [(n, 0.95) for n in (
    "feasts_01_annunciation", "feasts_02_nativity", "feasts_03_presentation", "feasts_04_baptism",
    "feasts_05_transfiguration", "feasts_06_raising_of_lazarus", "feasts_07_entry_into_jerusalem",
    "feasts_08_last_supper", "feasts_09_crucifixion", "feasts_10_entombment", "feasts_14_harrowing",
    "feasts_11_ascension", "feasts_13_pentecost", "feasts_12_dormition")]
# the Kirillov set of 1497 in its own order with David on the axis (the same topic file, F33); the lost
# panel beside the centre is skipped
_PROPHETS = [(n, 2.58) for n in (
    "prophets_01_habakkuk_jeremiah_jonah", "prophets_05_nathan_haggai_samuel", "prophets_06_hosea_amos_zephaniah",
    "prophets_03_daniel_david_solomon", "prophets_04_ezekiel_isaiah_jacob", "prophets_07_elisha_zechariah_joel",
    "prophets_02_micah_elijah_gideon")]
_FOREFATHERS = [("patriarchs_08_abel", 0.55), ("patriarchs_01_enoch", 0.55), ("patriarchs_06_shem", 0.55),
                ("patriarchs_10_paternity", 1.05), ("patriarchs_07_noah", 0.55), ("patriarchs_09_isaac", 0.55),
                ("patriarchs_02_gad", 0.55)]

# Atlas pixels per metre by tier: the eye-level icons get the most
DENSITY = {"local": 1.0, "doors": 1.0, "deesis": 0.75, "feasts": 0.62, "prophets": 0.5, "forefathers": 0.5}
# Part of the source image used (left, top, right, bottom; fractions), trimming the photos' margins:
# the Novgorod Royal Doors lose their carved crest (the doorway's frame stands for it) and the
# forefathers their arched tops (their corners are bare background in the photos)
EDGE = (0.015, 0.015, 0.985, 0.985)
CROP = {"royal_doors_01_royal_doors_novgorod": (0.04, 0.27, 0.96, 0.985),
        "deesis_08_john_chrysostom": (0.05, 0.01, 0.95, 0.99)}
CROP.update({n: (0.03, 0.16, 0.97, 0.985) for n, _ in _FOREFATHERS})
ROYAL_DOORS = "royal_doors_01_royal_doors_novgorod"


def _row(items, z, centre_gap=0.0):
    """Panels of one tier centred on y = 0, north first; `centre_gap` leaves a gap of that width
    on the axis (the local row's Royal Doors)."""
    total = sum(w for _, w in items) + GAP * (len(items) - 1)
    y = total / 2
    out = []
    for name, w in items:
        out.append((name, y, y - w, z[0], z[1]))
        y -= w + GAP
    return out


def panels():
    """Every icon panel: (name, y_north, y_south, z0, z1, tier); one image may hang twice."""
    out = []
    y = DOORS_HALF + 0.20  # local row north of the doors, outward
    for name, w in reversed(_LOCAL_N):
        out.append((name, y + w, y, LOCAL[0], LOCAL[1], "local"))
        y += w + GAP
    y = -(DOORS_HALF + 0.20)
    for name, w in _LOCAL_S:
        out.append((name, y, y - w, LOCAL[0], LOCAL[1], "local"))
        y -= w + GAP
    out += [(name, yn, ys, LOCAL[0], LOCAL[1], "local") for name, yn, ys in _LOCAL_OUTER]
    out.append((ROYAL_DOORS, DOORS_HALF, -DOORS_HALF, Z0, DOORS_TOP, "doors"))
    for items, z, tier in ((_DEESIS, DEESIS, "deesis"), (_FEASTS, FEASTS, "feasts"),
                           (_PROPHETS, PROPHETS, "prophets"), (_FOREFATHERS, FOREFATHERS, "forefathers")):
        out += [p + (tier,) for p in _row(items, z)]
    return out


def icons():
    """{name: (width m, height m, tier)} of each distinct image, at its largest panel."""
    out = {}
    for name, yn, ys, z0, z1, tier in panels():
        w, h = yn - ys, z1 - z0
        if name not in out or w * h * DENSITY[tier] ** 2 > out[name][0] * out[name][1] * DENSITY[out[name][2]] ** 2:
            out[name] = (w, h, tier)
    return out


SKY = 4  # px: skyline resolution of the packer


def _pack(sizes, scale):
    """Skyline (bottom-left) packing of {name: (w px float, h px float)} at `scale`, tallest first
    (ties by name): each icon goes where its cell's top ends lowest, then leftmost.
    {name: (x0, y0, x1, y1)} of the image area (PAD px inside its cell), or None if it does not fit."""
    order = sorted(sizes, key=lambda n: (-sizes[n][1], n))
    cols = ATLAS_W // SKY
    sky = [0] * cols
    rects = {}
    for n in order:
        w = max(8, round(sizes[n][0] * scale))
        h = max(8, round(sizes[n][1] * scale))
        cw = -(-(w + 2 * PAD) // SKY)  # columns
        ch = h + 2 * PAD
        if cw > cols:
            return None
        best = None
        for c in range(cols - cw + 1):
            y = max(sky[c:c + cw])
            if best is None or y < best[0]:
                best = (y, c)
        y, c = best
        if y + ch > ATLAS_H:
            return None
        for k in range(c, c + cw):
            sky[k] = y + ch
        x = c * SKY
        rects[n] = (x + PAD, y + PAD, x + PAD + w, y + PAD + h)
    return rects


_ATLAS = {}


def atlas():
    """{name: (x0, y0, x1, y1)} in atlas pixels (row 0 at the top): the largest scale (to 1 px per
    metre of density, binary search) at which every icon fits."""
    if "rects" in _ATLAS:
        return dict(_ATLAS["rects"])
    sizes = {n: (w * DENSITY[t], h * DENSITY[t]) for n, (w, h, t) in icons().items()}
    lo, hi = 1.0, 4000.0
    for _ in range(24):
        mid = (lo + hi) / 2
        if _pack(sizes, mid) is None:
            hi = mid
        else:
            lo = mid
    _ATLAS["rects"] = _pack(sizes, float(int(lo)))
    return dict(_ATLAS["rects"])


def uv_rect(name, rects=None):
    """(u0, v0, u1, v1) Blender uvs (v up, image bottom at v = 0) of an icon's atlas rectangle:
    (u0, v0) its bottom left, (u1, v1) its top right."""
    x0, y0, x1, y1 = (rects or atlas())[name]
    return (x0 / ATLAS_W, 1 - y1 / ATLAS_H, x1 / ATLAS_W, 1 - y0 / ATLAS_H)


def layout_hash():
    """sha256 of the atlas layout and crops (tools/icons.py records it next to the atlas image)."""
    data = {"size": [ATLAS_W, ATLAS_H], "pad": PAD, "rects": atlas(), "crop": CROP, "edge": EDGE}
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
