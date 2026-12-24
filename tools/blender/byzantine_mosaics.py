"""Mosaics and marble facing of the Byzantine church: the two atlases' layouts (wallpaint.Atlas).

Marble (research/topics/byzantine-interior.md F7 to F12): a white base to 0.20 m, grey slabs to 1.3 m, a
red band of 0.42 m between white fillets, tall framed panels with mirrored veins, a white cornice; drawn
by tools/murals.py from the marble of textures.py. Mosaics (F29 to F40): photographs of works of the 11th
century at Hosios Loukas, Daphni, Nea Moni and Saint Sophia in Kyiv, each cut to its own outline and set
on one drawn gold ground whose colour its own gold is brought to. The scheme follows those churches; the
exact combination, and which picture hangs where, are ours. Pure Python (tools/murals.py imports it).
"""
from __future__ import annotations

import math

import wallpaint

PAD = 6
M_SIZE = (4096, 4096)
# --- marble ---
M_REGIONS = {
    "dado": (0, 0, 4096, 564), "redband": (0, 564, 4096, 192), "panels": (0, 756, 4096, 1000), "cornice": (0, 1756, 4096, 100),
    "white": (0, 1856, 1024, 524), "greenband": (1024, 1856, 3072, 140),
    "omphalion": (0, 2380, 1716, 1070), "roundel": (1716, 2380, 1070, 1070), "discs": (2786, 2380, 1070, 1070),
}
M_TILES = {"dado": (9.6, 1.3), "redband": (9.6, 0.42), "panels": (9.6, 2.5), "cornice": (9.6, 0.2), "white": (2.4, 1.2),
           "greenband": (7.2, 0.3)}
PANEL_W = 1.2  # eight panels to the tile
MARBLE = wallpaint.Atlas("wall_marble", "assets/murals/byzantine_marble.webp", M_SIZE, PAD, M_REGIONS, M_TILES, ground="white")
OMPHALION = (5.8, 3.6)  # the slab under the dome with its green border (F15), along x and y

# --- mosaics ---
APOSTLES = ("peter", "matthew", "andrew", "luke", "paul", "john", "philip")
BUSTS = ("mark", "james", "bartholomew", "simon")
BISHOPS = ("bishop1", "bishop2", "bishop3", "bishop4", "bishop5")
REGIONS = {
    "anastasis": (0, 0, 1360, 900), "crucifixion": (1360, 0, 1160, 900), "washing": (2520, 0, 1412, 900),
    "dome": (0, 900, 1400, 1400), "nativity": (1400, 900, 1030, 860), "baptism": (2430, 900, 1030, 860),
    "anastasis_chios": (1400, 1760, 1030, 540), "archangel": (2430, 1760, 1030, 540),
    "bishop1": (3460, 900, 212, 700), "bishop2": (3672, 900, 212, 700), "bishop3": (3884, 900, 212, 700),
    "bishop4": (3460, 1600, 212, 700), "bishop5": (3672, 1600, 212, 700),
    "gold": (3060, 2300, 1036, 1036), "christ": (2000, 3340, 900, 500),
    "vine": (0, 3840, 4096, 160), "line": (0, 4000, 4096, 64),
}
REGIONS.update({n: (380 * i, 2300, 380, 1040) for i, n in enumerate(APOSTLES)})
REGIONS.update({n: (500 * i, 3340, 500, 500) for i, n in enumerate(BUSTS)})
TILES = {"gold": (2.4, 2.4), "vine": (9.6, 0.375), "line": (9.6, 0.15)}


def _arch(cx, y0, rx, ry, n=24):
    """Outline of an arched field: the upper half of an ellipse standing on y0."""
    return tuple((round(cx - rx * math.cos(math.pi * k / n), 4), round(y0 - ry * math.sin(math.pi * k / n), 4)) for k in range(n + 1))


def _disc(cx, cy, rx, ry, n=40):
    return tuple((round(cx + rx * math.cos(2 * math.pi * k / n), 4), round(cy + ry * math.sin(2 * math.pi * k / n), 4)) for k in range(n))


# region -> (asset in assets/cc0, quarter turns clockwise, crop, outline of the mosaic kept or None); all
# in fractions of the turned photograph, y down
PHOTOS = {
    "anastasis": ("hl_anastasis", 0, (0.0, 0.11, 1.0, 0.975), _arch(0.5, 0.97, 0.5, 0.845)),
    "crucifixion": ("hl_crucifixion", 0, (0.04, 0.09, 0.985, 1.0), ((0.04, 0.2), (0.16, 0.1), (0.84, 0.1), (0.985, 0.2), (0.985, 1.0), (0.04, 1.0))),
    "washing": ("hl_washing", 1, (0.02, 0.02, 0.98, 0.98), None),
    "dome": ("kyiv_dome", 0, (0.297, 0.213, 0.669, 0.658), _disc(0.483, 0.4355, 0.171, 0.2045)),
    "nativity": ("daphni_nativity", 0, (0.0, 0.0, 1.0, 1.0), ((0.0, 0.04), (0.16, 0.05), (0.29, 0.12), (0.45, 0.14), (0.455, 0.05), (0.62, 0.05), (0.79, 0.1),
                 (0.92, 0.2), (0.985, 0.31), (0.985, 0.7), (0.52, 0.89), (0.51, 0.97), (0.3, 0.985), (0.27, 0.86), (0.19, 0.66), (0.11, 0.5), (0.05, 0.36), (0.0, 0.3))),
    "baptism": ("hl_baptism", 0, (0.0, 0.05, 1.0, 0.93), ((0.03, 0.405), (0.09, 0.31), (0.2, 0.2), (0.35, 0.11), (0.5, 0.075), (0.65, 0.11), (0.8, 0.2),
                (0.92, 0.31), (0.965, 0.405), (0.505, 0.875))),
    "anastasis_chios": ("nea_moni_anastasis", 0, (0.08, 0.12, 0.96, 0.9), ((0.105, 0.47), (0.12, 0.33), (0.2, 0.22), (0.33, 0.155), (0.44, 0.14), (0.6, 0.165), (0.78, 0.24),
                        (0.9, 0.36), (0.945, 0.5), (0.93, 0.62), (0.83, 0.75), (0.68, 0.84), (0.55, 0.875), (0.42, 0.85), (0.25, 0.75), (0.12, 0.6))),
    "archangel": ("daphni_archangel", 0, (0.04, 0.09, 0.96, 0.9), ((0.04, 0.19), (0.2, 0.125), (0.4, 0.105), (0.6, 0.105), (0.8, 0.125), (0.96, 0.19), (0.96, 0.7), (0.8, 0.83),
                  (0.65, 0.885), (0.35, 0.885), (0.2, 0.83), (0.04, 0.7))),
    "christ": ("hl_christ", 0, (0.05, 0.235, 0.9, 0.93), ((0.05, 0.63), (0.17, 0.44), (0.3, 0.315), (0.45, 0.255), (0.6, 0.265), (0.75, 0.33), (0.9, 0.48), (0.9, 0.905), (0.05, 0.94))),
    "bishop1": ("kyiv_bishops_left", 0, (0.0, 0.14, 0.2, 0.89), None), "bishop2": ("kyiv_bishops_left", 0, (0.215, 0.14, 0.435, 0.89), None),
    "bishop3": ("kyiv_bishops_left", 0, (0.44, 0.14, 0.625, 0.89), None), "bishop4": ("kyiv_bishops_left", 0, (0.62, 0.14, 0.8, 0.89), None),
    "bishop5": ("kyiv_bishops_left", 0, (0.815, 0.14, 1.0, 0.89), None),
}
PHOTOS.update({n: (f"hl_{n}", 0, (0.03, 0.05, 0.97, 0.99), None) for n in APOSTLES})
PHOTOS.update({n: (f"hl_{n}_bust", 0, (0.02, 0.02, 0.98, 0.98), None) for n in BUSTS})
FIELD = (196, 156, 72)  # sRGB: textures.py mosaic_gold's field, which every photograph's gold is brought to
FEATHER = 0.012  # of the photograph's width, over which an outline runs out into the drawn gold
MOSAIC = wallpaint.Atlas("mosaics", "assets/murals/byzantine_mosaics.webp", M_SIZE, PAD, REGIONS, TILES, ground="gold", others=(MARBLE,))


def marble(w, top, shift=0.0, z0=0.0, first=None):
    """The marble zones on a wall from the floor z0 to the cornice's top edge `top`: base and slabs, red
    band, panels, cornice; `first` puts a cornice there and a second row of panels above it."""
    w.strip("dado", z0, shift=shift).strip("redband", z0 + 1.3, shift=shift)
    z = z0 + 1.72
    for t in ([first] if first else []) + [top]:
        w.strip("panels", z, shift=shift, height=t - 0.2 - z).strip("cornice", t - 0.2)
        z = t
    return w
